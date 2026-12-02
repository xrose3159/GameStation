"""Prospective task-design reducers, separate from the historical live protocol.

Inputs are PRIVATE normalized native evidence, never model assertions. Native
collectors must implement the contracts in tasks/design before runner adoption.
This module implements the mathematics; it does not certify those collectors.
"""
import hashlib
import json
import math
from pathlib import Path

PROTOCOL = 'native-task-design-scoring-v1'
CATALOG = Path(__file__).resolve().parents[1] / 'tasks/design/native-task-design-v1.json'


def fingerprint(catalog=CATALOG):
    return hashlib.sha256(Path(catalog).read_bytes() + Path(__file__).read_bytes()).hexdigest()


def number(value, low=0, high=1):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError('Invalid finite score evidence')
    return value


def flag(value):
    if type(value) is not bool:
        raise ValueError('Expected native boolean evidence')
    return value


def keyed(rows, expected):
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        raise ValueError('Expected complete native ledger')
    ids = [r['id'] for r in rows]
    if len(ids) != len(set(ids)) or set(ids) != set(expected):
        raise ValueError('Native ledger differs from the complete task denominator')
    return {r['id']: r for r in rows}


def causal_progress(spec, evidence):
    """Maximum coherent snapshot, never union facts across undo/restart branches.

    Fact IDs denote the effect contracts in the per-task spec. A snapshot's
    collector must erase undone causal history and exclude bootstrap facts.
    Different legitimate effects can satisfy one milestone via any_of.
    """
    milestones = spec['milestones']
    if (not isinstance(milestones, list) or not milestones
            or len({m['id'] for m in milestones}) != len(milestones)
            or any(not m['any_of'] or number(m['points'], 0, 80) <= 0 for m in milestones)
            or sum(m['points'] for m in milestones) != 80):
        raise ValueError('Puzzle milestone weights must uniquely partition 80 points')
    known = {f for m in milestones for f in m['any_of']}
    by_id = {m['id']:m for m in milestones}
    order, visiting = [], set()
    def visit(ident):
        if ident not in by_id:raise ValueError('Unknown milestone dependency')
        if ident in visiting:raise ValueError('Cyclic milestone dependency')
        if ident in order:return
        visiting.add(ident)
        requires=by_id[ident].get('requires',[])
        if not isinstance(requires,list) or len(requires)!=len(set(requires)):raise ValueError('Invalid milestone dependencies')
        for dependency in requires:visit(dependency)
        visiting.remove(ident);order.append(ident)
    for milestone in milestones:visit(milestone['id'])
    best, best_detail, witness = 0., {}, None
    identities = set()
    snapshots = evidence['snapshots']
    if not isinstance(snapshots, list) or not snapshots:
        raise ValueError('Missing coherent initial/current puzzle snapshot')
    for snapshot in snapshots:
        if not snapshot.get('attempt_id') or not snapshot.get('state_id'):
            raise ValueError('Missing puzzle lineage')
        identity = (snapshot['attempt_id'], snapshot['state_id'])
        if identity in identities:
            raise ValueError('Repeated puzzle snapshot identity')
        identities.add(identity)
        facts = snapshot['facts']
        if not isinstance(facts, dict) or set(facts) != known:
            raise ValueError('Missing or unknown native causal facts')
        for value in facts.values():
            flag(value)
        detail={}
        for ident in order:
            m=by_id[ident]
            detail[ident]=m['points'] if any(facts[f] for f in m['any_of']) and all(detail[d]>0 for d in m.get('requires',[])) else 0
        if sum(detail.values()) >= best:
            best, best_detail = sum(detail.values()), detail
            witness = {'attempt_id': snapshot['attempt_id'], 'state_id': snapshot['state_id'],
                       'satisfied_facts': sorted(f for f, value in facts.items() if value)}
            if spec.get('stage_policy')=='baba-solution-stages-v2':
                witness.update(credited_stages=[ident for ident in order if detail[ident]>0],stage_proofs=snapshot.get('stage_proofs',{}))
    return best, best_detail, witness


def score(task, evidence):
    """Score a design task from its explicitly bound private evidence contract.

    Missing evidence raises; a valid loss remains a numeric score. Runtime
    source/asset attestations and action traces belong to the collector/runner.
    """
    if evidence.get('protocol') != PROTOCOL or evidence.get('task_id') != task['id']:
        raise ValueError('Task/protocol mismatch')
    if evidence.get('status') != 'valid':
        raise ValueError('Unavailable evidence must not become a zero score')
    if task['binding']['status'] != 'selected':
        raise ValueError('Original content has not been selected for this slot')
    if evidence.get('identity') != task['native']:
        raise ValueError('Evidence belongs to another task identity')
    won = flag(evidence['won'])
    spec = task['scoring']; family = spec['family']; detail = {}
    if family == 'causal_puzzle':
        partial, milestones, witness = causal_progress(spec, evidence)
        detail = {'causal_progress': 80. if won else partial,
                  'native_completion': 20. if won else 0.}
        diagnostics = {'milestones': milestones, 'coherent_partial_witness': witness,
                       'native_completion_override': won}
    elif family == 'spire_run':
        from .native_spire.scoring import reduce
        detail, diagnostics = reduce(spec, evidence)
    elif family == 'rally_route':
        fraction = number(evidence['effective_route_fraction'])
        elapsed = number(evidence['native_time_with_penalties'], 0, 10**9)
        if won and (flag(evidence['terminal_damage']) or elapsed <= 0):
            raise ValueError('Invalid native finish')
        from .native_rally.gradient import speed_metrics, SCORE_FORMULA
        advanced = number(evidence['game_seconds'], 0, task['budget']['game_seconds'] + 1/60 + 1e-6)
        metrics = speed_metrics(fraction, won, elapsed, task['budget']['game_seconds'], task['native']['route_length_m'])
        detail = {'effective_speed': metrics['score']}
        diagnostics = {**metrics, 'game_seconds': advanced, 'finish_time_comparable': won, 'time_policy': SCORE_FORMULA}
    elif family == 'kingdom_defense':
        waves = keyed(evidence['waves'], spec['wave_ids'])
        damage = sum(number(w['effective_damage_fraction']) for w in waves.values()) / len(waves)
        has_boss = bool(spec['boss_slots'])
        bosses = keyed(evidence['bosses'], spec['boss_slots'])
        b = sum(number(p['effective_damage_fraction']) for p in bosses.values()) / len(bosses) if bosses else 0.
        boss_kills = [flag(p['killed']) for p in bosses.values()]
        if any(p['killed'] and p['effective_damage_fraction'] != 1 for p in bosses.values()):
            raise ValueError('Incomplete boss phase pool on death')
        lives = number(evidence['lives'], 0, spec['starting_lives'])
        if won and (lives <= 0 or not all(boss_kills)):
            raise ValueError('Invalid native defense victory')
        detail = {'wave_progress': (50. if has_boss else 70.) * (1. if won else damage),
                  'boss_progress': 20 * (1. if won else b) if has_boss else 0.,
                  'native_completion': 20. if won else 0.,
                  'lives_preserved': 10 * lives / spec['starting_lives'] if won else 0.}
        diagnostics = {'wave_damage_fraction': damage, 'lives': lives}
    elif family == 'terraria_encounter':
        pools = keyed(evidence['bosses'], spec['boss_slots'])
        damage = 0.; maximum = 0.; kills = 0
        for p in pools.values():
            d = number(p['effective_damage_fraction']); k = flag(p['killed'])
            hp = number(p['maximum_hp'], 1, 10**12)
            if k and d != 1:
                raise ValueError('Incomplete unique boss pool on death')
            damage += d*hp; maximum += hp; kills += k
        elapsed = number(evidence['game_seconds'], 0, task['budget']['game_seconds'])
        if won and (kills != len(pools) or not flag(evidence['alive']) or not flag(evidence['conditions_met'])):
            raise ValueError('Victory violates one-life/native encounter conditions')
        detail = {'required_health': 100 * damage / maximum}
        diagnostics = {'game_seconds': elapsed, 'bosses_defeated': kills,
                       'required_maximum_hp':maximum,'required_consumed_hp':damage,
                       'termination_reason':evidence.get('termination_reason')}
    elif family == 'overcooked2_native_net_score':
        from .native_overcooked2.tasks import normalized_score
        contract=task['native']['contract']
        base=number(evidence['base_score'],0,10**9)
        tips=number(evidence['tips'],0,10**9)
        deductions=number(evidence['deductions'],0,10**9)
        net=base+tips-deductions
        if won != (flag(evidence['native_finished']) and net>=contract['three_star']):
            raise ValueError('Native three-star diagnostic disagrees with score')
        detail={'native_net_score':normalized_score(net,[contract[k] for k in ('one_star','two_star','three_star','four_star')])}
        diagnostics={'net_score':net,'base_score':base,'tips':tips,'deductions':deductions}
    elif family == 'mania_judgement':
        # Weights must be read from the independently locked full chart, not
        # inferred from the judged prefix. The native binding supplies them.
        weights = spec.get('block_maximum_weights')
        if not weights or any(number(v, 0, 10**12) <= 0 for v in weights.values()):
            raise ValueError('Bind the full original chart judgement denominator first')
        blocks = keyed(evidence['blocks'], weights)
        maximum = sum(weights.values()); earned = 0.; second_moment = 0.
        for key, weight in weights.items():
            value = number(blocks[key]['earned_weight'], 0, weight)
            earned += value; second_moment += weight * (value / weight)**2
        accuracy = earned / maximum
        if won != (flag(evidence['native_finished']) and not flag(evidence['failed'])):
            raise ValueError('Native chart outcome differs from successful finish')
        native_total=number(evidence['native_total_score'],0,2**53)
        if earned==0 and native_total!=0:raise ValueError('Native score without earned judgements')
        detail = {'native_total_score':native_total}
        diagnostics = {'full_chart_accuracy': accuracy, 'pass_95': won and accuracy>=.95,
                       'native_finished':evidence['native_finished'],'failed':evidence['failed']}
    else:
        raise ValueError('Unknown scoring family')
    total = sum(detail.values())
    if not math.isfinite(total) or total<0 or family not in ('rally_route','mania_judgement') and total>100+1e-8:
        raise ValueError('Score outside registered range')
    return {'protocol': PROTOCOL, 'task_id': task['id'], 'game': task['game'],
            'score': round(total, 6), 'won': won,
            **({'score_unit':'m/s','score_maximum':None} if family=='rally_route' else {}),
            **({'score_unit':'native_points','score_maximum':None} if family=='mania_judgement' else {}),
            'components': {k: round(v, 6) for k, v in detail.items()}, 'diagnostics': diagnostics,
            'scope': 'design reducer; native adapter adoption is separate'}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, default=CATALOG)
    parser.add_argument('--task', required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    args = parser.parse_args()
    catalog = json.loads(args.catalog.read_text())
    task = next(t for t in catalog['tasks'] if t['id'] == args.task)
    print(json.dumps({**score(task, json.loads(args.evidence.read_text())),
                      'design_fingerprint': fingerprint(args.catalog)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
