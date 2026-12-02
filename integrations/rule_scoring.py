"""Auditable arithmetic explanations for the current original-game task bank.

Only validated private native evidence enters here. These explanations never
enter the model's observation. Weights are design choices, not calibrated
probabilities or an empirical proof of model discrimination.
"""
import math

PROTOCOL = 'gamebench-rule-breakdown-v1'


def objective_rule(task):
    """Publish the exact reducer selected by this original battle, not a generic kill goal."""
    kind = task['mechanism']
    formulas = {
        'native': 'sum(original earned objective rewards) / sum(original possible objective rewards)',
        'acid': 'min(1, original acid-kill count / 4)',
        'kills': 'min(1, original kill count / original frozen kill target)',
        'blocks': 'min(1, original spawn-block count / 3)',
        'dam': 'reward-weighted mean of [0.8 × (1 - current dam HP / 2) + 0.2 × dam destroyed] and original bonus; kill bonus uses kills / original kill target, block bonus uses blocks / 3',
        'disposal': '0.5 × first original reward fraction + 0.5 × max(0, 1 - remaining mountains / initial mountains)',
        'boss': '0.5 × [0.8 × max(0, 1 - current leader HP / initial leader maximum HP) + 0.2 × leader dead] + 0.5 × headquarters objective reward fraction',
    }
    return formulas[kind]


def explain(task, raw, result, evidence):
    components = []
    adjustments = []
    game = task['game']

    def add(name, points, maximum, formula, operands, source):
        if type(points) not in (int,float) or not math.isfinite(points) or maximum is not None and (type(maximum) not in (int,float) or not math.isfinite(maximum)):
            raise ValueError('Nonfinite rule component')
        if points< -1e-6 or maximum is not None and (maximum<=0 or points>maximum+1e-6):
            raise ValueError('Rule component exceeds its registered range: ' + name)
        components.append({'id': name, 'points': round(points, 6),
                           'maximum_points': maximum, 'formula': formula,
                           'operands': operands, 'native_evidence': source})

    policy = 'Final acknowledged native evidence of this episode; no best-of checkpoint selection.'
    limitations = []
    if game in ('baba_is_you', 'portal'):
        spec = task['design']['scoring']
        won = result['won']
        diagnostics = result['diagnostics']
        witness = diagnostics['coherent_partial_witness']
        details = diagnostics['milestones']
        for milestone in spec['milestones']:
            maximum = milestone['points']
            points = maximum if won and game != 'portal' else details.get(milestone['id'], 0)
            add(milestone['id'], points, maximum,
                'native victory ? weight : weight × predicate in the selected coherent state',
                {'weight': maximum, 'native_victory': won,
                 'effect_contract': milestone['effect_contract'],
                 'requires': milestone.get('requires',[]),
                 'predicate': milestone.get('native_predicate', {'any_of': milestone['any_of']}),
                 'coherent_partial_witness': witness},
                'native_output_events grouped by attempt/tick' if game == 'portal'
                else 'gradient_attempts.snapshots reconstructed along native parent links')
        if game == 'portal':
            adjustments.append({'id':'route_closure','points':round(diagnostics.get('route_closure_points',0),6),
                'formula':'Top up actual milestone subtotal to 80 on final exit safe side/native exit; not a separate point budget',
                'native_victory':won,'exit_safe':diagnostics.get('exit_safe_override',False),
                'actual_milestone_points':sum(details.values())})
        add('native_completion', 20 if won else 0, 20, '20 × native victory',
            {'native_victory': won}, 'verified original exit event' if game == 'portal' else 'original native level win')
        policy = 'Maximum sum in one historically observed coherent living state; undo/restart branches never union. Native victory overrides all reference milestones.'
        limitations.append('Partial milestones measure specified effects, not distance to a solution. Alternative unfinished strategies may receive different credit; multi-strategy qualification remains required.')
    elif game == 'spire':
        spec = task['design']['scoring']
        c, d = result['components'], result['diagnostics']
        add('map_progress', c['map_progress'], 40,
            '40 × deepest non-boss map-row equivalent / 45; legal skips count as depth',
            {'map_depth': d['map_depth'], 'denominator': 45, 'rooms': evidence['rooms']},
            'native map rows and entered boss encounters')
        for boss in evidence['bosses']:
            maximum = spec['boss_weights'][boss['id']]
            add('boss:' + boss['id'], d['boss_points'][boss['id']], maximum,
                'encounter weight × (0.8 × net phase HP fraction + 0.2 × native defeat)',
                {'weight': maximum, **boss}, 'native encounter identity and conserved phase HP')
        add('act4_approach', c['act4_approach'], 5,
            'Act IV rest 1 + shop 1 + Shield/Spear encounter 3; unfinished combat gets 0.8 × net HP fraction; Heart victory closes to 5',
            {'rooms': [r for r in evidence['rooms'] if r['act'] == 4], 'heart_victory': result['won']},
            'native Act IV rows 0, 1, 2; Shield/Spear share one encounter pool')
        add('native_completion', c['native_completion'], 10, '10 × native Heart victory',
            {'heart_victory': result['won']}, 'heart_defeated, native CorruptHeart encounter, hp, dead')
        policy = 'Four-act progression; native Heart victory is 100. Act III completion is 70. A20 splits the fixed 15-point Act III budget equally across its two bosses.'
        limitations.append('Native-inspired benchmark weights, not full original score normalization. Two seeds are paired controls, not 24 independent random samples.')
    elif game == 'art_of_rally':
        from .native_rally.gradient import speed_metrics, SCORE_FORMULA
        won = result['won']
        metrics = speed_metrics(evidence['best_valid_route_fraction'], won,
            evidence['native_time_with_penalties'], task['game_seconds'], evidence['route_length_m'])
        time = metrics['native_time_with_penalties']
        add('effective_speed', metrics['score'], None, SCORE_FORMULA, {**metrics, 'native_finish': won},
            'best_valid_route_fraction; directed local arc; measured native route length; native_time_ms including recovery penalties; finished, terminal_damage')
        policy = SCORE_FORMULA + ' Inference and API wall time do not enter native stage time.'
        limitations.extend(['Score is unbounded m/s; report rally separately from other games with 0..100 scores. No cross-game normalization is registered.',
            'DNF uses its actual penalized native elapsed time. A fast short run can outscore a slower completed run under this average-speed metric; report distance, elapsed time and finish separately.',
            'Kilometers use the original displayed catalog distance scaled by native directed progress, not a separately surveyed physical road length.'])
    elif game == 'kingdom_rush_frontiers':
        bosses, waves = evidence['bosses'], evidence['waves']
        wave_cap = 50 if bosses else 70
        damage = sum(w['effective_damage_fraction'] for w in waves) / len(waves)
        add('wave_progress', wave_cap * (1 if result['won'] else damage), wave_cap,
            'wave weight × mean full-wave net HP fraction; victory closes the denominator',
            {'weight': wave_cap, 'wave_denominator': len(waves), 'waves': waves,
             'native_victory': result['won']}, 'complete wave contract, event lineage and group_net_hp; unspawned enemies remain in denominator')
        if bosses:
            fraction = sum(b['effective_damage_fraction'] for b in bosses) / len(bosses)
            add('boss_progress', 20 * (1 if result['won'] else fraction), 20,
                '20 × mean conserved boss phase fraction', {'bosses': bosses, 'native_victory': result['won']},
                'bosses; excluded from ordinary wave denominator')
        add('native_completion', 20 if result['won'] else 0, 20, '20 × native victory',
            {'native_victory': result['won']}, 'original victory event, final wave and boss outcomes')
        add('lives_preserved', 10 * evidence['lives'] / task['design']['scoring']['starting_lives'] if result['won'] else 0,
            10, 'victory only: 10 × remaining lives / initial lives',
            {'lives': evidence['lives'], 'initial_lives': task['design']['scoring']['starting_lives'],
             'native_victory': result['won']}, 'final.state.lives')
        limitations.append('Complex revival, transformation and boss summon lineages still require original gameplay reference traces.')
    elif game == 'terraria' and task.get('scoring_protocol')=='terraria-diverse-native-v1':
        for name,value in result['components'].items():
            add(name,value,task['score_components'][name],task['score'],{'native_event_seq':raw['native_event_seq']},'complete native event ledger and final acknowledged native facts')
        policy='Episode-relative native events, current final validity, cumulative Softcore budget; Eye is single-life.'
        limitations.append(task['qualification'])
    elif game == 'terraria':
        bosses = evidence['bosses']
        maximum=sum(boss['maximum_hp'] for boss in bosses)
        for boss in bosses:
            add('health:' + boss['id'], 100*boss['maximum_hp']*boss['effective_damage_fraction']/maximum, 100*boss['maximum_hp']/maximum,
                '100 × consumed required pool HP / total frozen required HP',
                {'total_required_hp':maximum,**boss},'encounter_events reconciled against native_pools; full reserved native initial HP')
        policy='Final acknowledged net required HP, weighted by native initial HP; confirmed deaths persist, despawn preserves last live HP; no historical best or kill/survival bonus.'
        limitations.append('Optional limbs and summons may have tactical value but earn no main score. Same-frame mutual defeat can score 100 with success false.')
    elif game == 'osu':
        add('native_total_score',evidence['native_total_score'],None,'Original osu! TotalScore, unchanged',
            {'native_total_score':evidence['native_total_score'],'full_chart_accuracy':evidence['full_chart_accuracy'],
             'combo':raw.get('combo'),'highest_combo':raw.get('highest_combo'),'native_finished':raw['finished'],'failed':raw['failed']},
            'original read-only ScoreProcessor.TotalScore; native judgement object ledger reconciled against complete chart')
        policy='Original TotalScore at final acknowledged state; no benchmark normalization, variance penalty or completion bonus.'
        limitations.append('Native score scale depends on the installed original scoring system. Report native_points separately from 0..100 benchmark points and rally m/s.')
    elif game == 'overcooked2':
        final = raw['final']
        thresholds = [task['native_contract'][k] for k in ('one_star', 'two_star', 'three_star', 'four_star')]
        from .native_overcooked2.tasks import SCORE_POINTS
        knots = list(zip([0, *thresholds], SCORE_POINTS))
        net = max(0, final['points'])
        interval = next(((a, b) for a, b in zip(knots, knots[1:]) if net <= b[0]), None)
        value = 100 if interval is None else interval[0][1] + (interval[1][1] - interval[0][1]) * (net - interval[0][0]) / (interval[1][0] - interval[0][0])
        add('native_net_score', value, 100, 'continuous piecewise linear interpolation of final net score through original star references',
            {'base_meal_points': final['base_score'], 'tips': final['tips'],
             'deductions': final['deductions'], 'net_score': final['points'],
             'normalization_knots': knots, 'selected_interval': interval, 'deliveries': final['deliveries']},
            'final.points = base_score + tips - deductions; initial counters are zero; no historical peak')
        cap = task['game_seconds'] * 60
        fraction = 1.0 if final['terminal'] is True or final['advanced_frames'] >= cap else final['advanced_frames'] / cap
        if fraction < 1:
            # Wall budget ended the run early: unplayed game time scores zero.
            adjustments.append({'id': 'unplayed_game_time', 'points': value * fraction - value,
                                'formula': 'score × played simulation frames / simulation cap',
                                'played_frames': final['advanced_frames'], 'budget_frames': cap, 'played_fraction': fraction})
        limitations.append('Four-star boundary is a fixed score reference under Normal rules, not an asserted native NG+ star or empirically demonstrated attainability.')
    elif game == 'into_the_breach':
        initial, final = raw['initial'], raw['final']
        q = result['resolved_turn_fraction']
        objective = result['objective_fraction']
        add('grid_points', 60 * q * min(1, final['power'] / initial['power_start']), 60,
            '60 × resolved-turn fraction × min(1, final pre-reward grid / initial grid)',
            {'resolved_turns': final['completed_turns'], 'turn_limit': initial['turn_limit'],
             'resolved_turn_fraction': q, 'remaining_grid': final['power'], 'initial_grid': initial['power_start']}, 'final.completed_turns and final.power; initial.power_start')
        add('objective_points', 30 * q * objective, 30, '30 × resolved-turn fraction × task-specific original objective fraction',
            {'resolved_turn_fraction': q, 'objective_fraction': objective, 'mechanism': task['mechanism'],
             'objective_reducer': objective_rule(task),
             'initial': {k: initial[k] for k in ('objectives', 'kill_target', 'mountains', 'boss', 'dam') if k in initial},
             'final': {k: final[k] for k in ('objectives', 'kills', 'kill_target', 'blocks', 'acid_kills', 'mountains', 'boss', 'dam', 'bonus') if k in final}},
            'original objective counters, reward denominators, net boss/dam HP and initial mountain count; current reset branch only')
        alive = sum(m['alive'] for m in final['mechs'])
        add('mech_points', 10 * q * alive / 3, 10, '10 × resolved-turn fraction × original surviving mechs / 3',
            {'resolved_turn_fraction': q, 'surviving_mechs': alive, 'mech_denominator': 3}, 'final.mechs; no HP, experience or money bonus')
        if final['power'] <= 0:
            # Losing the whole grid loses the battle: the native scorer zeroes every component.
            adjustments.append({'id': 'grid_lost', 'points': -sum(c['points'] for c in components),
                                'formula': 'final grid 0 loses the battle: subtract every component so the score is 0',
                                'remaining_grid': final['power']})
        limitations.append('Resolved rounds represent actual enemy resolutions, not time or clicks. Completing a mission and completing every bonus objective are reported separately.')
    else:
        raise ValueError('Missing rule explanation for original game: ' + game)

    computed = sum(c['points'] for c in components)+sum(a['points'] for a in adjustments)
    if not math.isclose(computed, result['score'], abs_tol=1e-5):
        raise ValueError('Rule explanation differs from native scorer: ' + task['id'])
    if game not in ('art_of_rally','osu') and not math.isclose(sum(c['maximum_points'] for c in components), 100, abs_tol=1e-7):
        raise ValueError('Rule component maxima must sum to 100')
    return {'protocol': PROTOCOL, 'task_id': task['id'], 'game': game,
            'score': result['score'], 'score_unit':'m/s' if game=='art_of_rally' else 'native_points' if game=='osu' else 'points', 'components': components, 'adjustments': adjustments,
            'secondary_measures': {'native_finish_time_seconds': time if won else None,
                                   'effective_speed_kmh': metrics['effective_speed_kmh'],
                                   'effective_distance_km': metrics['effective_distance_km'],
                                   'charged_seconds': metrics['charged_seconds'],
                                   'effective_speed_mps':metrics['effective_speed_mps'],
                                   'comparison_scope': 'paired same-task speed comparisons; rally game mean in m/s, no mixed-unit macro score'} if game == 'art_of_rally' else {},
            'trajectory_reduction_policy': policy, 'limitations': limitations,
            'weights_status': 'declared design weights; empirical sensitivity and discrimination not yet established',
            'evidence_access': 'private, post-episode only; no agent assertions or subjective judge model'}
