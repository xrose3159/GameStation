import math

import pytest

from harness.tool_modes import ToolModeAdapter, simulation_frame_ceil, validate_events
from test_tool_modes import Inner, Input


@pytest.mark.parametrize('hz',[60,240])
def test_exact_frame_offsets_round_trip_through_json_numbers(hz):
    import json
    for frame in range(0,int(5*hz)):
        ms=json.loads(json.dumps(1000*frame/hz))
        assert simulation_frame_ceil(ms,hz)==frame


@pytest.mark.parametrize('hz',[60,240])
def test_real_offsets_after_boundary_still_round_up(hz):
    for frame in (1,2,4,8,16,32,64,128):
        ms=1000*frame/hz
        assert simulation_frame_ceil(ms-0.000001,hz)==frame
        assert simulation_frame_ceil(ms+0.000001,hz)==frame+1
    assert simulation_frame_ceil(0,hz)==0
    assert simulation_frame_ceil(math.nextafter(0,1),hz)==1


@pytest.mark.parametrize('hz',[60,240])
def test_two_frame_click_release_is_accepted_on_exact_middle_frame(hz):
    inner=Inner();inner.clock_hz=hz
    adapter=ToolModeAdapter(inner,'gui');adapter.gui_input=Input()
    events=[{'at_ms':0,'keys':[],'buttons':[1]},
            {'at_ms':1000/hz,'keys':[],'buttons':[]}]
    adapter.execute('gui_input',{'observation_id':'now','events':events},inner.obs)
    adapter.advance_window(2000/hz)
    assert inner.steps==[1,1]
    assert len(adapter.gui_input.calls)==2
    assert not adapter.gui_input.buttons


@pytest.mark.parametrize('hz',[60,240])
def test_boundary_release_at_end_and_same_frame_conflicts_remain_rejected(hz):
    event=lambda at:{'at_ms':at,'keys':[],'buttons':[]}
    with pytest.raises(ValueError,match='fall inside'):
        validate_events([event(0),event(2000/hz)],'spire',2,hz)
    with pytest.raises(ValueError,match='distinct simulation frames'):
        validate_events([event(0),event(1000/hz/3),event(1000/hz/2)],'spire',3,hz)


def test_native_frame_clock_and_semantic_osu_use_same_boundary():
    from harness.native.frame_clock import FrameClock
    from harness.adapters.osu import Osu
    from types import SimpleNamespace
    clock=object.__new__(FrameClock);clock.hz=240
    clock.advance_frames=lambda frames,*args:frames
    assert clock.advance(1000/240)==1
    osu=Osu()
    osu.execute('timed_keys',{'observation_id':'current','events':[
        {'at_ms':0,'keys':['s']},{'at_ms':1000/240,'keys':[]}]},None)
    assert [tick for tick,_ in osu.staged_input['events']]==[0,1]
    osu.session=SimpleNamespace(clock=clock)
    osu.input=SimpleNamespace(apply=lambda event:None)
    assert osu.advance_window(2000/240)==2
