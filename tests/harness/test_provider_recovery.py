import json
import time
import pytest
from harness.provider_recovery import PausedProviderRecovery
from harness.provider_recovery import retry_delay
from harness.provider_recovery import channel_unavailable
from types import SimpleNamespace
from harness.task_clock import TaskRunner
from test_runner import Fake,Provider
from harness.runner import WallBudgetExpired

class ClockFake(Fake):
    native_decision_clock=True
    def __init__(self):super().__init__();self.windows=[]
    def advance_window(self,ms):self.windows.append(ms);return {'paused':True}
class RecoveryRunner(PausedProviderRecovery,TaskRunner):pass


def test_public_budget_reflects_pacing_wall_limit_and_pending_wait(tmp_path,monkeypatch):
    now=[100.0]
    clock=SimpleNamespace(monotonic=lambda:now[0])
    monkeypatch.setattr('harness.runner.time',clock)
    monkeypatch.setattr('harness.provider_recovery.time',clock)
    runner=RecoveryRunner(ClockFake(),Provider(lambda m:None),tmp_path,max_calls=100,minimum_request_interval=60)
    runner.deadline=3700
    assert runner.remaining_budget()['request_capacity_upper_bound']==60
    runner.calls=10;runner.deadline=220;runner.last_request_started=90
    assert runner.remaining_budget()['request_capacity_upper_bound']==2
    runner.deadline=150
    assert runner.remaining_budget()['request_capacity_upper_bound']==0
    runner.deadline=3700;runner.calls=99
    assert runner.remaining_budget()['request_capacity_upper_bound']==1


def test_registered_pacing_waits_while_paused_without_spending_requests(tmp_path,monkeypatch):
    adapter=ClockFake();runner=RecoveryRunner(adapter,Provider(lambda m:None),tmp_path,minimum_request_interval=60)
    now=[10.0];waits=[]
    monkeypatch.setattr('harness.provider_recovery.time',SimpleNamespace(monotonic=lambda:now[0]))
    runner.stop=SimpleNamespace(wait=lambda seconds:(waits.append(seconds),now.__setitem__(0,now[0]+seconds)))
    runner.calls=1;runner.last_request_started=0;runner.deadline=180
    runner.before_model_request()
    assert waits==[50] and runner.calls==1 and not adapter.windows
    row=json.loads((tmp_path/'provider-pacing.jsonl').read_text())
    assert row['before_call']==2 and row['counts_toward_wall_budget'] and row['simulation_paused']
    runner.last_request_started=60;runner.deadline=75
    with pytest.raises(WallBudgetExpired):runner.before_model_request()
    assert now[0]==75 and waits==[50,15] and runner.calls==1 and not adapter.windows


def test_pacing_exhausts_wall_budget_without_sending_another_request(tmp_path):
    adapter=ClockFake();starts=[]
    def response(messages):
        starts.append(time.monotonic())
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    runner=RecoveryRunner(adapter,Provider(response),tmp_path/'run',wall_seconds=.5,max_calls=5,
                          minimum_request_interval=5)
    result=runner.run()
    assert result['status']=='wall_budget' and result['error'] is None
    assert result['model_calls']==len(starts)==1 and adapter.windows==[100]
    manifest=json.loads((tmp_path/'run/manifest.json').read_text())
    assert manifest['provider_pacing']['minimum_interval_seconds']==5


def test_pacing_applies_to_actual_request_starts_and_preserves_actions(tmp_path):
    adapter=ClockFake();starts=[]
    def response(messages):
        starts.append(time.monotonic())
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    result=RecoveryRunner(adapter,Provider(response),tmp_path/'run',wall_seconds=10,max_calls=2,
                          minimum_request_interval=.2).run()
    assert result['status']=='call_budget' and result['model_calls']==2
    assert starts[1]-starts[0]>=.19 and adapter.windows==[100,100]


@pytest.mark.parametrize('interval',[-1,True,float('inf'),float('nan')])
def test_invalid_pacing_is_rejected(interval,tmp_path):
    with pytest.raises(ValueError,match='minimum_request_interval'):
        RecoveryRunner(ClockFake(),Provider(lambda m:None),tmp_path,minimum_request_interval=interval)


def test_rate_limits_respect_real_cooldowns():
    limited=SimpleNamespace(status_code=429)
    assert [retry_delay(limited,i) for i in range(3)]==[60,120,240]
    limited.response=SimpleNamespace(headers={'retry-after':'93'})
    assert retry_delay(limited,0)==93
    limited.response=SimpleNamespace(headers={'retry-after-ms':'2500'})
    assert retry_delay(limited,0)==2.5
    limited.response=SimpleNamespace(headers={'retry-after':'nan'})
    assert retry_delay(limited,0)==60
    assert retry_delay(SimpleNamespace(status_code=503),1)==2


def test_only_explicit_gateway_channel_exhaustion_is_transient(tmp_path,monkeypatch):
    class NotFoundError(Exception):
        status_code=404
        def __init__(self,code):self.body={'error':{'code':code}}
    assert channel_unavailable(NotFoundError('channel_not_found'))
    assert retry_delay(NotFoundError('channel_not_found'),1)==120
    assert not channel_unavailable(NotFoundError('model_not_found'))
    assert not channel_unavailable(SimpleNamespace(status_code=404,body='Not Found'))
    monkeypatch.setattr('harness.provider_recovery.retry_delay',lambda *args:0)
    adapter=ClockFake();calls=[]
    def unavailable_then_ready(messages):
        calls.append(1)
        assert adapter.windows==[]
        if len(calls)==1:raise NotFoundError('channel_not_found')
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    result=RecoveryRunner(adapter,Provider(unavailable_then_ready),tmp_path/'recover',max_calls=2,wall_seconds=10).run()
    assert result['completed_calls']==1 and adapter.windows==[100]
    def wrong_model(messages):raise NotFoundError('model_not_found')
    provider=Provider(wrong_model)
    result=RecoveryRunner(ClockFake(),provider,tmp_path/'wrong-model',max_calls=5,wall_seconds=10).run()
    assert result['status']=='error' and len(provider.requests)==1


def test_connection_retry_preserves_paused_clock_and_records_failure(tmp_path):
    adapter=ClockFake();calls=[]
    Connection=type('APIConnectionError',(Exception,),{})
    def response(messages):
        calls.append(1)
        assert adapter.windows==[]
        if len(calls)==1:raise Connection('temporary disconnect')
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':json.dumps({'advance_ms':100})}}]}}]}
    result=RecoveryRunner(adapter,Provider(response),tmp_path/'run',max_calls=2,wall_seconds=10).run()
    assert result['status']=='call_budget' and adapter.windows==[100]
    failure=json.loads((tmp_path/'run/provider-errors.jsonl').read_text())
    assert failure['call']==1 and failure['simulation_paused']


def test_auth_error_is_not_retried_and_evidence_is_preserved(tmp_path):
    adapter=ClockFake()
    def response(messages):raise ValueError('invalid profile')
    provider=Provider(response)
    result=RecoveryRunner(adapter,provider,tmp_path/'run',max_calls=10,wall_seconds=10).run()
    assert result['status']=='error' and len(provider.requests)==1 and not adapter.windows
    assert 'PRIVATE_SENTINEL' in (tmp_path/'run/private/outcome.json').read_text()


def test_success_resets_backoff_but_consecutive_failures_remain_bounded(tmp_path,monkeypatch):
    delays=[]
    monkeypatch.setattr('harness.provider_recovery.retry_delay',lambda exc,count:delays.append(count) or 0)
    Connection=type('APIConnectionError',(Exception,),{})
    n=0
    def intermittent(messages):
        nonlocal n
        n+=1
        if n%2:raise Connection('temporary')
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    result=RecoveryRunner(ClockFake(),Provider(intermittent),tmp_path/'intermittent',max_calls=8,wall_seconds=30).run()
    assert result['status']=='call_budget' and result['completed_calls']==4
    assert delays==[0,0,0,0]
    delays.clear()
    def broken(messages):raise Connection('continuous')
    result=RecoveryRunner(ClockFake(),Provider(broken),tmp_path/'broken',max_calls=8,wall_seconds=30).run()
    assert result['status']=='error' and result['model_calls']==4
    assert delays==[0,1,2]


def test_long_episode_can_recover_more_than_twelve_times_without_extra_requests(tmp_path,monkeypatch):
    monkeypatch.setattr('harness.provider_recovery.retry_delay',lambda *args:0)
    Connection=type('APIConnectionError',(Exception,),{})
    calls=[];adapter=ClockFake()
    def alternating(messages):
        calls.append(1)
        if len(calls)%2:raise Connection('intermittent service failure')
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    runner=RecoveryRunner(adapter,Provider(alternating),tmp_path/'long',max_calls=30,wall_seconds=30)
    result=runner.run()
    assert result['status']=='call_budget' and result['model_calls']==len(calls)==30
    assert result['completed_calls']==15 and adapter.windows==[100]*15
    assert runner.provider_retries==15
    policy=runner.backend_metadata()['provider_recovery']
    assert policy['maximum_retries_per_episode']==29 and policy['retries_count_toward_request_budget']


def test_separate_pacing_allows_same_actions_without_charging_idle_time(tmp_path):
    adapter=ClockFake();starts=[]
    def response(messages):
        starts.append(time.monotonic())
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    result=RecoveryRunner(adapter,Provider(response),tmp_path/'separate',wall_seconds=.2,max_calls=2,
                          minimum_request_interval=.3,provider_wait_budget='separate').run()
    assert result['status']=='call_budget' and result['completed_calls']==2
    assert adapter.windows==[100,100] and starts[1]-starts[0]>=.29
    assert result['wall_seconds']>=.3 and result['active_wall_seconds']<.2
    assert result['excluded_provider_wait_seconds']>=.25
    row=json.loads((tmp_path/'separate/provider-pacing.jsonl').read_text())
    assert row['counts_toward_wall_budget'] is False and row['simulation_paused']


def test_separate_wait_allowance_failure_is_not_a_game_score(tmp_path):
    adapter=ClockFake()
    def response(messages):
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    result=RecoveryRunner(adapter,Provider(response),tmp_path/'cap',wall_seconds=.2,max_calls=2,
                          minimum_request_interval=5,provider_wait_budget='separate').run()
    assert result['status']=='error' and 'allowance exhausted' in result['error']
    assert result['model_calls']==1 and adapter.windows==[100]
    assert result['excluded_provider_wait_seconds']==0


def test_model_inference_is_still_charged_with_separate_waiting(tmp_path):
    adapter=ClockFake()
    def slow(messages):
        time.sleep(.3)
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    result=RecoveryRunner(adapter,Provider(slow),tmp_path/'inference',wall_seconds=.1,max_calls=2,
                          provider_wait_budget='separate').run()
    assert result['status']=='wall_budget' and result['completed_calls']==0
    assert not adapter.windows and result['excluded_provider_wait_seconds']==0


def test_separate_backoff_recovers_without_using_active_budget(tmp_path,monkeypatch):
    monkeypatch.setattr('harness.provider_recovery.retry_delay',lambda *args:.3)
    adapter=ClockFake();requests=[]
    Connection=type('APIConnectionError',(Exception,),{})
    def response(messages):
        requests.append(messages)
        if len(requests)==1:raise Connection('temporary')
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    result=RecoveryRunner(adapter,Provider(response),tmp_path/'retry',wall_seconds=.2,max_calls=2,
                          provider_wait_budget='separate').run()
    assert result['status']=='call_budget' and result['completed_calls']==1
    assert len(requests)==2 and adapter.windows==[100]
    assert result['excluded_provider_wait_seconds']>=.3
    row=json.loads((tmp_path/'retry/provider-errors.jsonl').read_text())
    assert row['counts_toward_wall_budget'] is False


def test_separate_wait_budget_is_part_of_comparability_contract(tmp_path):
    from integrations.evaluation_report import contract
    adapter=ClockFake()
    def response(messages):
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":0}'}}]}}]}
    manifests=[]
    for policy in ('included','separate'):
        out=tmp_path/policy
        RecoveryRunner(adapter,Provider(response),out,wall_seconds=2,max_calls=1,provider_wait_budget=policy).run()
        manifests.append(json.loads((out/'manifest.json').read_text()))
    assert contract(manifests[0])!=contract(manifests[1])
