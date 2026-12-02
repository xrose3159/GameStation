import json
import time
from types import SimpleNamespace

from PIL import Image
import pytest

from harness.adapters.portal import Portal
from harness.contracts import Frame
from harness.tool_modes import ToolModeAdapter
from harness.task_clock import TaskRunner, TaskVistaRunner
from harness.vista_backend import VistaProcess, python_path


def fixture():
    a=Portal()
    state=dict(hp=100,dead=False,deaths=0,elapsed_game_seconds=1,paused=True,
               x=1,y=2,z=3,view_yaw=90,view_pitch=0,terminal=False,
               progress_attempts='PRIVATE_MILESTONE',entry='PRIVATE_ENTRY',
               placed_portals={'available':True,'items':[
                   {'color':'blue','active':True,'linked_to_other':False,
                    'position':{'x':41,'y':42,'z':43},
                    'orientation_degrees':{'pitch':270,'yaw':90,'roll':0}}]})
    a.session=SimpleNamespace(state=lambda:state)
    a.capture=SimpleNamespace(latest=lambda *args,**kwargs:(Frame('screen',time.monotonic(),Image.new('RGB',(1280,720))),))
    a.last_game_clock={'paused':True,'elapsed_game_seconds':1}
    return a,state


def test_missing_reader_is_unknown_not_known_empty():
    a,state=fixture();del state['placed_portals']
    assert a.state()[0]['placed_portals']=={'available':False,'items':[]}


def test_previous_feedback_is_delivered_evidence_and_survives_native_reset():
    a,state=fixture()
    first=a.observation();assert first.state['previous_feedback'] is None
    state['placed_portals']['items'][0]['position']['x']=90
    state['x']=15
    second=a.observation()
    old=second.state['previous_feedback']
    assert old['observation_id']==first.id
    assert old['player_pose']['position']['x']==1
    assert old['placed_portals']['items'][0]['position']['x']==41
    assert second.state['placed_portals']['items'][0]['position']['x']==90
    # Mutating a returned old record cannot corrupt the internal history.
    old['player_pose']['position']['x']=-999
    state['placed_portals']={'available':True,'items':[]};state['x']=1472
    reset=a.observation()
    assert reset.state['previous_feedback']['observation_id']==second.id
    assert reset.state['previous_feedback']['player_pose']['position']['x']==15
    assert reset.state['placed_portals']['items']==[]


@pytest.mark.parametrize('mode',['gui','hybrid'])
@pytest.mark.parametrize('runner_type',[TaskRunner,TaskVistaRunner])
def test_feedback_request_and_archive_track_boundary(mode,runner_type,tmp_path):
    if runner_type is TaskVistaRunner and not python_path().is_file():pytest.skip('VISTA absent')
    a,state=fixture();adapter=ToolModeAdapter(a,mode)
    runner=runner_type(adapter,SimpleNamespace(metadata={'transport':'offline'}),tmp_path)
    runner.deadline=time.monotonic()+60;(tmp_path/'frames').mkdir()
    if runner_type is TaskVistaRunner:runner.vista=VistaProcess()
    try:
        obs=adapter.observation();messages=runner.messages(obs)
        payload=json.loads(messages[-1]['content'][0]['text'])
        public=payload['observation']['state']
        if mode=='gui':
            assert set(public)=={'game_clock','gui_held','tool_mode'}
            assert 'placed_portals' not in public
            assert 'orientation_degrees' not in json.dumps(runner.memory.history(10))
        else:assert public['placed_portals']==state['placed_portals']
        if mode=='hybrid':assert public['previous_feedback'] is None
        assert 'PRIVATE_' not in json.dumps(messages)
        # Reset/invalidated portal data must replace the old observation immediately.
        state['placed_portals']={'available':True,'items':[]}
        next_obs=adapter.observation()
        if mode=='hybrid':
            assert next_obs.state['placed_portals']['items']==[]
            assert next_obs.state['previous_feedback']['placed_portals']['items']
        else:assert 'previous_feedback' not in next_obs.state
    finally:
        if runner_type is TaskVistaRunner:runner.vista.close()
