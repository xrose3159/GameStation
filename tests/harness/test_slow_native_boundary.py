"""Slow native acknowledgements must not resend physical game windows."""
import json
from types import SimpleNamespace

import pytest

from harness.native.frame_clock import FrameClock
import harness.native.frame_clock as module


def test_slow_ack_keeps_one_command_and_exact_requested_frames(tmp_path,monkeypatch):
    initial={'paused':True,'command_id':0,'ticks_elapsed':2598}
    (tmp_path/'clock.json').write_text(json.dumps(initial))
    now=[0.0];killed=[]
    process=SimpleNamespace(poll=lambda:None,kill=lambda:killed.append(True))
    clock=FrameClock(tmp_path,process,boundary_timeout=60)
    def sleep(_seconds):
        now[0]+=1
        assert (tmp_path/'command.txt').read_text()=='1,180'
        if now[0]==20:
            (tmp_path/'clock.json').write_text(json.dumps({
                'paused':True,'command_id':1,'ticks_elapsed':2778}))
    monkeypatch.setattr(module,'time',SimpleNamespace(monotonic=lambda:now[0],sleep=sleep))
    state=clock.step(180)
    assert now[0]==20 and state['ticks_elapsed']-initial['ticks_elapsed']==180
    assert clock.command==1 and not killed


def test_stale_paused_receipt_cannot_acknowledge_pending_window(tmp_path,monkeypatch):
    (tmp_path/'clock.json').write_text(json.dumps({
        'paused':True,'command_id':0,'ticks_elapsed':2598}))
    now=[0.0];killed=[]
    monkeypatch.setattr(module,'time',SimpleNamespace(
        monotonic=lambda:now[0],sleep=lambda _seconds:now.__setitem__(0,now[0]+1)))
    process=SimpleNamespace(poll=lambda:None,kill=lambda:killed.append(True))
    clock=FrameClock(tmp_path,process,boundary_timeout=60)
    with pytest.raises(TimeoutError,match='Native frame boundary not acknowledged'):
        clock.step(180)
    assert now[0]==60 and killed==[True]
    assert (tmp_path/'command.txt').read_text()=='1,180' and clock.command==1
