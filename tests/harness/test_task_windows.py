"""Boundary checks that protect the native paused-game contract."""
import json
import time
from types import SimpleNamespace
import pytest
from harness.adapters import create
from harness.task_clock import TaskRunner,TaskVistaRunner
from harness.native.frame_clock import FrameClock
from test_runner import Fake,Provider

GAMES=('into_the_breach','overcooked2','kingdom_rush_frontiers','baba_is_you','art_of_rally','spire','osu','terraria','portal')


def test_frame_clock_caps_both_gui_and_semantic_segments_at_task_budget(tmp_path):
    directory=tmp_path/'clock';directory.mkdir()
    state={'paused':True,'command_id':0,'ticks_elapsed':239,'elapsed_game_seconds':239/240}
    clock=FrameClock(directory,SimpleNamespace(poll=lambda:None),hz=240)
    clock.maximum_frames=240
    clock.state=lambda:dict(state)
    def acknowledged(command):
        text=(directory/'command.txt').read_text();ident,frames=map(int,text.split(','))
        assert ident==command and frames==1
        state.update(command_id=command,ticks_elapsed=240,elapsed_game_seconds=1)
        return dict(state)
    clock.wait=acknowledged
    assert clock.step(1200)['ticks_elapsed']==240
    assert clock.step(1200)['ticks_elapsed']==240 and clock.command==1

@pytest.mark.parametrize('game',GAMES)
def test_every_active_game_exposes_only_explicit_advance(game,tmp_path):
    adapter=create(game)
    assert adapter.native_decision_clock
    runner=TaskRunner(adapter,Provider(lambda m:None),tmp_path/game)
    definitions=runner.tools()
    assert all('advance_ms' in t['function']['parameters']['required'] for t in definitions)
    assert all(not {'observe_after_ms','duration_ms','valid_for_ms'} & t['function']['parameters']['properties'].keys() for t in definitions)
    assert runner.backend_metadata()['observation_timing']['inference_time_advances_game'] is False

@pytest.mark.parametrize('runner_type',[TaskRunner,TaskVistaRunner])
def test_bad_time_or_stale_observation_cannot_consume_game_time(tmp_path,runner_type):
    class ClockFake(Fake):
        native_decision_clock=True
        def __init__(self):super().__init__();self.windows=[]
        def advance_window(self,ms):self.windows.append(ms);return {'paused':True}
    a=ClockFake();a.start();r=runner_type(a,Provider(lambda m:None),tmp_path/'episode');r.deadline=time.monotonic()+10
    obs=a.observation()
    try:
        for args in ({},{'advance_ms':True},{'advance_ms':-1},{'advance_ms':5001},{'advance_ms':float('nan')},{'advance_ms':20,'observe_after_ms':1}):
            with pytest.raises(ValueError):r.dispatch('observe',args,obs)
        assert a.windows==[]
        assert a.staged_input=={} if hasattr(a,'staged_input') else True
    finally:a.close()


def test_frame_plan_validated_before_first_input():
    clock=object.__new__(FrameClock);clock.hz=60;seen=[]
    clock.state=lambda:{'paused':True};clock.step=lambda n:seen.append(n)
    with pytest.raises(ValueError):clock.advance_frames(30,[(0,{}),(30,{})],seen.append)
    assert seen==[]


def test_osu_chords_and_out_of_window_events_are_rejected_without_input():
    from harness.adapters.osu import Osu
    a=Osu();a.staged_input={};calls=[];a.input=SimpleNamespace(apply=calls.append)
    a.session=SimpleNamespace(clock=SimpleNamespace(advance=lambda *v,**kw:calls.append(v)))
    obs=SimpleNamespace(id='current')
    for events in ([{'at_ms':0,'keys':['s','s']}],[{'at_ms':0,'keys':['Escape']}],[{'at_ms':1,'keys':['s']}],
                   [{'at_ms':0,'keys':['s']},{'at_ms':0,'keys':['d']}]):
        with pytest.raises(ValueError):a.execute('timed_keys',{'observation_id':'current','events':events},obs)
    a.execute('timed_keys',{'observation_id':'current','events':[{'at_ms':0,'keys':['s','d']},{'at_ms':500,'keys':[]}]},obs)
    with pytest.raises(ValueError):a.advance_window(100)
    assert calls==[]


def test_spire_short_drag_stays_paused():
    from harness.adapters.spire import Spire
    a=Spire();a.staged_input={'events':a.drag_events([20,30],[500,300])}
    with pytest.raises(ValueError):a.advance_window(50)


def test_osu_motion_estimates_use_game_time(monkeypatch):
    from harness import perception
    from harness.contracts import Frame
    from PIL import Image
    a=Frame('a',1,Image.new('RGB',(1280,720)));b=Frame('b',101,Image.new('RGB',(1280,720)))
    monkeypatch.setattr(perception,'heads',lambda f:[{'lane':1,'y':100 if f.id=='a' else 200}])
    notes=perception.perceive((a,b),elapsed_seconds=.2)['notes']
    assert notes[0]['velocity_px_s']==500


def test_stale_osu_plan_never_reaches_clock(tmp_path):
    from harness.adapters.osu import Osu
    adapter=Osu();windows=[];adapter.advance_window=lambda ms:windows.append(ms)
    runner=TaskRunner(adapter,Provider(lambda m:None),tmp_path/'stale');runner.deadline=time.monotonic()+10
    with pytest.raises(ValueError,match='stale observation_id'):
        runner.dispatch('timed_keys',{'observation_id':'old','events':[{'at_ms':0,'keys':['s']}],'advance_ms':100},SimpleNamespace(id='current'))
    assert windows==[] and adapter.staged_input=={}


def test_capture_started_before_pause_cannot_be_delivered_as_endpoint():
    import threading
    from PIL import Image
    from harness.capture import Capture
    entered=threading.Event();release=threading.Event();calls=[]
    def grab():
        calls.append(1)
        if len(calls)==1:entered.set();release.wait(timeout=2)
        return Image.new('RGB',(2,2),(len(calls),0,0))
    capture=Capture(grab,20)
    try:
        assert entered.wait(timeout=2)
        paused_at=time.monotonic();release.set()
        frame=capture.latest(1,after=paused_at)[0]
        assert frame.image.getpixel((0,0))[0]>=2
    finally:release.set();capture.close()
