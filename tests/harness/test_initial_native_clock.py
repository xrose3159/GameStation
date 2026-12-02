from types import SimpleNamespace

import pytest

from harness.tool_modes import ToolModeAdapter
from test_tool_modes import Inner


@pytest.mark.parametrize('mode', ['gui', 'hybrid'])
def test_start_records_real_clock_before_any_valid_action(mode, tmp_path):
    inner = Inner()
    inner.page = object()
    inner.metadata = {}
    inner.start = lambda *args, **kwargs: None
    inner.bridge = SimpleNamespace(game_tick=lambda: 43)
    inner.last_game_clock = {}
    adapter = ToolModeAdapter(inner, mode)
    adapter.start(tmp_path)
    assert adapter.last_game_clock == {
        'paused': True, 'ticks_elapsed': 43,
        'game_advance_ms': 43*1000/60, 'elapsed_game_seconds': 43/60,
    }
    initial = adapter.last_game_clock.copy()
    adapter.execute('gui_input', {'observation_id': 'now', 'events': [
        {'at_ms': 0, 'keys': [], 'buttons': []},
        {'at_ms': 50, 'keys': [], 'buttons': []},
    ]}, None)
    with pytest.raises(ValueError, match='fall inside'):
        adapter.advance_window(50)
    assert adapter.last_game_clock == initial
    assert inner.steps == []
    if mode == 'gui':
        assert adapter.observation().state['game_clock'] == initial
