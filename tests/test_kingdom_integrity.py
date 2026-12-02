import hashlib
import pytest
from integrations.native_kingdom.session import KingdomSession, verify_bundled_libraries, verify_loaded_libraries


def test_changed_library_rejected_even_at_same_size(tmp_path):
    payload = b'original'
    path = tmp_path / 'liblove.so.0'
    path.write_bytes(payload)
    manifest = {'bundled_libraries': {path.name: {'bytes': len(payload), 'sha256': hashlib.sha256(payload).hexdigest()}}}
    assert verify_bundled_libraries(tmp_path, manifest) == manifest['bundled_libraries']
    path.write_bytes(b'modified')
    with pytest.raises(ValueError, match='fingerprint mismatch'):
        verify_bundled_libraries(tmp_path, manifest)
    path.unlink()
    with pytest.raises(ValueError, match='fingerprint mismatch'):
        verify_bundled_libraries(tmp_path, manifest)


def test_loaded_library_shadowing_and_missing_mapping_rejected(tmp_path):
    names = ('liblove.so.0', 'libluajit-5.1.so.2', 'libphysfs.so.1', 'libSDL2-2.0.so.0')
    manifest = {'bundled_libraries': dict.fromkeys(names, {})}
    lines = [f'1000-2000 r-xp 00000000 01:01 12 {tmp_path / name}' for name in names]
    assert set(verify_loaded_libraries(tmp_path, manifest, '\n'.join(lines))) == set(names)
    with pytest.raises(RuntimeError, match='unlocked library'):
        verify_loaded_libraries(tmp_path, manifest, '\n'.join(lines + ['1000-2000 r-xp 0 01:01 1 /usr/lib/liblove.so.0']))
    with pytest.raises(RuntimeError, match='not verified'):
        verify_loaded_libraries(tmp_path, manifest, '\n'.join(lines[1:]))
    with pytest.raises(RuntimeError, match='unlocked library'):
        verify_loaded_libraries(tmp_path, manifest, '\n'.join(lines) + ' (deleted)')


def test_original_level14_additional_hero_does_not_replace_profile_hero(tmp_path):
    session = KingdomSession(tmp_path, level=14)
    profile_hero = {'template_name': 'hero_alric', 'hero': {'level': 10, 'skills': {
        str(i): {'level': 3, 'hr_cost': {'1': 2, '2': 2, '3': 2}} for i in range(5)}}}
    state = {'state': {'level_idx': 14, 'level_mode': 1, 'level_difficulty': 3, 'tick': 120,
                      'wave_group_number': 0, 'lives': 20, 'player_gold': 1700, 'selected_hero': 'hero_alric'},
             'entities': {'35': {'template_name': 'hero_dwarf', 'hero': {'level': 10, 'skills': []}}, '34': profile_hero},
             'progression': {'native_progress': 66, 'upgrades': {'archers': 5}}, 'remaining': 0, 'boot': False}
    session.validate_initial(state)
    state['state']['selected_hero'] = 'hero_dwarf'
    with pytest.raises(RuntimeError, match='selected hero'):
        session.validate_initial(state)


def test_gradient_handoff_rejects_blocking_notifications(tmp_path):
    session = KingdomSession(tmp_path, level=4, gradient=True)
    hero = {'template_name': 'hero_alric', 'hero': {'level': 10, 'skills': {
        str(i): {'level': 3, 'hr_cost': {'1': 2, '2': 2, '3': 2}} for i in range(5)}}}
    state = {'state': {'level_idx': 4, 'level_mode': 1, 'level_difficulty': 3, 'tick': 120,
                      'wave_group_number': 0, 'lives': 20, 'player_gold': 600, 'selected_hero': 'hero_alric'},
             'entities': {'34': hero}, 'progression': {'native_progress': 66, 'upgrades': {'archers': 5}},
             'remaining': 0, 'boot': False,
             'gui': {'notification_visible': False, 'pause_visible': False}}
    session.validate_initial(state)
    state['gui']['notification_visible'] = True
    with pytest.raises(RuntimeError, match='GUI modal'):
        session.validate_initial(state)
    state.pop('gui')
    with pytest.raises(RuntimeError, match='GUI modal'):
        session.validate_initial(state)
