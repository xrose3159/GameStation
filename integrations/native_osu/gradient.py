"""Full original native judgement objects, frozen before gameplay, then reconciled."""
import copy,hashlib,json,math
from pathlib import Path
from .. import scoring_cache
from ..designed_scoring import score as reduce_score,PROTOCOL as DESIGN_PROTOCOL
from .charts import select as chart_select,verify_identity as chart_identity
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
PATH=ROOT/'tasks/osu/gradient-original-charts-v1.json';PROTOCOL='osu-gradient-native-judgement-v1'
SCORE_FORMULA='Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.'
def load():return json.loads(scoring_cache.read_text(PATH))
def select(ident):
    rows=[r for r in load()['scenarios'] if ident in (r['task']['id'],r['chart_id'])]
    if len(rows)!=1:raise ValueError('Unknown locked original mania chart task')
    return rows[0]
def verify_task(task):
    row=select(task['id'])
    if task!=row['task']:raise ValueError('Changed original mania task')
    return row
def fingerprint():
    def compute():
        paths=list(HERE.glob('*.py'))+list(HERE.glob('*.json'))+[PATH,ROOT/'integrations/designed_scoring.py']
        paths+=list((ROOT/'harness/native').glob('*Osu*'))+[ROOT/'harness/native/osu_hook.py',ROOT/'harness/adapters/osu.py']
        paths+=list((ROOT/'tasks/saves/osu-gradient').rglob('*.json'))
        return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(scoring_cache.read_bytes(p)).hexdigest() for p in sorted(paths)},sort_keys=True).encode()).hexdigest()
    return scoring_cache.fingerprint(('osu-gradient',str(PATH)),compute,roots=(HERE,PATH.parent,ROOT/'tasks/saves/osu-gradient',ROOT/'harness/native'),files=(ROOT/'integrations/designed_scoring.py',ROOT/'harness/adapters/osu.py'))
def verify_identity(task,raw):
    row=verify_task(task);chart_identity(chart_select(row['chart_id']),raw)
    if raw.get('native_score_protocol')!=PROTOCOL or raw.get('native_score_fingerprint')!=fingerprint() or raw.get('diagnostic',False) is not False or raw.get('infrastructure_error'):
        raise ValueError('Unavailable original mania score source')
    if raw.get('native_chart_contract')!=row['native_contract']:raise ValueError('Changed full native chart judgement denominator')
    return row

def freeze_blocks(contract,chart):
    chart_identity(chart,contract)
    rows=contract['objects'];weights={};seen=set()
    for o in rows:
        ident=o['id'];maximum=o['maximum_weight'];time=o['root_head_ms']
        if not isinstance(ident,str) or ident in seen or type(maximum) not in (int,float) or not math.isfinite(maximum) or maximum<0 or type(time) not in (int,float) or not chart['first_note_ms']<=time<=chart['last_event_ms']:
            raise ValueError('Invalid original native judgement object')
        seen.add(ident)
        if maximum>0:
            block=str(int((time-chart['first_note_ms'])//10000));weights[block]=weights.get(block,0)+maximum
    if not weights or sum(weights.values())!=contract['maximum_base_score']:raise ValueError('Full native chart denominator mismatch')
    return weights

def score(task,raw):
    row=verify_identity(task,raw);contract=row['native_contract'];chart=chart_select(row['chart_id'])
    clock=raw.get('native_clock')
    if not isinstance(clock,dict) or clock.get('paused') is not True or clock.get('remaining_frames')!=0:
        raise ValueError('Missing acknowledged native chart clock')
    ticks=clock.get('ticks_elapsed');elapsed=clock.get('elapsed_game_seconds')
    if type(ticks) is not int or not 0<=ticks<=task['game_seconds']*240 or type(elapsed) not in (int,float) or not math.isfinite(elapsed) or not math.isclose(elapsed,ticks/240,abs_tol=1e-7):
        raise ValueError('Original chart simulation exceeded or differs from its locked budget')
    weights=freeze_blocks(contract,chart);objects={o['id']:o for o in contract['objects']};earned={b:0. for b in weights};events=raw['native_judgement_details'];seen=set()
    if [e['seq'] for e in events]!=list(range(1,len(events)+1)):raise ValueError('Incomplete native judgement sequence')
    for e in events:
        ident=e['object_id'];value=e['earned_weight']
        if ident not in objects or ident in seen or type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=objects[ident]['maximum_weight'] or e['maximum_weight']!=objects[ident]['maximum_weight'] or e['maximum_weight']<=0:
            raise ValueError('Invalid/repeated original judgement object')
        seen.add(ident);o=objects[ident];block=str(int((o['root_head_ms']-chart['first_note_ms'])//10000));earned[block]+=value
    if not math.isclose(raw['earned_base_score'],sum(earned.values()),rel_tol=0,abs_tol=1e-7) or raw['maximum_base_score']!=contract['maximum_base_score'] or raw['current_maximum_base_score']!=sum(objects[i]['maximum_weight'] for i in seen):
        raise ValueError('Native aggregate score differs from object ledger')
    if type(raw['finished']) is not bool or type(raw['failed']) is not bool:raise ValueError('Invalid native chart outcome')
    if raw['finished'] and not raw['failed'] and seen!={i for i,o in objects.items() if o['maximum_weight']>0}:raise ValueError('Native results missing full chart judgements')
    native_score=raw.get('score')
    if type(native_score) not in (int,float) or not math.isfinite(native_score) or not 0<=native_score<=2**53 or not seen and native_score!=0:
        raise ValueError('Missing/invalid native osu TotalScore')
    accuracy=sum(earned.values())/sum(weights.values());won=raw['finished'] and not raw['failed']
    spec=task['design'];evidence={'protocol':DESIGN_PROTOCOL,'status':'valid','task_id':spec['id'],'identity':spec['native'],
        'blocks':[{'id':b,'earned_weight':earned[b]} for b in weights],'won':won,'native_finished':raw['finished'],'failed':raw['failed'],
        'native_total_score':native_score,'full_chart_accuracy':accuracy}
    result=reduce_score(spec,evidence);c=result['components'];result.update(task_id=task['id'],protocol=PROTOCOL,
        progress_points=c['native_total_score'],quality_points=0,completion_points=0,
        native_total_score=native_score,full_chart_accuracy=accuracy,pass_95=won and accuracy>=.95,
        scope='original full-chart candidate; native entry and complete scoring denominator bound; execution qualification separate')
    return result,dict(evidence,task_id=task['id'],protocol=PROTOCOL)

def build_scenario(design,base,chart_id,contract):
    chart=chart_select(chart_id);design=copy.deepcopy(design);weights=freeze_blocks(contract,chart)
    design['scoring']['block_maximum_weights']=weights
    task=copy.deepcopy(base);task.update(id='osu-'+chart_id+'-gradient-v1',base_task_id=base['id'],title=chart['selection_title'],
        entry={'type':'fresh_chart',**design['native']},objective='Play the untouched original '+chart['selection_title']+' / '+str(chart['keys'])+'K, native speed without mods. Score is the original native TotalScore, including original combo and judgement rules. No additional accuracy, stability or completion points.',
        difficulty=design['demand_hypothesis'],difficulty_reason=design['selection_reason'],design=design,
        fixture={'type':'generated_chart_library','recipe':'integrations/native_osu/session.py','manifest':f'tasks/saves/osu-gradient/{chart_id}/manifest.json','required':['native-contract.json']},
        scoring_protocol=PROTOCOL,score=design['scoring']['formula'],score_unit='native_points',score_maximum=None,qualification='integration_candidate; original full chart, not converted/cut',**design['budget'])
    return {'chart_id':chart_id,'task':task,'native_contract':contract}
