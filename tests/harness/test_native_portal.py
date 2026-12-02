"""Original Portal boundaries; no test uses the archived authored Portal game."""
import struct
import pytest
from harness.adapters.portal import Portal
from integrations.native_portal.fixture import instrument_map
from integrations.suite_scoring import score,ScoreError


def test_explicit_controls_and_no_console_or_solver():
    adapter=Portal();valid=dict(observation_id='o',forward=1,strafe=0,jump=False,crouch=False,use=False,fire=1,yaw=0,pitch=0)
    adapter.execute('control',valid,None)
    for key,value in (('forward',True),('strafe',.5),('jump',1),('fire',3),('yaw',float('nan')),('pitch',179)):
        with pytest.raises(ValueError):adapter.execute('control',{**valid,key:value},None)
    with pytest.raises(ValueError):adapter.execute('control',{**valid,'console':'noclip'},None)
    with pytest.raises(ValueError):adapter.execute('control',{'observation_id':'o'},None)
    assert {d['function']['name'] for d in adapter.tools()}=={'aim','control','control_sequence','restart'}


def test_restart_only_after_death_and_public_state_is_limited():
    adapter=Portal();e=dict(hp=100,dead=False,deaths=0,elapsed_game_seconds=0,paused=True,terminal=False,x=1472,y=-192,z=276.56,view_yaw=180,view_pitch=0,exit_event=None,progress_attempts='PRIVATE')
    class Session:
        def state(self):return e
    adapter.session=Session()
    with pytest.raises(ValueError):adapter.execute('restart',{'observation_id':'o'},None)
    e['dead']=True;adapter.execute('restart',{'observation_id':'o'},None)
    assert adapter.staged_input=={'restart':True}
    with pytest.raises(ValueError):adapter.advance_window(500)
    public,*_=adapter.state();assert set(public)=={'hp','dead','deaths','elapsed_game_seconds','paused','player_pose','placed_portals','player_motion'}
    assert public['player_motion']=={'available':False}
    assert public['placed_portals']=={'available':False,'items':[]}
    assert public['player_pose']=={'position':{'x':1472,'y':-192,'z':276.56},'view_degrees':{'yaw':180,'pitch':0}}


def test_zero_time_control_rejected_before_native_command_but_observe_is_allowed():
    from types import SimpleNamespace
    adapter=Portal();calls=[]
    def advance(ms,**controls):
        calls.append((ms,controls))
        return dict(paused=True,command_id=len(calls),ticks_elapsed=len(calls),remaining_frames=0,elapsed_game_seconds=0)
    adapter.session=SimpleNamespace(advance=advance)
    adapter.execute('control',dict(observation_id='o',forward=0,strafe=0,jump=False,crouch=False,
                                  use=False,fire=0,yaw=180,pitch=0),None)
    with pytest.raises(ValueError,match='game frame'):adapter.advance_window(0)
    assert calls==[] and adapter.minimum_advance_ms['control']==1
    adapter.advance_window(1)
    assert calls[0][1]['yaw']==180
    adapter.advance_window(0)
    assert calls[-1]==(0,{})


def test_exit_observer_preserves_original_map_bytes_and_outputs(tmp_path):
    header=bytearray(1036);header[:4]=b'VBSP'
    entities=b'{\n"targetname" "a14_a15_trigger_elevator_close"\n"classname" "trigger_once"\n"OnTrigger" "bonus,Complete,,2,-1"\n}\n\0'
    struct.pack_into('<ii',header,8,len(header),len(entities));original=bytes(header)+entities+b'OTHER NATIVE LUMPS'
    source=tmp_path/'original.bsp';source.write_bytes(original);out=tmp_path/'private.bsp'
    instrument_map(source,out);assert source.read_bytes()==original
    patched=out.read_bytes();assert patched[16:len(original)]==original[16:] and patched[:8]==original[:8]
    offset,length=struct.unpack_from('<ii',patched,8);new=patched[offset:offset+length]
    assert b'"OnTrigger" "bonus,Complete,,2,-1"' in new
    assert new.count(b'GAMEBENCH_PORTAL_NATIVE_EXIT')==1
    source.write_bytes(original.replace(b'bonus,Complete',b'other,Complete'))
    with pytest.raises(ValueError):instrument_map(source,out)


def test_score_needs_native_event_and_consistent_non_diagnostic_clock():
    e=dict(map='testchmb_a_14_advanced',ticks_elapsed=18000,elapsed_game_seconds=300,deaths=2,exit_reached=True,
        judge_version='portal-native-v1',fixture_id='portal-advanced18-v1',diagnostic=False,exit_event='a14_a15_trigger_elevator_close:OnTrigger:bonus.Complete')
    assert score('portal',e)['score']==90
    assert score('portal',{**e,'exit_reached':False})['score']==0
    for change in ({'diagnostic':True},{'diagnostic':None},{'exit_event':None},{'ticks_elapsed':1},{'judge_version':'self-report'},{'map':'testchmb_a_14'}):
        with pytest.raises(ScoreError):score('portal',{**e,**change})
