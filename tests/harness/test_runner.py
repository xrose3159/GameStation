import json
import time
import threading
import pytest
from PIL import Image
from harness.contracts import Frame,Observation,tool
from harness.runner import Runner
from harness.scheduler import Scheduler

class Fake:
    game='osu';objective='test';metadata={};sink=None
    def __init__(self):
        self.sent=[];self.scheduler=None;self.capture=None;self.session=None;self.done=False
    def start(self,*args,**kwargs):
        self.scheduler=Scheduler(lambda k,d:self.sent.append((k,d)),['s']);return self
    def tools(self):return [tool('timed_keys','test',{'observation_id':{'type':'string'},'events':{'type':'array'},'valid_for_ms':{'type':'number'}})]
    def observation(self, *, after=None):
        t=time.monotonic();return Observation(str(t),'osu','scene',t,t,{'visible':'ok'},(Frame(str(t),t,Image.new('RGB',(4,4))),))
    def terminal(self):return self.done
    def judge(self):return {'secret_future_chart':'PRIVATE_SENTINEL'}
    def execute(self,name,args,obs):return self.scheduler.submit(args['events'],obs.observed_at,args['valid_for_ms'])
    def close(self):
        if self.scheduler:self.scheduler.close()

class Provider:
    metadata={'transport':'offline'}
    def __init__(self,callback):self.callback=callback;self.requests=[]
    def complete(self,messages,tools,timeout):self.requests.append(messages);return self.callback(messages)
    def close(self):pass

def reply(messages,observation_id=None):
    obs=json.loads(messages[-1]['content'][0]['text'])['observation']
    args={'observation_id':observation_id or obs['observation_id'],'events':[{'at_ms':20,'keys':['s']}],
          'valid_for_ms':1000,'observe_after_ms':0}
    return {'choices':[{'message':{'tool_calls':[{'function':{'name':'timed_keys','arguments':json.dumps(args)}}]}}]}

def test_terminal_during_inference_discards_reply_and_keeps_private_state_out(tmp_path):
    adapter=Fake()
    def delayed(messages):adapter.done=True;time.sleep(.1);return reply(messages)
    provider=Provider(delayed)
    output=tmp_path/'episode'
    result=Runner(adapter,provider,output,wall_seconds=1,max_calls=5).run()
    assert result['status']=='game_terminal' and not adapter.sent
    assert 'PRIVATE_SENTINEL' not in json.dumps(provider.requests)
    assert 'PRIVATE_SENTINEL' in (output/'private/outcome.json').read_text()

def test_stale_binding_rejected_and_release_on_end(tmp_path):
    adapter=Fake();provider=Provider(lambda m:reply(m,'old'))
    result=Runner(adapter,provider,tmp_path/'episode',wall_seconds=1,max_calls=1).run()
    assert result['status']=='call_budget' and not adapter.sent
    assert 'stale observation' in (tmp_path/'episode/tools.jsonl').read_text()

def test_provider_exception_preserved_and_input_cleaned(tmp_path):
    adapter=Fake()
    def broken(m):raise RuntimeError('provider failed')
    result=Runner(adapter,Provider(broken),tmp_path/'episode',wall_seconds=1,max_calls=2).run()
    assert result['status']=='error' and 'provider failed' in result['error']
    assert not adapter.scheduler.held and adapter.scheduler.closed


def test_explicit_output_limit_rejection_never_executes_partial_tool_and_continues(tmp_path):
    from harness.task_clock import TaskRunner
    class Paused(Fake):
        native_decision_clock=True
        def __init__(self):super().__init__();self.windows=[]
        def advance_window(self,ms):
            self.windows.append(ms)
            return {'paused':True,'elapsed_game_seconds':sum(self.windows)/1000}
    adapter=Paused();seen=[]
    def response(messages):
        seen.append(messages)
        if len(seen)==1:
            value=reply(messages)
            value['choices'][0]['finish_reason']='length'
            value['usage']={'prompt_tokens':100,'completion_tokens':32768}
            return value
        return {'choices':[{'finish_reason':'tool_calls','message':{'tool_calls':[{
            'function':{'name':'observe','arguments':'{"advance_ms":250}'}}]}}],
            'usage':{'prompt_tokens':110,'completion_tokens':20}}
    result=TaskRunner(adapter,Provider(response),tmp_path/'run',wall_seconds=2,max_calls=2,
                      output_limit_policy='reject').run()
    assert result['status']=='call_budget' and result['error'] is None
    assert adapter.windows==[250] and not adapter.sent
    assert result['model_calls']==2 and result['completed_calls']==1
    assert result['completion_tokens']==32788 and result['output_limit_rejections']==1
    rows=[json.loads(x) for x in (tmp_path/'run/tools.jsonl').read_text().splitlines()]
    assert rows[0]['error_kind']=='output_token_limit' and rows[0]['action_executed'] is False
    assert 'tool' not in rows[0] and rows[1]['tool']=='observe'
    assert 'output token limit' in json.dumps(seen[1])
    assert 'reject'==json.loads((tmp_path/'run/manifest.json').read_text())['model_response_policy']['output_limit']


def test_output_rejection_policy_requires_paused_clock(tmp_path):
    import pytest
    with pytest.raises(ValueError,match='paused simulation clock'):
        Runner(Fake(),Provider(reply),tmp_path/'run',output_limit_policy='reject')

def test_late_plan_recorded_as_skipped(tmp_path):
    adapter=Fake()
    def late(m):time.sleep(.06);return reply(m)
    result=Runner(adapter,Provider(late),tmp_path/'episode',wall_seconds=1,max_calls=1).run()
    assert result['skipped_input_events']==1 and not adapter.sent


def test_stuck_transport_is_abandoned_after_grace_and_retried(tmp_path, monkeypatch):
    import harness.runner
    monkeypatch.setattr(harness.runner,'REQUEST_GRACE_SECONDS',.05)
    release=threading.Event()
    recoveries=[]
    class RecoveringRunner(Runner):
        def recover_provider_error(self,exc):
            recoveries.append(exc)
            return True
    def slow(messages):
        if len(provider.requests)==1:release.wait(3)  # first transport ignores its timeout
        return reply(messages)
    provider=Provider(slow)
    try:
        result=RecoveringRunner(Fake(),provider,tmp_path/'run',timeout=.03,
                                wall_seconds=2,max_calls=2).run()
        assert result['status']=='call_budget'
        assert len(provider.requests)==2 and len(recoveries)==1
        assert isinstance(recoveries[0],TimeoutError)
        rows=[json.loads(x) for x in (tmp_path/'run/request-events.jsonl').read_text().splitlines()]
        assert rows[0]['event']=='request_deadline' and rows[0]['transport_worker_alive']
    finally:release.set()


def test_finished_timed_out_transport_can_retry_with_fresh_observation(tmp_path):
    recoveries=[]
    class RecoveringRunner(Runner):
        def recover_provider_error(self,exc):
            recoveries.append(exc)
            self.next_observation_at=time.monotonic()+.01
            return True
    seen=[]
    def complete(messages):
        seen.append(json.loads(messages[-1]['content'][0]['text'])['observation'])
        if len(seen)==1:
            time.sleep(.08)
            raise TimeoutError('transport timeout')
        return reply(messages)
    result=RecoveringRunner(Fake(),Provider(complete),tmp_path/'run',timeout=.03,
                            wall_seconds=2,max_calls=2).run()
    assert result['status']=='call_budget' and result['completed_calls']==1
    assert len(recoveries)==1 and seen[0]['observation_id']!=seen[1]['observation_id']


def test_timeout_wall_budget_does_not_retry(tmp_path):
    recoveries=[]
    class RecoveringRunner(Runner):
        def recover_provider_error(self,exc):
            recoveries.append(exc)
            return True
    def slow(messages):
        time.sleep(.2)
        return reply(messages)
    result=RecoveringRunner(Fake(),Provider(slow),tmp_path/'run',timeout=1,
                            wall_seconds=.05,max_calls=2).run()
    assert result['status']=='wall_budget' and not recoveries


def test_truncated_empty_provider_reply_stops_invalid_configuration(tmp_path):
    provider=Provider(lambda m:{'choices':[{'finish_reason':'length','message':{'content':''}}],
                                'usage':{'prompt_tokens':100,'completion_tokens':2048}})
    result=Runner(Fake(),provider,tmp_path/'truncated',wall_seconds=5,max_calls=10).run()
    assert result['status']=='error' and 'output token budget' in result['error']
    assert result['model_calls']==1 and len(provider.requests)==1


def test_truncated_response_discards_even_parseable_tool_calls(tmp_path):
    adapter=Fake()
    def truncated(messages):
        result=reply(messages)
        result['choices'][0]['finish_reason']='length'
        return result
    result=Runner(adapter,Provider(truncated),tmp_path/'truncated-tool',wall_seconds=5,max_calls=10).run()
    assert result['status']=='error' and 'tool calls discarded' in result['error']
    assert result['model_calls']==1 and not adapter.sent
    assert not (tmp_path/'truncated-tool/tools.jsonl').exists()


def test_filtered_response_is_not_a_token_limit_or_completed_call(tmp_path):
    adapter = Fake()
    def filtered(messages):
        result = reply(messages)
        result['choices'][0]['finish_reason'] = 'content_filter'
        result['native_response'] = {'status': 'incomplete', 'incomplete_details': {'reason': 'content_filter'}}
        return result
    result = Runner(adapter, Provider(filtered), tmp_path/'filtered', wall_seconds=5, max_calls=10).run()
    assert result['status'] == 'error' and 'content_filter' in result['error']
    assert 'output token budget' not in result['error']
    assert result['completed_calls'] == 0 and not adapter.sent
    assert not (tmp_path/'filtered/tools.jsonl').exists()


def test_unknown_incomplete_response_is_not_executed(tmp_path):
    adapter = Fake()
    def incomplete(messages):
        result = reply(messages)
        result['choices'][0]['finish_reason'] = 'incomplete'
        return result
    result = Runner(adapter, Provider(incomplete), tmp_path/'incomplete', wall_seconds=5, max_calls=10).run()
    assert result['status'] == 'error' and 'response incomplete' in result['error']
    assert result['completed_calls'] == 0 and not adapter.sent


def paused_slow_run(tmp_path,policy,latency=.25,wall=.4,calls=3,**options):
    from harness.task_clock import TaskRunner
    class Paused(Fake):
        native_decision_clock=True
        def __init__(self):super().__init__();self.windows=[]
        def advance_window(self,ms):
            self.windows.append(ms)
            return {'paused':True,'elapsed_game_seconds':sum(self.windows)/1000}
    def slow(messages):
        time.sleep(latency)
        return {'choices':[{'finish_reason':'tool_calls','message':{'tool_calls':[{
            'function':{'name':'observe','arguments':'{"advance_ms":10}'}}]}}],
            'usage':{'prompt_tokens':1000,'completion_tokens':100}}
    provider=Provider(slow);provider.metadata={'transport':'offline','model':'reference-model'}
    runner=TaskRunner(Paused(),provider,tmp_path/policy,wall_seconds=wall,max_calls=calls,
                      inference_budget=policy,**options)
    return runner,runner.run()


def test_included_inference_latency_exhausts_wall_budget(tmp_path):
    _,result=paused_slow_run(tmp_path,'included')
    assert result['status']=='wall_budget' and result['completed_calls']<3
    assert result['excluded_inference_seconds']==0
    assert result['charged_inference_seconds']==pytest.approx(sum(result['request_latency_ms'])/1000)
    assert 'inference_budget' not in json.loads((tmp_path/'included/manifest.json').read_text())


def test_excluded_inference_keeps_wall_budget_for_game_and_tools(tmp_path):
    runner,result=paused_slow_run(tmp_path,'excluded')
    assert result['status']=='call_budget' and result['completed_calls']==3
    assert result['charged_inference_seconds']==0
    assert result['excluded_inference_seconds']==pytest.approx(sum(result['request_latency_ms'])/1000)
    assert result['budget_wall_seconds_used']<.4<result['wall_seconds']
    manifest=json.loads((tmp_path/'excluded/manifest.json').read_text())
    assert manifest['inference_budget']['policy']=='excluded'
    assert all(json.loads(x)['charged_inference_seconds']==0 for x in (tmp_path/'excluded/responses.jsonl').read_text().splitlines())
    first=json.loads(json.loads((tmp_path/'excluded/requests.jsonl').read_text().splitlines()[0])['messages'][1]['content'][0]['text'])
    assert 'model inference does not' in json.dumps(first['remaining']).lower()
    checkpoint=json.loads((tmp_path/'excluded/checkpoint.json').read_text())
    assert checkpoint['inference_budget']=='excluded'
    assert checkpoint['counters']['excluded_inference_seconds']==pytest.approx(result['excluded_inference_seconds'])


def test_normalized_inference_charges_declared_reference_rates(tmp_path):
    config=tmp_path/'timing.json'
    config.write_text(json.dumps({'schema_version':1,'models':{'reference-model':{'normalized':{
        'reference':'test reference','prefill_tokens_per_second':20000,'decode_tokens_per_second':1000,
        'output_tokens_include_reasoning':True}}}}))
    # Measured latency (3 x 0.5 s) would exhaust the 1 s wall; the reference charge does not.
    _,result=paused_slow_run(tmp_path,'normalized',latency=.5,wall=1,timing_config=config)
    assert result['status']=='call_budget' and result['completed_calls']==3
    # 1000/20000 + 100/1000 = 0.15 s per call, whatever the measured latency.
    assert result['charged_inference_seconds']==pytest.approx(.45)
    assert result['inference_timing_invalid_calls']==0
    manifest=json.loads((tmp_path/'normalized/manifest.json').read_text())
    assert manifest['inference_budget']['timing']['timing_mode']=='normalized'


def test_inference_budget_policies_are_validated(tmp_path):
    with pytest.raises(ValueError,match='paused simulation clock'):
        Runner(Fake(),Provider(reply),tmp_path/'a',inference_budget='excluded')
    with pytest.raises(ValueError,match='inference_budget'):
        Runner(Fake(),Provider(reply),tmp_path/'b',inference_budget='free')
    from bench.model_timing import ModelTimingError
    with pytest.raises(ModelTimingError):
        paused_slow_run(tmp_path,'normalized')
