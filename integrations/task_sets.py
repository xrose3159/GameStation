"""Explicit multi-task selection and identity checks; separate from the frozen eight-task suite.

A valid draft is not an accepted benchmark. New scenarios require their own native
entry and scoring support before they may be run through this entry point.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path

from . import suite
from . import scoring_cache
from .scoring_dispatch import V4, evaluate, fingerprint as legacy_fingerprint

ROOT = Path(__file__).resolve().parents[1]
LEGACY_DEFAULT = ROOT/'tasks/sets/three-per-game-candidate-v1.json'
DEFAULT = ROOT/'tasks/sets/native-games-gradient-v2.json'
PROTOCOL = 'gamebench-task-set-scoring-v1'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(data, *, require_complete=False):
    if data.get('schema') == 'gamebench-task-bank-v2':
        from .task_bank import validate
        return validate(data, require_complete=require_complete)
    games = {t['game'] for t in json.loads((ROOT/'tasks/legacy-active-suite-v2.json').read_text())['tasks']}
    if (data.get('schema') != 'gamebench-task-set-v1'
            or data.get('tasks_per_game') != 3
            or len(data.get('expected_games', [])) != 8
            or set(data['expected_games']) != games):
        raise ValueError('Task set must declare exactly eight games and three tasks per game')
    if data.get('status') not in ('draft', 'frozen'):
        raise ValueError('Unknown task-set lifecycle')
    tasks = data.get('tasks')
    if not isinstance(tasks, list) or not tasks:
        raise ValueError('No registered tasks')
    ids = set(); signatures = set(); counts = collections.Counter()
    # These fields define distinct scenarios, not merely another display name,
    # weather setting on the same track, or another budget on the same level.
    identity = {'spire': ('seed',), 'baba_is_you': ('world','level'),
        'art_of_rally': ('scene','stage'), 'portal': ('map',),
        'kingdom_rush_frontiers': ('level',), 'tower_defense': ('map',), 'overcooked': ('map','orders'),
        'osu': ('beatmap_id',), 'terraria': ('world_seed','summoning_item')}
    for task in tasks:
        if not isinstance(task, dict) or not isinstance(task.get('id'), str) or not task['id']:
            raise ValueError('Invalid task identity')
        if task['id'] in ids or task.get('game') not in games:
            raise ValueError('Duplicate task ID or unknown game')
        ids.add(task['id']);game = task['game'];counts[game] += 1
        entry = task.get('entry')
        if not isinstance(entry, dict) or any(k not in entry for k in identity[game]):
            raise ValueError('Missing native scenario identity')
        signature = (game, json.dumps({k:entry[k] for k in identity[game]}, sort_keys=True))
        if signature in signatures:
            raise ValueError('Duplicate scenario under another task ID')
        signatures.add(signature)
        for key in ('wall_seconds','max_calls'):
            if type(task.get(key)) is not int or task[key] <= 0:
                raise ValueError('Missing positive integer evaluation budget')
        if not task.get('objective') or not task.get('score') or not task.get('base_task_id'):
            raise ValueError('Missing task objective, scoring rule or implementation family')
    if set(counts) != games or max(counts.values()) > 3:
        raise ValueError('Draft must retain all eight games, with at most three tasks each')
    complete = len(tasks) == 24 and all(v == 3 for v in counts.values())
    if (require_complete or data['status'] == 'frozen') and not complete:
        raise ValueError('Incomplete task set: final scope requires all 24 tasks')
    return {'tasks':len(tasks), 'tasks_by_game':dict(counts),
            'structurally_complete':complete, 'native_qualification_proven':False}


def load(path=DEFAULT):
    data = json.loads(scoring_cache.read_text(path));validate(data)
    return data


def select(data, task_or_game):
    validate(data)
    exact = [t for t in data['tasks'] if t['id'] == task_or_game]
    if exact:
        return exact[0]
    game = suite.ALIASES.get(task_or_game, task_or_game)
    matches = [t for t in data['tasks'] if t['game'] == game]
    if len(matches) != 1:
        raise ValueError('Select an explicit task ID; game selection is unknown or ambiguous')
    return matches[0]


def implementation(task):
    """Reject unsupported scenario changes instead of silently launching the old default."""
    if task['game']=='osu' and task.get('scoring_protocol')=='osu-gradient-native-judgement-v1':
        from .native_osu.gradient import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    if task['game']=='terraria' and task.get('scoring_protocol')=='terraria-diverse-native-v1':
        from .native_terraria.diverse_runtime import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    if task['game']=='terraria' and task.get('scoring_protocol')=='terraria-gradient-native-lineages-v1':
        from .native_terraria.gradient import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    if task['game']=='portal' and task.get('scoring_protocol')=='portal-gradient-native-effects-v2':
        from .native_portal.gradient import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    if task['game']=='baba_is_you' and task.get('scoring_protocol')=='baba-gradient-native-causal-v1':
        from .native_baba.gradient import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    if task['game']=='spire' and task.get('scoring_protocol')=='spire-gradient-four-act-v2':
        from .native_spire.gradient import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    if task['game']=='art_of_rally' and task.get('scoring_protocol')=='rally-gradient-native-route-v1':
        from .native_rally.gradient import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    if task['game']=='kingdom_rush_frontiers' and task.get('scoring_protocol')=='kingdom-gradient-wave-lineage-v1':
        from .native_kingdom.gradient import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    if task['game'] == 'into_the_breach':
        from .native_itb.tasks import verify_task
        return verify_task(task)
    if task['game'] == 'overcooked2':
        from .native_overcooked2.tasks import verify_task
        return verify_task(task)
    if task['game'] == 'kingdom_rush_frontiers':
        from .native_kingdom.tasks import verify_task
        verify_task(task)
        return suite.legacy_task_for(task['base_task_id'])
    base = suite.legacy_task_for(task['base_task_id'])
    if base['game'] != task['game']:
        raise ValueError('Task implementation belongs to another game')
    if task['game'] == 'baba_is_you':
        from .baba_scenarios import verify_task
        verify_task(task)
        return base
    if task['game'] == 'terraria':
        from .terraria_scenarios import verify_task
        verify_task(task)
        return base
    for key in ('fixture','game_seconds','wall_seconds','max_calls','objective','score'):
        if task.get(key) != base.get(key) and not (task['game']=='tower_defense' and key=='objective' or task['game']=='art_of_rally' and key in ('objective','fixture')):
            raise ValueError('Task changes require explicit implementation support: '+key)
    if task['game'] == 'spire':
        from .native_spire.protocol import validate_seed
        if validate_seed(task['entry'].get('seed')) != task['entry']['seed']:
            raise ValueError('Spire seed must be a canonical display-seed string')
        actual = {k:v for k,v in task['entry'].items() if k != 'seed'}
        expected = {k:v for k,v in base['entry'].items() if k != 'seed'}
        if actual != expected:
            raise ValueError('Only Spire seed variants are implemented in this candidate')
    elif task['game'] == 'art_of_rally':
        from .rally_scenarios import verify_task
        verify_task(task)
    elif task['game'] == 'tower_defense':
        from .defense_scenarios import verify_task
        verify_task(task)
    elif task['game'] == 'overcooked':
        from .kitchen_scenarios import verify_task
        verify_task(task)
    elif task['id'] != base['id'] or task['entry'] != base['entry']:
        raise ValueError('New scenario requires native entry and scoring implementation')
    return base


def verify_native_identity(task, raw):
    implementation(task)
    if task['game']=='osu' and task.get('scoring_protocol')=='osu-gradient-native-judgement-v1':
        from .native_osu.gradient import verify_identity
        return verify_identity(task,raw)
    if task['game']=='terraria' and task.get('scoring_protocol')=='terraria-diverse-native-v1':
        from .native_terraria.diverse_runtime import verify_identity
        return verify_identity(task,raw)
    if task['game']=='terraria' and task.get('scoring_protocol')=='terraria-gradient-native-lineages-v1':
        from .native_terraria.gradient import verify_identity
        return verify_identity(task,raw)
    if task['game']=='portal' and task.get('scoring_protocol')=='portal-gradient-native-effects-v2':
        from .native_portal.gradient import verify_identity
        return verify_identity(task,raw)
    if task['game'] == 'into_the_breach':
        from .native_itb.tasks import verify_identity
        verify_identity(task, raw)
    elif task['game'] == 'overcooked2':
        from .native_overcooked2.tasks import verify_identity
        verify_identity(task, raw)
    elif task['game'] == 'kingdom_rush_frontiers':
        if task.get('scoring_protocol')=='kingdom-gradient-wave-lineage-v1':
            from .native_kingdom.gradient import verify_identity
            return verify_identity(task,raw)
        from .native_kingdom.tasks import verify_identity
        verify_identity(task, raw)
    elif task['game'] == 'baba_is_you':
        if task.get('scoring_protocol')=='baba-gradient-native-causal-v1':
            from .native_baba.gradient import verify_identity
            return verify_identity(task,raw)
        from .baba_scenarios import verify_identity
        verify_identity(task, raw)
    elif task['game'] == 'terraria':
        from .terraria_scenarios import verify_identity
        verify_identity(task, raw)
    elif task['game'] == 'spire':
        if task.get('scoring_protocol')=='spire-gradient-four-act-v2':
            from .native_spire.gradient import verify_identity
            return verify_identity(task,raw)
        entry = task['entry']
        for key in ('seed','character','ascension'):
            if type(raw.get(key)) is not type(entry[key]) or raw.get(key) != entry[key]:
                raise ValueError('Native task identity mismatch: '+key)
        if raw.get('seed_set') is not True or raw.get('ascension_mode') is not True:
            raise ValueError('Native seeded ascension mode is not active')
        if any(type(raw.get(k)) is not int or raw[k] != 0 for k in ('locked_cards','locked_relics')):
            raise ValueError('Spire unlock profile differs from the task')
    elif task['game'] == 'art_of_rally':
        from .rally_scenarios import verify_task,verify_identity
        verify_identity(verify_task(task),raw)
    elif task['game'] == 'tower_defense':
        from .defense_scenarios import verify_task,verify_identity
        verify_identity(verify_task(task),raw)
    elif task['game'] == 'overcooked':
        from .kitchen_scenarios import verify_task,verify_identity
        verify_identity(verify_task(task),raw)
    elif task['game'] == 'osu':
        from .native_osu.charts import select,verify_identity
        verify_identity(select(),raw)


def scoring_fingerprint(path=DEFAULT):
    path = Path(path).absolute()
    return scoring_cache.fingerprint(('task-set', str(path)),
        lambda: _scoring_fingerprint(path),
        roots=(ROOT/'integrations', ROOT/'tasks', ROOT/'harness/native',ROOT/'harness/adapters'),
        files=(path, suite.CATALOG))


def _scoring_fingerprint(path):
    from .baba_prison_scoring import fingerprint as prison_fingerprint
    from .baba_insulation_scoring import fingerprint as insulation_fingerprint
    payload={'protocol':PROTOCOL,'code':sha(__file__),'task_set':sha(path),
             'source_cache':sha(ROOT/'integrations/scoring_cache.py'),
             'bank_validation':sha(ROOT/'integrations/task_bank.py'),
             'legacy_implementation_catalog':sha(ROOT/'tasks/legacy-active-suite-v2.json'),
             'prison_scoring':prison_fingerprint(),'baba_identity':sha(ROOT/'integrations/baba_scenarios.py'),
             'baba_original_levels':sha(ROOT/'tasks/baba/original-levels-v1.json'),
             'prison_task':sha(ROOT/'tasks/baba/prison-task-v1.json'),
             'prison_fixture':{str(f.relative_to(ROOT)):sha(f) for f in sorted((ROOT/'tasks/saves/baba-prison').glob('*.json'))},
             'insulation_scoring':insulation_fingerprint(),
             'insulation_task':sha(ROOT/'tasks/baba/insulation-task-v1.json'),
             'insulation_fixture':{str(f.relative_to(ROOT)):sha(f) for f in sorted((ROOT/'tasks/saves/baba-insulation').glob('*.json'))},
             'osu_chart_registry':sha(ROOT/'integrations/native_osu/charts.json'),
             'osu_chart_identity':sha(ROOT/'integrations/native_osu/charts.py'),
             'osu_native_observer':sha(ROOT/'harness/native/OsuObserver.cs'),
             'canonical_catalog':sha(suite.CATALOG),'base_scoring':legacy_fingerprint(V4),
             'rally_scenarios':sha(ROOT/'tasks/rally/scenarios-v1.json'),
             'rally_identity_and_scoring':sha(ROOT/'integrations/rally_scenarios.py'),
             'rally_native_collector':sha(ROOT/'integrations/native_rally/GamebenchRally.cs'),
             'rally_profiles':sha(ROOT/'integrations/native_rally/profiles.py'),
             'rally_fixtures':{str(f.relative_to(ROOT)):sha(f) for name in ('rally-germany-mini-afternoon','rally-norway-grunnfor-mini-afternoon','rally-finland-lassila-mini-afternoon') for f in sorted((ROOT/'tasks/saves'/name).glob('*.json'))},
             'defense_scenarios':sha(ROOT/'tasks/tower-defense/scenarios-v1.json'),
             'defense_identity_code':sha(ROOT/'integrations/defense_scenarios.py'),
             'kitchen_scenarios':sha(ROOT/'tasks/kitchen/scenarios-v1.json'),
             'kitchen_identity_code':sha(ROOT/'integrations/kitchen_scenarios.py')}
    payload['rule_explanations'] = sha(ROOT/'integrations/rule_scoring.py')
    from .native_kingdom.tasks import fingerprint as kingdom_fingerprint
    payload['kingdom_scoring'] = kingdom_fingerprint()
    from .terraria_scenarios import fingerprint as terraria_fingerprint
    payload['terraria_scenarios']=terraria_fingerprint()
    if any(t.get('scoring_protocol')=='osu-gradient-native-judgement-v1' for t in load(path)['tasks']):
        from .native_osu.gradient import fingerprint as osu_gradient_fingerprint
        payload['osu_gradient']=osu_gradient_fingerprint()
    if any(t.get('scoring_protocol')=='terraria-diverse-native-v1' for t in load(path)['tasks']):
        from .native_terraria.diverse_runtime import fingerprint as diverse_fingerprint
        payload['terraria_diverse']=diverse_fingerprint()
    if any(t.get('scoring_protocol')=='terraria-gradient-native-lineages-v1' for t in load(path)['tasks']):
        from .native_terraria.gradient import fingerprint as terraria_gradient_fingerprint
        payload['terraria_gradient']=terraria_gradient_fingerprint()
    if any(t.get('scoring_protocol')=='portal-gradient-native-effects-v2' for t in load(path)['tasks']):
        from .native_portal.gradient import fingerprint as portal_gradient_fingerprint
        payload['portal_gradient']=portal_gradient_fingerprint()
    if any(t.get('scoring_protocol')=='baba-gradient-native-causal-v1' for t in load(path)['tasks']):
        from .native_baba.gradient import fingerprint as baba_gradient_fingerprint
        payload['baba_gradient']=baba_gradient_fingerprint()
    if any(t.get('scoring_protocol')=='spire-gradient-four-act-v2' for t in load(path)['tasks']):
        from .native_spire.gradient import fingerprint as spire_fingerprint
        payload['spire_gradient']=spire_fingerprint()
    if any(t.get('scoring_protocol')=='rally-gradient-native-route-v1' for t in load(path)['tasks']):
        from .native_rally.gradient import fingerprint as rally_fingerprint
        payload['rally_gradient']=rally_fingerprint()
    if any(t.get('scoring_protocol')=='kingdom-gradient-wave-lineage-v1' for t in load(path)['tasks']):
        from .native_kingdom.gradient import fingerprint as kingdom_gradient_fingerprint
        payload['kingdom_gradient']=kingdom_gradient_fingerprint()
    if any(t['game']=='overcooked2' for t in load(path)['tasks']):
        from .native_overcooked2.tasks import fingerprint as overcooked_fingerprint
        payload['overcooked2']=overcooked_fingerprint()
    if any(t['game']=='into_the_breach' for t in load(path)['tasks']):
        from .native_itb.tasks import fingerprint as itb_fingerprint
        payload['into_the_breach']=itb_fingerprint()
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()


def score_task(path, task_id, raw, expected_fingerprint):
    result, evidence = _score_task(path, task_id, raw, expected_fingerprint)
    task = select(load(path), task_id)
    if task.get('qualification', '').startswith('integration_candidate'):
        from .rule_scoring import explain
        result = dict(result, rule_breakdown=explain(task, raw, result, evidence))
    return result, evidence


def _score_task(path, task_id, raw, expected_fingerprint):
    if expected_fingerprint != scoring_fingerprint(path):
        raise ValueError('Missing or changed task-set scoring fingerprint')
    task = select(load(path), task_id)
    if task['id'] != task_id:
        raise ValueError('Scoring requires an explicit task ID')
    verify_native_identity(task, raw)
    base = implementation(task)
    if task['game']=='osu' and task.get('scoring_protocol')=='osu-gradient-native-judgement-v1':
        from .native_osu.gradient import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game']=='terraria' and task.get('scoring_protocol')=='terraria-diverse-native-v1':
        from .native_terraria.diverse_runtime import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game']=='terraria' and task.get('scoring_protocol')=='terraria-gradient-native-lineages-v1':
        from .native_terraria.gradient import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game']=='portal' and task.get('scoring_protocol')=='portal-gradient-native-effects-v2':
        from .native_portal.gradient import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game']=='baba_is_you' and task.get('scoring_protocol')=='baba-gradient-native-causal-v1':
        from .native_baba.gradient import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game']=='spire' and task.get('scoring_protocol')=='spire-gradient-four-act-v2':
        from .native_spire.gradient import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game']=='kingdom_rush_frontiers' and task.get('scoring_protocol')=='kingdom-gradient-wave-lineage-v1':
        from .native_kingdom.gradient import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game'] == 'into_the_breach':
        from .native_itb.tasks import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game'] == 'overcooked2':
        from .native_overcooked2.tasks import score
        result,evidence=score(task,raw)
        return dict(result,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['game'] == 'kingdom_rush_frontiers':
        from .native_kingdom.tasks import score
        result, evidence = score(task, raw)
        return dict(result, protocol=PROTOCOL), dict(evidence, protocol=PROTOCOL)
    if task['game'] == 'terraria':
        from .terraria_scenarios import evaluate as terra_evaluate, fingerprint as terra_fingerprint
        scored,evidence=terra_evaluate(task,raw,terra_fingerprint())
        return dict(scored,protocol=PROTOCOL),dict(evidence,protocol=PROTOCOL)
    if task['id'] in ('baba-prison-v1','baba-insulation-v1'):
        from .baba_prison_scoring import evaluate as prison_evaluate, fingerprint as prison_fingerprint
        from .baba_insulation_scoring import evaluate as insulation_evaluate, fingerprint as insulation_fingerprint
        from .baba_scenarios import verify_identity
        scored = (prison_evaluate(raw, prison_fingerprint()) if task['id']=='baba-prison-v1'
                  else insulation_evaluate(raw, insulation_fingerprint()))
        return (dict(scored, protocol=PROTOCOL, task_id=task['id'], game=task['game'], progress_points=round(scored['progress'],6), completion_points=round(scored['completion'],6), quality_points=round(scored['quality'],6)),
                {'protocol':PROTOCOL, 'task_id':task['id'],
                 'native_task_identity':verify_identity(task, raw),
                 'attempts':raw['progress_attempts'], 'native_puzzle_actions':raw['native_puzzle_actions'],
                 'native_win_event':'level_win' if raw['won'] else None})
    if task['game']=='art_of_rally':
        from .rally_scenarios import score
        scored,evidence=score(task,raw)
    else:scored, evidence = evaluate(V4, base, raw, legacy_fingerprint(V4))
    return (dict(scored,protocol=PROTOCOL,task_id=task['id']),
            dict(evidence,protocol=PROTOCOL,task_id=task['id'],
                 native_task_identity={k:raw[k] for k in ('seed','character','ascension')}
                    if task['game']=='spire' else raw.get('scenario_identity') if task['game'] in ('overcooked','tower_defense','art_of_rally') else None))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('list','validate','score'))
    parser.add_argument('--catalog',type=Path,default=DEFAULT)
    parser.add_argument('--task')
    parser.add_argument('--evidence',type=Path)
    parser.add_argument('--expected-fingerprint')
    parser.add_argument('--require-complete',action='store_true')
    args=parser.parse_args();data=load(args.catalog)
    if args.command=='validate':
        result=validate(data,require_complete=args.require_complete)
    elif args.command=='list':
        result={'tasks':[{'id':t['id'],'game':t['game'],'entry':t['entry']} for t in data['tasks']],
                'coverage':validate(data),'scoring_fingerprint':scoring_fingerprint(args.catalog)}
    else:
        if not args.task or not args.evidence or not args.expected_fingerprint:
            parser.error('score requires --task, --evidence and --expected-fingerprint')
        result=score_task(args.catalog,args.task,json.loads(args.evidence.read_text()),args.expected_fingerprint)[0]
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
