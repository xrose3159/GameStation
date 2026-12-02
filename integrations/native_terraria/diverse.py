"""Prospective diverse-task scoring and explicit runtime admission boundary.

This reducer consumes normalized PRIVATE native evidence. It is not a collector
and cannot score production episodes until a fixture, native event collector and
same-interface qualification are registered. Never accept model assertions here.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from integrations.designed_scoring import number, flag

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / 'tasks/terraria/diverse-designs-v1.json'
PROTOCOL = 'terraria-diverse-design-v1'


def designs():
    return json.loads(PATH.read_text())['tasks']


def select(design_id):
    rows = [t for t in designs() if t['id'] == design_id]
    if len(rows) != 1:
        raise ValueError('Unknown Terraria diverse design')
    return rows[0]


def integer(value, low=0, high=10**9):
    if type(value) is not int:
        raise ValueError('Expected integer native evidence')
    return number(value, low, high)


def unique(rows, field):
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        raise ValueError('Expected complete native event ledger')
    ids = [r[field] for r in rows]
    if any(type(i) is not str or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('Duplicate or missing native identity')
    return rows


def design_score(design, evidence):
    """Mathematical contract tests ONLY; deliberately absent from runtime dispatch.

    All current-state facts belong to the same final acknowledged snapshot.
    Events are complete, branch-local, native, episode-relative and deduplicated.
    Respawns preserve the episode and consumed budget; reloads do not.
    """
    if design != select(design['id']):
        raise ValueError('Design differs from registered prospective specification')
    if evidence['protocol'] != PROTOCOL or evidence['design_id'] != design['id'] or evidence['status'] != 'valid':
        raise ValueError('Unavailable or mismatched native evidence')
    if evidence.get('diagnostic', False) is not False or evidence.get('infrastructure_error'):
        raise ValueError('Unavailable evidence is not a model zero')
    if evidence['attempts'] != 1 or type(evidence['attempts']) is not int or evidence['reloaded'] is not False:
        raise ValueError('Reloaded evidence cannot merge progress across attempts')
    ticks = integer(evidence['ticks'])
    integer(evidence['budget_ticks'], 1)
    if ticks > evidence['budget_ticks'] or evidence['paused'] is not True:
        raise ValueError('Invalid cumulative simulation budget')
    deaths = integer(evidence['deaths'])
    alive = flag(evidence['alive'])
    facts = evidence['facts']; kind = design['kind_key']
    components = {}; won = False
    if kind == 'housing':
        rooms = unique(facts['rooms'], 'room_id')
        # The collector identifies disjoint native rooms, not arbitrary rectangles.
        target = {'Guide', 'Merchant'}; assigned = set(); eligible = []
        for room in rooms:
            valid = flag(room['valid_now']) and flag(room['new_since_entry']) and flag(room['in_camp'])
            resident = room['resident']
            resident_alive = flag(room['resident_alive']); assigned_now = flag(room['assigned_now'])
            if valid:
                eligible.append(room)
                if resident in target and resident_alive and assigned_now:
                    if resident in assigned:
                        raise ValueError('One NPC cannot occupy multiple scored rooms')
                    assigned.add(resident)
        components = {'valid_new_houses': 25*min(2,len(eligible)), 'assigned_residents':25*len(assigned)}
        won = len(eligible) >= 2 and assigned == target
    elif kind == 'gold_sword':
        mines = unique(facts['mined_tiles'], 'tile_id')
        ore = sum(integer(r['ore_quantity'],0,1) for r in mines
                  if r['tile_type']=='Gold' and flag(r['natural_at_entry']) and flag(r['in_survey']))
        crafts = unique(facts['crafts'], 'event_id')
        bars = sum(integer(r['quantity']) for r in crafts if r['recipe']=='GoldBar' and flag(r['task_ore_consumed']))
        # Provenance is carried through ingredient consumption and stack splits.
        sword = any(r['recipe']=='GoldBroadsword' and integer(r['quantity'])>0 and flag(r['task_bars_consumed'])
                    and flag(r['result_in_hotbar_now']) for r in crafts)
        if bars*4 > ore or (sword and bars < 8):
            raise ValueError('Crafted material lacks sufficient native mining provenance')
        components = {'mining':25*min(1,ore/32), 'smelting':25*min(1,bars/8), 'crafted_hotbar_sword':50*int(sword)}
        won = ore>=32 and bars>=8 and sword
    elif kind == 'life_crystals':
        initial = integer(facts['initial_permanent_hp'],100,100)
        permanent = integer(facts['permanent_hp_now'],100,400)
        uses = unique(facts['crystal_uses'], 'event_id')
        tiles = [r['source_tile'] for r in uses if flag(r['natural_at_entry']) and flag(r['in_survey'])]
        if len(tiles)!=len(set(tiles)):
            raise ValueError('Reused life-crystal source')
        # Wrong-source crystals must not score the natural exploration objective.
        gain = min(permanent-initial,20*len(tiles))
        components = {'permanent_growth':100*min(1,gain/60)}; won=gain>=60
    elif kind == 'cave_exploration':
        raise ValueError('Cave v2 requires the native event reducer; prospective flags cannot establish sign identity')
    elif kind == 'traversal':
        paths = unique(facts['branches'], 'branch_id')
        stage = max((integer(p['highest_bottleneck'],0,3) for p in paths),default=0)
        won = alive and flag(facts['in_target_now']) and flag(facts['target_sign_interacted'])
        components = {'spatial_progress':100 if won else 25*stage}
    elif kind == 'spelunker':
        station = flag(facts['placed_bottle_station_valid_now'])
        crafts = unique(facts['crafts'], 'event_id')
        ids = {r['event_id'] for r in crafts if r['recipe']=='SpelunkerPotion' and integer(r['quantity'])>0}
        uses = unique(facts['uses'], 'event_id')
        used = any(r['craft_event_id'] in ids and flag(r['underground']) and flag(r['native_spelunker_buff']) for r in uses)
        components = {'station':25*int(station),'crafting':50*int(bool(ids)),'underground_use':25*int(used)}
        won = station and bool(ids) and used
    elif kind == 'angler':
        if facts['initial_quest'] != facts['current_quest'] or facts['initial_day'] != facts['current_day']:
            raise ValueError('Daily quest rollover: evidence outside the frozen quest window')
        water = flag(facts['valid_quest_water_cast']); caught = flag(facts['native_target_catch'])
        delivered = flag(facts['native_delivery'])
        count = integer(facts['quest_count_delta'],0,1); consumed=flag(facts['target_fish_consumed'])
        if caught and not water or delivered and not (caught and count==1 and consumed):
            raise ValueError('Quest completion lacks native catch/delivery provenance')
        won = delivered; components={'quest_progress':100 if delivered else 75 if caught else 25 if water else 0}
    elif kind == 'goblin_rescue':
        rescued=flag(facts['native_rescue']);housed=flag(facts['goblin_alive_housed_now'])
        purchased=flag(facts['native_rocket_boots_purchase']) and flag(facts['purchased_boots_held_now'])
        if (housed or purchased) and not rescued:
            raise ValueError('Goblin service preceded this task\'s native rescue')
        components={'rescue':50*int(rescued),'housing':25*int(housed),'purchase':25*int(purchased)}
        won=rescued and housed and purchased
    elif kind == 'happiness':
        start=number(facts['initial_happiness_price'],.75,2)
        now=number(facts['happiness_price_now'],.75,2)
        if start<=.75 or flag(facts['other_discounts']):
            raise ValueError('Invalid happiness baseline or confounded discounts')
        measurable=flag(facts['goblin_alive_housed_now']) and flag(facts['fresh_native_shop_calculation'])
        valid=(measurable and flag(facts['relevant_neighbors_alive_housed_now'])
               and flag(facts['underground_home']) and flag(facts['interaction_biome_correct'])
               and flag(facts['shop_confirmed_current_layout']))
        score=100*max(0,min(1,(start-now)/(start-.75))) if measurable else 0
        components={'happiness_improvement':score}; won=valid and now<=.750001
    elif kind == 'pylons':
        forest=flag(facts['forest_endpoint_valid_now']); desert=flag(facts['desert_endpoint_valid_now'])
        trips=unique(facts['trips'],'event_id');outbound=False;returned=False
        for trip in trips:
            if trip['native_source']!='pylon':continue
            if (trip['from'],trip['to'])==('forest','desert'):outbound=True
            elif outbound and (trip['from'],trip['to'])==('desert','forest'):returned=True
        # Trips count only while the final two-endpoint network remains usable.
        network=forest and desert
        components={'forest_endpoint':25*int(forest),'desert_endpoint':25*int(desert),
                    'outbound':25*int(network and outbound),'return':25*int(network and returned)}
        won=network and outbound and returned
    elif kind == 'wiring':
        revision=integer(facts['current_wiring_revision']);pulses=unique(facts['pulses'],'event_id')
        outputs=set(); previous=None
        for pulse in pulses:
            integer(pulse['wiring_revision'])
            if pulse['wiring_revision']!=revision:continue
            if pulse['source'] not in ('switch_A','switch_B') or flag(pulse['manual_light_mutation']):
                outputs.clear();previous=None;continue
            before=pulse['before'];after=pulse['after']
            if not isinstance(before,list) or not isinstance(after,list) or len(before)!=2 or len(after)!=2:
                raise ValueError('Expected both complete torch-group outputs')
            before=[flag(v) for v in before];after=[flag(v) for v in after]
            if previous is not None and before!=previous:
                outputs.clear()
            previous=after
            idx=0 if pulse['source']=='switch_A' else 1
            if after[idx]!=before[idx] and after[1-idx]==before[1-idx]:outputs.add(tuple(after))
            else:outputs.clear()
        components={'independent_truth_table':25*len(outputs)};won=len(outputs)==4
    elif kind == 'invasion':
        started=flag(facts['native_started']);finished=flag(facts['native_finished'])
        maximum=integer(facts['initial_invasion_size'],1);remaining=integer(facts['remaining_invasion_size'],0,maximum)
        if finished and (not started or remaining!=0):raise ValueError('Inconsistent native invasion victory')
        if not started and remaining!=maximum:raise ValueError('Progress without this episode\'s invasion')
        components={'native_invasion_progress':100*(maximum-remaining)/maximum if started else 0};won=finished
    elif kind == 'eye':
        maximum=integer(facts['required_hp'],1);remaining=integer(facts['net_remaining_hp'],0,maximum)
        defeated=flag(facts['native_defeated']);summoned=flag(facts['native_summoned'])
        if defeated and (not summoned or remaining!=0):raise ValueError('Invalid native boss defeat')
        if not summoned and remaining!=maximum:raise ValueError('Boss progress before summon')
        if deaths>1 or (deaths==1 and (alive or facts['terminal_reason']!='mutual_defeat' and defeated)):
            raise ValueError('Boss task cannot continue after first death')
        components={'required_net_hp':100*(maximum-remaining)/maximum};won=defeated and alive and deaths==0
    else:
        raise ValueError('Unsupported diverse scoring family')
    score=sum(components.values())
    number(score,0,100)
    return {'protocol':PROTOCOL,'design_id':design['id'],'score':round(score,6),'won':bool(won),
            'components':{k:round(v,6) for k,v in components.items()},'runtime_qualified':False,
            'scope':'prospective mathematical reducer; not native episode evidence'}


def admission_report(design):
    """Distinguish registered executable candidates from full qualification.

    Readiness labels alone cannot certify a design or score an episode.
    Production dispatch uses diverse_runtime and its native identity checks.
    """
    if design != select(design['id']):raise ValueError('Unregistered design')
    missing=[name for name in ('survey','fixture','native_collector','reference_trace','counterexamples','calibrated_budget')
             if design['readiness'].get(name)!='verified']
    if design.get('runtime_kind',design['kind_key']) in ('angler','goblin_rescue') and design['readiness'].get('randomness_trials')!='verified':
        missing.append('randomness_trials')
    from .diverse_runtime import load
    native=next((r['task'] for r in load()['scenarios']
                 if r['task']['id']==design.get('runtime_task_id')
                 and r['task']['design_id']==design['id']),None)
    catalog=json.loads((ROOT/'tasks/sets/native-games-gradient-v2.json').read_text())
    registered=native is not None and any(t==native for t in catalog['tasks'])
    return {'design_id':design['id'],'ready':False,
            'status':'qualification_pending' if registered else 'unavailable',
            'missing':missing,'runtime_dispatch':'registered_native_candidate' if registered else 'not_registered',
            'runtime_task_id':native['id'] if registered else None,'score':None}


def require_runtime(design_id):
    report=admission_report(select(design_id))
    raise RuntimeError('Terraria diverse task is not admitted: '+json.dumps(report,ensure_ascii=False))
