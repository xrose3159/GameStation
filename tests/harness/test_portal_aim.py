import math
from types import SimpleNamespace
import pytest
from integrations.native_portal.aim import screen_turn
from harness.adapters.portal import Portal
from harness.tool_modes import ToolModeAdapter


def state(yaw=0,pitch=0):
    a,b=map(math.radians,(yaw,pitch))
    forward=[math.cos(b)*math.cos(a),math.cos(b)*math.sin(a),-math.sin(b)]
    right=[math.sin(a),-math.cos(a),0]
    up=[math.sin(b)*math.cos(a),math.sin(b)*math.sin(a),math.cos(b)]
    return {'view_yaw':yaw,'view_pitch':pitch,'camera_projection':{'available':True,
            'world_to_clip':[*right,0,*[2*v for v in up],0,0,0,1,0,*forward,0]}}


@pytest.mark.parametrize('yaw,pitch',[(0,0),(179,30),(-179,-40),(90,80)])
def test_center_uses_current_camera_and_wraps(yaw,pitch):
    turn=screen_turn(state(yaw,pitch),640,360)
    assert abs(turn['yaw'])<1e-8 and abs(turn['pitch'])<1e-8


def test_off_center_uses_projection_instead_of_guessing_mouse_pixels():
    turn=screen_turn(state(),960,360)
    assert turn['yaw']==pytest.approx(-math.degrees(math.atan(.5)))
    assert turn['pitch']==pytest.approx(0)
    turn=screen_turn(state(),640,180)
    assert turn['pitch']==pytest.approx(-math.degrees(math.atan(.25)))


@pytest.mark.parametrize('x,y',[(True,360),(-1,360),(1280,360),(640,720),(float('nan'),360)])
def test_invalid_pixel_cannot_stage_action(x,y):
    a=Portal();a.session=SimpleNamespace(state=state);a.staged_input={}
    with pytest.raises(ValueError):a.execute('aim',dict(observation_id='now',x=x,y=y,fire=1),None)
    assert a.staged_input=={}


@pytest.mark.parametrize('bad',[{}, {'available':True,'world_to_clip':[0]*16}, {'available':True,'world_to_clip':[float('nan')]*16}])
def test_missing_or_degenerate_camera_fails_closed(bad):
    s=state();s['camera_projection']=bad
    with pytest.raises(ValueError):screen_turn(s,640,360)


def test_mismatched_rendered_camera_does_not_fire():
    s=state();s['view_yaw']=90
    a=Portal();a.session=SimpleNamespace(state=lambda:s);a.staged_input={}
    with pytest.raises(ValueError,match='disagree'):a.execute('aim',dict(observation_id='now',x=900,y=300,fire=1),None)
    assert not a.staged_input


def test_native_recoil_explains_camera_offset_without_changing_pixel_ray():
    s=state(-89.951424585,34.145413447)
    s.update(view_yaw=-89.880402,view_pitch=34.741055)
    s['camera_projection']['view_punch_degrees']={
        'available':True,'yaw':-.071022585,'pitch':-.595641553,'roll':0}
    expected=screen_turn(state(-89.951424585,34.145413447),1000,330)
    actual=screen_turn(s,1000,330)
    assert actual['yaw']==pytest.approx(expected['yaw']-.071022585)
    assert actual['pitch']==pytest.approx(expected['pitch']-.595641553)
    s['view_yaw']+=3
    with pytest.raises(ValueError,match='disagree'):screen_turn(s,1000,330)


@pytest.mark.parametrize('punch',[
    {'available':False}, {'available':True,'yaw':0,'pitch':0},
    {'available':True,'yaw':0,'pitch':float('nan'),'roll':0},
    {'available':True,'yaw':True,'pitch':0,'roll':0}, [],
])
def test_unknown_native_recoil_cannot_stage_a_shot(punch):
    s=state();s['camera_projection']['view_punch_degrees']=punch
    a=Portal();a.session=SimpleNamespace(state=lambda:s);a.staged_input={}
    with pytest.raises(ValueError,match='view punch unavailable'):
        a.execute('aim',dict(observation_id='now',x=900,y=300,fire=1),None)
    assert not a.staged_input


def test_aim_releases_movement_and_is_not_a_gui_capability():
    a=Portal();a.session=SimpleNamespace(state=state)
    result=a.execute('aim',dict(observation_id='now',x=960,y=360,fire=2),None)
    assert a.staged_input['forward']==a.staged_input['strafe']==0
    assert all(a.staged_input[k] is False for k in ['jump','crouch','use'])
    assert a.staged_input['fire']==2 and a.staged_input['yaw']<0
    assert result['selected_screen_pixel']==[960,360]
    assert 'camera_projection' not in str(result)
    assert 'aim' not in {t['function']['name'] for t in ToolModeAdapter(a,'gui').tools()}
    assert a.minimum_advance_ms['aim']==1
