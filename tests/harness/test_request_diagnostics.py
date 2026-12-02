import json
import threading
import time
from types import SimpleNamespace

import pytest

from harness.request_diagnostics import RequestDiagnostics, observed_events, safe_snapshot
from integrations.native_spire.runner import Gateway, normalize_response
from integrations.native_spire.streaming import chat_stream
from test_provider_recovery import ClockFake, RecoveryRunner


RAW = {'status': 'completed', 'output': [{'type': 'function_call', 'call_id': 'one',
       'name': 'observe', 'arguments': '{"advance_ms":100}'}]}
EVENTS = [{'type': 'response.function_call_arguments.delta', 'delta': 'PRIVATE_SENTINEL'},
          {'type': 'response.completed', 'response': RAW}]


def gateway(create, transport='responses'):
    provider = Gateway.__new__(Gateway)
    provider.streaming = True
    provider.transport = transport
    provider.stream_compatibility = 'strict'
    provider.model = 'offline-test'
    provider.options = {}
    provider.metadata = {'transport': 'offline'}
    provider._request_diagnostics = RequestDiagnostics()
    client = SimpleNamespace(responses=SimpleNamespace(create=create),
                             chat=SimpleNamespace(completions=SimpleNamespace(create=create)),
                             close=lambda: None)
    client.with_options = lambda **kwargs: client
    provider.client = client
    return provider


class Stream:
    def __init__(self, events): self.events = events
    def __enter__(self): return iter(self.events)
    def __exit__(self, *args): pass


@pytest.mark.parametrize('stage,count,terminal', [('headers', 0, False), ('partial', 1, False), ('terminal', 2, True)])
def test_real_gateway_timeout_stages_do_not_release_late_actions(tmp_path, monkeypatch, stage, count, terminal):
    import harness.runner
    # A stuck transport is abandoned after this grace; max_calls=1 leaves no retry.
    monkeypatch.setattr(harness.runner, 'REQUEST_GRACE_SECONDS', .05)
    release = threading.Event()
    finished = threading.Event()
    requests = []
    def events():
        yield EVENTS[0]
        if stage == 'partial': release.wait(5)
        yield EVENTS[1]
        if stage == 'terminal': release.wait(5)
    def create(**kwargs):
        requests.append(kwargs)
        if stage == 'headers': release.wait(5)
        return Stream(events())
    provider = gateway(create)
    complete = provider.complete
    def tracked(*args):
        try: return complete(*args)
        finally: finished.set()
    provider.complete = tracked
    adapter = ClockFake()
    output = tmp_path / stage
    try:
        result = RecoveryRunner(adapter, provider, output, timeout=.08, wall_seconds=2,
                                max_calls=1, observation_binding='request').run()
        assert result['status'] == 'request_timeout'
        assert result['completed_calls'] == 0 and not adapter.windows
        assert len(requests) == 1
        row = json.loads((output / 'request-events.jsonl').read_text())
        assert row['event'] == 'request_deadline' and row['transport_worker_alive']
        assert not row['episode_wall_budget_exhausted']
        trace = row['provider']
        assert trace['available'] and trace['sdk_events_received'] == count
        assert trace['terminal_marker_seen'] is terminal
        assert trace['phase'] == ('awaiting_response_headers' if stage == 'headers' else 'reading_response_stream')
        assert 'PRIVATE_SENTINEL' not in json.dumps(row)
    finally:
        release.set()
        assert finished.wait(2)
    assert not adapter.windows and not adapter.sent


@pytest.mark.parametrize('transport', ['responses', 'chat.completions'])
def test_gateway_observations_preserve_normal_reply_and_request_options(transport):
    events = EVENTS if transport == 'responses' else [
        {'choices': [{'delta': {'content': 'public', 'reasoning_content': 'PRIVATE_SENTINEL'}, 'finish_reason': 'stop'}]}]
    requests = []
    def create(**kwargs):
        requests.append(kwargs)
        return Stream(events)
    provider = gateway(create, transport)
    started = time.monotonic()
    result = provider.complete([], [], 42)
    assert result == (normalize_response(RAW) if transport == 'responses' else chat_stream(events))
    trace = safe_snapshot(provider, request_started_at=started)
    assert trace['phase'] == 'completed' and trace['terminal_marker_seen']
    assert trace['sdk_events_received'] == len(events)
    assert trace['configured_timeout_seconds'] == 42
    assert requests[0]['stream'] and requests[0]['parallel_tool_calls'] is False
    assert 'PRIVATE_SENTINEL' not in json.dumps(trace)


def test_provider_exception_records_type_and_status_without_message():
    class ServiceError(Exception): status_code = 503
    def create(**kwargs): raise ServiceError('PRIVATE_SENTINEL')
    provider = gateway(create)
    with pytest.raises(ServiceError): provider.complete([], [], 42)
    trace = safe_snapshot(provider)
    assert trace['phase'] == 'provider_exception' and trace['http_status'] == 503
    assert 'PRIVATE_SENTINEL' not in json.dumps(trace)


def test_stale_trace_is_unavailable_and_nonfinite_and_unapproved_fields_are_removed():
    raw = {'available': True, 'phase': 'completed', 'started_at': 10,
           'finished_at': float('nan'), 'last_sdk_event_at': float('inf'),
           'sdk_events_received': True, 'http_status': 'PRIVATE_SENTINEL',
           'body': 'PRIVATE_SENTINEL', 'exception_type': 'PRIVATE_SENTINEL'}
    provider = SimpleNamespace(request_diagnostics=lambda: raw)
    assert safe_snapshot(provider, request_started_at=11) == {
        'available': False, 'reason': 'no_current_request_diagnostics'}
    trace = safe_snapshot(provider, request_started_at=9)
    assert trace['available'] and 'finished_at' not in trace and 'last_sdk_event_at' not in trace
    assert 'sdk_events_received' not in trace and 'PRIVATE_SENTINEL' not in json.dumps(trace, allow_nan=False)
    for invalid in (None, [], {'available': True, 'started_at': float('nan')}):
        provider.request_diagnostics = lambda: invalid
        assert not safe_snapshot(provider, request_started_at=9)['available']


def test_sdk_objects_are_yielded_unchanged_and_previous_counts_reset():
    diagnostics = RequestDiagnostics()
    diagnostics.start(10, True)
    event = SimpleNamespace(type='response.completed', response='PRIVATE_SENTINEL')
    assert list(observed_events([event], diagnostics, 'responses'))[0] is event
    diagnostics.start(20, True)
    trace = diagnostics.snapshot()
    assert trace['request_sequence'] == 2 and trace['sdk_events_received'] == 0
    assert not trace['terminal_marker_seen'] and trace['response_headers_at'] is None


@pytest.mark.parametrize('failed', [False, True])
def test_late_abandoned_request_cannot_overwrite_current_diagnostics(failed):
    diagnostics = RequestDiagnostics()
    started, release = threading.Event(), threading.Event()
    def late_request():
        diagnostics.start(600, True)
        started.set()
        release.wait(2)
        diagnostics.headers_received()
        diagnostics.event_received(terminal=True)
        diagnostics.finish(ValueError('old failure') if failed else None)
    worker = threading.Thread(target=late_request)
    worker.start()
    try:
        assert started.wait(2)
        diagnostics.start(600, True)
        diagnostics.headers_received()
        diagnostics.event_received()
        current = diagnostics.snapshot()
    finally:
        release.set()
        worker.join(2)
    assert not worker.is_alive()
    assert diagnostics.snapshot() == current
    assert current['request_sequence'] == 2 and current['sdk_events_received'] == 1
    assert current['phase'] == 'reading_response_stream' and not current['terminal_marker_seen']
    diagnostics.finish()
    assert diagnostics.snapshot()['phase'] == 'completed'


def test_logging_delay_does_not_inflate_recorded_provider_latency(tmp_path, monkeypatch):
    provider = gateway(lambda **kwargs: Stream(EVENTS))
    original = RecoveryRunner.record_request_boundary
    def delayed(self, *args, **kwargs):
        time.sleep(.15)
        return original(self, *args, **kwargs)
    monkeypatch.setattr(RecoveryRunner, 'record_request_boundary', delayed)
    result = RecoveryRunner(ClockFake(), provider, tmp_path/'normal', wall_seconds=2,
                            max_calls=1, observation_binding='request').run()
    assert result['status'] == 'call_budget' and result['completed_calls'] == 1
    assert result['request_latency_ms'][0] < 100
