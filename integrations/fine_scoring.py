"""Executable development v3 scoring specification.

Inputs are normalized private collector receipts described in tasks/scoring/fine-v3.json.
This module checks arithmetic, identity, budget and anti-duplication constraints. It does
not infer native causal events from screenshots or certify a collector implementation.
Missing telemetry is an error, never a zero-performance result.
"""
import argparse
import itertools
import json
import math
from pathlib import Path

SPEC_PATH=Path(__file__).resolve().parents[1]/'tasks/scoring/fine-v3.json'
PROTOCOL='gamebench-fine-scoring-v3'

class EvidenceError(ValueError):pass


def num(d,k,lo=0,hi=math.inf,integer=False):
    v=d.get(k)
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi or integer and int(v)!=v:
        raise EvidenceError('Missing or invalid '+k)
    return v


def flag(d,k):
    if type(d.get(k)) is not bool:raise EvidenceError('Missing or invalid '+k)
    return d[k]


def rows(d,k):
    v=d.get(k)
    if not isinstance(v,list) or any(not isinstance(x,dict) for x in v):raise EvidenceError('Missing or invalid '+k)
    return v


def unique(values,label):
    try:
        if len(set(values))!=len(values):raise EvidenceError('Duplicate '+label)
    except TypeError:raise EvidenceError('Invalid '+label)


def hp_fraction(pool):
    maximum=num(pool,'max_hp',1);minimum=num(pool,'min_hp',0,maximum)
    killed=flag(pool,'killed')
    if killed and minimum!=0:raise EvidenceError('Native kill must close HP pool at zero')
    return 1-minimum/maximum


def milestone_progress(game,e,spec):
    definitions={m['id']:m for m in spec['games'][game]['milestones']}
    attempts=rows(e,'attempts');unique([a.get('id') for a in attempts],'attempt ID')
    if not attempts:raise EvidenceError('Missing attempt ledger')
    best=0.;best_detail={}
    for a in attempts:
        num(a,'id',0,integer=True)
        snapshots=rows(a,'snapshots')
        if not snapshots:raise EvidenceError('Missing coherent milestone snapshot')
        previous=-1
        for snapshot in snapshots:
            revision=num(snapshot,'revision',0,integer=True)
            if revision<=previous:raise EvidenceError('Non-increasing snapshot revision')
            previous=revision;ids=snapshot.get('milestones')
            if not isinstance(ids,list) or any(not isinstance(v,str) for v in ids):raise EvidenceError('Invalid milestone ledger')
            unique(ids,'milestone');active=set(ids)
            if not active<=set(definitions):raise EvidenceError('Unknown milestone')
            for key in active:
                if not set(definitions[key].get('requires',[]))<=active:raise EvidenceError('Missing milestone causal prerequisite')
            detail={key:definitions[key]['points'] for key in sorted(active)}
            total=sum(detail.values())
            if total>best:best=total;best_detail={'attempt_id':a['id'],'revision':revision,'milestones':detail}
    return best,best_detail


def kitchen_snapshot(snapshot):
    """Optimal matching of actual physical ingredients, not per-order historical maxima.

    items: id, food, chopped[0,1], cooked[0,1], burnt(bool), plate(str|null).
    deliveries: order_id(1..8), ingredient_ids(three consumed unique IDs).
    IDs 1..4 require beef; IDs 5..8 require mushroom, matching the fixed original batch.
    """
    items=rows(snapshot,'items');deliveries=rows(snapshot,'deliveries')
    ids=[i.get('id') for i in items]
    if any(not isinstance(i,str) or not i for i in ids):raise EvidenceError('Missing ingredient identity')
    unique(ids,'ingredient ID')
    delivered=[];consumed=[]
    for d in deliveries:
        delivered.append(num(d,'order_id',1,8,integer=True))
        ingredients=d.get('ingredient_ids')
        if not isinstance(ingredients,list) or len(ingredients)!=3 or any(not isinstance(x,str) or not x for x in ingredients):raise EvidenceError('Delivery requires three consumed ingredient IDs')
        consumed+=ingredients
    unique(delivered,'delivered order');unique(consumed,'consumed ingredient')
    if set(ids)&set(consumed):raise EvidenceError('Consumed food cannot also be live inventory')
    remaining=[('beef' if i<=4 else 'mushroom') for i in range(1,9) if i not in delivered]
    loose={k:[] for k in ('beef','mushroom','rice','tortilla')};plates={}
    for item in items:
        food=item.get('food')
        if food not in loose:raise EvidenceError('Unknown ingredient')
        chopped=num(item,'chopped',0,1);cooked=num(item,'cooked',0,1)
        if food in ('beef','mushroom') and cooked>0 and chopped!=1:raise EvidenceError('Cooking an unchopped filling')
        if food in ('rice','tortilla') and chopped!=0:raise EvidenceError('Invalid chop stage')
        if food=='tortilla' and cooked!=0:raise EvidenceError('Invalid tortilla cook stage')
        burnt=flag(item,'burnt');plate=item.get('plate')
        if plate is not None and (not isinstance(plate,str) or not plate):raise EvidenceError('Invalid plate identity')
        ready=food=='tortilla' or cooked==1
        credit=.05 if food=='tortilla' else .2*cooked if food=='rice' else .1*chopped+.2*cooked
        if plate is not None:
            # Native kitchen only permits ready ingredients onto a plate.
            if not ready or burnt:raise EvidenceError('Invalid plated ingredient')
            plates.setdefault(plate,[]).append((food,credit))
        elif not burnt:loose[food].append(credit)
    if len(plates)>3:raise EvidenceError('More plates than the fixed fixture permits')
    for values in loose.values():values.sort(reverse=True)
    best=0.;groups=list(plates.values());n=len(remaining)
    # At most three plates and eight remaining orders: <=9^3 assignments.
    for assignments in itertools.product(range(-1,n),repeat=len(groups)):
        assigned=[x for x in assignments if x>=0]
        if len(set(assigned))!=len(assigned):continue
        total=0.;occupied={};valid=True
        for group,target in zip(groups,assignments):
            if target<0:continue
            foods=[x[0] for x in group];allowed={'rice','tortilla',remaining[target]}
            if len(set(foods))!=len(foods) or not set(foods)<=allowed:valid=False;break
            occupied[target]=set(foods);total+=sum(x[1] for x in group)
            if set(foods)==allowed:total+=.15
        if not valid:continue
        needs={k:0 for k in loose}
        for index,filling in enumerate(remaining):
            for food in ('rice','tortilla',filling):
                if food not in occupied.get(index,set()):needs[food]+=1
        total+=sum(sum(loose[k][:count]) for k,count in needs.items())
        best=max(best,total)
    return len(delivered)+best,len(delivered)


def evaluate(game,evidence):
    spec=json.loads(SPEC_PATH.read_text());game_spec=spec['games'].get(game)
    if game_spec is None:raise EvidenceError('Unknown game')
    e=evidence
    if e.get('protocol')!=PROTOCOL or e.get('task_id')!=game_spec['task_id']:raise EvidenceError('Task or scoring protocol mismatch')
    if flag(e,'diagnostic') or e.get('infrastructure_error'):raise EvidenceError('Diagnostic/infrastructure record is not a task score')
    won=flag(e,'won');detail={};quality=0.;progress=0.
    if game=='tower_defense':
        # Collector must certify the whole fixed, recursively expanded spawn manifest.
        locked=json.loads((SPEC_PATH.parent/'td-dock60-hp-budget.json').read_text())
        budget=num(e,'fixed_enemy_hp_budget',locked['total_hp'],locked['total_hp']);pools=rows(e,'enemy_pools')
        unique([p.get('lineage_id') for p in pools],'enemy lineage')
        if any(not isinstance(p.get('lineage_id'),str) or not p['lineage_id'] for p in pools):raise EvidenceError('Missing enemy lineage')
        represented=[0.]*20;damage=[0.]*20
        for pool in pools:
            wi=int(num(pool,'wave',1,20,True))-1
            represented[wi]+=num(pool,'max_hp',1)
            damage[wi]+=num(pool,'max_hp',1)*hp_fraction(pool)
        if any(r>w['hp_budget']+1e-8 for r,w in zip(represented,locked['waves'])):raise EvidenceError('Enemy pools exceed fixed wave HP budget')
        waves=num(e,'completed_waves',0,20,True);hp=num(e,'remaining_hp_fraction',0,1)
        if won and (waves!=20 or hp<=0):raise EvidenceError('Contradictory tower-defense completion')
        num(e,'game_seconds',0,600)
        detail={'enemy_damage':2.5*sum(d/w['hp_budget'] for d,w in zip(damage,locked['waves'])),'waves':waves}
        progress=sum(detail.values());quality=hp
    elif game=='overcooked':
        snapshots=rows(e,'snapshots')
        if not snapshots:raise EvidenceError('Missing kitchen snapshot ledger')
        previous=-1;best=0.;delivered=0;delivery_history={};food_history={}
        for s in snapshots:
            tick=num(s,'tick',0,36000,True)
            if tick<=previous:raise EvidenceError('Non-increasing kitchen snapshot tick')
            previous=tick;credit,count=kitchen_snapshot(s)
            current={d['order_id']:tuple(d['ingredient_ids']) for d in s['deliveries']}
            if any(current.get(k)!=v for k,v in delivery_history.items()):raise EvidenceError('Delivery lineage changed across snapshots')
            delivery_history=current
            for item in s['items']:
                if item['id'] in food_history and food_history[item['id']]!=item['food']:raise EvidenceError('Ingredient identity changed food type')
                food_history[item['id']]=item['food']
            if count<delivered:raise EvidenceError('Delivered orders cannot disappear')
            delivered=count;best=max(best,credit)
        if won and delivered!=8:raise EvidenceError('Completion requires eight native deliveries')
        elapsed=num(e,'game_seconds',0,600)
        progress=70*best/8;quality=1-elapsed/600
        detail={'best_coherent_order_equivalents':best,'delivered_orders':delivered}
    elif game in ('baba_is_you','portal'):
        progress,detail=milestone_progress(game,e,spec)
        if won:
            expected='level_win' if game=='baba_is_you' else 'a14_a15_trigger_elevator_close:bonus.Complete'
            if e.get('native_win_event')!=expected:raise EvidenceError('Missing original completion event')
            progress=70. # Native-valid alternative solutions need not follow an annotated route.
        if game=='baba_is_you':quality=max(0,1-num(e,'native_puzzle_actions',0,integer=True)/1500)
        else:quality=1-num(e,'total_game_seconds',0,600)/600
    elif game=='art_of_rally':
        fraction=num(e,'best_valid_route_fraction',0,1)
        num(e,'game_seconds',0,600+1/60)
        native_seconds=num(e,'native_finish_seconds_including_penalties')
        damaged=flag(e,'terminal_damage')
        if won and (damaged or not flag(e,'native_finish') or native_seconds<=0):raise EvidenceError('Invalid native rally finish')
        progress=70*(1 if won else fraction);quality=max(0,1-native_seconds/600)
        detail={'directed_route_fraction':1 if won else fraction}
    elif game=='spire':
        rooms=rows(e,'rooms');bosses=rows(e,'bosses')
        keys=[];room_points=0.;incomplete_combat=0
        for r in rooms:
            keys.append((num(r,'act',1,3,True),num(r,'row',0,14,True)))
            complete=flag(r,'complete');combat=flag(r,'combat');damage=num(r,'effective_damage_fraction',0,1)
            if not combat and damage!=0:raise EvidenceError('Noncombat room cannot have combat damage')
            if complete:room_points+=1
            elif combat:room_points+=.8*damage;incomplete_combat+=1
        unique(keys,'map row')
        if incomplete_combat>1:raise EvidenceError('Only current unfinished combat may earn partial credit')
        ids=[b.get('id') for b in bosses];unique(ids,'boss slot')
        if set(ids)!={'act1','act2','act3a','act3b'}:raise EvidenceError('Expected four fixed boss slots')
        boss_points=0.;kills=0
        for b in bosses:
            killed=flag(b,'killed');damage=num(b,'effective_damage_fraction',0,1)
            if killed and damage!=1:raise EvidenceError('Boss victory must close its complete phase pool')
            kills+=int(killed);boss_points+=6.25*(.8*damage+.2*int(killed))
        hp=num(e,'hp');maximum=num(e,'max_hp',1)
        if hp>maximum or won and (kills!=4 or hp<=0 ):raise EvidenceError('Invalid A20 completion')
        progress=70 if won else room_points+boss_points;quality=hp/maximum;detail={'rooms':room_points,'bosses':boss_points}
    elif game=='osu':
        maximum=num(e,'full_chart_maximum_base_score',1);earned=num(e,'earned_base_score',0,maximum)
        judged=num(e,'judged_maximum_base_score',0,maximum)
        if earned>judged:raise EvidenceError('Earned score exceeds judged weight')
        finished=flag(e,'native_finished');failed=flag(e,'failed')
        if finished and not failed and not math.isclose(judged,maximum,abs_tol=1e-6):raise EvidenceError('Incomplete full-chart judgement ledger')
        accuracy=earned/maximum
        passed=finished and not failed and accuracy>=.95
        if won!=passed:raise EvidenceError('Pass-95 flag differs from native weighted outcome')
        progress=70*accuracy;quality=max(0,(accuracy-.95)/.05);detail={'effective_full_chart_accuracy':accuracy}
    elif game=='terraria':
        pools=rows(e,'boss_pools');names=[p.get('name') for p in pools];unique(names,'Twins pool')
        if set(names)!={'Retinazer','Spazmatism'}:raise EvidenceError('Expected both task boss pools, including unspawned pools')
        damage=sum(hp_fraction(p) for p in pools);kills=sum(int(flag(p,'killed')) for p in pools)
        hp=num(e,'hp',0,400);elapsed=num(e,'game_seconds',0,540);deaths=num(e,'deaths',0,1,True)
        if won and (kills!=2 or deaths or hp<=0):raise EvidenceError('Invalid one-life Twins victory')
        progress=25*damage+10*kills;quality=.5*hp/400+.5*(1-elapsed/540)
        detail={'boss_damage':25*damage,'boss_kills':10*kills}
    if not 0<=progress<=70+1e-7:raise EvidenceError('Progress exceeds task credit budget')
    completion=20. if won else 0.;quality_points=10*max(0,min(1,quality)) if won else 0.
    return {'protocol':PROTOCOL,'task_id':game_spec['task_id'],'game':game,'won':won,
        'progress_points':round(progress,6),'completion_points':completion,'quality_points':round(quality_points,6),
        'score':round(progress+completion+quality_points,6),'breakdown':detail,
        'scope':'development scoring; full-budget model calibration pending'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--game',required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args()
    print(json.dumps(evaluate(a.game,json.loads(a.evidence.read_text())),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
