"""Private original native enemy-pool scoring with continuous HP accounting."""
from collections import Counter
import json
import math
from pathlib import Path

WAVE_COUNTS = {int(k): v['wave_groups'] for k, v in
               json.loads(Path(__file__).with_name('manifest.json').read_text())['levels'].items()}


class EvidenceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise EvidenceError(message)


def values(table):
    require(isinstance(table, (dict, list)), 'Native table is unavailable')
    return table.values() if isinstance(table, dict) else table


def number(value, label, minimum=0):
    require(type(value) in (int, float) and math.isfinite(value) and value >= minimum, 'Invalid ' + label)
    return value


def native_budget(contract):
    """Use the actual native loaded contract; never guessed scripted-spawn totals."""
    require((contract.get('mode'), contract.get('difficulty')) == (1, 3), 'Wrong native mode/difficulty')
    expected = Counter()
    maximum = 0
    groups = contract['groups']
    require(type(contract.get('level')) is int and contract['level'] in WAVE_COUNTS,
            'Unregistered native campaign level')
    count = WAVE_COUNTS[contract['level']]
    require(isinstance(groups, dict) and len(groups) == count and
            set(groups) == {str(i) for i in range(1, count + 1)},
            'Unexpected native campaign wave count or group identity')
    for group_id, group in groups.items():
        for wave in values(group['waves']):
            for spawn in values(wave['spawns']):
                require(not spawn.get('creep_aux') and not spawn.get('spawn_data'), 'Dynamic native spawn contract is not qualified')
                count = number(spawn['max'], 'native spawn count')
                require(int(count) == count, 'Native spawn count must be integral')
                template = contract['templates'][spawn['creep']]
                hp = number(template['health']['hp_max'], 'native HP maximum', 1)
                expected[(int(group_id), int(wave['path_index']), spawn['creep'])] += int(count)
                maximum += int(count) * hp
    require(maximum > 0, 'Empty native HP denominator')
    return expected, maximum


def evaluate(contract, initial, final, events, *, infrastructure_ok):
    require(infrastructure_ok is True, 'Infrastructure failure cannot become a game score')
    require(initial.get('episode') == final.get('episode') and type(final.get('episode')) is int, 'Score must use one explicit native episode')
    episode = final['episode']
    require(all(type(e.get('episode')) is int and 0 <= e['episode'] <= episode for e in events), 'Invalid native event episode')
    require([e['seq'] for e in events] == list(range(1, len(events) + 1)), 'Native event stream is incomplete or duplicated')
    require(final['event_seq'] == len(events), 'Final acknowledgement does not match complete native events')
    require(final.get('remaining') == 0 and not final.get('boot'), 'Final native window is unacknowledged')
    state = final['state']
    require((state.get('level_idx'), state.get('level_mode'), state.get('level_difficulty')) == (contract['level'], 1, 3), 'Native task identity changed')
    require(initial['state']['selected_hero'] == 'hero_alric', 'Unexpected selected hero')
    require(initial['state']['wave_group_number'] == 0 and initial['state']['lives'] == 20, 'Initial task is not the fixed untouched native level')
    expected, maximum = native_budget(contract)
    observed = Counter()
    pools = {}
    damage_ids = set()
    leaks = life_cost = nominal_life_cost = 0
    ledger_lives = 20
    unsupported = Counter()
    for event in events:
        if event.get('episode') != episode:
            continue
        kind, data = event['kind'], event['data']
        if kind == 'native-twister-picked':
            entity = data['entity']; pool = pools.get(str(entity['id']))
            require(pool is not None and not pool['killed'] and not pool['leaked'] and not entity['health']['dead'] and
                    math.isclose(pool['hp'], entity['health']['hp'], abs_tol=1e-6), 'Invalid native twister pickup')
            pool['twister_pickup'] = data['transfer']
        if kind == 'entity-inserted' and data.get('enemy'):
            entity_id = str(data['id'])
            if entity_id in pools:
                pool=pools[entity_id]
                transfer=data.get('transfer') or {}
                require(pool.get('in_tunnel') and data.get('previous_pool_id') == pool.get('pool_id') and
                        transfer.get('kind') == pool.get('transfer_kind') and transfer.get('tunnel_id') == pool.get('tunnel_id'),
                        'Enemy reinsertion/revival requires qualified pool lineage')
                require(not pool['leaked'] and not pool['killed'] and not data['health']['dead'], 'Dead/leaked pool cannot return from tunnel')
                require(data['template_name'] == pool['template_name'] and data['health']['hp_max'] == pool['hp_max'] and
                        math.isclose(data['health']['hp'],pool['hp'],abs_tol=1e-6), 'Tunnel altered enemy HP or template')
                pool.update(pool_id=data['pool_id'],in_tunnel=False)
                continue
            origin = data.get('origin', {})
            qualified = origin.get('kind') == 'native-wave-spawner'
            hp = number(data['health']['hp'], 'enemy initial HP')
            hp_max = number(data['health']['hp_max'], 'enemy HP maximum', 1)
            require(hp <= hp_max, 'Enemy initial HP exceeds its native maximum')
            if qualified:
                key = (origin['group'], origin['path_index'], data['template_name'])
                observed[key] += 1
                require(observed[key] <= expected[key], 'Native wave spawned more units than the fixed contract')
                require(hp_max == contract['templates'][data['template_name']]['health']['hp_max'], 'Native wave HP differs from locked budget')
            else:
                unsupported['scripted_enemy_pools'] += 1
            pools[entity_id] = {'initial_hp': hp, 'hp': hp, 'hp_max': hp_max, 'qualified': qualified, 'group': origin.get('group'), 'pool_id':data.get('pool_id'), 'template_name':data['template_name'], 'in_tunnel':False, 'leaked': False, 'killed': False}
        if kind == 'enemy-health-step':
            for hit in data['damage']:
                require(hit['id'] not in damage_ids, 'Repeated damage object cannot be credited')
                damage_ids.add(hit['id'])
        if kind == 'enemy-health-tick':
            for entity_id, change in data['entities'].items():
                require(entity_id in pools, 'Enemy HP changed without a native birth record')
                pool = pools[entity_id]
                require(math.isclose(pool['hp'], change['before']['hp'], abs_tol=1e-6), 'Native HP ledger has a gap')
                require(change['before']['hp_max'] == change['after']['hp_max'] == pool['hp_max'], 'Dynamic HP maximum requires a qualified pool rule')
                require(not (change['before']['dead'] and not change['after']['dead']), 'Revived enemy requires qualified lineage')
                require(change['before']['template_name'] == change['after']['template_name'], 'Transformed enemy requires qualified lineage')
                pool['hp'] = number(change['after']['hp'], 'enemy remaining HP')
                require(pool['hp'] <= pool['hp_max'], 'Enemy HP exceeds fixed native maximum')
        if kind == 'entity-killed' and data.get('1', {}).get('enemy'):
            entity_id = str(data['1']['id'])
            require(entity_id in pools, 'Kill event is missing enemy pool')
            require(not pools[entity_id]['killed'], 'Duplicate native kill')
            pools[entity_id]['killed'] = True
        if kind in ('enemy-reached-goal', 'enemy-removal-requested'):
            entity = data['1'] if kind == 'enemy-reached-goal' else data
            entity_id = str(entity['id'])
            require(entity_id in pools, 'Removed/leaked enemy has no birth record')
            pool = pools[entity_id]
            require(math.isclose(pool['hp'], entity['health']['hp'], abs_tol=1e-6), 'Native removal HP contradicts ledger')
            if kind == 'enemy-removal-requested':
                transfer=data.get('transfer') or {}
                if transfer:
                    require(transfer.get('kind') in ('native-tunnel-transfer', 'native-twister-transfer') and not pool['leaked'] and not pool['killed'] and
                            (not entity['health']['dead'] or transfer.get('kind')=='native-twister-transfer' and pool.get('twister_pickup')==transfer) and data.get('pool_id') == pool.get('pool_id'), 'Invalid native tunnel removal')
                    pool.update(in_tunnel=True,tunnel_id=transfer['tunnel_id'],transfer_kind=transfer['kind'])
            if kind == 'enemy-reached-goal':
                require(not pool['leaked'], 'Duplicate native leak')
                pool['leaked'] = True
                leaks += 1
                cost = number(entity['enemy']['lives_cost'], 'native leak life cost')
                nominal_life_cost += cost
                remaining_lives = max(0, ledger_lives - cost)
                life_cost += ledger_lives - remaining_lives
                ledger_lives = remaining_lives
    number(state['lives'], 'remaining native lives')
    require(state['lives'] <= 20, 'Remaining lives exceed fixed fixture')
    require(life_cost == 20 - state['lives'], 'Native life loss does not match leak events')
    credit = 0
    group_credit = Counter()
    for entity_id, pool in pools.items():
        entity = final['entities'].get(entity_id)
        if entity is not None:
            require(math.isclose(pool['hp'], entity['health']['hp'], abs_tol=1e-6), 'Final native HP does not match ledger')
        else:
            require(pool['leaked'] or pool['killed'] or pool['in_tunnel'], 'Disappeared enemy needs explicit transformation/removal lineage')
        if pool['qualified']:
            amount = min(pool['hp_max'], max(0, pool['initial_hp'] - pool['hp']))
            credit += amount
            group_credit[pool['group']] += amount
    require(credit <= maximum, 'HP progress exceeds fixed native denominator')
    require(final.get('terminal') in (None, 'game-victory', 'game-defeat'), 'Unknown native terminal')
    if final.get('terminal') == 'game-defeat':
        require(state['lives'] == 0, 'Contradictory native defeat')
    won = final.get('terminal') == 'game-victory'
    if won:
        require(state['lives'] > 0 and state.get('waves_finished') is True, 'Contradictory native victory')
        require(observed == expected, 'Victory is missing fixed native wave births')
    # Summons receive no independent HP credit; final native victory still requires defeating them.
    progress = credit / maximum
    if won:
        progress = 1.0
    progress_points = 70 * progress
    completion_points = 20 if won else 0
    quality_points = 10 * state['lives'] / 20 if won else 0
    score = progress_points + completion_points + quality_points
    return {'status': 'native-evidence-validated',
            'progress_points': round(progress_points, 6), 'completion_points': completion_points,
            'quality_points': quality_points, 'group_net_hp': dict(group_credit),
            'score': round(score, 6), 'won': won, 'progress': progress, 'effective_net_hp': credit,
            'fixed_native_wave_hp': maximum, 'spawned_wave_units': sum(observed.values()),
            'expected_wave_units': sum(expected.values()), 'leaks': leaks, 'life_cost': life_cost,
            'nominal_leak_life_cost': nominal_life_cost,
            'native_kills': sum(pool['killed'] for pool in pools.values()), 'unsupported': dict(unsupported),
            'qualification': 'native wave HP credit only; scripted enemies have no independent credit'}
