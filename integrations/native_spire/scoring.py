"""Four-act progress, inspired by native depth and increasing boss rewards.

These are declared benchmark weights, not a rescaling of the full native score.
"""
FORMULA = ('40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) '
           '+ Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; '
           'boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100')


def specification(ascension):
    weights = {'act1': 5, 'act2': 10, 'act3a': 7.5 if ascension == 20 else 15}
    if ascension == 20:
        weights['act3b'] = 7.5
    weights['heart'] = 15
    return {'family': 'spire_run', 'revision': 'four-act-v2',
            'boss_slots': list(weights), 'boss_weights': weights, 'map_rows': 45,
            'formula': FORMULA,
            'phase_contract': 'Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.',
            'quality_policy': 'Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.'}


def reduce(spec, evidence):
    from ..designed_scoring import flag, number, keyed
    if spec.get('revision') != 'four-act-v2':
        raise ValueError('Obsolete three-act Spire scoring specification')
    weights = spec['boss_weights']
    expected = specification(20 if 'act3b' in weights else 15)
    if spec != expected:
        raise ValueError('Spire weights differ from the four-act contract')
    pools = keyed(evidence['bosses'], spec['boss_slots'])
    boss_points = {}; entered = {}; killed = {}
    for ident, p in pools.items():
        entered[ident] = flag(p['entered']); killed[ident] = flag(p['killed'])
        damage = number(p['effective_damage_fraction'])
        if (not entered[ident] and (damage or killed[ident])) or (killed[ident] and damage != 1):
            raise ValueError('Boss progress requires entry; defeat closes all phases')
        boss_points[ident] = weights[ident] * (.8 * damage + .2 * killed[ident])
    prior = []
    for ident in spec['boss_slots']:
        if entered[ident] and not all(killed[k] for k in prior):
            raise ValueError('Boss entry precedes required prior boss victories')
        prior.append(ident)
    act3 = flag(evidence['act3_complete'])
    if act3 != all(killed[k] for k in weights if k != 'heart'):
        raise ValueError('Act III outcome disagrees with boss ledger')
    depth = 0.; approach = 0.; seen = set(); current = 0
    for room in evidence['rooms']:
        act, row = room['act'], room['row']
        if (type(act) is not int or type(row) is not int or not 1 <= act <= 4
                or not 0 <= row < (3 if act == 4 else 15) or (act, row) in seen):
            raise ValueError('Invalid or duplicate map row')
        seen.add((act, row))
        complete = flag(room['complete']); combat = flag(room['combat'])
        damage = number(room['effective_damage_fraction'])
        if not combat and damage:
            raise ValueError('Noncombat rooms cannot earn damage credit')
        current += int(combat and not complete)
        credit = 1. if complete else .8 * damage if combat else 0.
        if act < 4:
            if act > 1 and not killed['act' + str(act - 1)]:
                raise ValueError('Map depth precedes required boss victory')
            depth = max(depth, (act - 1) * 15 + row + credit)
        else:
            if not act3 or (row == 2) != combat:
                raise ValueError('Invalid Act IV approach evidence')
            approach += (3 if row == 2 else 1) * credit
    if current > 1:
        raise ValueError('Only one unfinished ordinary combat is creditable')
    for ident, act in [('act1', 1), ('act2', 2), ('act3a', 3)]:
        if entered[ident]:
            depth = max(depth, act * 15)
    won = flag(evidence['won'])
    if won != killed['heart'] or (won and not flag(evidence['alive'])):
        raise ValueError('Heart victory requires native defeat and surviving player')
    if entered['heart'] and not any(r['act'] == 4 and r['row'] == 2 and r['complete'] for r in evidence['rooms']):
        raise ValueError('Heart entry requires native Shield/Spear victory')
    detail = {'map_progress': 40. if won else 40 * depth / 45,
              'boss_progress': sum(v for k, v in boss_points.items() if k != 'heart'),
              'act4_approach': 5. if won else approach,
              'heart_progress': boss_points['heart'],
              'native_completion': 10. if won else 0.}
    return detail, {'map_depth': depth, 'boss_points': boss_points,
                    'act3_complete': act3, 'heart_defeated': won,
                    'completed_rows': sum(r['complete'] for r in evidence['rooms'])}
