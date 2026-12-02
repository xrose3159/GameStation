"""Native resets must resynchronize physical holds without advancing game time."""
from types import SimpleNamespace
import pytest
from integrations.native_rally.session import RallySession

def test_native_reset_restores_actual_physical_keys_at_paused_boundary(monkeypatch):
    from Xlib import X
    from Xlib.ext import xtest
    calls=[]
    monkeypatch.setattr(xtest,'fake_input',lambda connection,kind,detail: calls.append((kind,detail)))
    monkeypatch.setattr('integrations.native_rally.session.time.sleep',lambda seconds: None)
    s=RallySession.__new__(RallySession);s.input_reset_seq=0
    s.connection=SimpleNamespace(keysym_to_keycode=lambda code: code,sync=lambda:None)
    s.focus=lambda:None
    s.restore_gui_after_native_reset({'native_input_reset_seq':1,'paused':True,'remaining_frames':0},['Up','Left'],[])
    assert s.input_reset_seq==1
    assert sum(kind==X.KeyPress for kind,detail in calls)==2
    assert sum(kind==X.KeyRelease for kind,detail in calls)==9
    assert sum(kind==X.ButtonRelease for kind,detail in calls)==3
    before=list(calls)
    s.restore_gui_after_native_reset({'native_input_reset_seq':1,'paused':True,'remaining_frames':0},['Up','Left'],[])
    assert calls==before
    with pytest.raises(RuntimeError,match='moved backward'):
        s.restore_gui_after_native_reset({'native_input_reset_seq':0,'paused':True,'remaining_frames':0},[],[])

def test_native_reset_never_represses_during_simulation():
    s=RallySession.__new__(RallySession);s.input_reset_seq=0
    with pytest.raises(RuntimeError,match='paused boundary'):
        s.restore_gui_after_native_reset({'native_input_reset_seq':1,'paused':False,'remaining_frames':12},['Up'],[])
    assert s.input_reset_seq==0
