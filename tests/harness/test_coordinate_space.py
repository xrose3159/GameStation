"""The optional normalized coordinate scale is opt-in and leaves pixel models untouched."""
import json
import time

import pytest

from harness.adapters import create
from harness.coordinate_space import NORMALIZED, apply, pixel_limits, to_pixels
from harness.gui_actions import compile_action
from harness.task_clock import TaskRunner
from test_gui_actions import Inner
from test_runner import Provider

GAMES = ('spire', 'into_the_breach', 'kingdom_rush_frontiers', 'terraria')


def profile(tmp_path, **fields):
    path = tmp_path/'profile.json'
    path.write_text(json.dumps({'model': 'test', **fields}))
    return path


def normalized(tmp_path, game='spire', adapter=None):
    runner_class = apply(TaskRunner, profile(tmp_path, coordinate_space=NORMALIZED), 'pure_gui')
    adapter = adapter or create(game, tool_mode='gui')
    return runner_class(adapter, Provider(None), tmp_path/'run', eval_scheme='pure_gui')


def test_profile_without_the_field_keeps_the_exact_runner_class(tmp_path):
    assert apply(TaskRunner, profile(tmp_path), 'pure_gui') is TaskRunner
    assert apply(TaskRunner, None, 'pure_gui') is TaskRunner


def test_unknown_space_and_unsupported_scheme_are_refused(tmp_path):
    with pytest.raises(ValueError):
        apply(TaskRunner, profile(tmp_path, coordinate_space='pixels'), 'pure_gui')
    with pytest.raises(ValueError):
        apply(TaskRunner, profile(tmp_path, coordinate_space=NORMALIZED), 'gui_harness')


@pytest.mark.parametrize('game', GAMES)
def test_only_coordinates_differ_from_the_pixel_tools(game, tmp_path):
    pixel = TaskRunner(create(game, tool_mode='gui'), Provider(None), tmp_path/'p', eval_scheme='pure_gui').tools()
    shown = normalized(tmp_path, game).tools()
    assert [t['function']['name'] for t in pixel] == [t['function']['name'] for t in shown]
    assert any(pixel_limits(t) for t in pixel)
    for before, after in zip(pixel, shown):
        limits = pixel_limits(before)
        for key, schema in before['function']['parameters']['properties'].items():
            changed = after['function']['parameters']['properties'][key]
            if key in limits:
                assert changed['maximum'] == 1000 and changed['minimum'] == 0 and changed['type'] == 'integer'
            else:
                assert changed == schema
        assert 'pixel' not in after['function']['description']


@pytest.mark.parametrize('value,expected', [((0, 0), (0, 0)), ((1000, 1000), (1279, 719)),
                                            ((135, 919), (173, 661)), ((500, 500), (640, 360))])
def test_scale_reaches_both_screen_edges(value, expected):
    limits = {'x': 1279, 'y': 719}
    converted = to_pixels({'x': value[0], 'y': value[1], 'button': 'left'}, limits)
    assert (converted['x'], converted['y']) == expected and converted['button'] == 'left'


@pytest.mark.parametrize('bad', [1001, -1, 1.5, '500', True, None])
def test_invalid_coordinates_execute_nothing(bad):
    with pytest.raises(ValueError):
        to_pixels({'x': bad, 'y': 10}, {'x': 1279, 'y': 719})


def test_dispatch_executes_scaled_pixels(tmp_path):
    inner = Inner();inner.game = 'spire';inner.clock_hz = 60
    from harness.tool_modes import ToolModeAdapter
    adapter = ToolModeAdapter(inner, 'gui');adapter.gui_input = inner.input
    runner = normalized(tmp_path, adapter=adapter);runner.deadline = time.monotonic()+10
    plans = []
    adapter.run_gui_action = lambda plan: plans.append(plan) or inner.state()
    arguments = {'observation_id': 'o', 'x': 135, 'y': 919}
    runner.dispatch('click', arguments, inner.observation())
    assert plans[0].events == compile_action('spire', 'click', {'observation_id': 'o', 'x': 173, 'y': 661}, 60).events
    assert arguments['y'] == 919
    with pytest.raises(ValueError, match=r'y must be in \[0, 1000\]'):
        runner.dispatch('click', {'observation_id': 'o', 'x': 10, 'y': 1001}, inner.observation())
    assert len(plans) == 1


def test_prompt_states_one_scale(tmp_path):
    runner = normalized(tmp_path)
    runner.adapter.simple_actions = True
    runner.adapter._frozen_agent_instructions = 'Coordinates are full screenshot pixels. Aim in 1280x720 screenshot pixels.'
    runner.after_episode_start()
    assert runner.adapter._frozen_agent_instructions == 'Coordinates are normalized 0-1000. Aim in normalized 0-1000 coordinates.'
    assert '0-1000' in runner.public_note_instruction()


def test_games_without_coordinates_get_no_instruction(tmp_path):
    runner = normalized(tmp_path, 'osu')
    assert 'COORDINATES' not in runner.public_note_instruction()
    assert runner.backend_metadata()['coordinate_space']['model'] == NORMALIZED
