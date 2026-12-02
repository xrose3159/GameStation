"""451c solution-stage evidence. Current resources and causal receipts stay separate.

No sequence comparison, optimistic flood fill or union across undo branches.
Near-win credit uses a semantic state certificate with a physically replayed
ordinary-win suffix. Certificates ignore runtime IDs and irrelevant directions.
"""
import copy,hashlib,json
from pathlib import Path
from .gradient_facts import ANCHORS,at,controlled,same_layer

CERTIFICATES=Path(__file__).resolve().parents[2]/'tasks/baba/stage-certificates-v2.json'

def signature(b,rules):
    def unit(u):
        p=sorted(u['props']);d=u.get('direction') if set(p)&{'move','shift','up','down','left','right','fall'} else None
        return [u['name'],u['x'],u['y'],p,d]
    rows=sorted([unit(u) for u in b.values()],key=lambda x:json.dumps(x))
    rs=sorted([[r['subject'],r['verb'],r['object'],bool(r.get('level_active')),sorted([unit(b[i]) for i in r.get('units') or [] if i in b],key=lambda x:json.dumps(x))] for r in rules],key=lambda x:json.dumps(x))
    return hashlib.sha256(json.dumps([rows,rs],sort_keys=True,separators=(',',':')).encode()).hexdigest()

def initialize(key,b,width,height):
    n,x,y,gn,gx,gy,_=ANCHORS[key]
    if not any(u['name']==n and at(u)==(x,y) for u in b.values()) or not any(u['name']==gn and at(u)==(gx,gy) for u in b.values()):raise ValueError('Original stage anchors changed')
    return {'initial':b,'lineage':{i:{i} for i in b},'history':{},'proofs':{},'flags':{},'machine':{},'steps':0}

def effects(key,parent,b,previous,events,width,height,rules,ident,ready=False):
    s=copy.deepcopy({k:v for k,v in parent.items() if k!='initial'});s['initial']=parent['initial'];s['steps']+=1
    initial=s['initial'];hist=s['history'];proof=s['proofs'];line=s['lineage'];facts={}
    for e in events:
        if e['kind']=='transform':
            if type(e.get('created')) is not int or e['id'] not in line:raise ValueError('Unproven native transform parent')
            # Multiple descendants may share a parent; never overwrite origin.
            line[e['created']]=set(line[e['id']])
        elif e['kind']=='has':
            if e.get('created') in b and e['id'] in line:line[e['created']]=set(line[e['id']])
    def origins(name):return {i for i,u in initial.items() if u['name']==name}
    def original(name,pos=None):
        rows=[i for i,u in initial.items() if u['name']==name and (pos is None or at(u)==pos)]
        if len(rows)!=1:raise ValueError('Ambiguous original stage object '+name)
        return rows[0]
    def descendants(ids,name=None):return [u for i,u in b.items() if line.get(i,{i})&set(ids) and (name is None or u['name']==name)]
    def has(u,p):return p in u['props']
    def rule(subject,verb,obj,unit=None):
        return any(r['subject']==subject and r['verb']==verb and r['object']==obj and (r.get('level_active') if subject=='level' else unit in (r.get('units') or []) if unit is not None else bool(r.get('units'))) for r in rules)
    you=controlled(b);alive=bool(you)
    def pushed(i):return any(e['kind']=='push' and e['id']==i and i in b and at(b[i])!=(e['x'],e['y']) for e in events)
    def cause(i,kinds):return next((e for e in events if e['id']==i and e['kind'] in kinds and i not in b),None)
    def remember(name,condition,data=None):
        if condition and alive:
            hist[name]=data if data is not None else True;proof.setdefault(name,{'state_id':str(ident),'event_ids':[e['id'] for e in events]})
        return bool(hist.get(name))
    def current(name,condition):
        facts[name]=bool(condition and alive)
        if facts[name]:proof[name]={'state_id':str(ident),'kind':'current_native_state'}
    def past(name,condition=False,data=None):facts[name]=remember(name,condition,data)
    def ready_fact(name):current(name,ready)
    # Logical stages are evaluated together; dependencies are enforced by reducer.
    if key=='off-limits':
        walls=descendants(origins('wall'));changed=any(pushed(i) for i in origins('text_wall')|origins('text_stop')|origins('text_is'))
        past('open_wall_rule',changed and walls and all(not has(u,'stop') for u in walls))
        current('remote_control_created',hist.get('open_wall_rule') and any(u['x']>=17 and line.get(u['id'],{u['id']})&origins('wall') for u in you))
        ready_fact('remote_win_ready')
    elif key=='tiny-pond':
        waters={i for i,u in initial.items() if u['name']=='water' and 10<=u['x']<=14 and 6<=u['y']<=9}
        open_you=[u for u in you if has(u,'open') and 'safe' not in u['props'] and 'float' not in u['props']]
        # Verified clear staging apron below the locked pond; survival is a second
        # distinct controlled actor, not the same entity counted twice.
        prepared=len(open_you)>=2 and any(10<=u['x']<=14 and 10<=u['y']<=13 for u in open_you) and any(i in b and has(b[i],'shut') for i in waters)
        opened=[e for e in events if e['id'] in waters and e['kind']=='lock' and e['id'] not in b and e.get('other') in previous and has(previous[e['other']],'open')]
        past('useful_water_opened',bool(opened) and (prepared or parent['flags'].get('sacrifice_plan_ready',False)))
        current('sacrifice_plan_ready',prepared or hist.get('useful_water_opened'))
        win=original('text_win',(12,8));w=b.get(win)
        external=w and 'push' in w['props'] and at(w)!=at(initial[win]) and not (10<=w['x']<=14 and 6<=w['y']<=9)
        local=w and any(11<=u['x']<=13 and 7<=u['y']<=8 and abs(u['x']-w['x'])+abs(u['y']-w['y'])<=2 for u in you)
        current('win_word_usable',hist.get('useful_water_opened') and (external or local))
        s['branch']='export_win' if external else 'use_win_in_pond' if local else None
        ready_fact('goal_rule_ready')
    elif key=='a-present-for-you':
        box=original('box',(16,9));boxes=descendants({box},'box');hot=any(has(u,'hot') for u in b.values() if u['name']=='water')
        takeover=any(has(u,'you') and (not hot or not has(u,'melt')) for u in boxes)
        past('box_control_ready',takeover and any(at(u)!=at(initial[box]) for u in boxes))
        past('external_rules_reached',hist.get('box_control_ready') and any(u['x']>=22 and 5<=u['y']<=14 and box in line.get(u['id'],set()) for u in you))
        melt=next((u for u in boxes if has(u,'melt') and rule('box','has','flag',u['id'])),None)
        heater=any(has(u,'hot') and u['name']=='love' for u in you)
        setup=melt and heater and any(u['id']!=melt['id'] for u in you)
        released=any(e['kind']=='has' and e['id']==box and e['name']=='flag' and e.get('created') in b and cause(box,{'melt','sink','lock','weak'}) for e in events)
        past('flag_birth',released and parent['flags'].get('release_setup_viable',False))
        flags=descendants({box},'flag')
        current('flag_released',hist.get('flag_birth') and any(has(u,'win') for u in flags))
        current('release_setup_viable',setup or facts['flag_released'])
    elif key=='walls-of-gold':
        trans=[e for e in events if e['kind']=='transform' and e['id'] in origins('wall') and e['result']=='rock']
        past('wall_transformation',bool(trans))
        past('outer_rules_access',hist.get('wall_transformation') and any(19<=u['x']<=23 and u['y']<=7 for u in you))
        ready_fact('touchable_win_target')
    elif key=='crab-storage':
        door=original('door',(16,12));flag=original('flag',(7,13));crab=original('text_crab',(18,12));c=b.get(crab)
        spare=len(you)>=2 and any(line.get(u['id'],set())&{flag} and u['name']=='baba' for u in you) and any(has(u,'open') for u in you)
        past('door_receipt',cause(door,{'lock'}) and parent['flags'].get('spare_control_created',False))
        current('spare_control_created',spare or hist.get('door_receipt'))
        past('crab_word_access',hist.get('door_receipt') and (pushed(crab) or c and any(u['x']>=17 and 11<=u['y']<=13 for u in you)))
        protected=any(u['name']=='baba' and rule('baba','is','baba',u['id']) for u in you)
        # 451c danger slot BABA IS CRAB at (10,6)..(12,6); protection can
        # be prepared earlier, but must coexist with retrieved CRAB there.
        past('identity_block_receipt',protected and c and pushed(crab) and at(c)==(12,6) and any(r['subject']=='baba' and r['verb']=='is' and r['object']=='crab' and crab in (r.get('text_ids') or []) for r in rules))
        current('identity_protection',hist.get('identity_block_receipt') or protected and c and 9<=c['x']<=14 and 5<=c['y']<=8 and hist.get('crab_word_access'))
        current('crab_win_formed',c and any(r['subject']=='crab' and r['verb']=='is' and r['object']=='win' and crab in (r.get('text_ids') or []) and r.get('units') for r in rules))
    elif key=='prison':
        k=original('keke',(17,8));bab=original('baba',(15,8));ks=descendants({k});bs=descendants({bab});ku=any(has(u,'you') for u in ks)
        overlap=any(at(u)==at(v) and has(u,'you') and u['id']!=v['id'] for u in ks for v in bs)
        past('keke_setup',ku and overlap)
        leverage=ku and any(has(v,'push') and v['x']>=18 and v['y']>=10 for v in bs) and any(e['kind']=='push' and e['id']==bab for e in events)
        past('overlap_leverage',leverage)
        wall_words=origins('text_wall')|origins('text_stop')
        past('wall_rule_broken',any(pushed(i) for i in wall_words) and all(not has(u,'stop') for u in descendants(origins('wall'))))
        ready_fact('win_text_recovered')
    elif key=='lovely-house':
        rock=original('rock',(16,11));door=original('door',(19,8));desc=descendants({rock});keys=[u for u in desc if u['name']=='key' and has(u,'open')];bab=[u for u in desc if u['name']=='baba' and has(u,'you')]
        split=bool(keys and bab and len(you)>=2)
        past('split_receipt',split)
        opened=cause(door,{'lock'});valid=opened and opened.get('other') in line and rock in line[opened['other']]
        past('door_opened',valid and parent['flags'].get('resources_multiplied',False))
        current('resources_multiplied',split or hist.get('door_opened') and any(rock in line.get(u['id'],set()) for u in you) or hist.get('water_cleared_with_survivor'))
        useful=[e for e in events if e['kind']=='sink' and e['id'] in initial and initial[e['id']]['name']=='water' and (20<=initial[e['id']]['x']<=24 and initial[e['id']]['y']==11)]
        past('water_cleared_with_survivor',hist.get('door_opened') and bool(useful))
        ready_fact('outside_route_ready')
    elif key=='insulation':
        k=original('keke',(8,9));carriers=descendants({k});wall_ids=origins('wall');dirs={0:(1,0),1:(0,-1),2:(-1,0),3:(0,1)}
        launch=False
        for u in carriers:
            dx,dy=dirs.get(u.get('direction'),(0,0));p=(u['x']+dx,u['y']+dy)
            launch|=any(at(w)==p and (4<=w['x']<=17 and w['y'] in (12,14) or w['x'] in (4,17) and 6<=w['y']<=11) for w in descendants(wall_ids))
        # Accept both UP preparation and the replayed down-facing launch with
        # WALL IS STOP and no HOT. This is orientation/launch, not random motion.
        oriented=launch and any(has(u,'up') or rule('wall','is','stop') and not rule('wall','is','hot') for u in carriers)
        skull=next((u for u in carriers if u['name']=='skull' and {'move','swap'}<=u['props']),None)
        past('launch_committed',skull and launch and parent['flags'].get('carrier_orientation',False))
        current('carrier_orientation',oriented or hist.get('launch_committed'))
        past('skull_carrier_created',bool(hist.get('launch_committed')))
        swaps=[e for e in events if e['kind']=='swap' and e.get('reason')=='move' and k in line.get(e['id'],set()) and e.get('other') in wall_ids and 4<=e['tx']<=17 and e['ty']==12 and e['other'] in b and at(b[e['other']])==(e['x'],e['y'])]
        past('wall_swapped_productively',bool(swaps) and hist.get('skull_carrier_created'),{'opening':[swaps[0]['tx'],swaps[0]['ty']]} if swaps else None)
        opening=hist.get('wall_swapped_productively');past('safe_escape',opening and any(u['x']==opening['opening'][0] and u['y']>=opening['opening'][1] for u in you))
    elif key=='lock-the-door':
        bug=original('bug',(17,8));belt=original('belt',(17,11));bu=b.get(bug);be=b.get(belt)
        past('bug_extracted',bu and bu['x']<=14 and 8<=bu['y']<=13 and any(e['kind']=='shift' and e['id']==bug for e in events))
        machine=bu and be and at(bu)==at(be) and bu.get('direction')==be.get('direction')==0 and has(bu,'shift') and has(be,'shift') and bu['y']==13
        mutual=machine and all(any(e['kind']=='shift' and e['id']==i and e.get('other')==j and i in previous and at(b[i])!=at(previous[i]) for e in events) for i,j in [(bug,belt),(belt,bug)])
        s['machine']['consecutive']=parent['machine'].get('consecutive',0)+1 if mutual else 0
        past('machine_receipt',s['machine']['consecutive']>=2)
        current('repeatable_shift_machine',machine and hist.get('machine_receipt'))
        love=original('text_love',(23,13));delivered=any(r['subject']=='love' and r['verb']=='is' and r['object']=='win' and love in (r.get('text_ids') or []) and r.get('units') for r in rules)
        past('goal_rule_delivered',machine and hist.get('machine_receipt') and delivered and pushed(love))
        past('player_and_trigger_synchronized',hist.get('goal_rule_delivered') and any(15<=u['x']<=19 and u['y']<=4 for u in you))
    elif key=='out-at-sea':
        lava=original('lava',(12,7));door=original('door',(20,10));box=original('box',(21,13))
        hots=descendants({lava},'lava');opens=[u for u in b.values() if u['name']=='ice' and has(u,'open') and has(u,'push')]
        hot_ready=any(has(u,'hot') and has(u,'push') for u in hots);open_ready=bool(opens)
        prepared=hot_ready and open_ready and all(u['x']<18 for u in hots+opens)
        past('dual_receipt',prepared)
        shifted=dict(hist.get('crossed_ids',{}))
        for e in events:
            if e['kind']=='shift' and (e['x'],e['y'])==(17,9) and e['id'] in b and b[e['id']]['x']>=18:
                shifted[str(e['id'])]=list(line.get(e['id'],{e['id']}))
        hist['crossed_ids']=shifted
        crossed=any(str(u['id']) in shifted and u['x']>=18 for u in opens) and any(str(u['id']) in shifted and u['x']>=18 for u in hots)
        past('resources_crossed',crossed and hist.get('dual_receipt'))
        ce=cause(door,{'lock'});opened=ce and ce.get('other') in previous and previous[ce['other']]['name']=='ice' and has(previous[ce['other']],'open') and hot_ready
        past('door_opened',opened and hist.get('resources_crossed'))
        melt=cause(box,{'melt'});release=any(e['kind']=='has' and e['id']==box and e['name']=='flag' and e.get('created') in b for e in events)
        past('flag_receipt',melt and melt.get('other') in line and lava in line[melt['other']] and release and hist.get('door_opened'))
        usable_flag=any(has(u,'win') for u in descendants({box},'flag'))
        current('box_melted_flag_created',hist.get('flag_receipt') and usable_flag)
        current('dual_resource_rules',hist.get('dual_receipt') and ((hot_ready and open_ready) or hist.get('door_opened') and hot_ready or facts['box_melted_flag_created']))
        # Resource-crossing receipt remains justified by a successful door use.
        current('resources_crossed',hist.get('resources_crossed') and (crossed or hist.get('door_opened')))
    elif key=='fragile-existence':
        keyids=origins('key')|origins('baba');keys=[u for u in descendants(keyids,'key') if has(u,'hot') and (has(u,'you') or has(u,'push'))]
        door=original('door',(16,12));prepared=bool(keys) and len(you)>=2 and any(12<=u['x']<=15 and u['y']==12 for u in keys)
        ce=cause(door,{'melt'});past('door_receipt',ce and ce.get('other') in line and line[ce['other']]&keyids and parent['flags'].get('hot_key_usable',False))
        current('hot_key_usable',prepared or hist.get('door_receipt'))
        past('outer_rule_access',hist.get('door_receipt') and any(u['x']>=17 and 8<=u['y']<=12 for u in you))
        win=original('text_win',(12,4));w=b.get(win)
        # LEVEL IS WIN is ordinary win. Taking control into the top corridor
        # makes the fixed WIN usable without moving it (verified reference).
        current('win_word_recovered_safely',hist.get('outer_rule_access') and w and any(10<=u['x']<=12 and 5<=u['y']<=6 for u in you) and not rule('level','is','sink') and not rule('level','is','weak'))
        ready_fact('ordinary_win_ready')
    elif key=='turn-the-corner':
        wall=original('wall',(9,7));rock=original('rock',(14,8));r=b.get(rock);w=b.get(wall);sink=original('text_sink',(8,7))
        setup=r and w and has(r,'open') and has(r,'push') and has(w,'shut') and r['y']==7 and 10<=r['x']<=12
        ce=cause(wall,{'lock'});past('sink_access_opened',ce and ce.get('other')==rock and parent['flags'].get('targeted_open_shut_setup',False))
        current('targeted_open_shut_setup',setup or hist.get('sink_access_opened'))
        si=b.get(sink);past('sink_displaced_safely',hist.get('sink_access_opened') and pushed(sink) and si and si['y']==7 and si['x']<8 and not rule('level','is','sink'))
        ready_fact('ordinary_goal_ready')
    else:raise ValueError('Unknown original stage puzzle')
    # No uncontrolled/dead endpoint gets partial credit. Past highwater snapshots
    # remain separate, rather than laundering resources through later dead states.
    s['flags']={k:bool(v and alive) for k,v in facts.items()};s['proofs']=proof
    return s
