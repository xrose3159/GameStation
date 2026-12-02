"""Registered original stages with common Mini/afternoon conditions; no driving shortcuts."""
from pathlib import Path
import copy,json,math,struct
from .fine_scoring import evaluate as arithmetic,PROTOCOL as FINE
from .suite_scoring import number,boolean,ScoreError

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/'tasks/rally/scenarios-v1.json'
BASE_ID='rally-germany-mini-afternoon-v2'
IDENTITY=('profile','stage','scene','car','weather','area','scene_constant','distance_km','road_primary','road_secondary','forward')

def load():
    data=json.loads(PATH.read_text())
    if data['schema']!='rally-three-stage-candidate-v1' or len(data['scenarios'])!=3:
        raise ValueError('Invalid registered rally catalog')
    if len({(s['scene'],s['stage']) for s in data['scenarios']})!=3:
        raise ValueError('Rally tasks require distinct original stages')
    return data

def select(value):
    rows=[s for s in load()['scenarios'] if value in (s['profile'],s['task_id'])]
    if not rows:
        from .native_rally.gradient import select as gradient_select
        return gradient_select(value)
    if len(rows)!=1:raise ValueError('Unregistered rally scenario')
    return rows[0]

def expected_identity(s):return {k:s[k] for k in IDENTITY}

def verify_identity(s,raw):
    actual=raw.get('scenario_identity')
    if not isinstance(actual,dict) or set(actual)!=set(IDENTITY):raise ValueError('Native rally identity missing or incomplete')
    for k,v in expected_identity(s).items():
        a=actual[k]
        if k=='distance_km':
            if type(a) not in (int,float) or not math.isfinite(a) or not 0<a<1000 or struct.pack('f',a)!=struct.pack('f',v):
                raise ValueError('Native rally distance differs')
        elif type(a) is not type(v) or a!=v:raise ValueError('Native rally identity differs: '+k)
    for key in ('profile','stage','scene','car','weather'):
        if raw.get(key)!=s[key]:raise ValueError('Native rally public identity differs: '+key)

def expected_task(s):
    from .suite import task_for
    task=copy.deepcopy(task_for(BASE_ID));task['base_task_id']=BASE_ID;task['id']=s['task_id']
    task['title']=f"art of rally：{s['stage'].title()} 晴朗下午 / Mini"
    if s['task_id']!=BASE_ID:
        task['objective']=f"驾驶1960s Mini完成{s['country']} {s['stage'].title()}正向下午赛段，600模拟秒上限，原生损伤与恢复罚时生效，禁止重开刷起点。"
        task['difficulty_reason']=f"原版{s['distance_km']:.1f}km完整赛段，固定90hp Mini和晴朗下午；实际弯道、路面和模型难度仍需原生资格验证及校准。"
    task['entry']={**task['entry'],**{k:s[k] for k in ('stage','scene','car','weather','forward','profile')}}
    task['fixture']={**task['fixture'],'manifest':s['fixture_manifest']}
    return task

def verify_task(task):
    if task.get('scoring_protocol')=='rally-gradient-native-route-v1':
        from .native_rally.gradient import verify_task as gradient_verify
        return gradient_verify(task)
    s=select(task['id']);expected=expected_task(s)
    for key in ('id','base_task_id','game','entry','fixture','objective','score','clock','wall_seconds','max_calls','game_seconds'):
        if task.get(key)!=expected.get(key):raise ValueError('Unregistered rally task field: '+key)
    return s

def score(task,raw):
    if task.get('scoring_protocol')=='rally-gradient-native-route-v1':
        from .native_rally.gradient import score as gradient_score
        return gradient_score(task,raw)
    s=verify_task(task);verify_identity(s,raw)
    if raw.get('diagnostic',False) is not False or raw.get('infrastructure_error'):raise ScoreError('Diagnostic or infrastructure record cannot receive task score')
    if raw.get('route_collector')!='native-local-route-arc-v2':raise ScoreError('Missing native local route arc collector')
    elapsed=number(raw,'native_time_ms')/1000;advanced=number(raw,'game_advance_ms')/1000
    finished=boolean(raw,'finished');damaged=boolean(raw,'terminal_damage')
    won=finished and not damaged and advanced<=600+1/60
    evidence={'protocol':FINE,'task_id':BASE_ID,'diagnostic':False,'won':won,
              'best_valid_route_fraction':number(raw,'best_valid_route_fraction',0,1),
              'game_seconds':advanced,'native_finish_seconds_including_penalties':elapsed,
              'terminal_damage':damaged,'native_finish':finished}
    scored=arithmetic('art_of_rally',evidence)
    # Reuse the common numeric rule after validating the actual variant. Never
    # rewrite raw native stage/car identity to impersonate the original task.
    return dict(scored,task_id=task['id']),dict(evidence,task_id=task['id'],arithmetic_task_family=BASE_ID,native_task_identity=raw['scenario_identity'])
