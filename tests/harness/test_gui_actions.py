"""Physical action contracts, replay and native-frame edge cases."""
import json
import time
from types import SimpleNamespace

import pytest
from PIL import Image

from harness import action_binding
from harness.adapters import create
from harness.contracts import Observation, Frame
from harness.gui_actions import PROFILES, compile_action, names, tools
from harness.task_clock import TaskRunner
from harness.tool_modes import ToolModeAdapter
from test_runner import Provider


def compile(game,name,**args):
    return compile_action(game,name,{'observation_id':'o',**args},240 if game=='osu' else 60)


@pytest.mark.parametrize('game',PROFILES)
@pytest.mark.parametrize('scheme',['pure_gui','gui_harness'])
def test_public_capabilities_and_schemas_are_game_specific(game,scheme,tmp_path):
    a=create(game,tool_mode='gui' if scheme=='pure_gui' else 'hybrid')
    r=TaskRunner(a,Provider(None),tmp_path,eval_scheme=scheme)
    surface={t['function']['name']:t['function']['parameters'] for t in r.tools()}
    assert set(names(game))<=surface.keys()
    assert len(surface)==len(r.tools())
    if scheme=='pure_gui':assert set(surface)==set(names(game))
    else:assert {'history','write_note'}<=surface.keys()
    assert not {'gui_input','cancel','inspect_frame','inspect_board','inspect_object','timed_keys','observe'}&surface.keys()
    for name in names(game):
        assert not {'advance_ms','observe_after_ms','observation_id','at_ms'}&surface[name]['properties'].keys()
    assert r.observation_binding=='request'
    assert r.configuration_metadata()['physical_actions']['version']=='physical-actions-v4'


def test_chord_held_then_released_and_timing_includes_confirmation():
    p=compile('overcooked2','hold_keys',keys=['d','alt'],duration_ms=300)
    assert p.frames==19
    assert p.events==[(0,{'keys':['d','Alt_L'],'buttons':[]}),(18,{'keys':[],'buttons':[]})]
    assert compile('overcooked2','press_key',key='space').frames==4
    assert compile('overcooked2','wait',duration_ms=5000).frames==300


@pytest.mark.parametrize('game,name,args',[
    ('baba_is_you','click',{'x':1,'y':1}),
    ('overcooked2','hold_keys',{'keys':['d'],'duration_ms':5000}),
    ('overcooked2','hold_keys',{'keys':['d','d'],'duration_ms':10}),
    ('overcooked2','hold_keys',{'keys':['d'],'duration_ms':float('nan')}),
    ('overcooked2','hold_keys',{'keys':['d'],'duration_ms':True}),
    ('overcooked2','press_key',{'key':'e'}),
    ('spire','click',{'x':1280,'y':10}),
    ('spire','click',{'x':10,'y':10,'modifiers':['shift']}),
    ('portal','fps_input',{'keys':[],'duration_ms':50,'mouse_delta':{'dx':10}}),
    ('portal','move_mouse_relative',{'dx':0.5,'dy':10}),
    ('osu','key_sequence',{'segments':[{'keys':['s'],'duration_ms':10}],'keep_held':1}),
    ('osu','key_sequence',{'segments':[{'keys':[],'duration_ms':5000}]}),
    ('osu','key_sequence',{'segments':[{'keys':[],'duration_ms':1},{'keys':['s'],'duration_ms':1},{'keys':[],'duration_ms':1}]}),
    ('terraria','type_text',{'text':'中'}),
    ('terraria','type_text',{'text':'a'*101}),
    ('spire','observe',{'advance_ms':0}),
])
def test_invalid_action_rejected_before_any_execution(game,name,args):
    with pytest.raises(ValueError):compile(game,name,**args)


def test_drag_is_physical_pixel_path_and_modifiers_release():
    p=compile('terraria','drag',from_x=100,from_y=600,to_x=700,to_y=300,modifiers=['shift'])
    assert p.frames==19
    assert p.events[0][1]=={'keys':['Shift_L'],'buttons':[1],'xy':(100,600)}
    assert p.events[-1]==(18,{'keys':[],'buttons':[],'xy':(700,300)})
    assert p.events[9][1]['xy']==(400,450)


def test_pointer_and_keyboard_can_operate_simultaneously():
    p=compile('terraria','hold_mouse',x=900,y=350,button='left',duration_ms=200,keys=['d','space'])
    assert p.events[0][1]=={'keys':['d','space'],'buttons':[1],'xy':(900,350)}
    p=compile('portal','fps_input',keys=['w','space'],duration_ms=200,button='right',mouse_delta={'dx':320,'dy':-10})
    assert p.events[0][1]=={'keys':['w','space'],'buttons':[3],'relative':(320,-10)}
    assert p.events[-1][1]=={'keys':[],'buttons':[]}


def test_text_is_key_edges_without_focus_paste_or_submit():
    p=compile('terraria','type_text',text='Aa!')
    assert p.frames==9
    assert [p.events[i][1]['keys'] for i in (0,2,4)]==[['Shift_L','a'],['a'],['Shift_L','1']]
    assert all(p.events[i][1]['keys']==[] for i in (1,3,5))


def test_osu_cumulative_rounding_and_long_note_overlap():
    p=compile('osu','key_sequence',segments=[{'keys':['s'],'duration_ms':5},{'keys':['s','d'],'duration_ms':5},{'keys':['s'],'duration_ms':5}],keep_held=True)
    assert [tick for tick,_ in p.events]==[0,2,3]  # cumulative, not independently rounded 0/2/4
    assert p.frames==4 and p.keep_held
    assert compile('osu','key_sequence',segments=[{'keys':[],'duration_ms':5000}],keep_held=True).frames==1200


def test_overcooked_key_sequence_chains_steps_and_releases():
    p=compile('overcooked2','key_sequence',segments=[{'keys':['a'],'duration_ms':600},{'keys':['space'],'duration_ms':50},
                                                     {'keys':[],'duration_ms':50},{'keys':['d','alt'],'duration_ms':600},{'keys':['ctrl'],'duration_ms':50}])
    assert [tick for tick,_ in p.events]==[0,36,39,42,78,81]
    assert [e['keys'] for _,e in p.events]==[['a'],['space'],[],['d','Alt_L'],['Control_L'],[]]
    assert p.frames==82 and not p.keep_held
    with pytest.raises(ValueError):compile('overcooked2','key_sequence',segments=[{'keys':['d'],'duration_ms':5000}])
    with pytest.raises(ValueError):compile('overcooked2','key_sequence',segments=[{'keys':['d'],'duration_ms':100}],keep_held=True)
    with pytest.raises(ValueError):compile('overcooked2','key_sequence',segments=[{'keys':['e'],'duration_ms':100}])


class Input:
    def __init__(self):self.keys=set();self.buttons=set();self.edges=[]
    def apply(self,event):
        self.edges.append((set(event['keys'])-self.keys,self.keys-set(event['keys'])))
        self.keys=set(event['keys']);self.buttons=set(event['buttons'])
    def release(self):self.keys.clear();self.buttons.clear()


class Inner:
    game='osu';clock_hz=240;native_decision_clock=True;objective='Test';scheduler=capture=None
    def __init__(self):
        self.input=Input();self.ticks=0;self.sampled=[];self.staged_input={};self.done=False
        self.clock=SimpleNamespace(step=self.step,state=self.state)
    def step(self,n):
        self.sampled.extend([set(self.input.keys)]*n);self.ticks+=n
    def state(self):return {'paused':True,'ticks_elapsed':self.ticks,'elapsed_game_seconds':self.ticks/240}
    def terminal(self):return self.done
    def tools(self):return []
    def observation(self,**kw):
        return Observation('o','osu','hidden',time.monotonic(),time.monotonic(),{'secret':'HIDDEN'},(Frame('f',time.monotonic(),Image.new('RGB',(4,4))),))
    def close(self):pass


def test_long_hold_survives_screenshot_and_next_window_without_retrigger():
    inner=Inner();a=ToolModeAdapter(inner,'gui');a.gui_input=inner.input
    a.run_gui_action(compile('osu','key_sequence',segments=[{'keys':['s'],'duration_ms':100}],keep_held=True))
    a.observation()  # Screenshots are returned automatically; they never release keys.
    assert inner.ticks==24 and inner.input.keys=={'s'}
    a.run_gui_action(compile('osu','key_sequence',segments=[{'keys':['s','d'],'duration_ms':50}]))
    assert inner.input.edges[1]==({'d'},set())
    assert inner.sampled[:24]==[{'s'}]*24
    assert inner.sampled[24:36]==[{'s','d'}]*12
    assert inner.sampled[-1]==set() and not inner.input.keys


def test_exception_releases_even_explicitly_continued_keys():
    inner=Inner();a=ToolModeAdapter(inner,'gui');a.gui_input=inner.input
    def fail(n):raise RuntimeError('native failure')
    inner.clock.step=fail
    with pytest.raises(RuntimeError):a.run_gui_action(compile('osu','key_sequence',segments=[{'keys':['s'],'duration_ms':50}],keep_held=True))
    assert not inner.input.keys


def test_request_binding_replay_and_rejection_without_side_effects(tmp_path):
    inner=Inner();a=ToolModeAdapter(inner,'gui');a.gui_input=inner.input
    r=TaskRunner(a,Provider(None),tmp_path,eval_scheme='pure_gui');r.deadline=time.monotonic()+10
    a.last_game_clock=inner.state();o=inner.observation()
    with pytest.raises(ValueError):action_binding.bind('press_key',{'key':'escape','observation_id':'stale'},o,a.tools())
    with pytest.raises(ValueError):r.dispatch('press_key',{'key':'escape','observation_id':'stale'},o)
    with pytest.raises(ValueError):r.dispatch('write_note',{'section':'working','text':'hidden'},o)
    assert inner.ticks==0
    args,binding=action_binding.bind('key_sequence',{'segments':[{'keys':['s'],'duration_ms':100}]},o,a.tools())
    result=r.dispatch('key_sequence',args,o)
    assert binding['observation_id']=='o'
    assert result['actual_duration_ms']==pytest.approx(25/240*1000)
    assert a.last_action_trace['executed_events'][-1]['keys']==[]
    assert 'HIDDEN' not in json.dumps(result)


@pytest.mark.parametrize('game',PROFILES)
def test_v8_prompt_has_no_obsolete_gui_timeline(game,tmp_path):
    from harness.handbooks import agent_instructions
    a=create(game,tool_mode='gui');r=TaskRunner(a,Provider(None),tmp_path,eval_scheme='pure_gui')
    s=agent_instructions(a,observation_binding=r.observation_binding)
    assert not any(x in s for x in ('gui_input','at_ms','timed_keys','inspect_frame','events=['))


def test_full_runner_records_only_executed_inputs_after_stale_reply(tmp_path):
    inner=Inner();a=ToolModeAdapter(inner,'gui');a.gui_input=inner.input
    a.start=lambda *args,**kwargs:a
    a.metadata={};inner.judge=lambda:{'private':'HIDDEN'}
    a.last_game_clock=inner.state()
    responses=iter([
        ('key_sequence',{'segments':[{'keys':['s'],'duration_ms':100}]}),
        ('press_key',{'key':'escape','observation_id':'stale'}),
        ('release_all',{}),
    ])
    def choose(messages):
        name,args=next(responses)
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':name,'arguments':json.dumps(args)}}]}}]}
    output=tmp_path/'episode'
    r=TaskRunner(a,Provider(choose),output,eval_scheme='pure_gui',max_calls=3,wall_seconds=30)
    result=r.run()
    assert result['status']=='call_budget',result
    rows=[json.loads(x) for x in (output/'tools.jsonl').read_text().splitlines()]
    assert rows[0]['physical_input']['frames']==25
    assert rows[0]['observation_binding']['observation_id']=='o'
    assert 'error' in rows[1] and 'physical_input' not in rows[1]
    assert rows[2]['physical_input']['frames']==0
    assert inner.ticks==25 and not inner.input.keys


def test_long_hold_releases_when_native_terminal_interrupts_plan():
    inner=Inner();a=ToolModeAdapter(inner,'gui');a.gui_input=inner.input
    original=inner.step
    def finish(n):original(n);inner.done=True
    inner.clock.step=finish
    a.run_gui_action(compile('osu','key_sequence',segments=[{'keys':['s'],'duration_ms':100}],keep_held=True))
    assert not inner.input.keys


def test_rally_receipt_uses_its_native_millisecond_clock(tmp_path):
    inner=Inner();inner.game='art_of_rally';inner.clock_hz=60
    inner.clock.state=lambda:{'paused':True,'advanced_frames':inner.ticks,'game_advance_ms':inner.ticks*1000/60}
    a=ToolModeAdapter(inner,'gui');a.gui_input=inner.input;a.last_game_clock=inner.clock.state()
    r=TaskRunner(a,Provider(None),tmp_path,eval_scheme='pure_gui');r.deadline=time.monotonic()+10
    result=r.dispatch('hold_keys',{'keys':['up'],'duration_ms':100,'observation_id':'o'},inner.observation())
    assert result['actual_duration_ms']==pytest.approx(7000/60)


@pytest.mark.parametrize('scheme',['pure_gui','gui_harness'])
def test_baba_has_one_shared_physical_puzzle_surface(scheme,tmp_path):
    a=create('baba_is_you',tool_mode='gui' if scheme=='pure_gui' else 'hybrid')
    r=TaskRunner(a,Provider(None),tmp_path,eval_scheme=scheme)
    surface={t['function']['name'] for t in r.tools()}
    assert surface=={'wait','release_all','press_key'}|({'history','write_note'} if scheme=='gui_harness' else set())
    for name,args in [('move',{'direction':'right','steps':3}),('undo',{}),('restart',{}),('confirm',{}),('move_sequence',{'directions':['right']})]:
        with pytest.raises(ValueError):compile('baba_is_you',name,**args)
    schema=next(t['function']['parameters'] for t in r.tools() if t['function']['name']=='press_key')
    assert set(schema['properties'])=={'actions'} and schema['required']==['actions']
    assert schema['properties']['actions']['items']['required']==['key']


def test_baba_repeats_key_edges_without_state_lookup_or_extra_attempts():
    plan=compile('baba_is_you','press_key',actions=[{'key':'right','repeat':3}])
    assert plan.frames==18 and plan.requested_ms==300
    assert plan.events==[(0,{'keys':['Right'],'buttons':[]}),(2,{'keys':[],'buttons':[]}),
                         (6,{'keys':['Right'],'buttons':[]}),(8,{'keys':[],'buttons':[]}),
                         (12,{'keys':['Right'],'buttons':[]}),(14,{'keys':[],'buttons':[]})]
    assert compile('baba_is_you','press_key',actions=[{'key':'left'}]).frames==6
    assert compile('baba_is_you','press_key',actions=[{'key':'up','repeat':50}]).frames==300
    undo=compile('baba_is_you','press_key',actions=[{'key':'z','repeat':3}])
    assert undo.frames==18 and [e['keys'] for _,e in undo.events]==[['z'],[],['z'],[],['z'],[]]
    for key in ('r','space','down'):
        plan=compile('baba_is_you','press_key',actions=[{'key':key,'repeat':2}])
        assert plan.frames==12 and len(plan.events)==4
    for repeat in (0,51,1.5,True):
        with pytest.raises(ValueError):compile('baba_is_you','press_key',actions=[{'key':'up','repeat':repeat}])
    with pytest.raises(ValueError):compile('baba_is_you','press_key',actions=[{'key':'undo'}])
    with pytest.raises(ValueError):compile('baba_is_you','press_key',key='right',steps=3)
    with pytest.raises(ValueError):compile('overcooked2','press_key',key='space',repeat=2)


def test_baba_mixed_actions_match_individual_key_inputs():
    actions=[{'key':'right','repeat':2},{'key':'up'},{'key':'z'},
             {'key':'r'},{'key':'down'},{'key':'space'}]
    batch=compile('baba_is_you','press_key',actions=actions)
    events=[];offset=0
    for action in actions:
        for _ in range(action.get('repeat',1)):
            single=compile('baba_is_you','press_key',actions=[{'key':action['key']}])
            events.extend((tick+offset,event) for tick,event in single.events)
            offset+=single.frames
    assert batch.events==events and batch.frames==offset==42
    assert batch.requested_ms==700 and not batch.keep_held
    assert [e['keys'] for _,e in batch.events][::2]==[['Right'],['Right'],['Up'],['z'],['r'],['Down'],['space']]
    maximum=compile('baba_is_you','press_key',actions=[{'key':'left','repeat':25},{'key':'right','repeat':25}])
    assert maximum.frames==300 and maximum.requested_ms==5000


@pytest.mark.parametrize('actions',[
    [],'right',[{'key':'up'}]*51,[{'key':'right','repeat':50},{'key':'up'}],
    [{'key':'right'},{'key':'bad'}],[{'key':'right'},{'repeat':2}],
    [{'key':'right'},{'key':'up','repeat':'2'}],[{'key':'up','extra':1}],
])
def test_baba_rejects_entire_invalid_sequence_before_sending_input(actions,tmp_path):
    inner=Inner();inner.game='baba_is_you';inner.clock_hz=60
    a=ToolModeAdapter(inner,'gui');a.gui_input=inner.input
    runner=TaskRunner(a,Provider(None),tmp_path,eval_scheme='pure_gui');runner.deadline=time.monotonic()+10
    before=inner.state();obs=inner.observation()
    with pytest.raises(ValueError):runner.dispatch('press_key',{'observation_id':obs.id,'actions':actions},obs)
    assert inner.state()==before and inner.input.edges==[]


def test_baba_sequence_stops_at_terminal_and_releases_keys():
    inner=Inner();inner.game='baba_is_you';inner.clock_hz=60
    original_step=inner.step
    def step(frames):
        original_step(frames)
        if inner.ticks>=6:inner.done=True
    inner.clock.step=step
    adapter=ToolModeAdapter(inner,'gui');adapter.gui_input=inner.input
    plan=compile('baba_is_you','press_key',actions=[{'key':'right'},{'key':'up'},{'key':'z'}])
    adapter.run_gui_action(plan)
    assert inner.ticks==6 and not inner.input.keys
    assert [e['keys'] for e in adapter.last_action_trace['executed_events']]==[['Right'],[]]


@pytest.mark.parametrize('terminal',[False,True])
def test_release_all_delivers_keyups_and_receipt_without_a_simulation_frame(tmp_path,terminal):
    inner=Inner();a=ToolModeAdapter(inner,'gui');a.gui_input=inner.input
    a.run_gui_action(compile('osu','key_sequence',segments=[{'keys':['s'],'duration_ms':100}],keep_held=True))
    inner.done=terminal
    a.gui_input.buttons={1}
    a.last_game_clock=inner.state()
    runner=TaskRunner(a,Provider(None),tmp_path,eval_scheme='pure_gui');runner.deadline=time.monotonic()+10
    result=runner.dispatch('release_all',{'observation_id':'o'},inner.observation())
    assert result['actual_duration_ms']==0 and inner.ticks==24
    assert not a.gui_input.keys and not a.gui_input.buttons
    assert a.last_action_trace['executed_events']==[{'frame':0,'keys':[],'buttons':[]}]
    assert a.last_source=='gui'


@pytest.mark.parametrize('game',['portal','terraria'])
def test_zero_time_release_clears_semantic_controls_without_stepping(game):
    inner=Inner();inner.game=game;inner.clock_hz=60;calls=[]
    inner.session=SimpleNamespace(advance=lambda ms,**kwargs:calls.append((ms,kwargs)))
    a=ToolModeAdapter(inner,'hybrid');a.gui_input=inner.input
    inner.input.keys={'w'}
    a.run_gui_action(compile(game,'release_all'))
    assert calls==[(0,{'gui':True})]
    assert inner.ticks==0 and not inner.input.keys
    a.run_gui_action(compile(game,'release_all'))
    assert len(calls)==1  # Already in physical-input mode; no native command needed.
