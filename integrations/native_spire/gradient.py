"""Locked original full-run tasks and private net-health evidence binding."""
import hashlib
import json
import math
from pathlib import Path
from .. import scoring_cache
from ..designed_scoring import score as reduce_score, PROTOCOL as DESIGN_PROTOCOL
from .protocol import objective
from .tasks import GRADIENT_PROTOCOL

ROOT=Path(__file__).resolve().parents[2]
PATH=ROOT/'tasks/spire/gradient-fullruns-v1.json'
PROTOCOL='spire-gradient-four-act-v2'


def select(task_id):
    rows=[t for t in json.loads(scoring_cache.read_text(PATH))['tasks'] if t['id']==task_id]
    if len(rows)!=1:raise ValueError('Unknown locked Spire gradient task')
    return rows[0]


def verify_task(task):
    if task!=select(task['id']):raise ValueError('Spire gradient task differs from locked definition')
    return task


def verify_identity(task,raw):
    verify_task(task)
    expected={k:task['entry'][k] for k in ('seed','character','ascension')}
    expected.update(seed_set=True,ascension_mode=task['entry']['ascension']>0,locked_cards=0,locked_relics=0,
                    native_run_count=1,final_act_available=True,progress_collector='spire-room-net-hp-v4')
    for key,value in expected.items():
        if type(raw.get(key)) is not type(value) or raw[key]!=value:
            raise ValueError('Native Spire gradient identity mismatch: '+key)


def score(task,raw):
    verify_identity(task,raw)
    if raw.get('diagnostic',False) is not False or raw.get('infrastructure_error'):
        raise ValueError('Unavailable Spire evidence cannot receive a score')
    clock=raw.get('native_clock')
    if not isinstance(clock,dict) or clock.get('paused') is not True or clock.get('remaining_frames')!=0:
        raise ValueError('Missing acknowledged native Spire clock')
    ticks=clock.get('ticks_elapsed');elapsed=clock.get('elapsed_game_seconds')
    budget=task.get('game_seconds')
    if type(ticks) is not int or ticks<0 or (budget is not None and ticks>budget*60) or type(elapsed) not in (int,float) or not math.isfinite(elapsed) or not math.isclose(elapsed,ticks/60,abs_tol=1e-7):
        raise ValueError('Native Spire time differs from or exceeds locked budget')
    spec=task['design'];slots=spec['scoring']['boss_slots']
    bosses=raw['bosses']
    ids=[b['id'] for b in bosses]
    if len(ids)!=5 or set(ids)!={'act1','act2','act3a','act3b','heart'}:
        raise ValueError('Missing complete native boss ledger')
    if 'act3b' not in slots:
        unused=next(b for b in bosses if b['id']=='act3b')
        if unused['entered'] is not False or unused['killed'] is not False or unused['effective_damage_fraction']!=0:
            raise ValueError('Unexpected second Act III boss below A20')
    for key in ('dead','act3_complete','heart_defeated'):
        if type(raw.get(key)) is not bool:raise ValueError('Missing native run outcome')
    hp=raw.get('hp')
    if type(hp) is not int or hp<0:raise ValueError('Missing native player health')
    alive=hp>0 and not raw['dead']
    won=raw['heart_defeated']
    if won and not alive:raise ValueError('Heart victory requires surviving player')
    if raw['act3_complete'] and raw.get('act3_bosses_defeated')!=(2 if task['entry']['ascension']==20 else 1):
        raise ValueError('Act III completion disagrees with native boss count')
    evidence={'protocol':DESIGN_PROTOCOL,'status':'valid','task_id':spec['id'],
              'identity':spec['native'],'rooms':raw['rooms'],
              'bosses':[b for b in bosses if b['id'] in slots],'alive':alive,'won':won,
              'act3_complete':raw['act3_complete']}
    result=reduce_score(spec,evidence)
    c=result['components']
    result.update(task_id=task['id'],protocol=PROTOCOL,scope='registered native full-run candidate',
                  progress_points=round(c['map_progress']+c['boss_progress']+c['act4_approach']+c['heart_progress'],6),
                  completion_points=c['native_completion'],quality_points=0.)
    return result,dict(evidence,task_id=task['id'],protocol=PROTOCOL,native_task_identity=task['entry'])


def fingerprint():
    paths=[PATH,Path(__file__),ROOT/'integrations/designed_scoring.py',
           ROOT/'harness/adapters/spire.py']
    paths.extend(Path(__file__).parent.glob('*.py'))
    paths.extend((Path(__file__).parent/'judge').glob('*.java'))
    return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(scoring_cache.read_bytes(p)).hexdigest()
        for p in sorted(set(paths))},sort_keys=True).encode()).hexdigest()


def build_task(design,base):
    import copy
    task=copy.deepcopy(base)
    task.update(id=design['id'].replace('-design-v1','-v1'),base_task_id=base['id'],
                title=design['title'],difficulty=design['demand_hypothesis'],
                difficulty_reason=design['selection_reason'],entry=copy.deepcopy(design['native']),
                objective=objective(GRADIENT_PROTOCOL,design['native']['character'],design['native']['ascension']),
                score=design['scoring']['formula'],scoring_protocol=PROTOCOL,
                qualification='integration_candidate; full per-task execution qualification pending',
                design=copy.deepcopy(design),**design['budget'])
    return task
