import json
import time
import pytest
from types import SimpleNamespace

from harness.automatic_recovery import CONSECUTIVE_LIMITS, AutomaticRecovery, AutomaticProviderRecovery, TenantGate, error_kind, recovery_class
from harness.task_clock import TaskRunner
from harness.runner import WallBudgetExpired, EvaluationStopped
from test_provider_recovery import ClockFake
from test_runner import Provider


class Runner(AutomaticRecovery, TaskRunner):
    pass


def make(tmp_path, monkeypatch, response, calls=8):
    monkeypatch.setenv('GAMEBENCH_API_GATE_ROOT', str(tmp_path/'gate'))
    provider = Provider(response)
    provider.metadata = {'transport': 'offline', 'model': 'test'}
    runner = Runner(ClockFake(), provider, tmp_path/'episode', max_calls=calls,
                    wall_seconds=10, provider_wait_budget='separate')
    waits = []
    runner._wait_for_provider = lambda seconds: waits.append(seconds)
    runner.maximum_provider_wait_seconds = 10000
    # Test transport recovery without real-time admission waits.
    runner.before_model_request = lambda: None
    return runner, provider, waits


def test_filtered_stream_discards_tools_and_retries_without_memory(tmp_path, monkeypatch):
    count = []
    def reply(messages):
        count.append(1)
        return {'usage': {'prompt_tokens': 1, 'completion_tokens': 2}, 'choices': [{
            'finish_reason': 'content_filter' if len(count) < 5 else 'tool_calls',
            'message': {'content': 'FILTERED_TEXT' if len(count) < 5 else 'ready',
                        'tool_calls': [{'function': {'name': 'observe', 'arguments': '{"advance_ms":100}'}}]}}]}
    runner, provider, waits = make(tmp_path, monkeypatch, reply, calls=1)
    result = runner.run()
    assert result['completed_calls'] == 1 and runner.adapter.windows == [100]
    assert waits == [15]*4 and result['completion_tokens'] == 10
    assert 'FILTERED_TEXT' not in json.dumps(provider.requests)


def test_rate_limit_waits_half_hour_and_no_three_retry_cutoff(tmp_path, monkeypatch):
    class Limited(Exception):
        status_code = 429
    attempts=[]
    def fail(messages):
        attempts.append(1)
        if len(attempts)<5:raise Limited('rate limit')
        return {'choices':[{'message':{'tool_calls':[{'function':{
            'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    runner, _, waits = make(tmp_path, monkeypatch, fail, calls=1)
    result = runner.run()
    assert result['model_calls'] == 5 and waits == [1800]*4
    assert runner.adapter.windows==[100] and result['evaluation_calls_used']==1
    cooldowns = json.loads((tmp_path/'gate/tenant-recovery.json').read_text())['model_cooldowns']
    assert list(cooldowns.values())[0] > time.monotonic()


def test_rate_limit_with_several_keys_cools_only_that_key(tmp_path, monkeypatch):
    class Limited(Exception):
        status_code = 429
    used = []
    def reply(messages):
        if provider.current_key in ('k0', 'k1'):
            raise Limited('rate limit')
        return {'choices':[{'message':{'tool_calls':[{'function':{
            'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    runner, provider, waits = make(tmp_path, monkeypatch, reply, calls=1)
    provider.key_envs, provider.cooling_keys, provider._slot = ['k0', 'k1', 'k2'], set(), -1
    provider.current_key = 'k0'
    def complete(messages, tools, timeout):
        # Same key choice as harness.provider_gateway.Gateway.complete.
        slots = [(provider._slot+step) % 3 for step in range(1, 4)]
        provider._slot = next((s for s in slots if provider.key_envs[s] not in provider.cooling_keys), slots[0])
        provider.current_key = provider.key_envs[provider._slot]
        used.append(provider.current_key)
        return reply(messages)
    provider.complete = complete
    result = runner.run()
    # Each rate-limited key is switched at once instead of pausing the model.
    assert used == ['k0', 'k1', 'k2'] and waits == [0, 0] and result['completed_calls'] == 1
    state = json.loads((tmp_path/'gate/tenant-recovery.json').read_text())
    assert set(state['key_cooldowns']) == {'k0', 'k1'} and not state.get('model_cooldowns')
    errors = [json.loads(line) for line in (tmp_path/'episode/provider-errors.jsonl').read_text().splitlines()]
    assert [(e['rate_limited_key'], e['api_key_switch'], e['consecutive_retry']) for e in errors] == [
        ('k0', True, 0), ('k1', True, 0)]
    # Once every key cools down the episode waits for the earliest one and the
    # model pauses at the shared admission gate.
    provider.current_key = 'k2'
    assert 1790 < runner._cool_key('k2', 1800) <= 1800
    gate = TenantGate(tmp_path/'gate', 'test', interval=0)
    assert set(gate.cooling_keys()) == {'k0', 'k1', 'k2'}


def test_auth_pauses_but_episode_deadline_is_not_a_provider_error():
    assert error_kind(SimpleNamespace(status_code=401)) == 'configuration'
    assert error_kind(WallBudgetExpired()) is None
    assert error_kind(SimpleNamespace(status_code=428, body={'error': {'type': 'content_filter'}})) == 'content_filter'


def test_rate_limit_cooldown_blocks_only_that_model(tmp_path):
    a = TenantGate(tmp_path, 'a', interval=0)
    b = TenantGate(tmp_path, 'b', interval=0)
    a.transact(cooldown=1800)
    assert a.try_acquire() is None
    lease = b.try_acquire()
    assert lease
    lease.release()


def test_model_cooldown_from_older_code_does_not_block_a_usable_key(tmp_path):
    a = TenantGate(tmp_path, 'a', interval=0)
    a.transact(cooldown=1800)  # written by an episode with single-model cooldowns
    keyed = TenantGate(tmp_path, 'a', interval=0)
    keyed.key_envs = ['k0', 'k1']
    keyed.cool_key('k0', 1800)
    lease = keyed.try_acquire()
    assert lease
    lease.release()
    keyed.cool_key('k1', 1800)
    assert keyed.try_acquire() is None


def test_pre_v2_waiters_keep_their_rule_without_blocking_v2(tmp_path):
    # Legacy processes share the root: their tenant-wide cooldown and 30s
    # spacing hold them back, but v2 waiters behind them are admitted.
    now = time.monotonic()
    (tmp_path/'tenant-recovery.json').write_text(json.dumps({'cooldown_until': now+1800, 'next_admission': now-25}))
    (tmp_path/'admission-queue.json').write_text(json.dumps([{'token': 'legacy', 'model': 'x', 'pid': 1}]))
    (tmp_path/'waiter-legacy.lock').touch()
    legacy = (tmp_path/'waiter-legacy.lock').open('a+')
    import fcntl
    fcntl.flock(legacy, fcntl.LOCK_EX)
    lease = TenantGate(tmp_path, 'b', interval=0).try_acquire()
    assert lease
    lease.release()
    legacy.close()


def test_wait_allowance_is_still_bounded(tmp_path, monkeypatch):
    runner, _, waits = make(tmp_path, monkeypatch, None)
    runner.deadline = time.monotonic()+100
    runner.maximum_provider_wait_seconds = 50
    runner.output.mkdir()
    runner.provider_suspended=lambda event:runner.stop.set()
    with pytest.raises(EvaluationStopped):runner._provider_suspended(60)
    assert json.loads((runner.output/'provider-pause.json').read_text())['state']=='stopped_by_user'


def test_default_works_for_arbitrary_models_without_gate_setup(tmp_path, monkeypatch):
    monkeypatch.delenv('GAMEBENCH_API_GATE_ROOT', raising=False)
    assert recovery_class() is AutomaticProviderRecovery
    class DefaultRunner(recovery_class(), TaskRunner): pass
    failure = type('APIConnectionError', (Exception,), {})
    sent = []
    def reply(messages):
        sent.append(messages)
        if len(sent) <= 5:
            raise failure('temporary service interruption')
        return {'choices': [{'message': {'tool_calls': [{'function': {
            'name': 'observe', 'arguments': '{"advance_ms":100}'}}]}}]}
    provider = Provider(reply)
    provider.metadata = {'transport': 'offline', 'model': 'an-unlisted-future-model'}
    runner = DefaultRunner(ClockFake(), provider, tmp_path/'default', max_calls=1, wall_seconds=1000)
    waits = []
    runner._wait_for_provider = waits.append
    result = runner.run()
    assert result['completed_calls'] == 1 and runner.adapter.windows == [100]
    assert waits == [30, 60, 120, 240, 300]
    metadata = json.loads((tmp_path/'default/manifest.json').read_text())
    assert metadata['provider_pacing']['provider_wait_budget'] == 'separate'
    assert metadata['provider_recovery']['maximum_consecutive_retries'] == CONSECUTIVE_LIMITS
    assert metadata['provider_recovery']['rate_limit_minimum_wait_seconds'] == 1800
    assert metadata['automatic_recovery']['version'] == metadata['provider_recovery']['policy']


def test_http_filter_timeout_retry_after_and_explicit_wall_budget(tmp_path, monkeypatch):
    runner, _, waits = make(tmp_path, monkeypatch, None)
    runner.output.mkdir()
    runner.deadline = time.monotonic()+10000
    limited = type('RateLimitError', (Exception,), {})('RPM')
    limited.response = SimpleNamespace(headers={'retry-after': '2400'})
    assert runner.recover_provider_error(limited)
    assert waits == [2400]
    filtered = type('HTTPError', (Exception,), {})('filtered')
    filtered.status_code = 400
    filtered.body = {'error': {'type': 'content_filter'}}
    assert runner.recover_provider_error(filtered)
    assert waits[-1] == 15
    assert runner.recover_provider_error(TimeoutError('request timed out'))
    assert waits[-1] == 120
    runner.calls = runner.max_calls
    assert runner.recover_provider_error(limited)
    runner.calls = 1
    runner.provider_wait_budget = 'included'
    runner.deadline = time.monotonic()+100
    assert runner.recover_provider_error(limited)
    assert len(waits) == 5


def test_gate_isolated_between_api_services(tmp_path, monkeypatch):
    monkeypatch.setenv('GAMEBENCH_API_GATE_ROOT', str(tmp_path/'gate'))
    def create(url, model, directory):
        provider = Provider(None)
        provider.metadata = {'model': model, 'base_url': url, 'transport': 'offline'}
        return Runner(ClockFake(), provider, tmp_path/directory, wall_seconds=1000)
    theta = create('https://theta.example/v1', 'a', 'theta')
    glink = create('https://glink.example/v1', 'a', 'glink')
    other_theta = create('https://theta.example/v1/', 'b', 'other-theta')
    lease = theta._gate.try_acquire()
    assert lease is not None
    lease.release()
    # Admission spacing is shared within one API service only.
    assert other_theta._gate.try_acquire() is None
    lease = glink._gate.try_acquire()
    assert lease is not None
    lease.release()


def test_harness_cli_uses_default_policy_without_starting_game(tmp_path, monkeypatch):
    import sys
    from harness import __main__ as cli
    monkeypatch.delenv('GAMEBENCH_API_GATE_ROOT', raising=False)
    seen = []
    def no_game(self, **kwargs):
        seen.append(self.backend_metadata())
        return {'status': 'call_budget'}
    monkeypatch.setattr(TaskRunner, 'run', no_game)
    monkeypatch.setattr(sys, 'argv', ['game-harness', 'smoke', '--game', 'spire',
                                    '--output', str(tmp_path/'cli')])
    assert cli.main() == 0
    assert seen[0]['provider_recovery']['maximum_consecutive_retries'] == CONSECUTIVE_LIMITS
    assert seen[0]['provider_pacing']['provider_wait_budget'] == 'separate'


