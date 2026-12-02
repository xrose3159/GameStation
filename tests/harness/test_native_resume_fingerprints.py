"""Replay fingerprints for Kingdom Rush and osu; Overcooked 2 and Terraria stay non-resumable but Terraria control windows are replayable."""
from types import SimpleNamespace

import pytest

from harness import episode_checkpoint
from harness.adapters import kingdom, overcooked2, terraria
from harness.adapters.osu import Osu
from harness.tool_modes import ToolModeAdapter


def test_kingdom_fingerprint_ignores_acknowledgements_and_entity_order():
    state = {'frame': 600, 'terminal': False, 'id': 'command-3', 'queued_inputs': 0, 'renderer': {'api': 'gl'},
             'state': {'lives': 20, 'player_gold': 300}, 'entities': {'1': {'id': 1, 'health': 10}, '2': {'id': 2}}}
    other = {**state, 'id': 'command-9', 'renderer': {'api': 'other'},
             'entities': {'2': {'id': 2}, '1': {'id': 1, 'health': 10}}}
    assert kingdom.fingerprint(state) == kingdom.fingerprint(other)
    assert kingdom.fingerprint({**state, 'entities': {'1': {'id': 1, 'health': 9}}}) != kingdom.fingerprint(state)
    assert kingdom.fingerprint({**state, 'state': {'lives': 19, 'player_gold': 300}}) != kingdom.fingerprint(state)
    assert kingdom.fingerprint({'boot': True}) is None


def test_kingdom_fingerprint_counts_frames_from_episode_entry():
    state = {'frame': 600, 'virtual_time': 10.0, 'state': {'lives': 20}, 'entities': {}}
    later_boot = {**state, 'frame': 615, 'virtual_time': 10.25}
    assert kingdom.fingerprint(state, 100) == kingdom.fingerprint(later_boot, 115)
    assert kingdom.fingerprint(state, 100) != kingdom.fingerprint(later_boot, 100)


def test_overcooked_stays_non_resumable():
    assert not hasattr(overcooked2.Overcooked2, 'resume_fingerprint')


def test_terraria_stays_non_resumable():
    assert not hasattr(terraria.Terraria, 'resume_fingerprint')


class TerrariaSession:
    """Deterministic stand-in: position integrates move per frame."""
    def __init__(self):
        self.value = {'ready': True, 'paused': True, 'command_id': 0, 'ticks_elapsed': 0, 'remaining_frames': 0,
                      'elapsed_game_seconds': 0, 'x': 0, 'slot': 1, 'terminal': False}
        self.calls = []
    def state(self):
        return dict(self.value)
    def advance(self, advance_ms, move=0, jump=False, down=False, use=False, heal=False, slot=0, aim_x=640, aim_y=300, gui=False):
        self.calls.append((advance_ms, gui))
        frames = -(-int(advance_ms*60) // 1000)
        v = self.value
        v['command_id'] += 1; v['ticks_elapsed'] += frames; v['elapsed_game_seconds'] = v['ticks_elapsed']/60
        v['x'] += frames*move
        if slot:
            v['slot'] = slot
        return dict(v)


def terraria_adapter():
    inner = terraria.Terraria(); inner.session = TerrariaSession(); inner.staged_input = {}
    a = ToolModeAdapter(inner, 'hybrid'); a.simple_actions = True
    a.gui_input = SimpleNamespace(release=lambda: None, keys=set(), buttons=set())
    return inner, a


def control(a, ms, **values):
    args = {'observation_id': 'o', 'move': 0, 'jump': False, 'down': False, 'use': False, 'heal': False,
            'slot': 0, 'aim_x': 640, 'aim_y': 300, **values}
    a.last_action_trace = None
    a.execute('control', args, None)
    a.advance_window(ms)
    return {'call': 1, 'tool': 'control', 'arguments': args, 'physical_input': a.last_action_trace}


def test_terraria_control_is_traced_and_replays_exactly():
    inner, a = terraria_adapter()
    receipts = [control(a, 500, move=1), {'call': 2, 'tool': 'control', 'error': 'stale'},
                control(a, 250, move=-1, slot=3)]
    assert receipts[0]['physical_input'] == {'protocol': terraria.TRACE, 'hz': 60, 'requested_ms': 500,
        'controls': {'move': 1, 'jump': False, 'down': False, 'use': False, 'heal': False, 'slot': 0,
                     'aim_x': 640, 'aim_y': 300}, 'source': 'semantic_tool'}
    expected = inner.session.state()
    fresh, b = terraria_adapter()
    episode_checkpoint.REPLAY_SETTLE_SECONDS = 0
    assert episode_checkpoint.replay(SimpleNamespace(adapter=b), receipts) == 2
    assert fresh.session.state() == expected and expected['ticks_elapsed'] == 45
    assert b.last_source == 'semantic'


def test_terraria_untraced_control_refuses_resume():
    _, a = terraria_adapter()
    with pytest.raises(episode_checkpoint.ResumeError):
        episode_checkpoint.replay(SimpleNamespace(adapter=a), [{'call': 1, 'tool': 'control', 'arguments': {}}])


def test_terraria_rejects_other_trace_protocol():
    _, a = terraria_adapter()
    with pytest.raises(episode_checkpoint.ResumeError):
        episode_checkpoint.replay(SimpleNamespace(adapter=a), [{'call': 1, 'tool': 'control',
                                  'physical_input': {'protocol': 'rally-drive-v1'}}])


def test_osu_fingerprint_drops_wall_stamps(tmp_path):
    osu = Osu.__new__(Osu)
    osu.session = SimpleNamespace(clock=SimpleNamespace(state=lambda: {'ticks_elapsed': 240}))
    osu.input = SimpleNamespace(keys={'s'})
    osu.judge = lambda: None
    osu.failed = osu.finished = False; osu.judgements = 3
    osu.last = {'score': 100, 'accuracy': .9, 'utc_ticks': 1, 'seq': 5}
    osu.judgement_details = [{'object_id': 1, 'type': 'Great', 'utc_ticks': 2, 'seq': 4}]
    first = osu.resume_fingerprint()
    osu.last = {**osu.last, 'utc_ticks': 99, 'seq': 6}
    osu.judgement_details = [{'object_id': 1, 'type': 'Great', 'utc_ticks': 98, 'seq': 7}]
    assert osu.resume_fingerprint() == first == {
        'ticks_elapsed': 240, 'held': ['s'], 'failed': False, 'finished': False, 'judgement_events': 3,
        'last': {'score': 100, 'accuracy': .9}, 'judgement_details': [{'object_id': 1, 'type': 'Great'}]}
    osu.last = {**osu.last, 'score': 101}
    assert osu.resume_fingerprint() != first
