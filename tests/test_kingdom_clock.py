import json
from types import SimpleNamespace
import pytest
from integrations.native_kingdom.clock import KingdomClock


def clock(tmp_path):
    raw={'frame': 800, 'remaining': 0, 'boot': False, 'id': 'bootstrap',
         'entities': {'secret-enemy': {'hp': 123}}, 'state': {'lives': 20}, 'progression': {'stars': 66}}
    (tmp_path/'clock-ack.json').write_text(json.dumps(raw))
    return KingdomClock(tmp_path, SimpleNamespace(poll=lambda: None), raw, timeout=0), raw


def test_public_clock_does_not_disclose_judge_data(tmp_path):
    c, _ = clock(tmp_path)
    public=c.state()
    assert set(public)=={'paused','command_id','ticks_elapsed','advanced_frames','remaining_frames','game_advance_ms','elapsed_game_seconds'}
    assert 'secret-enemy' not in json.dumps(public)
    assert public['elapsed_game_seconds']==0


@pytest.mark.parametrize('frames', [True, 1.5, -1, 301])
def test_bad_window_is_rejected_before_writing(tmp_path,frames):
    c,_=clock(tmp_path)
    with pytest.raises(ValueError): c.step(frames)
    assert not (tmp_path/'clock-command.json').exists()


def test_timeout_preserves_command_and_can_resume_without_replay(tmp_path):
    c,raw=clock(tmp_path)
    with pytest.raises(TimeoutError): c.step(60)
    command=json.loads((tmp_path/'clock-command.json').read_text())
    assert command=={'id':'command-1','frames':60}
    assert c.pending is not None
    with pytest.raises(RuntimeError, match='Previous command pending'): c.step(1)
    raw.update(id='command-1',frame=860)
    (tmp_path/'clock-ack.json').write_text(json.dumps(raw))
    assert c.wait_pending(timeout=.1)['elapsed_game_seconds']==1
    assert c.pending is None


def test_early_ack_requires_native_outcome(tmp_path):
    c,raw=clock(tmp_path)
    with pytest.raises(TimeoutError): c.step(60)
    raw.update(id='command-1',frame=830)
    (tmp_path/'clock-ack.json').write_text(json.dumps(raw))
    with pytest.raises(RuntimeError, match='ended early'): c.wait_pending(timeout=.1)
    raw['terminal']='game-defeat'
    (tmp_path/'clock-ack.json').write_text(json.dumps(raw))
    assert c.wait_pending(timeout=.1)['ticks_elapsed']==30
    assert c.step(60)['ticks_elapsed']==30


def test_engine_error_is_infrastructure_failure(tmp_path):
    c,_=clock(tmp_path)
    (tmp_path/'native-error.json').write_text('{"message":"engine exception"}')
    with pytest.raises(RuntimeError,match='Native Kingdom Rush failed'): c.state()

def test_fixed_simulation_budget_clamps_last_window(tmp_path):
    c,raw=clock(tmp_path);c.maximum_frames=100
    raw['frame']=890;(tmp_path/'clock-ack.json').write_text(json.dumps(raw))
    with pytest.raises(TimeoutError):c.step(300)
    command=json.loads((tmp_path/'clock-command.json').read_text())
    assert command['frames']==10
    raw.update(frame=900,id='command-1');(tmp_path/'clock-ack.json').write_text(json.dumps(raw))
    assert c.wait_pending(timeout=.1)['advanced_frames']==100
    before=c.command
    assert c.step(300)['advanced_frames']==100 and c.command==before
