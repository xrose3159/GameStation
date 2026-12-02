import json
import math
import threading
import time
from collections import deque

import pytest
from PIL import Image
from harness.adapters import create
from harness.capture import Capture
from harness.contracts import Frame
from harness.observation_timing import split_timing
from harness.runner import Runner
from test_runner import Fake, Provider, reply


def call(name,args):
    return {'choices':[{'message':{'tool_calls':[{'function':{'name':name,'arguments':json.dumps(args)}}]}}]}


def timing_record(path):
    return json.loads((path/'tools.jsonl').read_text().splitlines()[0])['observation_timing']


@pytest.mark.parametrize('game',['spire','baba_is_you','osu'])
def test_every_model_tool_exposes_timing(game,tmp_path):
    runner=Runner(create(game),Provider(lambda m: None),tmp_path/game)
    specs={t['function']['name']:t['function']['parameters'] for t in runner.tools()}
    assert 'wait' not in specs and 'observe' in specs
    with pytest.raises(ValueError,match='Tool not available'):
        runner.dispatch('wait',{'seconds':1},None)
    for name,spec in specs.items():
        assert 'observe_after_ms' in spec['required']
        assert spec['properties']['observe_after_ms']['maximum']==5000
    if game=='spire':assert 'observation_id' in specs['end_turn']['required']


@pytest.mark.parametrize('delay',[-1,5001,True,None,'300',math.nan,math.inf])
def test_invalid_timing_rejected_before_action(delay,tmp_path):
    adapter=Fake();adapter.start()
    runner=Runner(adapter,Provider(lambda m: None),tmp_path/'test')
    try:
        with pytest.raises(ValueError):runner.dispatch('cancel',{'observe_after_ms':delay},adapter.observation())
        assert not adapter.sent and runner.next_observation_at is None
    finally:adapter.close()


@pytest.mark.parametrize('args',[{'seconds':.1},{'seconds':.1,'observe_after_ms':100}])
def test_observe_rejects_seconds_arguments(args,tmp_path):
    runner=Runner(Fake(),Provider(lambda m: None),tmp_path/'episode')
    with pytest.raises(ValueError):runner.dispatch('observe',args,None)
    assert runner.next_observation_at is None


def test_timing_is_required():
    with pytest.raises(ValueError):split_timing({})


@pytest.mark.parametrize('delay',[0,120])
def test_model_controls_next_frame_and_request(delay,tmp_path):
    adapter=Fake();requests=[]
    def choose(messages):
        requests.append(time.monotonic())
        return call('observe',{'observe_after_ms':delay})
    output=tmp_path/'episode'
    result=Runner(adapter,Provider(choose),output,wall_seconds=2,max_calls=2).run()
    receipt=timing_record(output)
    second=json.loads((output/'requests.jsonl').read_text().splitlines()[1])
    obs=json.loads(second['messages'][-1]['content'][0]['text'])['observation']
    assert result['model_calls']==2 and requests[1]>=receipt['scheduled_observation_at']
    assert obs['frames'][-1]['captured_at']>=receipt['scheduled_observation_at']
    assert receipt['observe_after_ms']==delay and not adapter.sent


def test_queued_input_runs_while_waiting_for_model_observation(tmp_path):
    adapter=Fake();seen=[];provider_calls=0
    def choose(messages):
        nonlocal provider_calls
        provider_calls+=1
        if provider_calls==1:
            response=reply(messages)
            fn=response['choices'][0]['message']['tool_calls'][0]['function']
            args=json.loads(fn['arguments']);args['observe_after_ms']=180
            args['events']=[{'at_ms':40,'keys':['s']},{'at_ms':100,'keys':[]}]
            fn['arguments']=json.dumps(args);return response
        seen.extend(adapter.sent)
        return call('observe',{'observe_after_ms':100})
    result=Runner(adapter,Provider(choose),tmp_path/'episode',wall_seconds=2,max_calls=2).run()
    assert result['status']=='call_budget' and seen==[('s',True),('s',False)]


def test_observation_does_not_end_remaining_hold(tmp_path):
    # This checks holding through observation, not transport deadline handling.
    # Filesystem request logging can already take longer than the 20ms offset.
    class RelativeFake(Fake):
        def execute(self,name,args,obs):
            return self.scheduler.submit_relative(args['events'],args['valid_for_ms'])
    adapter=RelativeFake();held=[];count=0
    def choose(messages):
        nonlocal count
        count+=1
        if count==1:
            response=reply(messages);fn=response['choices'][0]['message']['tool_calls'][0]['function']
            args=json.loads(fn['arguments']);args['observe_after_ms']=100;fn['arguments']=json.dumps(args)
            return response
        held.append(adapter.scheduler.snapshot()['held_keys'])
        return call('cancel',{'observe_after_ms':0})
    Runner(adapter,Provider(choose),tmp_path/'episode',wall_seconds=2,max_calls=2).run()
    assert held==[['s']] and not adapter.scheduler.held


def test_delay_is_after_tool_returns_not_after_old_observation(tmp_path):
    class SlowTool(Fake):
        def execute(self,name,args,obs):
            time.sleep(.08)
            self.completed=time.monotonic()
            return {'ok':True}
    adapter=SlowTool();output=tmp_path/'episode'
    def choose(messages):
        response=reply(messages);fn=response['choices'][0]['message']['tool_calls'][0]['function']
        args=json.loads(fn['arguments']);args['observe_after_ms']=120;fn['arguments']=json.dumps(args)
        return response
    Runner(adapter,Provider(choose),output,wall_seconds=2,max_calls=1).run()
    timing=timing_record(output)
    assert timing['tool_completed_at']>=adapter.completed
    assert timing['scheduled_observation_at']-adapter.completed>=.12


def test_terminal_interrupts_wait_without_another_model_call(tmp_path):
    adapter=Fake();timer=None
    def choose(messages):
        nonlocal timer
        timer=threading.Timer(.08,lambda:setattr(adapter,'done',True));timer.start()
        return call('observe',{'observe_after_ms':5000})
    try:
        result=Runner(adapter,Provider(choose),tmp_path/'episode',wall_seconds=2,max_calls=4).run()
        assert result['status']=='game_terminal' and result['model_calls']==1
        assert result['wall_seconds']<1 and adapter.scheduler.closed
    finally:
        if timer:timer.cancel()


def test_wall_budget_interrupts_wait(tmp_path):
    result=Runner(Fake(),Provider(lambda m:call('observe',{'observe_after_ms':5000})),tmp_path/'episode',
                  wall_seconds=.15,max_calls=4).run()
    assert result['status']=='wall_budget' and result['model_calls']==1
    assert result['wall_seconds']<1


def test_input_error_interrupts_wait_and_releases_keys(tmp_path):
    adapter=Fake();timer=None
    def choose(messages):
        nonlocal timer
        timer=threading.Timer(.06,lambda:setattr(adapter.scheduler,'error','input transport failed'));timer.start()
        return call('observe',{'observe_after_ms':5000})
    try:
        result=Runner(adapter,Provider(choose),tmp_path/'episode',wall_seconds=2,max_calls=4).run()
        assert result['status']=='error' and 'input transport failed' in result['error']
        assert result['model_calls']==1 and adapter.scheduler.closed
    finally:
        if timer:timer.cancel()


def test_capture_rejects_pre_deadline_cached_frame():
    # A condition-backed ring without a worker gives exact timestamp control.
    capture=Capture.__new__(Capture)
    capture.condition=threading.Condition();capture.stopped=threading.Event();capture.error=None
    stamp=time.monotonic();image=Image.new('RGB',(4,4))
    capture.ring=deque([Frame('old',stamp,image)])
    with pytest.raises(TimeoutError):capture.latest(timeout=0,after=stamp+.1)
    capture.ring.append(Frame('new',stamp+.1,image))
    assert capture.latest(timeout=0,after=stamp+.1)[-1].id=='new'


def test_capture_stall_is_detected_even_before_future_observation_deadline():
    capture=Capture.__new__(Capture)
    capture.condition=threading.Condition();capture.stopped=threading.Event();capture.error=None
    stamp=time.monotonic()
    capture.ring=deque([Frame('stale',stamp-3,Image.new('RGB',(4,4)))])
    with pytest.raises(RuntimeError,match='stale'):capture.latest(timeout=0,after=stamp+5)


def test_paused_capture_idles_and_grabs_again_when_a_newer_frame_is_needed():
    grabs=[]
    def grab():
        grabs.append(time.monotonic());return Image.new('RGB',(4,4))
    capture=Capture(grab,50,idle_while_paused=True)
    try:
        capture.latest(timeout=2)
        capture.pause();time.sleep(.1);count=len(grabs);time.sleep(.3)
        assert len(grabs)==count  # nothing grabbed while the game is paused
        # The held frame stays current however long the model thinks.
        time.sleep(2.1);assert capture.latest(timeout=0)[-1].captured_at<grabs[-1]+.01
        after=time.monotonic()
        assert capture.latest(timeout=2,after=after)[-1].captured_at>=after and len(grabs)>count
    finally:capture.close()
    # Capture without the option ignores pause.
    plain=Capture(grab,50)
    try:plain.pause();assert not plain.paused
    finally:plain.close()


def test_non_async_variant_keeps_plan_during_wait_but_releases_before_inference(tmp_path):
    class RelativeFake(Fake):
        def execute(self,name,args,obs):
            return self.scheduler.submit_relative(args['events'],args['valid_for_ms'])
    adapter=RelativeFake();count=0;seen=[]
    def choose(messages):
        nonlocal count
        count+=1
        if count==1:
            response=reply(messages);fn=response['choices'][0]['message']['tool_calls'][0]['function']
            args=json.loads(fn['arguments']);args['observe_after_ms']=100;fn['arguments']=json.dumps(args)
            return response
        seen.extend(adapter.sent)
        assert adapter.scheduler.snapshot()['held_keys']==[]
        return call('observe',{'observe_after_ms':0})
    Runner(adapter,Provider(choose),tmp_path/'episode',wall_seconds=2,max_calls=2,variant='no_async').run()
    assert seen==[('s',True),('s',False)]
