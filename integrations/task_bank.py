"""Variable-size original-game banks. Registration does not certify an episode."""
from collections import Counter
import json

SCHEMA = 'gamebench-task-bank-v2'
LEGACY_GAMES = frozenset(('kingdom_rush_frontiers', 'baba_is_you', 'art_of_rally',
                   'spire', 'osu', 'terraria', 'portal'))
EIGHT_GAMES = LEGACY_GAMES | {'overcooked2'}
GAMES = EIGHT_GAMES | {'into_the_breach'}
ROSTERS = (LEGACY_GAMES, EIGHT_GAMES, GAMES)
BOUNDS = {'minimum': 12, 'maximum': 20}
IDENTITY = {
    'into_the_breach': ('mission','map','island','difficulty','squad'),
    'overcooked2': ('dlc', 'directory', 'level_index', 'scene', 'players', 'new_game_plus'),
    'kingdom_rush_frontiers': ('level', 'mode', 'difficulty', 'seed'),
    'baba_is_you': ('world', 'level'),
    'art_of_rally': ('scene', 'stage', 'forward', 'car', 'weather'),
    'spire': ('seed', 'character', 'ascension'),
    'osu': ('beatmap_id', 'keys', 'mods', 'rate'),
    'terraria': ('world_seed', 'summoning_item', 'difficulty', 'loadout'),
    'portal': ('map',),
}


def validate(data, *, require_complete=False):
    expected = data.get('expected_games', [])
    if (data.get('schema') != SCHEMA or not isinstance(expected, list)
            or len(expected) != len(set(expected)) or set(expected) not in ROSTERS
            or data.get('tasks_per_game') != BOUNDS):
        raise ValueError('Native bank requires a registered original-game roster and 12–20 tasks per game')
    if data.get('status') not in ('draft', 'frozen'):
        raise ValueError('Unknown task-bank lifecycle')
    overrides = data.get('tasks_per_game_overrides', {})
    if overrides not in ({}, {'spire': {'minimum': 12, 'maximum': 24}}):
        raise ValueError('Unregistered task-count override')
    bounds = lambda game: overrides.get(game, BOUNDS)
    tasks = data.get('tasks')
    if not isinstance(tasks, list) or not tasks:
        raise ValueError('No registered tasks')
    ids, scenarios, counts = set(), set(), Counter()
    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError('Invalid task definition')
        task_id, game = task.get('id'), task.get('game')
        if not isinstance(task_id, str) or not task_id or task_id in ids or game not in expected:
            raise ValueError('Duplicate task ID or unknown original game')
        if task.get('origin') != 'external' or task.get('implementation') == 'authored':
            raise ValueError('Authored replacements cannot enter the native bank')
        ids.add(task_id); counts[game] += 1
        entry = task.get('entry')
        identity_fields = ('fixture_id','task_kind','difficulty') if game=='terraria' and task.get('scoring_protocol')=='terraria-diverse-native-v1' else IDENTITY[game]
        if not isinstance(entry, dict) or any(k not in entry for k in identity_fields):
            raise ValueError('Missing native scenario identity')
        signature = (game, json.dumps({k: entry[k] for k in identity_fields}, sort_keys=True))
        if signature in scenarios:
            raise ValueError('Duplicate scenario under another task ID')
        scenarios.add(signature)
        for key in ('wall_seconds', 'max_calls'):
            if type(task.get(key)) is not int or task[key] <= 0:
                raise ValueError('Missing positive integer evaluation budget')
        for key in ('objective', 'score', 'base_task_id'):
            if not isinstance(task.get(key), str) or not task[key]:
                raise ValueError('Missing task objective, scoring rule or implementation family')
        if counts[game] > bounds(game)['maximum']:
            raise ValueError('More tasks than the registered per-game maximum')
    if set(counts) != set(expected):
        raise ValueError('A draft must retain every selected original game')
    complete = all(bounds(g)['minimum'] <= counts[g] <= bounds(g)['maximum'] for g in expected)
    if (require_complete or data['status'] == 'frozen') and not complete:
        raise ValueError('Incomplete task bank: each game requires 12–20 tasks')
    return {'tasks': len(tasks), 'tasks_by_game': dict(counts),
            'structurally_complete': complete, 'native_qualification_proven': False,
            'remaining_to_minimum': {g: max(0, BOUNDS['minimum'] - counts[g]) for g in sorted(expected)},
            'scope': 'Catalog structure only; original entry, GUI, scoring, repeatability and calibration need separate evidence.'}
