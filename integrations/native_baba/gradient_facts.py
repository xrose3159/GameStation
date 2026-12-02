"""Hand-bound original board effects. No solver, distance bonus or text matching.

Regions use locked original geometry; current reachability is conservative and
rejects pushing, dynamic carriers and lethal contacts. Such routes still receive
full credit on the native victory receipt. Events follow one native undo tree.
"""
from collections import deque

# Original controlled/object/goal anchors, not positions in a reference solution.
ANCHORS={
 'off-limits':('baba',9,7,'flag',18,4,('wall','rock','skull')),
 'tiny-pond':('baba',12,4,'text_win',12,8,('water',)),
 'crab-storage':('baba',9,13,'text_crab',18,12,('hedge','door')),
 'lock-the-door':('baba',12,4,'love',19,2,('hedge','fungus')),
 'walls-of-gold':('baba',13,12,'text_win',21,13,('wall','ice')),
 'a-present-for-you':('love',15,9,'water',20,9,('wall','water')),
 'lovely-house':('baba',11,6,'flag',22,14,('love','door','water')),
 'prison':('baba',15,8,'text_win',23,6,('wall',)),
 'turn-the-corner':('baba',12,8,'flag',6,7,('wall',)),
 'fragile-existence':('baba',9,12,'text_win',12,4,('wall','door')),
 'insulation':('baba',6,6,'flag',19,8,('wall',)),
 'out-at-sea':('baba',6,9,'box',21,13,('wall','door','water')),
}

def board(rows,width,height):
    if rows=={}:rows=[]  # original Lua serializes an empty table as {}
    if not isinstance(rows,list):raise ValueError('Missing original board')
    result={}
    for row in rows:
        ident=row['id'];props=row['props'] or []
        if type(ident) is not int or ident in result or not 0<=row['x']<width or not 0<=row['y']<height:
            raise ValueError('Invalid native unit identity/coordinate')
        if not isinstance(props,list) or len(props)!=len(set(props)):raise ValueError('Invalid native property set')
        if 'direction' in row and row['direction'] not in (0,1,2,3,'up','down','left','right'):raise ValueError('Invalid native facing')
        result[ident]={**row,'props':set(props)}
    return result

def controlled(b):return [u for u in b.values() if u['props']&{'you','you2'}]
def at(u):return u['x'],u['y']
def same_layer(a,b):return ('float' in a['props'])==('float' in b['props'])

def safe_cell(pos,mover,b,occupants=None):
    for other in (occupants if occupants is not None else b.values()):
        if at(other)!=pos or not same_layer(mover,other):continue
        p=other['props'];m=mover['props'];safe='safe' in m
        if p&{'stop','push','pull','swap','shift','move'}:return False
        if not safe and (p&{'defeat','sink'} or 'hot' in p and 'melt' in m or
                         'open' in p and 'shut' in m or 'shut' in p and 'open' in m or 'weak' in m):return False
    return True

def flood(start,blocked,width,height):
    q=deque([start]);seen=set()
    while q:
        pos=q.popleft();x,y=pos
        if pos in seen or pos in blocked or not 0<x<width-1 or not 0<y<height-1:continue
        seen.add(pos);q.extend(((x+1,y),(x-1,y),(x,y+1),(x,y-1)))
    return seen

def contacts(b):
    for u in controlled(b):
        for g in b.values():
            if 'win' in g['props'] and same_layer(u,g) and abs(u['x']-g['x'])+abs(u['y']-g['y'])<=1 and safe_cell(at(g),u,b):return True
    return False

def reachable_goal(b,width,height):
    goals=[g for g in b.values() if 'win' in g['props']]
    if not goals:return False
    cells={}
    for v in b.values():cells.setdefault(at(v),[]).append(v)
    for u in controlled(b):
        blocked={pos for pos,occupants in cells.items() if not safe_cell(pos,u,b,occupants)}
        region=flood(at(u),blocked,width,height)
        if any(same_layer(u,g) and at(g) in region for g in goals):return True
    return False

def initialize(key,b,width,height):
    n,x,y,gn,gx,gy,barriers=ANCHORS[key]
    if not any(u['name']==n and at(u)==(x,y) for u in b.values()) or not any(u['name']==gn and at(u)==(gx,gy) for u in b.values()):
        raise ValueError('Original puzzle anchors changed')
    blocked={at(u) for u in b.values() if u['name'] in barriers}
    region=flood((x,y),blocked,width,height)
    goal_region=flood((gx,gy),blocked-{(gx,gy)},width,height)
    return {'initial':b,'region':region,'goal_region':goal_region,'barriers':barriers,'flags':{},'transported':set()}

def effects(key,state,current,previous,events,width,height):
    initial=state['initial'];flags=dict(state['flags']);transported=set(state['transported'])
    alive=bool(controlled(current));moved=[];shifted=[];swapped=[];causes=[];births=[]
    for e in events:
        kind=e['kind'];ident=e['id'];u=current.get(ident)
        if kind=='push' and u and at(u)!=(e['x'],e['y']):moved.append(e);transported.add(ident)
        if kind=='shift' and u and at(u)!=(e['x'],e['y']):shifted.append(e)
        if kind=='swap' and e.get('other') in current and at(current[e['other']])==(e['x'],e['y']) and (e['x'],e['y'])!=(e['tx'],e['ty']):swapped.append(e)
        if kind in ('lock','melt','sink','weak') and ident not in current:causes.append(e)
        if kind=='has' and e.get('created') in current:births.append(e)
    def originals(name):return [u for u in initial.values() if u['name']==name]
    def original_at(name,x,y):
        rows=[u for u in originals(name) if at(u)==(x,y)]
        if len(rows)!=1:raise ValueError('Changed original effect anchor')
        return rows[0]['id']
    def moved_named(*names):return any(e['name'] in names for e in moved)
    def changed_barrier(name):
        return any(u['id'] not in current or current[u['id']]['name']!=name or
                   ('stop' in u['props'] and 'stop' not in current[u['id']]['props']) for u in originals(name))
    def release(name):
        rows=[current[u['id']] for u in originals(name) if u['id'] in current]
        return bool(rows) and all('stop' not in u['props'] for u in rows)
    escaped=alive and any(at(u) not in state['region'] for u in controlled(current))
    goal_side=alive and any(at(u) in state['goal_region'] for u in controlled(current))
    contact=contacts(current);goal_reachable=reachable_goal(current,width,height) if alive else False
    def earn(name,condition):
        if condition and alive:flags[name]=True
    if key=='off-limits':
        words={original_at('text_wall',13,10),original_at('text_is',14,10),original_at('text_stop',15,10)}
        earn('boundary_effect',any(e['id'] in words for e in moved) and release('wall'))
        earn('leave_enclosure',flags.get('boundary_effect') and escaped)
        earn('hazard_passage',goal_side)
    elif key=='tiny-pond':
        transfer=any(u['name']!='baba' and (u['x'],u['y']) in state['goal_region'] and u['id'] in previous and at(u)!=at(previous[u['id']]) for u in controlled(current))
        earn('useful_control_transfer',transfer)
        earn('opening_effect',any(e['kind']=='lock' and e['name']=='water' for e in causes))
        earn('pond_crossing',goal_side or goal_reachable)
    elif key=='crab-storage':
        # Beyond the hedge gateway x=16, or retrieval into the isolated upper rule pocket.
        earn('useful_object_transport',any(e['name']=='flag' or e['name'].startswith('text_') for e in moved) and any(u['id'] in transported and (u['x']>=16 or 12<=u['x']<=14 and 4<=u['y']<=5) for u in current.values()))
        earn('door_resolved',any(e['name']=='door' and e['kind']=='lock' for e in causes) or changed_barrier('door') and escaped)
        flags['control_and_goal_coexist']=goal_reachable
    elif key=='lock-the-door':
        earn('carrier_positioned',any(e['name'] in ('bug','belt') and current[e['id']]['x']>=15 and current[e['id']]['y']<=8 for e in moved))
        earn('shift_transport',any(e['id'] in previous and previous[e['id']]['name'].startswith('text_') and current[e['id']]['x']>=15 for e in shifted))
        earn('goal_condition_accessible',goal_side or goal_reachable)
    elif key=='walls-of-gold':
        earn('object_positioned',any(e['name']=='rock' and (current[e['id']]['x'] in (11,23) or current[e['id']]['y'] in (10,14)) for e in moved))
        earn('effective_rewrite',moved_named('text_wall','text_rock','text_win') and (changed_barrier('wall') or changed_barrier('ice')))
        earn('target_region_accessible',escaped or goal_reachable)
    elif key=='a-present-for-you':
        box=original_at('box',16,9)
        earn('box_transport',any(e['id']==box and current[box]['x']>=19 and 8<=current[box]['y']<=10 for e in moved))
        earn('safe_destruction_setup',moved_named('text_water','text_hot','text_love','text_melt') and goal_side or any(e['name']=='box' for e in causes))
        earn('contents_released',any(e['id']==box and e['name']=='flag' for e in births) or goal_reachable)
    elif key=='lovely-house':
        earn('usable_key_created',any(e['id'] in current and current[e['id']]['name']=='key' and current[e['id']]['x']>=18 for e in moved))
        earn('water_passage',any(e['name']=='water' and e['kind']=='sink' for e in causes) or goal_side and escaped)
        earn('door_passage',any(e['name']=='door' and e['kind']=='lock' for e in causes) or changed_barrier('door') and escaped)
        earn('leave_house',escaped or goal_reachable)
    elif key=='prison':
        carrier=original_at('keke',17,8)
        earn('transport',any(e['id']==carrier for e in moved))
        earn('barrier_effect',moved_named('text_wall','text_is','text_stop') and release('wall'))
        earn('escape',escaped or goal_reachable)
    elif key=='turn-the-corner':
        earn('useful_transport',any(e['name'] in ('rock','text_level','text_sink','text_open','text_shut') and current[e['id']]['x']<=10 for e in moved))
        earn('level_effect',any(e['name']=='wall' for e in causes) or moved_named('text_wall','text_level','text_sink') and changed_barrier('wall'))
        earn('corner_passage',goal_side or goal_reachable)
    elif key=='fragile-existence':
        earn('key_transport',any(e['name']=='key' and 'hot' in current[e['id']]['props'] and current[e['id']]['x']>=15 for e in moved))
        earn('barrier_interaction',any(e['name'] in ('door','wall') for e in causes) or changed_barrier('door') and escaped)
        earn('separated_goal_reached',goal_side or goal_reachable)
    elif key=='insulation':
        carrier=original_at('keke',8,9)
        earn('carrier_transport',any(e['id']==carrier for e in moved))
        walls=[current[u['id']] for u in originals('wall') if u['id'] in current]
        earn('effective_insulation',moved_named('text_wall','text_hot','text_melt') and walls and
             (all('hot' not in u['props'] for u in walls) or all('melt' not in u['props'] for u in controlled(current))))
        moving=current.get(carrier);old=previous.get(carrier)
        earn('moving_carrier',moving and old and 'move' in moving['props'] and at(moving)!=at(old))
        earn('boundary_swap',any(e.get('reason')=='move' and e['other'] in initial and initial[e['other']]['name']=='wall' and
             any((e['x']+dx,e['y']+dy) in state['region'] for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))) for e in swapped))
        earn('escape_or_goal_transfer',escaped or goal_reachable)
    elif key=='out-at-sea':
        earn('hot_carrier_transport',any(e['hot'] and 'hot' in current[e['id']]['props'] for e in moved))
        earn('barrier_effect',any(e['name'] in ('box','door') for e in causes))
        earn('safe_crossing',any(u['x']>=18 and 10<=u['y']<=14 for u in controlled(current)) or goal_reachable)
    flags['winning_contact_available']=contact
    return {**state,'flags':flags,'transported':transported}
