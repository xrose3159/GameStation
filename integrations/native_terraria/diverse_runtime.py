"""Native diverse Terraria candidates. Admission requires archived GUI qualification."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from integrations import scoring_cache
ROOT=Path(__file__).resolve().parents[2]
PATH=ROOT/'tasks/terraria/diverse-runtime-v1.json'
PROTOCOL='terraria-diverse-native-v1'
def load(): return json.loads(scoring_cache.read_text(PATH))
def select(ident):
    rows=[r for r in load()['scenarios'] if ident in (r['scenario'],r['task']['id'])]
    if len(rows)!=1: raise ValueError('Unknown native Terraria diverse task: '+ident)
    return rows[0]
def fingerprint():
    here=Path(__file__).parent
    manifests=[ROOT/r['task']['fixture']['manifest'] for r in load()['scenarios']]
    def compute():
        paths=sorted(here.glob('*.py'))+sorted(here.glob('*.cs'))+[PATH]+manifests
        return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(scoring_cache.read_bytes(p)).hexdigest() for p in paths if p.exists()},sort_keys=True).encode()).hexdigest()
    # Manifest hashes bind the surveyed world/player files; suite.fixture_check
    # independently verifies all file bytes before cloning a runtime episode.
    return scoring_cache.fingerprint(('terraria-diverse',str(PATH)),compute,
        roots=(here,PATH.parent,ROOT/'tasks/saves/terraria-diverse'))
def verify_identity(task,raw):
    row=select(task['id'])
    if row['task']!=task:raise ValueError('Changed diverse task specification')
    if raw.get('scenario_identity')!={'scenario':row['scenario'],'kind':row['kind'],'entry_validated':True}:raise ValueError('Wrong diverse native fixture')
    if raw.get('native_score_protocol')!=PROTOCOL or raw.get('native_score_fingerprint')!=fingerprint():raise ValueError('Changed diverse scoring implementation')
    if raw.get('original_assembly_sha256')!=load()['original_assembly_sha256']:raise ValueError('Changed original Terraria assembly')
    collector='terraria-cave-exploration-events-v2' if row['kind']=='cave_exploration' else 'terraria-diverse-events-v3'
    if raw.get('collector_version')!=collector:raise ValueError('Changed native event collector')
    if raw.get('error') or raw.get('infrastructure_error') or raw.get('diagnostic',False):raise ValueError('Unavailable native evidence')
    return row


def verify_task(task):
    row=select(task['id'])
    if row['task']!=task:raise ValueError('Changed diverse task specification')
    return row


def _integer(value,low=0,high=10**9):
    if type(value) is not int or not low<=value<=high:raise ValueError('Invalid integer native evidence')
    return value


def _flag(value):
    if type(value) is not bool:raise ValueError('Invalid boolean native evidence')
    return value


def reduce_native(kind,raw,budget_ticks):
    """Reduce a complete acknowledged native ledger; never ingest agent claims.

    This is also the isolated entry point for counterexample tests. Runtime
    callers must verify the task, original assembly and collector fingerprint.
    """
    if raw.get('unavailable') or raw.get('error') or raw.get('infrastructure_error') or raw.get('diagnostic',False):
        raise ValueError('Native episode unavailable: '+str(raw.get('unavailable') or raw.get('error')))
    ticks=_integer(raw['ticks_elapsed'],0,budget_ticks)
    if raw['paused'] is not True or raw['remaining_frames']!=0 or raw['presented_ticks']!=ticks or not math.isclose(raw['elapsed_game_seconds'],ticks/60,abs_tol=1e-6):
        raise ValueError('Unacknowledged native simulation window')
    events=raw['native_events'];last=0;deaths=0;dead=False
    allowed={'death','respawn','natural_gold_mined','natural_crystal_mined','craft','life_crystal_use',
             'spelunker_buff','gold_pickup','valid_cast','fish_caught','quest_interaction','shop_purchase','teleport',
             'wiring_revision','switch_pulse','invasion_start','invasion_finished','eye_birth','eye_death','tile_placed','sign_opened'}
    if kind=='cave_exploration':allowed.add('cave_sign_opened')
    if not isinstance(events,list) or len(events)!=_integer(raw['native_event_seq']):raise ValueError('Incomplete native event ledger')
    for seq,event in enumerate(events,1):
        if _integer(event['seq'],1)!=seq or event['kind'] not in allowed:raise ValueError('Unknown or reordered native event')
        last=_integer(event['tick'],last,ticks)
        if not isinstance(event['data'],dict):raise ValueError('Invalid native event data')
        if event['kind']=='death':
            if dead:raise ValueError('Duplicate death')
            dead=True;deaths+=1
            if event['data']['count']!=deaths:raise ValueError('Changed cumulative death count')
        if event['kind']=='respawn':
            if not dead or event['data']['count']!=deaths:raise ValueError('Unbound respawn')
            dead=False
    if _integer(raw['deaths'])!=deaths or _flag(raw['dead'])!=dead:raise ValueError('Death policy disagrees with native history')
    facts=raw['native_facts'];inventory=facts['inventory']
    def held(typ,hotbar=False):return any(i['type']==typ and _integer(i['stack'])>0 and (not hotbar or _integer(i['slot'])<10) for i in inventory)
    def possessed(typ):
        # Equipped/vanity accessories and an item held by the cursor remain
        # player-owned. Chests, sold items and world drops do not.
        return (held(typ) or any(i['type']==typ and _integer(i['stack'])>0 for i in facts['armor'])
                or facts['mouse_item']['type']==typ and _integer(facts['mouse_item']['stack'])>0)
    def rows(name):return [dict(e['data'],event_id=str(e['seq'])) for e in events if e['kind']==name]
    components={};won=False
    if kind=='housing':
        rooms=facts['rooms'];ids=[r['room_id'] for r in rooms]
        if len(ids)!=len(set(ids)):raise ValueError('Duplicate native rooms')
        rooms=[r for r in rooms if _flag(r['valid_now']) and _flag(r['new_since_entry']) and _flag(r['in_camp'])]
        residents=[r['resident'] for r in rooms if r['resident'] in ('Guide','Merchant') and _flag(r['resident_alive']) and _flag(r['assigned_now'])]
        if len(residents)!=len(set(residents)):raise ValueError('Duplicate assigned resident')
        components={'valid_new_houses':25*min(2,len(rooms)),'assigned_residents':25*len(residents)};won=len(rooms)>=2 and len(residents)==2
    elif kind=='gold_sword':
        tiles=[r['tile'] for r in rows('natural_gold_mined')]
        if len(tiles)!=len(set(tiles)):raise ValueError('Repeated natural tile credit')
        # Ore counts once it is both broken from a surveyed natural tile and
        # picked up into the player's inventory; broken-but-dropped ore is not mined.
        mined=0;picked=0;ore=0;bars=0;sword=False;available_ore=0;available_bars=0
        for e in events:
            d=e['data']
            if e['kind'] in ('natural_gold_mined','gold_pickup'):
                if e['kind']=='natural_gold_mined':mined+=1
                else:picked+=_integer(d['quantity'],1)
                gained=min(mined,picked)-ore;ore+=gained;available_ore+=gained
            if e['kind']=='craft':
                quantity=_integer(d['quantity'],1)
                if d['recipe']==19:
                    eligible=min(quantity,available_ore//4);available_ore-=4*eligible;available_bars+=eligible;bars+=eligible
                elif d['recipe']==3520 and available_bars>=8:
                    available_bars-=8;sword=True
        # These are ordered production stages with a conserved material budget,
        # not per-Item object taint tracking. Admission records this distinction.
        sword=sword and held(3520,True)
        components={'mining':25*min(1,ore/32),'smelting':25*min(1,bars/8),'crafted_hotbar_sword':50*int(sword)};won=ore>=32 and bars>=8 and sword
    elif kind=='life_crystals':
        if facts['initial_hp']!=100:raise ValueError('Wrong permanent HP baseline')
        sources=[];consumed=set();growth=0;last_hp=100
        for e in events:
            if e['kind']=='natural_crystal_mined':
                if e['data']['tile'] in sources:raise ValueError('Repeated native crystal object')
                sources.append(e['data']['tile'])
            if e['kind']=='life_crystal_use':
                hp=_integer(e['data']['permanent_hp'],100,400)
                if hp!=last_hp+20:raise ValueError('Non-native permanent HP increment')
                last_hp=hp
                if len(consumed)<len(sources):consumed.add(sources[len(consumed)]);growth+=20
        permanent=_integer(facts['permanent_hp'],100,400)
        if permanent!=last_hp:raise ValueError('Unobserved permanent HP change')
        components={'permanent_growth':100*min(1,growth/60)};won=growth>=60
    elif kind=='cave_exploration':
        from .cave_scoring import grade
        # The single registered cave version supplies both the goal and its weights.
        cave=next(r for r in load()['scenarios'] if r['kind']=='cave_exploration')
        arrived,won=grade(raw,cave['goal_contract']);weights=cave['task']['score_components']
        components={'camp_arrival':weights['camp_arrival']*int(arrived),'original_sign_confirmation':weights['original_sign_confirmation']*int(won)}
    elif kind=='traversal':
        # Survey gates are native spatial regions. Paths may bypass any gate.
        stage=_integer(facts['traversal_stage'],0,3)
        pos=facts['position_tiles'];target=facts['target'];at=math.dist(pos,target)<=6
        interacted=any(math.dist([r['x'],r['y']],target)<=4 for r in rows('sign_opened'))
        won=not dead and at and interacted;components={'spatial_progress':100 if won else 25*stage}
    elif kind=='spelunker':
        # Native crafting already requires a placed bottle station, so the station
        # earns no separate credit. Underground means below the native rock layer.
        crafts=rows('craft');crafted=any(r['recipe']==296 and _integer(r['quantity'],1)>0 for r in crafts)
        craft_seq=min((int(r['event_id']) for r in crafts if r['recipe']==296),default=10**12)
        used=any(_flag(r['underground']) and int(r['event_id'])>craft_seq for r in rows('spelunker_buff'))
        components={'crafting':75*int(crafted),'underground_use':25*int(used)};won=crafted and used
    elif kind=='angler':
        if facts['day_count']!=0 or facts['quest']!=facts['initial_quest']:raise ValueError('Daily quest rollover')
        casts=rows('valid_cast')
        # Any water meeting the original FishingContext quest, size and depth
        # facts counts; the authored camp pool is a convenience, not required.
        water=any(r['quest']==facts['initial_quest']
                  and _integer(r['native_water_tiles'],75)>=_integer(r['native_water_needed'],75)
                  and _integer(r['native_height_level'],0,4)==1
                  and r['native_quest_fish']==facts['quest_item'] for r in casts)
        caught=any(r['item']==facts['quest_item'] and r['quest']==facts['initial_quest'] for r in rows('fish_caught'))
        delivered=any(r['quest']==facts['initial_quest'] and _flag(r['finished']) and r['count']==facts['initial_quest_count']+1 and r['fish_remaining']==0 for r in rows('quest_interaction'))
        if caught and not water or delivered and (not caught or facts['quest_count_delta']!=1):raise ValueError('Quest lacks cast/catch/delivery provenance')
        won=delivered;components={'quest_progress':100 if delivered else 75 if caught else 25 if water else 0}
    elif kind=='goblin_services':
        housed=_flag(facts['goblin']['goblin_housed']);bought=any(r['item']==128 and r['npc']==107 and _integer(r['quantity'],1)>0 for r in rows('shop_purchase')) and possessed(128)
        components={'housing':50*int(housed),'rocket_boots_purchase':50*int(bought)};won=housed and bought
    elif kind=='happiness':
        g=facts['goblin'];initial=g['initial'];now=g['current']
        if type(initial) not in (int,float) or not math.isfinite(initial) or initial<=.75:raise ValueError('Happiness baseline already optimal or invalid')
        housed=_flag(g['goblin_housed'])
        complete=all(_flag(g[k]) for k in ('goblin_housed','neighbors_housed','underground_home','interaction_underground','shop_confirmed'))
        if type(now) not in (int,float) or not math.isfinite(now) or (housed and not .75-1e-6<=now<=2):raise ValueError('Invalid native happiness price')
        # Progress measures actual, freshly computed happiness. Full layout
        # constraints and the original shop confirmation govern success only.
        value=100*max(0,min(1,(initial-now)/(initial-.75))) if housed else 0
        components={'happiness_improvement':value};won=complete and now<=.750001
    elif kind=='pylons':
        forest=[p for p in facts['pylons'] if p['type']==0 and _flag(p['valid'])];desert=[p for p in facts['pylons'] if p['type']==5 and _flag(p['valid'])]
        outbound=False;returned=False
        def near(pos,endpoints):return any(math.dist(pos,[p['x'],p['y']])<=12 for p in endpoints)
        for e in rows('teleport'):
            if e['style']!=9:continue
            if near(e['from'],forest) and near(e['to'],desert):outbound=True
            elif outbound and near(e['from'],desert) and near(e['to'],forest):returned=True
        components={'forest_endpoint':25*int(bool(forest)),'desert_endpoint':25*int(bool(desert)),
                    'outbound':25*int(bool(forest and desert and outbound)),'return':25*int(bool(forest and desert and returned))};won=all(v==25 for v in components.values())
    elif kind=='wiring':
        revision=_integer(facts['wire_revision']);outputs=set();previous=None
        for p in rows('switch_pulse'):
            if _integer(p['revision'])!=revision:continue
            before=p['before'];after=p['after']
            if len(before)!=2 or len(after)!=2:raise ValueError('Incomplete native lights')
            before=tuple(map(_flag,before));after=tuple(map(_flag,after))
            if previous is not None and before!=previous:outputs.clear()
            if p['source'] not in ('switch_A','switch_B'):outputs.clear();previous=None;continue
            index=0 if p['source']=='switch_A' else 1
            if after[index]!=before[index] and after[1-index]==before[1-index]:outputs.add(after)
            else:outputs.clear()
            previous=after
        if previous is not None and tuple(map(_flag,facts['lights']))!=previous:outputs.clear()
        components={'independent_truth_table':25*len(outputs)};won=len(outputs)==4
    elif kind=='invasion':
        started=_flag(facts['invasion_started']);finished=_flag(facts['invasion_finished']);births=rows('invasion_start')
        if len(births)!=int(started):raise ValueError('Repeated or unbound native invasion')
        maximum=_integer(facts['invasion_max'],1 if started else 0);remaining=_integer(facts['invasion_remaining'],0,maximum)
        if started and births[0]['size']!=maximum or finished and (not started or remaining!=0 or len(rows('invasion_finished'))!=1):raise ValueError('Invalid native invasion denominator/outcome')
        components={'native_invasion_progress':100*(maximum-remaining)/maximum if started else 0};won=finished
    elif kind=='eye':
        maximum=_integer(facts['eye_max'],1);remaining=_integer(facts['eye_remaining'],0,maximum)
        started=_flag(facts['eye_summoned']);killed=_flag(facts['eye_killed'])
        births=rows('eye_birth')
        if started and (len(births)!=1 or births[0]['maximum']!=maximum or births[0]['hp']!=maximum):raise ValueError('Changed frozen native Eye denominator')
        if len(rows('eye_birth'))!=int(started) or len(rows('eye_death'))!=int(killed) or not started and remaining!=maximum or killed and (not started or remaining!=0):raise ValueError('Invalid original Eye encounter history')
        if deaths>1 or deaths and not dead:raise ValueError('Eye task continued after first death')
        components={'required_net_hp':100*(maximum-remaining)/maximum};won=killed and not dead and raw.get('hp',1)>0
    else:raise ValueError('Unsupported diverse native family')
    value=sum(components.values())
    if not math.isfinite(value) or not 0<=value<=100:raise ValueError('Invalid native score range')
    return {'score':round(value,6),'won':bool(won),'success':bool(won),'components':{k:round(v,6) for k,v in components.items()}}


def score(task,raw):
    row=verify_identity(task,raw)
    result=reduce_native(row['kind'],raw,task['game_seconds']*60)
    result.update(protocol=PROTOCOL,task_id=task['id'],game='terraria',progress_points=result['score'],completion_points=0,quality_points=0,
                  runtime_qualified=False,scope='Executable native draft; full GUI reference qualification and budget calibration recorded separately.')
    if row['kind']=='cave_exploration':
        result.update(progress_points=result['components']['camp_arrival'],completion_points=result['components']['original_sign_confirmation'])
    result['termination_reason']=('mutual_defeat' if row['kind']=='eye' and raw['native_facts']['eye_killed'] and (raw['dead'] or raw['hp']<=0) else
        'victory' if result['success'] else 'player_death' if row['kind']=='eye' and (raw['dead'] or raw['hp']<=0) else
        'boss_despawn' if row['kind']=='eye' and raw['terminal'] and raw['ticks_elapsed']<task['game_seconds']*60 else
        'simulation_budget' if raw['ticks_elapsed']==task['game_seconds']*60 else 'in_progress')
    return result,{'protocol':PROTOCOL,'task_id':task['id'],'native_event_seq':raw['native_event_seq'],'components':result['components'],'ticks_elapsed':raw['ticks_elapsed']}
