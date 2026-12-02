"""Locked twelve original puzzles with private causal state-tree scoring."""
import copy,hashlib,json
from pathlib import Path
from .. import scoring_cache
from ..designed_scoring import score as reduce_score,PROTOCOL as DESIGN_PROTOCOL
from .gradient_facts import board
from .stage_facts import initialize,effects,signature,CERTIFICATES
from .session import original_level_spec

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
PATH=ROOT/'tasks/baba/gradient-puzzles-v1.json'
PROTOCOL='baba-gradient-native-causal-v1'

def load():return json.loads(scoring_cache.read_text(PATH))
def select(ident):
    rows=[t for t in load()['tasks'] if t['id']==ident]
    if len(rows)!=1:raise ValueError('Unknown original Baba gradient task')
    return rows[0]
def verify_task(task):
    if task!=select(task['id']):raise ValueError('Locked Baba gradient task changed')
    return task['entry']['level_key']
def fingerprint():
    def compute():
        paths=list(HERE.glob('*.py'))+list(HERE.glob('*.lua'))+[PATH,CERTIFICATES,ROOT/'tasks/baba/stage-design-v2.json',ROOT/'tasks/baba/original-levels-v1.json',ROOT/'integrations/designed_scoring.py']+list((ROOT/'tasks/saves/baba-gradient').rglob('*.json'))
        return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(scoring_cache.read_bytes(p)).hexdigest() for p in sorted(paths)},sort_keys=True).encode()).hexdigest()
    return scoring_cache.fingerprint(('baba-gradient',str(PATH)),compute,roots=(HERE,PATH.parent,ROOT/'tasks/saves/baba-gradient'),files=(ROOT/'integrations/designed_scoring.py',))

def verify_identity(task,raw):
    key=verify_task(task);spec=original_level_spec(key)
    if raw.get('level')!=spec['level'] or raw.get('gradient_level')!=spec['level'] or raw.get('progress_collector')!='baba-native-state-tree-v1':
        raise ValueError('Wrong original Baba gradient collector/level')
    if raw.get('native_score_protocol')!=PROTOCOL or raw.get('native_score_fingerprint')!=fingerprint() or raw.get('original_level_sha256')!=spec['original_files']:
        raise ValueError('Changed Baba source/level scoring stamp')
    if raw.get('diagnostic',False) is not False or raw.get('infrastructure_error'):raise ValueError('Unavailable native evidence')
    if raw.get('stage_collector')!='baba-stage-evidence-v2' or raw.get('native_goal_kind') not in ('ordinary','map_transform'):raise ValueError('Missing versioned native solution-stage evidence')
    return spec

def normalize(task,raw):
    verify_identity(task,raw);spec=task['design'];width=raw['width'];height=raw['height'];key=task['entry']['level_key']
    attempts=raw['gradient_attempts']
    if not isinstance(attempts,list) or [a['id'] for a in attempts]!=list(range(raw['restarts']+1)):
        raise ValueError('Incomplete original Baba attempt history')
    if type(raw['won']) is not bool or type(raw['native_puzzle_actions']) is not int or raw['native_puzzle_actions']<0:
        raise ValueError('Invalid native puzzle outcome/action budget')
    certificates=json.loads(scoring_cache.read_text(CERTIFICATES))['tasks'].get(key,{})
    known={f for m in spec['scoring']['milestones'] for f in m['any_of']};result=[];ids=set()
    for a in attempts:
        states={};boards={};snapshots=a['snapshots']
        if not isinstance(snapshots,list) or not snapshots:raise ValueError('Missing untouched original puzzle state')
        for index,s in enumerate(snapshots):
            ident=s['id'];parent=s.get('parent');events=s['events'] or [];rules=s.get('rules')
            # The versioned Lua collector encodes every empty table as {}.
            # An explicitly present empty rules table is an empty list, not
            # missing evidence. Missing/nonempty mappings must still fail.
            if rules=={}:rules=[]
            if not isinstance(rules,list) or s.get('goal') not in ('ordinary','map_transform'):raise ValueError('Missing native effective rule/goal snapshot')
            if type(ident) is not int or ident<=0 or ident in ids:raise ValueError('Repeated native state identity')
            ids.add(ident)
            if index==0:
                if parent is not None or events:raise ValueError('Original bootstrap is not untouched')
                b=board(s['board'],width,height)
                state=initialize(key,b,width,height)
                baseline=effects(key,state,b,b,[],width,height,rules,ident)
                state['bootstrap_true']={k for k,v in baseline['flags'].items() if v}
            else:
                if parent not in states or not isinstance(events,list):raise ValueError('Missing native undo ancestor')
                if 'board' in s:b=board(s['board'],width,height)
                else:
                    b=dict(boards[parent]);removed=s['removed'] or []
                    if not isinstance(removed,list) or len(removed)!=len(set(removed)) or any(i not in b for i in removed):raise ValueError('Invalid native board delta')
                    for i in removed:del b[i]
                    b.update(board(s['changed'],width,height))
                state=effects(key,states[parent],b,boards[parent],events,width,height,rules,ident,ready=signature(b,rules) in certificates)
            if s['goal']=='map_transform':state['flags']={}
            state['flags']={k:v for k,v in state['flags'].items() if k not in state['bootstrap_true']}
            states[ident]=state;boards[ident]=b
            result.append({'attempt_id':str(a['id']),'state_id':str(ident),'facts':{f:bool(state['flags'].get(f,False)) for f in known},'stage_proofs':{f:state['proofs'].get(f) for f in known if state['flags'].get(f)}})
        if a is attempts[-1] and raw['gradient_active_state'] not in states:raise ValueError('Unknown active native state')
    return {'protocol':DESIGN_PROTOCOL,'status':'valid','task_id':spec['id'],'identity':spec['native'],'won':raw['won'] and raw['native_goal_kind']=='ordinary','snapshots':result}

def score(task,raw):
    evidence=normalize(task,raw);result=reduce_score(task['design'],evidence);c=result['components']
    result.update(task_id=task['id'],protocol=PROTOCOL,progress_points=c['causal_progress'],completion_points=c['native_completion'],quality_points=0,
                  scope='original 451c solution stages v2; reference and counterexample validation recorded separately')
    return result,dict(evidence,task_id=task['id'],protocol=PROTOCOL)

def build_task(design,base):
    task=copy.deepcopy(base);key=next(k for k in __import__('integrations.native_baba.session',fromlist=['LEVELS']).LEVELS if design['id']==f'baba_is_you-{k}-design-v1')
    task.update(id=f'baba-{key}-gradient-v1',base_task_id=base['id'],title='Baba Is You: '+design['title'],
        difficulty=design['demand_hypothesis'],difficulty_reason=design['selection_reason'],
        objective='Solve the untouched original '+design['title']+'. Undo and restart are allowed without resetting budgets. Native victory gives 100; partial credit follows the published causal effects in one coherent state.',
        entry={**base['entry'],**design['native'],'level_key':key},score=design['scoring']['formula'],
        scoring_protocol=PROTOCOL,design=copy.deepcopy(design),qualification='integration_candidate; per-level execution qualification pending',
        fixture={'type':'generated_level_entry','recipe':'integrations/native_baba/session.py','changes_puzzle':False,
                 'manifest':f'tasks/saves/baba-gradient/{key}/manifest.json','required':['original-level.json']},
        max_calls=design['budget']['max_calls'],wall_seconds=design['budget']['wall_seconds'])
    return task
