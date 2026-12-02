"""Twelve native encounter candidates; finite HP and physical NPC provenance."""
import copy,hashlib,json,math
from pathlib import Path
from .. import scoring_cache
from ..designed_scoring import score as reduce_score,PROTOCOL as DESIGN_PROTOCOL

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;PATH=ROOT/'tasks/terraria/gradient-encounters-v1.json'
PROTOCOL='terraria-gradient-native-lineages-v1'
SCORE_FORMULA='Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.'
TYPES={'slime':[50],'eye':[4],'eater':[13,14,15],'brain':[266,267],'bee':[222],'skeletron':[35],'twins':[125,126],'destroyer':[134],'prime':[127]}
SUMMONS={'slime':560,'eye':43,'eater':70,'brain':1331,'bee':1133,'skeletron':0,'twins':544,'destroyer':556,'prime':557}
SLOTS={'slime':['KingSlime'],'eye':['EyeOfCthulhu'],'eater':['EaterOfWorldsLineage'],'brain':['BrainEncounter'],'bee':['QueenBee'],'skeletron':['SkeletronHead'],'twins':['Retinazer','Spazmatism'],'destroyer':['TheDestroyer'],'prime':['SkeletronPrime']}

def load():return json.loads(scoring_cache.read_text(PATH))
def select(ident):
    rows=[r for r in load()['scenarios'] if ident in (r['scenario'],r['task']['id'])]
    if len(rows)!=1:raise ValueError('Unknown original Terraria encounter')
    return rows[0]
def verify_task(task):
    row=select(task['id'])
    if task!=row['task']:raise ValueError('Changed native Terraria task')
    return row
def fingerprint():
    def compute():
        paths=list(HERE.glob('*.py'))+list(HERE.glob('*.cs'))+[PATH,ROOT/'integrations/designed_scoring.py']
        for row in load()['scenarios']:
            folder=(ROOT/row['task']['fixture']['manifest']).parent
            paths+=list(folder.glob('*'))
        return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(scoring_cache.read_bytes(p)).hexdigest() for p in sorted(paths)},sort_keys=True).encode()).hexdigest()
    return scoring_cache.fingerprint(('terraria-gradient',str(PATH)),compute,roots=(HERE,PATH.parent,ROOT/'tasks/saves/terraria-gradient'),files=(ROOT/'integrations/designed_scoring.py',))
def verify_identity(task,raw):
    row=verify_task(task);expected={'scenario':row['scenario'],'encounter':row['encounter'],'tier':row['tier'],'mode':row['mode'],
         'world_seed':20261014,'entry_validated':True,'summoning_item_type':SUMMONS[row['encounter']]}
    if raw.get('scenario_identity')!=expected or raw.get('difficulty')!=task['entry']['mode'] or raw.get('starting_max_hp')!=row['hp'] or raw.get('collector_version')!='terraria-native-lineages-v4':
        raise ValueError('Wrong native encounter/mode/loadout')
    if raw.get('native_score_protocol')!=PROTOCOL or raw.get('native_score_fingerprint')!=fingerprint() or raw.get('original_assembly_sha256')!=load()['original_assembly_sha256']:
        raise ValueError('Changed original Terraria assembly/scoring stamp')
    if raw.get('diagnostic',False) is not False or raw.get('infrastructure_error') or raw.get('lineage_error'):raise ValueError('Unavailable native encounter evidence')
    return row

def score(task,raw):
    row=verify_identity(task,raw);encounter=row['encounter'];contract=raw['native_contract'];templates=contract['template_hp']
    if row.get('native_contract') is not None and contract!=row['native_contract']:raise ValueError('Changed frozen native encounter denominator')
    expected=set(map(str,TYPES[encounter]))
    if set(templates)!=expected or any(type(v) is not int or v<=0 for v in templates.values()):raise ValueError('Missing native template denominator')
    ticks=raw['ticks_elapsed'];events=raw['encounter_events'];actors={};roots=[];previous_tick=0;pending={}
    if type(ticks) is not int or not 0<=ticks<=task['game_seconds']*60 or not math.isclose(raw['elapsed_game_seconds'],ticks/60,abs_tol=1e-6):raise ValueError('Invalid native time budget')
    if raw.get('paused') is not True or raw.get('remaining_frames')!=0:raise ValueError('Unacknowledged native encounter')
    if [e['seq'] for e in events]!=list(range(1,len(events)+1)) or len(events)!=raw['native_event_seq']:raise ValueError('Incomplete native encounter stream')
    for e in events:
        if type(e['tick']) is not int or not previous_tick<=e['tick']<=ticks:raise ValueError('Invalid native event time')
        previous_tick=e['tick'];p=e['pool'];ident=p['id'];kind=e['kind'];typ=p['type']
        if type(ident) is not int or ident<=0 or typ not in TYPES[encounter] or type(p['hp']) is not int or not 0<=p['hp']<=p['max_hp']:raise ValueError('Invalid native HP pool')
        if kind=='birth':
            if ident in actors or p['killed'] or p['hp']!=p['initial_hp'] or p['hp']!=p['max_hp'] or p['max_hp']!=templates[str(typ)]:raise ValueError('Changed original NPC birth')
            parent=p['parent'];a={**p,'fraction':p['hp']/p['max_hp'],'damage':0.,'birth_type':typ}
            if parent is None:
                if encounter in ('eater','brain') and typ not in (13,266):raise ValueError('Missing native child provenance')
                roots.append(ident)
            elif encounter not in ('eater','brain') or parent not in actors or encounter=='eater' and (actors[parent]['birth_type'] not in (13,14) or typ not in (14,15)) or encounter=='brain' and (actors[parent]['birth_type']!=266 or typ!=267):
                raise ValueError('Unbound native child provenance')
            actors[ident]=a
        else:
            if ident not in actors:raise ValueError('HP/death without native birth')
            a=actors[ident]
            if p['parent']!=a['parent'] or p['initial_hp']!=a['initial_hp'] or p['npc_slot']!=a['npc_slot']:raise ValueError('Native physical pool identity changed')
            if kind=='activity':
                if p['hp']!=a['hp'] or p['max_hp']!=a['max_hp'] or p['killed']!=a['killed'] or type(p['active']) is not bool or p['active']==a['active'] or p['active']:
                    raise ValueError('Invalid native disappearance/reactivation')
                a['active']=p['active']
            elif kind=='transform-before':
                if encounter!='eater' or ident in pending or p['hp']!=a['hp'] or p['max_hp']!=a['max_hp']:raise ValueError('Unbound original transform')
                pending[ident]=dict(p)
            elif kind=='transform-after':
                before=pending.pop(ident,None)
                if before is None or encounter!='eater' or typ not in (13,15) or p['max_hp']!=templates[str(typ)]:raise ValueError('Missing original split transform')
                # Native Transform rescales current life, with integer floor and minimum1.
                if p['hp']!=max(1,before['hp']*p['max_hp']//before['max_hp']):raise ValueError('Transform refreshed native health')
                a.update(type=typ,hp=p['hp'],max_hp=p['max_hp'],fraction=p['hp']/p['max_hp'])
            elif kind in ('health','death'):
                if typ!=a['type'] or p['max_hp']!=a['max_hp'] or a['killed']:raise ValueError('Changed/revived native pool')
                fraction=p['hp']/p['max_hp'];a['damage']+=a['fraction']-fraction;a['fraction']=fraction
                a.update(hp=p['hp'],killed=p['killed'],active=p['active'])
                if kind=='health' and p['killed'] or kind=='death' and (not p['killed'] or p['hp']!=0):raise ValueError('False native death')
            else:raise ValueError('Unknown native encounter event')
    if pending:raise ValueError('Unacknowledged original transformation')
    finals={p['id']:p for p in raw['native_pools']}
    if len(finals)!=len(raw['native_pools']) or set(finals)!=set(actors):raise ValueError('Incomplete native pool snapshot')
    for ident,a in actors.items():
        if any(finals[ident][k]!=a[k] for k in ('type','hp','max_hp','killed','parent','initial_hp','npc_slot','active')):raise ValueError('Final native pool differs from ledger')
    if encounter=='eater':
        counts={13:1,14:contract['eater_bodies'],15:1}
        if contract['eater_bodies']!=70 or len(roots)>1:raise ValueError('Wrong original expert worm denominator/attempt')
    elif encounter=='brain':
        counts={266:1,267:contract['brain_creepers']}
        if contract['brain_creepers']!=20 or len(roots)>1:raise ValueError('Wrong original Creeper denominator/attempt')
    else:
        counts={typ:1 for typ in TYPES[encounter]}
        if len(roots)!=len(actors) or len(roots)>len(counts):raise ValueError('Repeated original boss summon')
    for typ,count in counts.items():
        if sum(a['birth_type']==typ for a in actors.values())>count:raise ValueError('Native births exceed reserved denominator')
    bosses=[]
    if encounter in ('eater','brain'):
        maximum=sum(count*templates[str(typ)] for typ,count in counts.items())
        damage=sum(max(0,min(1,a['damage']))*templates[str(a['birth_type'])] for a in actors.values())
        killed=len(actors)==sum(counts.values()) and all(a['killed'] for a in actors.values())
        bosses=[{'id':SLOTS[encounter][0],'maximum_hp':maximum,'effective_damage_fraction':1. if killed else damage/maximum,'killed':killed}]
    else:
        for typ,name in zip(TYPES[encounter],SLOTS[encounter]):
            rows=[a for a in actors.values() if a['birth_type']==typ];a=rows[0] if rows else None
            bosses.append({'id':name,'maximum_hp':templates[str(typ)],'effective_damage_fraction':1. if a and a['killed'] else max(0,min(1,a['damage'])) if a else 0.,'killed':bool(a and a['killed'])})
    if raw['terminal']!=bool(raw['dead'] or raw['hp']<=0 or ticks==task['game_seconds']*60 or actors and not any(a['active'] and not a['killed'] for a in actors.values()) or raw['won']):
        raise ValueError('Native terminal disagrees with encounter ledger')
    if type(raw['dead']) is not bool or type(raw['won']) is not bool or not 0<=raw['hp']<=row['hp']:raise ValueError('Invalid native player outcome')
    won=all(b['killed'] for b in bosses) and not raw['dead'] and raw['hp']>0
    if raw['won']!=won or won and not raw['terminal']:raise ValueError('Native encounter victory disagrees with finite ledger')
    all_killed=all(b['killed'] for b in bosses)
    reason=('mutual_defeat' if all_killed and (raw['dead'] or raw['hp']<=0) else
            'victory' if won else 'player_death' if raw['dead'] or raw['hp']<=0 else
            'simulation_budget' if ticks==task['game_seconds']*60 else
            'boss_despawn' if raw['terminal'] else 'in_progress')
    if raw.get('termination_reason')!=reason:raise ValueError('Native termination reason disagrees with encounter')
    spec=task['design'];evidence={'protocol':DESIGN_PROTOCOL,'status':'valid','task_id':spec['id'],'identity':spec['native'],
        'bosses':bosses,'won':won,'alive':not raw['dead'] and raw['hp']>0,'conditions_met':won,'game_seconds':raw['elapsed_game_seconds'],
        'termination_reason':reason}
    result=reduce_score(spec,evidence);c=result['components'];result.update(task_id=task['id'],protocol=PROTOCOL,
        progress_points=c['required_health'],completion_points=0,quality_points=0,success=won,termination_reason=reason,
        scope='original native encounter candidate; per-encounter lineage and fixture qualification pending')
    return result,dict(evidence,task_id=task['id'],protocol=PROTOCOL)

def build_scenario(design,base):
    key=design['id'].removeprefix('terraria-').removesuffix('-design-v1');encounter=key.split('-')[0]
    if encounter=='king':encounter='slime'
    mode={'classic':0,'expert':1,'master':2}[design['native']['mode']];tier=design['native']['loadout_id']
    task=copy.deepcopy(base);task.update(id=f'terraria-{key}-gradient-v1',base_task_id=base['id'],title=design['title'],
        difficulty=design['demand_hypothesis'],difficulty_reason=design['selection_reason'],entry={**design['native'],'difficulty':design['native']['mode'],'loadout':tier,'version':'1.4.5.6'},
        objective='Defeat the original '+design['title']+' in one life, using the fixed native '+tier+' loadout. '+('Interact with the original Old Man and choose Curse; slot2 is empty. ' if encounter=='skeletron' else 'Slot2 holds the original summon item. ')+
        'Slot1 is the ranged weapon, slot3 healing, slots4–6 buffs. Use native movement, aiming, item cooldowns and biome rules. Score:100 times net required HP consumed / frozen total required HP. No kill, survival or speed bonus; optional limbs and summons are unscored.',
        fixture={'type':'native_save','manifest':f'tasks/saves/terraria-gradient/{key}/manifest.json','required':['player.plr','world.wld']},
        score=design['scoring']['formula'],scoring_protocol=PROTOCOL,design=copy.deepcopy(design),qualification='integration_candidate; full encounter qualification pending',**design['budget'])
    return {'scenario':key,'encounter':encounter,'tier':tier,'mode':mode,'hp':design['start']['loadout']['hp'],
            'summoning_item_type':SUMMONS[encounter],'summoning_item_name':design['native']['summoning_item'],'task':task}
