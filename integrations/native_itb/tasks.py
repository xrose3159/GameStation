"""Private, versioned objective scoring for one original battle."""
import hashlib
import json
import math
from pathlib import Path
from .design import ROOT,PROTOCOL
from .. import scoring_cache

HERE=Path(__file__).parent
TASKS=ROOT/'tasks/into-the-breach/battle-tasks-v1.json'
RULES=ROOT/'tasks/into-the-breach/original-rules-v1.json'
BASELINE=ROOT/'tasks/saves/itb-world-baseline'
FIXTURES=ROOT/'tasks/saves/itb-battles'
PASSIVE=ROOT/'tasks/into-the-breach/passive-baselines-v1.json'

def sha(path):return hashlib.sha256(scoring_cache.read_bytes(path)).hexdigest()

def initial_digest(state):
    # Presentation/clock acknowledgement fields do not define a tactical state.
    projection={k:v for k,v in state.items() if k not in ('frames','command','paused','busy','setup')}
    return hashlib.sha256(json.dumps(projection,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def verify_resources(source):
    for name,digest in json.loads(scoring_cache.read_text(RULES))['files'].items():
        require(sha(source/name)==digest,'Original Into the Breach rule/map changed: '+name)
    return sha(RULES)

def verify_fixture(task,*,allow_pending=False):
    fixture=task.get('fixture')
    require(isinstance(fixture,dict),'Original deployment fixture has not been bound')
    require(allow_pending or fixture.get('canonical_reload_verified') is True,'Native deployment has not been frozen after reload')
    require(sha(ROOT/fixture['save'])==fixture['save_sha256'],'Original deployment save changed')
    initial=json.loads(scoring_cache.read_text(ROOT/fixture['initial']))
    require(initial_digest(initial)==fixture['initial_sha256'],'Frozen initial tactical state changed')
    return fixture

def fingerprint():
    def compute():
        paths=[p for p in HERE.iterdir() if p.suffix in ('.py','.cpp','.lua')]
        paths.extend((ROOT/'tasks/into-the-breach').glob('*.json'))
        paths.extend(BASELINE.glob('*.lua'))
        paths.extend(FIXTURES.rglob('*.lua'));paths.extend(FIXTURES.rglob('*.json'))
        paths.append(ROOT/'integrations/scoring_cache.py')
        return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)},sort_keys=True).encode()).hexdigest()
    return scoring_cache.fingerprint(('itb',str(TASKS)),compute,roots=(HERE,ROOT/'tasks/into-the-breach',BASELINE,FIXTURES),files=(ROOT/'integrations/scoring_cache.py',))

def select(task_id='itb-train-v1'):
    tasks=json.loads(scoring_cache.read_text(TASKS))['tasks']
    found=[t for t in tasks if t['id']==task_id]
    require(len(found)==1,'Unknown original Into the Breach task')
    return found[0]

def require(condition,message):
    if not condition:raise ValueError(message)

def verify_task(task):
    require(task==select(task['id']),'Into the Breach task differs from its locked definition')
    return task

def number(value,lower,upper):
    require(type(value) in (int,float) and math.isfinite(value) and lower<=value<=upper,'Invalid native score counter')
    return value

def objective_fraction(task,initial,final):
    rows=final['objectives']
    require(isinstance(rows,list) and len(rows)>0,'Missing native mission objectives')
    require(len(rows)==len(initial['objectives']),'Native objective count changed')
    for a,b in zip(initial['objectives'],rows):
        # Native text can legitimately change (e.g. a damaged train).
        require(a['possible']==b['possible'] and a['category']==b['category'],'Native reward denominator changed')
        number(b['possible'],1,10);number(b['earned'],0,b['possible'])
    kind=task['mechanism']
    if kind=='acid':return min(1,number(final['acid_kills'],0,10000)/4)
    if kind=='kills':
        require(final['kill_target']==initial['kill_target'],'Kill target changed')
        return min(1,number(final['kills'],0,10000)/number(final['kill_target'],1,100))
    if kind=='blocks':return min(1,number(final['blocks'],0,10000)/3)
    if kind=='dam':
        d=final['dam'];require(type(d['alive']) is bool,'Missing native dam outcome')
        health=number(d['health'],0,2)
        require(d['alive'] or health==0,'Dead dam has HP')
        require(len(rows)==2,'Missing original dam bonus objective')
        dam=.8*(1-health/2)+.2*(not d['alive'])
        bonus=rows[1]['earned']/rows[1]['possible']
        if final['bonus']==[6]:bonus=min(1,number(final['kills'],0,10000)/number(final['kill_target'],1,100))
        if final['bonus']==[5]:bonus=min(1,number(final['blocks'],0,10000)/3)
        return (dam*rows[0]['possible']+bonus*rows[1]['possible'])/sum(r['possible'] for r in rows)
    if kind=='disposal':
        initial_count=number(initial['mountains'],1,64)
        current=number(final['mountains'],0,64)
        require(len(rows)==2,'Missing disposal objectives')
        return .5*(rows[0]['earned']/rows[0]['possible'])+.5*max(0,1-current/initial_count)
    if kind=='boss':
        require(len(rows)==2,'Boss task must include the original headquarters objective')
        b=final['boss'];a=initial['boss']
        require(b['id']==a['id'] and b['max_health']==a['max_health'],'Wrong native boss identity')
        require(type(b['alive']) is bool,'Missing boss outcome')
        # The fixture's actual starting HP (e.g. scorpion 8 with max 7), so a
        # full kill is exactly 100% and no damage is credited before any hit.
        denominator=number(a['health'],1,1000)
        hp=number(b['health'],0,1000)
        require(b['alive'] or hp==0,'Dead boss has HP')
        # A native health Psion can raise current HP above the starting
        # pool. This grants no negative credit or extra pool.
        boss=.8*max(0,1-hp/denominator)+.2*(not b['alive'])
        return .5*boss+.5*rows[1]['earned']/rows[1]['possible']
    require(kind=='native','Unknown battle objective reducer')
    return sum(r['earned'] for r in rows)/sum(r['possible'] for r in rows)

def passive_baseline(task):
    """Raw score of the no-model End-Turn-only run on this task's frozen fixture."""
    value=json.loads(scoring_cache.read_text(PASSIVE))['baselines'].get(task['id'])
    return number(value,0,99.999999)

def normalized(task,raw):
    """Share of the headroom above the passive baseline: max(0,(S-B)/(100-B))*100."""
    b=passive_baseline(task)
    return round(max(0,(raw-b)/(100-b))*100,6)

def reduce(task,initial,final):
    for state in (initial,final):
        require(type(state['ended']) is bool and type(state['paused']) is bool and state['paused'],'Missing native paused outcome')
        require(state['mission']==task['entry']['mission'] and state['difficulty']==task['entry']['difficulty'], 'Wrong native battle identity')
        require(type(state['turn_limit']) is int and state['turn_limit']>0,'Missing native turn limit')
        number(state['power'],0,7)
        require(state['power_start']==task['entry']['initial_grid'],'Starting grid changed')
        require(len(state['mechs'])==3 and [p['id'] for p in state['mechs']]==[0,1,2],'Wrong original squad evidence')
        require(all(type(p['alive']) is bool for p in state['mechs']),'Missing original mech survival evidence')
        require(type(state['completed_turns']) is int and state['completed_turns']>=0,'Invalid resolved-turn count')
        require(type(state['turn']) is int and state['turn']>=0,'Invalid native turn number')
        resolved_ceiling=max(0,state['turn']-1)
        if state['ended'] and state['turn']>=state['turn_limit'] and state['power']>0:
            resolved_ceiling=max(resolved_ceiling,state['turn_limit'])
        require(state['completed_turns']<=resolved_ceiling,'Resolved-turn count precedes native enemy resolution')
        require(state.get('invalid_restart') is False,'Mission restart is outside the single-battle contract')
        identity=state['entry_identity']
        for key in ('map','mission','difficulty','island','seed'):
            require(identity[key]==task['entry'][key],'Wrong original map/save identity: '+key)
        require(identity['advanced_content']==0 and identity['grid']==5 and identity['turn']==0 and identity['reset_turns']==1,'Wrong original deployment settings')
    require(initial['turn']==0 and initial['completed_turns']==0 and initial['frames']==0 and not initial['ended'],'Task did not start at untouched deployment')
    require(initial['power']==initial['power_start'] and all(p['alive'] for p in initial['mechs']),'Damaged entry fixture')
    require([p['type'] for p in initial['mechs']]==task['entry']['squad'],'Wrong starting mechs')
    require(final['turn_limit']==initial['turn_limit'],'Native turn limit changed')
    require(final['bonus']==initial['bonus'],'Native bonus objective changed')
    require(type(final['frames']) is int and 0<=final['frames']<=task['game_seconds']*60,'Simulation budget exceeded')
    q=min(1,final['completed_turns']/initial['turn_limit'])
    g=min(1,final['power']/initial['power_start'])
    obj=objective_fraction(task,initial,final)
    alive=sum(p['alive'] for p in final['mechs'])/3
    parts={'grid_points':60*q*g,'objective_points':30*q*obj,'mech_points':10*q*alive}
    # Losing the whole grid loses the battle: no objective or mech credit survives it.
    if final['power']<=0:parts={k:0 for k in parts}
    raw_score=round(sum(parts.values()),6)
    survived=final['ended'] and final['power']>0 and q==1
    all_objectives=all(r['earned']==r['possible'] for r in final['objectives'])
    return {'task_id':task['id'],'game':'into_the_breach','score':raw_score,
        'normalized_score':normalized(task,raw_score),'passive_baseline':passive_baseline(task),
        **{k:round(v,6) for k,v in parts.items()},'progress_points':round(parts['grid_points']+parts['objective_points'],6),
        'completion_points':0,'quality_points':round(parts['mech_points'],6),
        'won':survived and all_objectives,
        'native_mission_survived':survived,'all_native_objectives_met':all_objectives,
        'native_mission_finished':final['ended'],'resolved_turn_fraction':q,'objective_fraction':obj,
        'remaining_grid':final['power'],'surviving_mechs':round(alive*3),'simulated_seconds':final['frames']/60}

def verify_identity(task,raw):
    verify_task(task)
    require(raw.get('task_id')==task['id'] and raw.get('native_score_protocol')==PROTOCOL,'Missing native Into the Breach identity')
    require(raw.get('native_score_fingerprint')==fingerprint(),'Into the Breach observer or scoring changed')
    from .session import EXE_SHA
    require(raw.get('original_executable_sha256')==EXE_SHA,'Wrong original Into the Breach executable')
    require(raw.get('original_rules_sha256')==sha(RULES),'Wrong original mission rules')
    fixture=verify_fixture(task)
    require(raw.get('fixture_sha256')==fixture['save_sha256'],'Wrong original deployment fixture')
    require(initial_digest(raw['initial'])==fixture['initial_sha256'],'Initial battle differs from frozen fixture')
    return task['entry']

def score(task,raw):
    identity=verify_identity(task,raw)
    result=reduce(task,raw['initial'],raw['final'])
    return dict(result,scoring_protocol=PROTOCOL),{'native_identity':identity,'objective_fraction':result['objective_fraction'],
        'resolved_turn_fraction':result['resolved_turn_fraction'],'policy':'Final acknowledged native state before mission rewards; no peak or cross-reset aggregation.'}
