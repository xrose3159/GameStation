"""Explicit live practice configurations, separate from the active benchmark task."""
PROFILES = {
    'benchmark': {'task_id': 'rally-finland-groupb-rain-v1', 'stage': 'noormarkku',
                  'car': 'Car_S1E2', 'weather': 'Rain', 'scene': 'Finland1',
                  'title': 'art of rally · 芬兰雨战 / Group B'},
    'easy': {'task_id': 'rally-germany-mini-afternoon-practice-v1', 'stage': 'hockweiler',
             'car': 'Car_Mini', 'weather': 'Afternoon', 'scene': 'Germany1',
             'title': 'art of rally · 德国 Hockweiler / 晴朗下午 / Mini · 练习'},
    'bright': {'task_id': 'rally-germany-mini-afternoon-v2', 'stage': 'hockweiler',
               'car': 'Car_Mini', 'weather': 'Afternoon', 'scene': 'Germany1',
               'title': 'art of rally · 德国 Hockweiler / 晴朗下午 / Mini · benchmark v2'},
}


from integrations.rally_scenarios import load as scenario_catalog
for _scenario in scenario_catalog()['scenarios']:
    PROFILES[_scenario['profile']]={**_scenario,'title':f"art of rally · {_scenario['country']} {_scenario['stage']} / Afternoon / Mini"}

from .gradient import PATH as gradient_path,load as gradient_catalog
if gradient_path.exists():
    for _scenario in gradient_catalog()['scenarios']:
        PROFILES[_scenario['profile']]={**_scenario,'title':f"art of rally · {_scenario['country']} {_scenario['stage']} / {_scenario['weather']} / Mini"}


def profile_fixture(profile):
    spec=PROFILES[profile]
    if 'fixture_manifest' in spec:
        return {'id':spec['task_id'],'fixture':{'manifest':spec['fixture_manifest'],'required':['season.json']}}
    bright=profile=='bright'
    return {'id':spec['task_id'] if bright else PROFILES['benchmark']['task_id'],
            'fixture':{'manifest':'tasks/saves/'+('rally-germany-mini-afternoon' if bright else 'rally-finland-groupb-rain')+'/manifest.json',
                       'required':['season.json']}}


def validate_profile_state(profile, state):
    spec = PROFILES[profile]
    if 'fixture_manifest' in spec:
        from integrations.rally_scenarios import verify_identity
        verify_identity(spec,state)
    if any(state.get(key) != spec[key] for key in ('stage', 'car', 'weather', 'scene')):
        raise ValueError('Native rally configuration does not match requested profile')


def practice_score(state):
    from integrations.suite_scoring import number, boolean, ScoreError
    validate_profile_state('easy', state)
    elapsed = number(state, 'native_time_ms') / 1000
    advanced = number(state, 'game_advance_ms') / 1000
    won = boolean(state, 'finished') and not boolean(state, 'terminal_damage') and advanced <= 600 + 1/60
    if won and elapsed <= 0:
        raise ScoreError('Victory without native finish time')
    return {'task_id': PROFILES['easy']['task_id'], 'practice_only': True, 'won': won,
            'score': (80 + 20 * max(0, 1 - elapsed/600)) if won else 0,
            'rule': 'Finish within 600 simulation seconds: 80 + up to 20 for native finish time, penalties included.'}
