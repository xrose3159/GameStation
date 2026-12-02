"""Tool-track boundaries and physical event clock semantics."""
import json
import time
from types import SimpleNamespace
import pytest
from PIL import Image
from harness.adapters import create
from harness.contracts import Observation,Frame
from harness.tool_modes import ToolModeAdapter,validate_events


def test_missing_gui_buttons_names_the_required_field_for_correction():
    with pytest.raises(ValueError, match='missing required fields: buttons'):
        validate_events([{'at_ms': 0, 'keys': ['Right']}], 'baba_is_you', 9, 60)
    with pytest.raises(ValueError, match='unexpected fields: button'):
        validate_events([{'at_ms': 0, 'keys': [], 'buttons': [], 'button': 1}], 'baba_is_you', 9, 60)
from harness.task_clock import TaskRunner,TaskVistaRunner
from test_runner import Provider

GAMES=('into_the_breach','overcooked2','kingdom_rush_frontiers','baba_is_you','art_of_rally','spire','osu','terraria','portal')

@pytest.mark.parametrize('game',GAMES)
@pytest.mark.parametrize('mode',['gui','hybrid'])
def test_tracks_have_explicit_time_and_distinct_actions(game,mode,tmp_path):
    adapter=create(game,tool_mode=mode)
    runner=TaskRunner(adapter,Provider(lambda m:None),tmp_path)
    game_tools={t['function']['name'] for t in adapter.tools()}
    assert 'gui_input' in game_tools
    if mode=='gui':assert game_tools=={'gui_input'}
    else:assert game_tools>={'gui_input'}
    # Native games use a paused observation clock: the action binds to the
    # captured frame instead of asking the model to advance a wall clock.
    gui=[t for t in runner.tools() if t['function']['name']=='gui_input']
    assert gui and {'observation_id','events'}<=set(gui[0]['function']['parameters']['required'])
    adapter.objective+='\nExtra task objective'
    assert adapter.objective.count('GUI controls:')==1
    assert 'Extra task objective' in adapter.objective
    assert runner.backend_metadata()['tool_mode']==mode

@pytest.mark.parametrize('events',[
 [{'at_ms':0,'keys':[['w']],'buttons':[]}],
 [{'at_ms':0,'keys':['d','d'],'buttons':[]}],
 [{'at_ms':0,'keys':[],'buttons':[True]}],
 [{'at_ms':0,'keys':[],'buttons':[],'x':1}],
 [{'at_ms':0,'keys':[],'buttons':[],'x':1,'y':2,'dx':1,'dy':0}],
 [{'at_ms':1,'keys':[],'buttons':[]}],
 [{'at_ms':0,'keys':[],'buttons':[]},{'at_ms':500,'keys':[],'buttons':[]}],
])
def test_bad_plan_is_rejected(events):
    with pytest.raises(ValueError):validate_events(events,'portal',30,60)


@pytest.mark.parametrize('movement,expected', [({'dx':320}, (320,0)), ({'dy':-100}, (0,-100)),
                                               ({'dx':0}, (0,0)), ({'dx':10,'dy':20}, (10,20))])
def test_single_axis_relative_motion_defaults_only_the_other_axis(movement,expected):
    events=[{'at_ms':0,'keys':[],'buttons':[],**movement}]
    assert validate_events(events,'portal',30,60)==[(0,{'keys':[],'buttons':[],'relative':expected})]


@pytest.mark.parametrize('movement', [{'dx':True}, {'dy':0.5}, {'dx':4097}, {'dy':-4097}, {'dx':None}])
def test_single_axis_motion_still_checks_types_and_bounds(movement):
    with pytest.raises(ValueError):
        validate_events([{'at_ms':0,'keys':[],'buttons':[],**movement}],'portal',30,60)


def test_portal_native_raw_motion_range_is_not_a_screen_coordinate_bound():
    event={'at_ms':0,'keys':[],'buttons':[],'dx':2727,'dy':400}
    assert validate_events([event],'portal',6,60)[0][1]['relative']==(2727,400)
    schema=ToolModeAdapter(create('portal'),'gui').tools()[0]['function']['parameters']['properties']['events']['items']['properties']
    assert schema['dx']['maximum']==schema['dy']['maximum']==4096
    for game in GAMES:
        if game!='portal':
            with pytest.raises(ValueError):validate_events([event],game,6,60)

class Input:
    def __init__(self):self.keys=set();self.buttons=set();self.calls=[]
    def apply(self,e):self.calls.append(e);self.keys=set(e['keys']);self.buttons=set(e['buttons'])
    def release(self):self.keys.clear();self.buttons.clear()

class Inner:
    game='spire';objective='Public rules';native_decision_clock=True;clock_hz=60
    scheduler=capture=None
    def __init__(self):
        self.staged_input={};self.steps=[];self.last_game_clock={'paused':True}
        self.clock=SimpleNamespace(step=self.steps.append,state=lambda:{'paused':True})
        self.obs=Observation('now','spire','SECRET_SCENE',1,1,{'SECRET_DECK':'private','hp':999},(Frame('img',1,Image.new('RGB',(1280,720))),))
    def observation(self,**kw):return self.obs
    def terminal(self):return False
    def tools(self):return []
    def execute(self,*a):self.staged_input={'events':[(0,{'keys':['s']})]};return {}
    def advance_window(self,ms):self.steps.append(('semantic',ms,self.staged_input.copy()));self.staged_input={};return {'paused':True}


def test_gui_timeline_and_hold_then_semantic_switch():
    inner=Inner();a=ToolModeAdapter(inner,'hybrid');a.gui_input=Input()
    events=[{'at_ms':0,'keys':['1'],'buttons':[1]},{'at_ms':100,'keys':['2'],'buttons':[]}]
    a.execute('gui_input',{'observation_id':'now','events':events},inner.obs)
    a.advance_window(200)
    assert inner.steps==[6,6] and a.gui_input.keys=={'2'}
    a.advance_window(100)
    assert inner.steps==[6,6,6] and a.gui_input.keys=={'2'}
    a.execute('play_card',{},inner.obs)
    assert a.gui_input.keys==set()
    a.advance_window(100)
    assert inner.steps[-1]==('semantic',100,{'events':[(0,{'keys':['s']})]})


def test_invalid_late_event_has_no_partial_effect():
    inner=Inner();a=ToolModeAdapter(inner,'gui');a.gui_input=Input()
    a.execute('gui_input',{'observation_id':'now','events':[{'at_ms':0,'keys':['1'],'buttons':[]},{'at_ms':200,'keys':['2'],'buttons':[]}]},inner.obs)
    with pytest.raises(ValueError):a.advance_window(100)
    assert not inner.steps and not a.gui_input.calls


@pytest.mark.parametrize('offset', [0, 100])
def test_portal_restart_discards_remaining_timeline_at_any_offset(offset):
    inner=Inner();inner.game='portal';inner.clock=None
    state={'dead':True,'paused':True,'ticks_elapsed':439}
    commands=[]
    def advance(ms,**kw):
        commands.append((ms,kw))
        if ms==0:state['dead']=False
        elif not state['dead']:state['ticks_elapsed']+=round(ms*60/1000)
        return state.copy()
    inner.session=SimpleNamespace(state=lambda:state.copy(),advance=advance)
    a=ToolModeAdapter(inner,'gui');a.gui_input=Input()
    events=([{'at_ms':0,'keys':[],'buttons':[]}] if offset else [])+[
        {'at_ms':offset,'keys':['Return'],'buttons':[]},
        {'at_ms':200,'keys':['w'],'buttons':[]}]
    a.execute('gui_input',{'observation_id':'now','events':events},inner.obs)
    result=a.advance_window(1000)
    assert result['ticks_elapsed']==439 and not state['dead']
    assert commands[-1]==(0,{'gui':True})
    assert not a.gui_input.keys and not a.gui_input.buttons
    assert all('w' not in event['keys'] for event in a.gui_input.calls)
    assert not a.staged_input

@pytest.mark.parametrize('runner_type',[TaskRunner,TaskVistaRunner])
def test_gui_request_and_memory_do_not_expose_structured_state(tmp_path,runner_type):
    inner=Inner();a=ToolModeAdapter(inner,'gui');a.gui_input=Input()
    runner=runner_type(a,Provider(lambda m:None),tmp_path)
    runner.deadline=time.monotonic()+60
    (tmp_path/'frames').mkdir()
    # VISTA integration starts a real worker; simple boundary here and full native
    # VISTA smoke exercise the actual request/archive path.
    obs=a.observation()
    assert set(obs.state)=={'game_clock','tool_mode','gui_held'}
    assert obs.scene=='spire'
    if runner_type is TaskRunner:
        request=runner.messages(obs)
        assert 'SECRET' not in json.dumps(request)
        assert 'SECRET' not in json.dumps(runner.memory.history(10))
    with pytest.raises(ValueError):a.execute('play_card',{},obs)


def test_gui_preserves_simulation_interval_without_semantic_state_or_clock_mutation():
    from dataclasses import replace
    inner=Inner();inner.game='portal'
    inner.last_game_clock={'paused':True,'elapsed_game_seconds':2.25}
    inner.obs=replace(inner.obs,state={**inner.obs.state,'frame_game_interval_ms':250},
                     frames=(Frame('before',10,Image.new('RGB',(1280,720))),
                             Frame('now',70,Image.new('RGB',(1280,720)))))
    wrapped=ToolModeAdapter(inner,'gui');obs=wrapped.observation()
    assert set(obs.state)=={'game_clock','tool_mode','gui_held'}
    assert obs.state['game_clock']['frame_game_interval_ms']==250
    assert obs.frames[1].captured_at-obs.frames[0].captured_at==60
    assert 'SECRET' not in str(obs.state)
    assert 'frame_game_interval_ms' not in inner.last_game_clock
    inner.obs=replace(inner.obs,frames=(inner.obs.frames[-1],))
    assert 'frame_game_interval_ms' not in wrapped.observation().state['game_clock']


def test_osu_entry_diagnostic_stays_private_across_gui_clock_and_observation():
    inner=Inner();inner.game='osu'
    native={'paused':True,'elapsed_game_seconds':0,'ticks_elapsed':0,
            'chart_time_ms':-372,'chart_start_ms':-372,'terminal':False}
    inner.clock=SimpleNamespace(state=lambda:native)
    adapter=ToolModeAdapter(inner,'gui')
    adapter.last_game_clock=adapter._clock()
    assert 'chart_start_ms' not in adapter.last_game_clock
    assert 'chart_start_ms' not in adapter.observation().state['game_clock']
    assert not {'chart_time_ms','terminal'}&set(adapter.last_game_clock)
    assert not {'chart_time_ms','terminal'}&set(adapter.observation().state['game_clock'])
    assert inner.clock.state()['chart_start_ms']==-372 and inner.clock.state()['chart_time_ms']==-372


def test_osu_original_outro_key_is_exposed_and_validated():
    adapter=create('osu',tool_mode='gui')
    keys=adapter.tools()[0]['function']['parameters']['properties']['events']['items']['properties']['keys']['items']['enum']
    assert 'Escape' in keys
    assert validate_events([{'at_ms':0,'keys':['Escape'],'buttons':[]}],'osu',240,240)


def test_physical_chord_wire_order_is_independent_of_process_hash_seed():
    import os,subprocess,sys
    code = """from harness.native.window_input import WindowInput
from types import SimpleNamespace
import json
w=WindowInput(SimpleNamespace(sync=lambda:None)); out=[]
w.key=lambda key,down:out.append([key,down])
w.apply({'keys':['s','d','f','space','j','k','l']})
w.apply({'keys':['j','Control_L','a']})
w.release()
print(json.dumps(out))
"""
    outputs=[]
    for seed in ('1','2','3'):
        run=subprocess.run([sys.executable,'-c',code],env=dict(os.environ,PYTHONHASHSEED=seed),
                           capture_output=True,text=True,check=True)
        outputs.append(json.loads(run.stdout))
    assert outputs[0]==outputs[1]==outputs[2]
    assert len(outputs[0])==18
    assert outputs[0].count(['j',True])==1
