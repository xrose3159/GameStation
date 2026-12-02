from types import SimpleNamespace

import pytest

from harness.handbooks import agent_instructions, GAMES


@pytest.mark.parametrize('game', GAMES)
@pytest.mark.parametrize('mode', ['gui','hybrid'])
def test_request_handbook_has_no_explicit_id_arguments_or_conflicting_requirements(game, mode):
    adapter = SimpleNamespace(game=game, tool_mode=mode, objective='UNCHANGED_TASK')
    explicit = agent_instructions(adapter, observation_binding='explicit')
    request = agent_instructions(adapter, observation_binding='request')
    assert request.startswith('UNCHANGED_TASK')
    assert 'observation_id=' not in request
    assert '必须给 observation_id' not in request
    assert '附当前 observation_id' not in request
    assert '旧 observation_id 不可复用' not in request
    assert '{{explicit:' not in request + explicit
    if mode == 'gui':
        assert 'gui_input 必须给 advance_ms 和 events' in request
        assert 'gui_input 必须给 observation_id、advance_ms 和 events' in explicit
        assert '(observation_id=当前ID, advance_ms=100' in explicit
    # Changing binding mode cannot refreeze different gameplay/task content.
    adapter.objective = 'CHANGED_TASK'
    assert agent_instructions(adapter, observation_binding='request') == request
    assert agent_instructions(adapter, observation_binding='explicit') == explicit


def test_portal_handbook_does_not_describe_unsupplied_state_fields():
    adapter = SimpleNamespace(game='portal', tool_mode='hybrid', objective='task')
    text = agent_instructions(adapter, observation_binding='request')
    for field in ('player_pose', 'player_motion', 'placed_portals', 'previous_feedback'):
        assert field not in text
