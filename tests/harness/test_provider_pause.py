"""API recovery preserves the active adapter, progress and evaluation budget."""
import json
import threading
import time
from types import SimpleNamespace

import pytest

from harness.automatic_recovery import AutomaticProviderRecovery, error_kind
from harness.runner import EvaluationStopped, WallBudgetExpired
from harness.storage import write_json_atomic
from harness.task_clock import TaskRunner
from integrations.native_spire.streaming import ProviderStreamError
from test_provider_recovery import ClockFake
from test_runner import Provider


class PausedRunner(AutomaticProviderRecovery, TaskRunner):
    pass


class TrackedGame(ClockFake):
    def __init__(self):
        super().__init__()
        self.starts=0
        self.closes=0
    def start(self,*args,**kwargs):
        self.starts+=1
        return super().start(*args,**kwargs)
    def close(self):
        self.closes+=1
        return super().close()


def action():
    return {'choices':[{'finish_reason':'tool_calls','message':{'content':'ready',
        'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}


@pytest.mark.parametrize('status', [400,401,403,404,405,422,429,500,502,503,504])
def test_http_errors_resume_same_board_and_keep_rounds(tmp_path,status):
    game=TrackedGame()
    attempt=[]
    failure=type('HTTPError',(Exception,),{'status_code':status})
    def reply(messages):
        attempt.append(1)
        assert game.starts==1 and game.closes==0
        if len(attempt)==2:
            assert game.windows==[100]
            raise failure('provider problem')
        if len(attempt)==3:assert game.windows==[100]
        return action()
    runner=PausedRunner(game,Provider(reply),tmp_path/'run',max_calls=2,wall_seconds=1000)
    waits=[]
    runner._wait_for_provider=waits.append
    summary=runner.run()
    assert summary['status']=='call_budget' and summary['error'] is None
    assert game.starts==game.closes==1 and game.windows==[100,100]
    assert summary['model_calls']==3 and summary['evaluation_calls_used']==2
    assert summary['provider_failed_calls']==1
    assert waits==([1800] if status<500 else [30])


@pytest.mark.parametrize('malformed', [None,[],{}, {'choices':[]},
    {'choices':[{'message':None}]}, {'choices':[{'message':{}}],'usage':'bad'},
    {'choices':[{'message':{}}],'usage':{'completion_tokens':-1}},
    {'choices':[{'message':{},'finish_reason':'error'}]},
    {'choices':[{'message':{}}],'native_response':[]},
    {'choices':[{'message':{}}],'error':{'type':'content_filter'}}])
def test_bad_transport_envelope_retries_before_memory_or_tools(tmp_path,malformed):
    game=TrackedGame()
    n=[]
    def reply(messages):
        n.append(1)
        return malformed if len(n)==1 else action()
    runner=PausedRunner(game,Provider(reply),tmp_path/'run',max_calls=1,wall_seconds=100)
    runner._wait_for_provider=lambda seconds:None
    summary=runner.run()
    assert game.windows==[100] and game.starts==1
    assert summary['provider_failed_calls']==1 and summary['evaluation_calls_used']==1
    assert len(runner.rounds)==0  # legacy memory receives observations, no failed action receipt
    assert len(runner.receipts)==1


def test_failed_request_time_is_not_successful_inference_time(tmp_path,monkeypatch):
    runner=PausedRunner(TrackedGame(),Provider(None),tmp_path,max_calls=2,wall_seconds=100)
    runner.deadline=110
    runner.calls=1
    monkeypatch.setattr('harness.automatic_recovery.time',SimpleNamespace(monotonic=lambda:20))
    runner.provider_request_failed(TimeoutError(),10)
    assert runner.deadline==120 and runner.provider_failed_request_seconds==10
    assert runner.budget_calls_used()==0
    runner.calls=2
    assert runner.budget_calls_used()==1
    runner.provider_request_failed(WallBudgetExpired(),10)
    assert runner.deadline==120 and runner.provider_failed_calls==1


def test_stream_error_retains_content_filter_and_status():
    assert error_kind(ProviderStreamError({'type':'content_filter'}))=='content_filter'
    assert error_kind(ProviderStreamError({'code':'rate_limit_exceeded'}))=='rate_limit'
    assert error_kind(ProviderStreamError({'code':'unknown_failure'}))=='provider_error'
    assert error_kind(KeyboardInterrupt()) is None


@pytest.mark.parametrize('resume', [True,False])
def test_exhausted_api_allowance_retains_live_game_until_explicit_control(tmp_path,resume):
    game=TrackedGame()
    n=[]
    def reply(messages):
        n.append(1)
        if len(n)==2:raise TimeoutError('temporary API outage')
        return action()
    # Accelerate only the registered backoff; suspension and recovery use real events.
    class FastRunner(PausedRunner):
        def _wait_for_provider(self,seconds):return super()._wait_for_provider(.01)
    runner=FastRunner(game,Provider(reply),tmp_path/'run',max_calls=2,wall_seconds=10)
    runner.maximum_provider_wait_seconds=.001
    suspended=threading.Event()
    runner.provider_suspended=lambda event:suspended.set()
    result=[]
    worker=threading.Thread(target=lambda:result.append(runner.run()))
    worker.start()
    try:
        assert suspended.wait(10)
        assert worker.is_alive() and game.starts==1 and game.closes==0
        assert game.windows==[100] and len(n)==2 and runner.budget_calls_used()==1
        assert not (runner.output/'summary.json').exists()
        pause=json.loads((runner.output/'provider-pause.json').read_text())
        assert pause['state']=='suspended' and not pause['automatic_retry']
        # A stale command cannot release the suspended game.
        write_json_atomic(runner.output/'provider-control.json',
            {'pause_id':0,'action':'resume','recovery_budget_extension_seconds':100})
        assert not runner.stop.wait(.3) and worker.is_alive() and len(n)==2
        command={'pause_id':pause['pause_id'],'action':'resume' if resume else 'stop'}
        if resume:command['recovery_budget_extension_seconds']=100
        write_json_atomic(runner.output/'provider-control.json',command)
        worker.join(10)
        assert not worker.is_alive()
        assert result[0]['status']==('call_budget' if resume else 'stopped_by_user')
        assert game.windows==([100,100] if resume else [100])
        assert game.starts==game.closes==1
        assert result[0]['provider_suspended_seconds']>=.3
    finally:
        runner.stop.set()
        worker.join(10)


def test_configured_timeout_and_grace_are_fault_time_then_same_game_continues(tmp_path,monkeypatch):
    monkeypatch.setattr('harness.runner.REQUEST_GRACE_SECONDS',.06)
    game=TrackedGame()
    release=threading.Event()
    n=[]
    def reply(messages):
        n.append(1)
        if len(n)==1:release.wait(2)
        return action()
    runner=PausedRunner(game,Provider(reply),tmp_path/'run',max_calls=1,wall_seconds=.12,timeout=.04)
    runner._wait_for_provider=lambda seconds:None
    try:
        summary=runner.run()
        assert summary['status']=='call_budget' and game.windows==[100]
        assert summary['provider_failed_calls']==1 and summary['model_calls']==2
        assert summary['provider_failed_request_seconds']>=.09
        assert summary['budget_wall_seconds_used']<.12
    finally:release.set()


def test_successful_slow_inference_still_reaches_normal_active_budget(tmp_path):
    def reply(messages):time.sleep(.2);return action()
    runner=PausedRunner(TrackedGame(),Provider(reply),tmp_path/'run',max_calls=1,wall_seconds=.05,timeout=1)
    summary=runner.run()
    assert summary['status']=='wall_budget' and summary['provider_failed_calls']==0
    assert not runner.adapter.windows
