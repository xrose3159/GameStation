"""Original wave lineages: fixed unspawned denominators and net current HP."""
from collections import Counter
import math
from .scoring import require,number,values

BOSSES={6:'eb_efreeti',11:'eb_gorilla',15:'eb_umbra',18:'eb_leviathan',21:'eb_dracula'}


def spawn_sequence(spawn):
    count=number(spawn['max'],'spawn count')
    require(int(count)==count,'Nonintegral native spawn count')
    same=spawn.get('max_same',0);aux=spawn.get('creep_aux')
    # This is the original spawner's deterministic alternation, not randomness.
    for i in range(int(count)):
        yield aux if aux and same>0 and (i//same)%2 else spawn['creep']


def continuation(template,templates):
    ds=template.get('death_spawns') or {}
    child=ds.get('name')
    if child in templates:
        quantity=ds['quantity']
        require(type(quantity) is int and quantity>0,'Invalid native death continuation count')
        return child,quantity
    return None,0


def full_hp(name,templates):
    t=templates[name];hp=number(t['health']['hp_max'],'template HP',1)
    child,n=continuation(t,templates)
    require(child!=name,'Recursive native death continuation')
    if child:hp+=n*number(templates[child]['health']['hp_max'],'continuation HP',1)
    if name=='enemy_lycan':
        require(t['moon']['transform_name']=='enemy_lycan_werewolf','Changed native lycan form')
        hp=number(templates['enemy_lycan_werewolf']['health']['hp_max'],'lycan full HP',1)
    return hp


def native_budget(contract):
    templates=contract['templates'];groups=contract['groups']
    expected=Counter();wave_hp=Counter()
    for gid,group in groups.items():
        for wave in values(group['waves']):
            for spawn in values(wave['spawns']):
                require(not spawn.get('spawn_data'),'Unbound original spawn-data transformation')
                for name in spawn_sequence(spawn):
                    expected[(int(gid),wave['path_index'],name)]+=1
                    wave_hp[int(gid)]+=full_hp(name,templates)
    require(set(wave_hp)=={int(k) for k in groups} and min(wave_hp.values())>0,'Empty wave denominator')
    return expected,wave_hp


def evaluate(contract,initial,final,events):
    require(initial['episode']==final['episode'],'One attempt only; restart cannot be scored')
    require(final['remaining']==0 and not final['boot'],'Unacknowledged native boundary')
    require([e['seq'] for e in events]==list(range(1,len(events)+1)) and len(events)==final['event_seq'],'Incomplete native event stream')
    require(initial['state']['wave_group_number']==0 and initial['state']['lives']==20,'Changed initial defense')
    require(type(contract['difficulty']) is int and contract['difficulty'] in (2,3) and contract['mode']==1,'Unsupported native campaign difficulty')
    for k,v in [('level_idx',contract['level']),('level_mode',1),('level_difficulty',contract['difficulty'])]:
        require(initial['state'][k]==v and final['state'][k]==v,'Native scenario identity changed')
    templates=contract['templates'];expected,wave_hp=native_budget(contract)
    observed=Counter();actors={};roots=[];damage_ids=set();leaks=0;ledger_lives=20
    boss_name=BOSSES.get(contract['level']);boss_births=[];boss_dead=False
    for event in events:
        if event['episode']!=final['episode']:continue
        data=event['data'];kind=event['kind']
        if kind=='native-twister-picked':
            entity=data['entity'];a=actors.get(str(entity['id']));transfer=data['transfer']
            require(a is not None and not a['killed'] and not a['leaked'] and not entity['health']['dead'] and
                    math.isclose(a['hp'],entity['health']['hp'],abs_tol=1e-6) and
                    transfer.get('kind')=='native-twister-transfer','Invalid native twister pickup')
            a['twister_pickup']=transfer
        if kind=='entity-inserted' and data.get('enemy'):
            key=str(data['id']);origin=data.get('origin') or {};name=data['template_name']
            hp=number(data['health']['hp'],'initial HP');maximum=number(data['health']['hp_max'],'initial max HP',1)
            if key in actors:
                a=actors[key];transfer=data.get('transfer') or {}
                require(a['transfer'] and data.get('previous_pool_id')==a['pool_id'] and
                        transfer.get('kind')==a['transfer']['kind'] and transfer.get('tunnel_id')==a['transfer']['tunnel_id'],
                        'Enemy reinsertion without native transfer lineage')
                require(a['hp']==hp and a['maximum']==maximum and a['name']==name,'Transfer changed native health')
                require(not a['leaked'] and not a['killed'] and not data['health']['dead'],'Dead/leaked pool cannot return')
                a.update(pool_id=data['pool_id'],transfer=None,removed=False);continue
            root=None
            if origin.get('kind')=='native-wave-spawner':
                identity=(origin['group'],origin['path_index'],name);observed[identity]+=1
                require(observed[identity]<=expected[identity],'More wave births than original denominator')
                require(maximum==templates[name]['health']['hp_max'],'Wrong wave birth health')
                child,n=continuation(templates[name],templates)
                root={'group':origin['group'],'name':name,'budget':full_hp(name,templates),
                      'actors':[],'child':child,'count':n,'children':0,'transformed':False}
                roots.append(root)
            elif origin.get('kind')=='native-death-continuation':
                parent=actors.get(str(origin['parent_id']))
                require(parent is not None and parent['name']==origin['parent_template'],'Missing native parent')
                root=parent['root']
                if root:
                    require(root['child']==name and root['count']==origin['quantity'] and root['children']<root['count'],'Unexpected native death continuation')
                    root['children']+=1
                    require(maximum==templates[name]['health']['hp_max'],'Wrong native continuation HP')
            elif origin.get('kind')=='native-lycan-transform':
                parent=actors.get(str(origin['parent_id']))
                require(parent is not None and parent['name']=='enemy_lycan' and name=='enemy_lycan_werewolf','Wrong lycan provenance')
                root=parent['root']
                if root:
                    require(not root['transformed'],'Duplicate native lycan transformation');root['transformed']=True
                    require(hp==origin['spawn_hp'] and maximum==origin['spawn_hp_max'] and
                            maximum==templates[name]['health']['hp_max'],'Changed transformed native HP')
                    parent['superseded']=True
            if name==boss_name:boss_births.append(key);require(len(boss_births)==1,'Repeated native boss attempt')
            a={'name':name,'hp':hp,'initial_hp':hp,'maximum':maximum,'root':root,'killed':False,
               'leaked':False,'removed':False,'superseded':False,'transfer':None,'pool_id':data.get('pool_id')}
            actors[key]=a
            if root:root['actors'].append(a)
        if kind=='enemy-health-step':
            for hit in data['damage']:
                require(hit['id'] not in damage_ids,'Duplicate native damage object');damage_ids.add(hit['id'])
        if kind=='enemy-health-tick':
            for key,change in data['entities'].items():
                require(key in actors,'Health change without native birth');a=actors[key];b=change['before'];n=change['after']
                require(math.isclose(a['hp'],b['hp'],abs_tol=1e-6) and a['maximum']==b['hp_max'],'Gap in native HP ledger')
                require(b['template_name']==n['template_name']==a['name'],'Unbound in-place native transform')
                if n['hp_max']!=b['hp_max']:
                    if a['name'] in ('enemy_cannibal','enemy_ghoul','enemy_cannibal_volcano'):
                        rule=templates[a['name']]['cannibalize']
                        require(n['hp_max']==b['hp_max']+rule['extra_hp'] and b['hp_max']<rule['max_hp'],'Invalid cannibal health growth')
                    else:require(a['name']=='eb_umbra','Unexpected native health maximum change')
                if b['dead'] and not n['dead']:
                    twister=a.get('twister_pickup')
                    require(a['name'] in ('eb_dracula','eb_umbra','enemy_umbra_piece') or
                            twister and twister==a['transfer'] and a['hp']==n['hp'] and a['maximum']==n['hp_max'],
                            'Unbound native revival')
                    a['killed']=False;a['revived']=True
                a.update(hp=number(n['hp'],'remaining HP'),maximum=number(n['hp_max'],'remaining max HP',1))
                require(a['hp']<=a['maximum'],'Health exceeds native maximum')
        if kind in ('entity-killed','boss-killed') and data.get('1',{}).get('enemy'):
            key=str(data['1']['id']);require(key in actors,'Missing killed native actor')
            actors[key]['killed']=True
            if kind=='boss-killed' and actors[key]['name']==boss_name:boss_dead=True
        if kind in ('enemy-reached-goal','enemy-removal-requested'):
            entity=data['1'] if kind=='enemy-reached-goal' else data;key=str(entity['id'])
            require(key in actors,'Missing removed native actor');a=actors[key]
            require(math.isclose(a['hp'],entity['health']['hp'],abs_tol=1e-6),'Removal contradicts health ledger')
            if kind=='enemy-removal-requested':
                transfer=data.get('transfer') or None
                if transfer:
                    require(transfer.get('kind') in ('native-tunnel-transfer','native-twister-transfer') and
                            not a['leaked'] and not a['killed'] and data.get('pool_id')==a['pool_id'] and
                            (not entity['health']['dead'] or transfer.get('kind')=='native-twister-transfer' and a.get('twister_pickup')==transfer),
                            'Invalid native displacement lineage')
                a.update(removed=True,transfer=transfer)
            else:
                require(not a['leaked'],'Duplicate native leak');a['leaked']=True;leaks+=1
                ledger_lives=max(0,ledger_lives-number(entity['enemy']['lives_cost'],'leak cost'))
    require(ledger_lives==final['state']['lives'],'Life ledger differs from native game')
    for key,a in actors.items():
        entity=final['entities'].get(key)
        if entity is not None:
            require(math.isclose(a['hp'],entity['health']['hp'],abs_tol=1e-6) and a['maximum']==entity['health']['hp_max'],
                    'Final native health disagrees with ledger')
        else:require(a['removed'] or a['killed'] or a['leaked'] or a['superseded'],'Native actor disappeared without lineage')
    group_damage=Counter()
    for root in roots:
        credit=0.
        for a in root['actors']:
            if a['superseded']:continue
            credit+=max(0,a['initial_hp']-a['hp'])
        # Transformation adds fixed native extra HP, already reserved from start.
        if root['name']=='enemy_lycan' and root['transformed']:
            first=root['actors'][0];second=root['actors'][1]
            credit=max(0,first['initial_hp']-(second['hp']-(second['maximum']-first['maximum'])))
        # Unspawned continuation mass remains reserved until its original native
        # death lineage closes. Parent removal alone is only a death animation,
        # and cannot prove a disintegrate/eat skip of the remaining child phases.
        all_dead=all(a['killed'] and not a['leaked'] for a in root['actors'] if not a['superseded'])
        if all_dead and (not root['child'] or root['children']==root['count']):credit=root['budget']
        group_damage[root['group']]+=min(root['budget'],credit)
    waves=[{'id':str(g),'effective_damage_fraction':min(1,group_damage[g]/wave_hp[g])} for g in sorted(wave_hp)]
    terminal=final.get('terminal');require(terminal in (None,'game-defeat','game-victory'),'Unknown native outcome')
    won=terminal=='game-victory'
    if terminal=='game-defeat':require(final['state']['lives']==0,'Invalid native defeat')
    if won:require(final['state']['lives']>0 and final['state']['waves_finished'] is True and observed==expected,'Invalid native victory')
    bosses=[]
    if boss_name:
        rows=[b for b in final['bosses'] if b['template_name']==boss_name]
        require(len(rows)<=1,'Duplicate native boss snapshot')
        d=0.;k=boss_dead or won
        if k:d=1.
        elif rows:
            b=rows[0];maximum=templates[boss_name]['health']['hp_max'];hp=b['health']['hp']
            actor=actors.get(str(b['id']))
            require(actor is not None and actor['hp']==hp and actor['maximum']==b['health']['hp_max'],
                    'Boss snapshot differs from native health ledger')
            if boss_name=='eb_dracula':d=((maximum if b.get('phase') in ('angry','dead') else 0)+max(0,maximum-hp))/(2*maximum)
            elif boss_name=='eb_umbra':
                require(all(x in b for x in ('death_cycles','pieces_alive','is_in_pieces','hp_per_piece')),'Missing original Umbra coroutine phase state')
                piece_hp=templates['enemy_umbra_piece']['health']['hp_max']
                if b['death_cycles']==0:d=max(0,maximum-hp)/(maximum+10*piece_hp)
                else:
                    if b['is_in_pieces']:
                        pieces=b['pieces'];returned=b.get('pieces_returned',[])
                        remaining=len(returned)*piece_hp+sum(piece_hp if p.get('recovered') or p.get('call_back') else p['hp'] for p in pieces if not p['dead'])
                    else:remaining=b['pieces_alive']*piece_hp*min(1,hp/b['health']['hp_max'])
                    d=(maximum+max(0,10*piece_hp-remaining))/(maximum+10*piece_hp)
            else:d=max(0,maximum-hp)/maximum
        elif boss_births and actors[boss_births[0]]['leaked']:
            # A boss leaving through the goal line has no final snapshot; its ledger HP
            # is the last native value. Dracula's second phase is a native revival;
            # Umbra's piece state is gone, so only its body damage is credited.
            a=actors[boss_births[0]];maximum=templates[boss_name]['health']['hp_max'];damage=max(0,maximum-a['hp'])
            if boss_name=='eb_dracula':d=((maximum if a.get('revived') else 0)+damage)/(2*maximum)
            elif boss_name=='eb_umbra':d=damage/(maximum+10*templates['enemy_umbra_piece']['health']['hp_max'])
            else:d=damage/maximum
        elif boss_births:require(boss_dead,'Boss disappearance needs explicit native defeat')
        bosses=[{'id':boss_name,'effective_damage_fraction':min(1,d),'killed':k}]
    return {'waves':waves,'bosses':bosses,'won':won,'lives':final['state']['lives'],
            'wave_hp':dict(wave_hp),'group_net_hp':dict(group_damage),'leaks':leaks}
