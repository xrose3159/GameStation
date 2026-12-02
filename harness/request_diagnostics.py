"""Content-free observations of one synchronous provider request's progress."""
import math
import threading
import time


class RequestDiagnostics:
    def __init__(self):
        self.lock = threading.Lock()
        self.local = threading.local()
        self.state = {'available': False}
        self.sequence = 0

    def start(self, timeout, streaming):
        with self.lock:
            self.sequence += 1
            self.state = {'available': True, 'request_sequence': self.sequence,
                'phase': 'awaiting_response_headers' if streaming else 'awaiting_complete_response',
                'started_at': time.monotonic(), 'configured_timeout_seconds': timeout,
                'response_headers_at': None, 'last_sdk_event_at': None,
                'sdk_events_received': 0, 'terminal_marker_seen': False,
                'finished_at': None, 'exception_type': None, 'http_status': None}
            self.local.state = self.state

    def headers_received(self):
        with self.lock:
            if getattr(self.local, 'state', None) is not self.state:
                return
            self.state.update(phase='reading_response_stream', response_headers_at=time.monotonic())

    def event_received(self, terminal=False):
        with self.lock:
            if getattr(self.local, 'state', None) is not self.state:
                return
            self.state['sdk_events_received'] += 1
            self.state['last_sdk_event_at'] = time.monotonic()
            self.state['terminal_marker_seen'] |= terminal

    def finish(self, exception=None):
        with self.lock:
            if getattr(self.local, 'state', None) is not self.state:
                return
            self.state.update(phase='provider_exception' if exception else 'completed',
                              finished_at=time.monotonic(),
                              exception_type=type(exception).__name__ if exception else None,
                              http_status=getattr(exception, 'status_code', None))

    def snapshot(self):
        with self.lock:
            return dict(self.state)


def observed_events(events, diagnostics, transport):
    """Count SDK events and completion markers without retaining any content."""
    for event in events:
        if transport == 'responses':
            kind = event.get('type') if isinstance(event, dict) else getattr(event, 'type', None)
            terminal = kind in ('response.completed', 'response.incomplete', 'response.failed')
        else:
            choices = event.get('choices', []) if isinstance(event, dict) else getattr(event, 'choices', [])
            terminal = any((c.get('finish_reason') if isinstance(c, dict)
                            else getattr(c, 'finish_reason', None)) is not None for c in choices)
        diagnostics.event_received(terminal)
        yield event


def safe_snapshot(provider, *, request_started_at=None):
    """Third-party provider diagnostics cannot inject body text into this log."""
    method = getattr(provider, 'request_diagnostics', None)
    if not callable(method):
        return {'available': False}
    try:
        raw = method()
        started = raw.get('started_at')
        if request_started_at is not None and (type(started) not in (int, float)
                or not math.isfinite(started) or started < request_started_at):
            return {'available': False, 'reason': 'no_current_request_diagnostics'}
        result = {'available': raw.get('available') is True}
        phases = {'awaiting_response_headers', 'awaiting_complete_response',
                  'reading_response_stream', 'completed', 'provider_exception'}
        if raw.get('phase') in phases:
            result['phase'] = raw['phase']
        for key in ('request_sequence', 'started_at', 'configured_timeout_seconds',
                    'response_headers_at', 'last_sdk_event_at', 'sdk_events_received',
                    'finished_at', 'http_status'):
            value = raw.get(key)
            if value is None or (type(value) in (int, float) and math.isfinite(value)):
                result[key] = value
        result['terminal_marker_seen'] = raw.get('terminal_marker_seen') is True
        return result
    except Exception as exc:
        return {'available': False, 'diagnostic_error_type': type(exc).__name__}
