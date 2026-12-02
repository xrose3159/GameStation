import math

import pytest

from harness.adapters import create
from harness.tool_modes import validate_events, simulation_frame_ceil


GAMES = ('into_the_breach','overcooked2','kingdom_rush_frontiers','baba_is_you',
         'art_of_rally','spire','osu','terraria','portal')


@pytest.mark.parametrize('game', GAMES)
def test_supplied_clock_and_safe_timeline_match_real_validator(game):
    adapter = create(game, tool_mode='gui')
    hz = getattr(adapter, 'clock_hz', 60)
    gui = next(t['function'] for t in adapter.tools() if t['function']['name']=='gui_input')
    text = gui['parameters']['properties']['events']['items']['properties']['at_ms']['description']
    assert f'{hz} Hz' in text and 'distinct frames' in text
    assert f'at least {math.ceil(1000/hz)} ms' in text
    event = lambda ms: {'at_ms':ms,'keys':[],'buttons':[]}
    assert len(validate_events([event(0),event(50),event(100)],game,simulation_frame_ceil(150,hz),hz))==3
    spacing = math.ceil(1000/hz)
    events = [event(i*spacing) for i in range(128)]
    assert len(validate_events(events,game,simulation_frame_ceil(128*spacing,hz),hz))==128


def test_real_pilot_collision_reports_offsets_clock_and_recovery_without_applying_input():
    events = [{'at_ms':ms,'keys':[],'buttons':[]} for ms in (0,20,30,40)]
    with pytest.raises(ValueError) as failure:
        validate_events(events,GAMES[0],3,60)
    message = str(failure.value)
    assert '20' in message and '30' in message and 'frame 2 at 60 Hz' in message
    assert '17 ms' in message and 'No input was applied' in message
