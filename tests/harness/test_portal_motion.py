import json

import pytest

from harness.adapters.portal import Portal
from harness.tool_modes import ToolModeAdapter
from test_portal_feedback import fixture


@pytest.mark.parametrize('value',[None,{}, {'available':False},
    {'available':True,'velocity':{'x':0,'y':0,'z':0},'grounded':1},
    {'available':True,'velocity':{'x':0,'y':0,'z':float('nan')},'grounded':False},
    {'available':True,'velocity':{'x':True,'y':0,'z':0},'grounded':False}])
def test_motion_unknown_is_not_a_stationary_or_grounded_claim(value):
    assert Portal.public_motion(value)=={'available':False}


def test_motion_whitelist_copy_and_previous_feedback():
    adapter,state=fixture()
    state['player_motion']={'available':True,'velocity':{'x':5,'y':2,'z':-100,'private':'SECRET'},
                            'grounded':False,'hidden_landing':'SECRET'}
    first=adapter.observation()
    assert first.state['player_motion']=={'available':True,'velocity':{'x':5,'y':2,'z':-100},'grounded':False}
    state['player_motion']['velocity']['z']=0;state['player_motion']['grounded']=True
    second=adapter.observation()
    assert second.state['previous_feedback']['player_motion']==first.state['player_motion']
    assert second.state['player_motion']['grounded']
    assert 'SECRET' not in json.dumps(second.public())


def test_gui_request_cannot_receive_own_motion_even_from_previous_feedback():
    adapter,state=fixture()
    state['player_motion']={'available':True,'velocity':{'x':5,'y':2,'z':-100},'grounded':False}
    gui=ToolModeAdapter(adapter,'gui')
    for _ in range(2):
        observation=gui.observation()
        assert 'player_motion' not in json.dumps(observation.public())
        assert 'grounded' not in json.dumps(observation.public())
