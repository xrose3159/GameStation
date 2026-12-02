"""Normalize real private collectors for the development v3 protocol.

Legacy v2 is retained only for historical comparison and native entry validation.
No fallback to invented zero evidence for missing collectors.
"""
import json
from .fine_scoring import PROTOCOL,SPEC_PATH,EvidenceError,evaluate
from .suite_scoring import score as legacy_score


def normalize(game,raw):
    # Reuse the original fixed-task and native-completion validation.
    task=json.loads(SPEC_PATH.read_text())['games'][game]['task_id']
    legacy=legacy_score(game,raw,task_id=task)
    e={'protocol':PROTOCOL,'task_id':task,'diagnostic':False,'won':legacy['won']}
    if game=='tower_defense':
        if 'enemy_pools' not in raw:raise EvidenceError('Missing native enemy HP ledger')
        budget=json.loads((SPEC_PATH.parent/'td-dock60-hp-budget.json').read_text())
        e.update(enemy_pools=raw['enemy_pools'],fixed_enemy_hp_budget=budget['total_hp'],completed_waves=raw['waves_cleared'],remaining_hp_fraction=raw['hp_frac'],game_seconds=raw['ticks_elapsed']/60)
    elif game=='terraria':
        if raw.get('collector_version')!='terraria-hp-pools-v1':raise EvidenceError('Missing native boss HP ledger')
        for p in raw['boss_pools']:
            if not isinstance(p.get('spawned'),bool) or not p['spawned'] and (p['killed'] or p['min_hp']!=p['max_hp']):raise EvidenceError('Unspawned boss cannot earn progress')
        e.update(boss_pools=raw['boss_pools'],hp=raw['hp'],deaths=raw['deaths'],game_seconds=raw['elapsed_game_seconds'])
    elif game=='art_of_rally':
        if raw.get('route_collector')!='native-local-route-arc-v2':raise EvidenceError('Requires native local route arc length v2; legacy waypoint-count fractions cannot be certified')
        e.update(best_valid_route_fraction=raw['best_valid_route_fraction'],game_seconds=raw['game_advance_ms']/1000,native_finish_seconds_including_penalties=raw['native_time_ms']/1000,terminal_damage=raw['terminal_damage'],native_finish=raw['finished'])
    elif game=='osu':
        e.update(full_chart_maximum_base_score=raw['maximum_base_score'],earned_base_score=raw['earned_base_score'],judged_maximum_base_score=raw['current_maximum_base_score'],native_finished=raw['finished'],failed=raw['failed'])
    elif game=='spire':
        if raw.get('progress_collector')!='spire-room-hp-v2':raise EvidenceError('Requires native room/combat ledger v2 with conserved slime split pools; legacy v1 cannot be certified')
        e.update(rooms=raw['rooms'],bosses=raw['bosses'],hp=raw['hp'],max_hp=raw['max_hp'])
    elif game=='overcooked':
        if raw.get('collector_version')!='kitchen-physical-inventory-v1':raise EvidenceError('Missing physical ingredient ledger')
        e.update(snapshots=raw['progress_snapshots'],game_seconds=raw['ticks_elapsed']/60)
    elif game=='portal':
        if raw.get('progress_collector')!='portal-native-milestones-v1':raise EvidenceError('Missing native Portal milestone ledger')
        e.update(attempts=raw['progress_attempts'],total_game_seconds=raw['elapsed_game_seconds'],native_win_event='a14_a15_trigger_elevator_close:bonus.Complete' if raw['exit_reached'] else None)
    elif game=='baba_is_you':
        if raw.get('progress_collector')!='baba-native-causal-v1':raise EvidenceError('Missing native Baba causal ledger')
        e.update(attempts=raw['progress_attempts'],native_puzzle_actions=raw['native_puzzle_actions'],native_win_event='level_win' if raw['won'] else None)
    else:raise EvidenceError('Native v3 collector not migrated for '+game)
    return e


def candidate(game,raw):
    evidence=normalize(game,raw)
    return evidence,evaluate(game,evidence)
