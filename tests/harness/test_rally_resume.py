"""Rally drive windows record their exact axes and frames; native physics is not replay-exact, so no resume."""
from types import SimpleNamespace

import pytest

from harness import episode_checkpoint
from harness.adapters.rally import Rally, TRACE
from harness.tool_modes import ToolModeAdapter


class Session:
    """Deterministic stand-in: position integrates the held axes per frame."""
    def __init__(self):
        self.value = {'ready': True, 'paused': True, 'stage': 'lassila', 'car': 'Car_Mini', 'weather': 'Afternoon',
                      'status': 'UNDERWAY', 'advanced_frames': 0, 'finished': False, 'terminal_damage': False,
                      'x': 0.0, 'y': 0.0, 'z': 0.0, 'car_yaw': 0.0, 'command_id': 0, 'remaining_frames': 0,
                      'game_advance_ms': 0.0}
    def state(self):
        return dict(self.value)
    def advance(self, advance_ms, frame_count, throttle=0, brake=0, steering=0, handbrake=0):
        v = self.value
        v['advanced_frames'] += frame_count; v['command_id'] += 1
        v['game_advance_ms'] = v['advanced_frames']*1000/60
        v['x'] += frame_count*(throttle-brake); v['car_yaw'] += frame_count*steering
        return dict(v)


def rally():
    inner = Rally(); inner.session = Session(); inner.game_seconds = 330; inner.staged_input = {}
    a = ToolModeAdapter(inner, 'hybrid'); a.simple_actions = True
    return inner, a


def drive(a, ms, **axes):
    a.last_action_trace = None
    a.execute('drive', {'observation_id': 'o', 'throttle': 0, 'brake': 0, 'steering': 0, 'handbrake': 0, **axes}, None)
    a.advance_window(ms)
    return {'call': 1, 'tool': 'drive', 'arguments': axes, 'physical_input': a.last_action_trace}


def test_drive_window_is_traced_and_replayable():
    inner, a = rally()
    receipts = [drive(a, 1500, throttle=1), {'call': 2, 'tool': 'drive', 'error': 'stale'},
                drive(a, 700, throttle=.8, steering=-1)]
    assert receipts[0]['physical_input'] == {'protocol': TRACE, 'hz': 60, 'frames': 90, 'requested_ms': 1500,
        'axes': {'throttle': 1, 'brake': 0, 'steering': 0, 'handbrake': 0}, 'source': 'semantic_tool'}
    expected = inner.session.state()
    fresh, b = rally()
    runner = SimpleNamespace(adapter=b)
    episode_checkpoint.REPLAY_SETTLE_SECONDS = 0
    assert episode_checkpoint.replay(runner, receipts) == 2
    assert fresh.session.state() == expected and expected['advanced_frames'] == 132


def test_untraced_drive_refuses_resume():
    _, a = rally()
    with pytest.raises(episode_checkpoint.ResumeError):
        episode_checkpoint.replay(SimpleNamespace(adapter=a), [{'call': 1, 'tool': 'drive', 'arguments': {}}])


def test_rally_checkpoints_are_not_resumable():
    inner, a = rally()
    assert episode_checkpoint.native_fingerprint(a) is None


def test_exact_numeric_strings_are_accepted_but_other_text_is_not():
    from harness.contracts import numeric_string
    assert [numeric_string(v) for v in ('0.6', '-1', '1500', '1e2', 0.5)] == [0.6, -1, 1500, 100.0, 0.5]
    for text in ('0.6 ', 'nan', 'inf', '1,5', '', 'full'):
        assert numeric_string(text) == text
    _, a = rally()
    assert a.execute('drive', {'observation_id': 'o', 'throttle': '0.6', 'brake': '0', 'steering': '-0.5',
                               'handbrake': 0}, None) == {'controller_axes': {'throttle': 0.6, 'brake': 0, 'steering': -0.5, 'handbrake': 0}}
    with pytest.raises(ValueError, match='must be a JSON number.*not str "full"'):
        a.execute('drive', {'observation_id': 'o', 'throttle': 'full', 'brake': 0, 'steering': 0, 'handbrake': 0}, None)
