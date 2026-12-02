import math
from types import SimpleNamespace

import pytest

from harness.adapters.portal import Portal


def event(at, **changes):
    return {'at_ms':at,'forward':0,'strafe':0,'jump':False,'crouch':False,
            'use':False,'fire':0,'yaw':0,'pitch':0,**changes}


def session(adapter, die_after=None):
    rows=[]
    state=dict(paused=True, command_id=0, ticks_elapsed=0, remaining_frames=0,
               elapsed_game_seconds=0, dead=False, terminal=False)
    def advance(ms, **controls):
        state['ticks_elapsed']+=math.ceil(ms*60/1000)
        state['elapsed_game_seconds']=state['ticks_elapsed']/60
        state['command_id']+=1
        state['dead']=len(rows)+1==die_after
        rows.append((ms,controls))
        return dict(state)
    adapter.session=SimpleNamespace(state=lambda:dict(state),advance=advance)
    return rows,state


def test_sequence_runs_only_declared_segments_in_the_requested_window():
    a=Portal();rows,state=session(a)
    a.execute('control_sequence',{'observation_id':'o','events':[
        event(0,yaw=90,fire=2),event(100,forward=1),event(350)]},None)
    result=a.advance_window(500)
    assert [math.ceil(ms*60/1000) for ms,_ in rows]==[6,15,9]
    assert rows[0][1]['yaw']==90 and rows[0][1]['fire']==2
    assert rows[1][1]['yaw']==rows[1][1]['fire']==0 and rows[1][1]['forward']==1
    assert result['ticks_elapsed']==30 and result['paused'] and a.staged_input=={}


@pytest.mark.parametrize('events',[
    [],[event(1)],[event(0),event(0)],[event(0),event(1),event(2)],
    [event(0),event(100,yaw=181)],[event(0),event(100,fire=3)],
    [event(0),event(100,jump=1)],[event(0),event(float('nan'))],
    [event(0),{**event(100),'console':'noclip'}],
])
def test_invalid_later_event_rejects_the_whole_sequence(events):
    a=Portal();rows,_=session(a);a.staged_input={}
    with pytest.raises(ValueError):a.execute('control_sequence',{'observation_id':'o','events':events},None)
    assert rows==[] and a.staged_input=={}


def test_out_of_window_event_cannot_execute_a_valid_prefix():
    a=Portal();rows,_=session(a)
    a.execute('control_sequence',{'observation_id':'o','events':[event(0,forward=1),event(100)]},None)
    with pytest.raises(ValueError,match='strictly inside'):a.advance_window(100)
    assert rows==[]


def test_death_discards_later_controls_without_restart():
    a=Portal();rows,_=session(a,die_after=1)
    a.execute('control_sequence',{'observation_id':'o','events':[event(0,forward=1),event(100,jump=True)]},None)
    result=a.advance_window(500)
    assert len(rows)==1 and result['ticks_elapsed']==6 and a.staged_input=={}


def test_fractional_timestamps_round_once_per_boundary():
    a=Portal();rows,_=session(a)
    a.execute('control_sequence',{'observation_id':'o','events':[event(0),event(17),event(34)]},None)
    result=a.advance_window(51)
    assert [math.ceil(ms*60/1000) for ms,_ in rows]==[2,1,1]
    assert result['ticks_elapsed']==4
