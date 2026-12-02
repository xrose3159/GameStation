"""Optional integer targets must reach physical inputs without coercion."""
import time

import pytest

from harness.adapters import create
from harness.adapters.spire import Spire, signature
from harness.contracts import Observation
from harness.task_clock import TaskRunner
from test_runner import Provider


@pytest.fixture
def spire_scene():
    adapter = Spire()
    state = {
        'screen': 'NONE', 'end_turn_enabled': True,
        'hand': [
            {'name': 'Strike', 'target': 'ENEMY', 'xy': [200, 650]},
            {'name': 'Defend', 'target': 'SELF', 'xy': [300, 650]},
        ],
        'enemies': [{'name': 'Cultist', 'xy': [900, 300]}],
        'potions': [
            {'name': 'Fire Potion', 'target_required': True, 'xy': [200, 30]},
            {'name': 'Block Potion', 'target_required': False, 'xy': [240, 30]},
        ],
    }
    adapter.player = lambda: (state, time.monotonic())
    now = time.monotonic()
    observation = Observation('obs', 'spire', signature(state), now, now, state, ())
    return adapter, observation


@pytest.mark.parametrize('name,key', [('play_card', 'card'), ('use_potion', 'slot')])
def test_public_target_schema_is_optional_integer(name, key, tmp_path):
    runner = TaskRunner(create('spire', tool_mode='hybrid'), Provider(None),
                        tmp_path, eval_scheme='gui_harness')
    schema = next(t['function']['parameters'] for t in runner.tools()
                  if t['function']['name'] == name)
    assert schema['properties']['target']['type'] == 'integer'
    assert set(schema['required']) == {key, 'advance_ms'}
    assert schema['properties']['target']['minimum'] == 1
    assert schema['properties']['target']['maximum'] == 6


@pytest.mark.parametrize('name,key', [('play_card', 'card'), ('use_potion', 'slot')])
@pytest.mark.parametrize('targeted', [True, False])
def test_target_or_omission_stages_correct_physical_input(spire_scene, name, key, targeted):
    adapter, observation = spire_scene
    args = {'observation_id': 'obs', key: 1 if targeted else 2}
    if targeted:
        args['target'] = 1
    result = adapter.execute(name, args, observation)
    assert result['staged'] == name
    if name == 'play_card':
        destination = [900, 300] if targeted else [640, 320]
        assert (4, {'xy': destination}) in adapter.staged_input['events']
    else:
        assert adapter.staged_input['potion_target'] == ([900, 300] if targeted else None)


@pytest.mark.parametrize('name,key', [('play_card', 'card'), ('use_potion', 'slot')])
@pytest.mark.parametrize('invalid', ['1', None, True, 1.0, 0, -1, 7])
def test_explicit_invalid_targets_are_rejected_before_input(spire_scene, name, key, invalid):
    adapter, observation = spire_scene
    with pytest.raises(ValueError, match='target'):
        adapter.execute(name, {'observation_id': 'obs', key: 1, 'target': invalid}, observation)
    assert not getattr(adapter, 'staged_input', None)


@pytest.mark.parametrize('name,key', [('play_card', 'card'), ('use_potion', 'slot')])
def test_required_enemy_target_cannot_be_omitted(spire_scene, name, key):
    adapter, observation = spire_scene
    with pytest.raises(ValueError, match='needs an enemy target'):
        adapter.execute(name, {'observation_id': 'obs', key: 1}, observation)
    assert not getattr(adapter, 'staged_input', None)
