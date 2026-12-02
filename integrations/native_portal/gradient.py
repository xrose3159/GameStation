"""Fourteen original map identities and coherent native event scoring."""
import copy,hashlib,json,math
from pathlib import Path
from .. import scoring_cache

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
PATH=ROOT/'tasks/portal/gradient-maps-v1.json';PROTOCOL='portal-gradient-native-effects-v2'

def load():return json.loads(scoring_cache.read_text(PATH))
def select(ident):
    rows=[r for r in load()['scenarios'] if ident in (r['task']['id'],r['config']['map'])]
    if len(rows)!=1:raise ValueError('Unknown original Portal gradient map')
    return rows[0]
def verify_task(task):
    row=select(task['id'])
    if task!=row['task']:raise ValueError('Locked Portal native task changed')
    return row
def fingerprint():
    def compute():
        paths=list(HERE.glob('*.py'))+list(HERE.glob('*.cpp'))+list(HERE.glob('*.c'))+[PATH]+list((ROOT/'tasks/saves/portal-gradient').rglob('*.json'))
        return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(scoring_cache.read_bytes(p)).hexdigest() for p in sorted(paths)},sort_keys=True).encode()).hexdigest()
    return scoring_cache.fingerprint(('portal-gradient',str(PATH)),compute,roots=(HERE,PATH.parent,ROOT/'tasks/saves/portal-gradient'))
def verify_identity(task,raw):
    config=verify_task(task)['config']
    if raw.get('map')!=config['map'] or raw.get('fixture_id')!=task['id'] or raw.get('progress_collector')!=config['collector']:
        raise ValueError('Wrong original Portal map/collector')
    if raw.get('native_score_protocol')!=PROTOCOL or raw.get('native_score_fingerprint')!=fingerprint() or raw.get('source_bsp_sha256')!=config['source_bsp_sha256']:
        raise ValueError('Changed original Portal source/scoring stamp')
    if raw.get('diagnostic',False) is not False or raw.get('infrastructure_error'):raise ValueError('Unavailable native evidence')
    if raw.get('paused') is not True or raw.get('remaining_frames')!=0:raise ValueError('Unacknowledged native state')
    if raw.get('tick_interval') is None or abs(raw['tick_interval']-1/60)>1e-7:raise ValueError('Wrong native clock')
    return config

def predicate(rule,values):
    if isinstance(rule,str):return float(values[rule])
    if 'signal' in rule:return float(values[rule['signal']])
    if 'scaled' in rule:return rule['scaled']*predicate(rule['predicate'],values)
    if 'any_of' in rule:return max(predicate(x,values) for x in rule['any_of'])
    if 'all_of' in rule:return min(predicate(x,values) for x in rule['all_of'])
    if 'fraction_of' in rule:return sum(predicate(x,values) for x in rule['fraction_of'])/len(rule['fraction_of'])
    raise ValueError('Unknown locked native predicate')

def score(task,raw):
    config=verify_identity(task,raw);events=raw['native_output_events'];spec=config['design']['scoring'];budget=task['game_seconds']
    ticks=raw['ticks_elapsed'];elapsed=raw['elapsed_game_seconds'];attempt=raw['native_attempt'];deaths=raw['deaths']
    if type(ticks) is not int or not 0<=ticks<=budget*60 or not math.isclose(elapsed,ticks/60,abs_tol=1e-6):raise ValueError('Invalid native budget time')
    if type(attempt) is not int or type(deaths) is not int or not 0<=attempt<=deaths:raise ValueError('Invalid native attempt history')
    if type(raw['dead']) is not bool or type(raw['exit_reached']) is not bool:raise ValueError('Invalid native outcome')
    if not isinstance(events,list) or [e['seq'] for e in events]!=list(range(1,len(events)+1)) or len(events)!=raw['native_event_seq']:
        raise ValueError('Incomplete native Portal output stream')
    signals={s['id']:s for s in config['signals']};derived=config.get('derived_latches',[]);empty={s:False for s in signals}|{s['id']:False for s in derived};values=dict(empty);best=0.;best_detail={};best_witness=None;current_attempt=0;previous_tick=0;won=False;best_exit_safe=False
    snapshots=[]
    # All events at one native tick form one state. Never score a transient
    # activation before another button's release in the same simulation tick.
    groups=[]
    for e in events:
        if type(e['attempt']) is not int or type(e['tick']) is not int or not 0<=e['attempt']<=attempt or not previous_tick<=e['tick']<=ticks:
            raise ValueError('Invalid native event lineage/time')
        previous_tick=e['tick']
        if type(e['value']) is not bool or type(e['alive']) is not bool:raise ValueError('Invalid original output state')
        if not groups or (e['attempt'],e['tick'])!=(groups[-1][0]['attempt'],groups[-1][0]['tick']):groups.append([])
        groups[-1].append(e)
    for group in groups:
        group_alive=all(e['alive'] for e in group)
        if group[0]['attempt']<current_attempt:raise ValueError('Native attempt moved backward')
        if group[0]['attempt']!=current_attempt:
            current_attempt=group[0]['attempt'];values=dict(empty)
        previous_values=dict(values)
        for e in group:
            ident=e['signal']
            if ident=='native_exit':
                if not e['value'] or not group_alive or current_attempt!=attempt:raise ValueError('Invalid native exit receipt')
                won=True;continue
            if ident not in signals or signals[ident]['latch'] and not e['value']:raise ValueError('Unknown native signal/reset')
            if group_alive:values[ident]=e['value']
        if group_alive:
            for derived_rule in derived:
                # Sequential checkpoints must follow an earlier native tick,
                # never retroactively unlock a checkpoint visited out of order.
                previous=derived_rule.get('previous')
                fresh=not previous or any(e['signal']==derived_rule['predicate'] and e['value'] for e in group)
                if fresh and (not previous or previous_values[previous]) and predicate(derived_rule['predicate'],values):values[derived_rule['id']]=True
        detail={m['id']:m['points']*predicate(m['native_predicate'],values) for m in spec['milestones']}
        exit_safe=group_alive and bool(predicate(spec['exit_safe_predicate'],values))
        partial=(80. if exit_safe else min(80.,sum(detail.values()))) if group_alive else 0.
        if group_alive and partial>=best:
            best=partial;best_detail=detail;best_exit_safe=exit_safe
            best_witness={'attempt_id':str(current_attempt),'tick':group[0]['tick'],
                          'event_sequences':[e['seq'] for e in group],'values':dict(values)}
        snapshots.append({'attempt_id':str(current_attempt),'state_id':str(group[0]['tick']),'values':dict(values),'points':partial,'alive':group_alive})
    if raw['exit_reached']!=won or won and raw['dead']:raise ValueError('Native exit and outcome disagree')
    if won and raw.get('exit_event')!=config['exit']['receipt']:raise ValueError('Wrong map exit event')
    progress=80. if won else best;completion=20. if won else 0.
    result={'protocol':PROTOCOL,'task_id':task['id'],'game':'portal','score':round(progress+completion,6),'won':won,
            'progress_points':round(progress,6),'completion_points':completion,'quality_points':0,
            'components':{'causal_progress':round(progress,6),'native_completion':completion},'diagnostics':{'milestones':best_detail,'coherent_partial_witness':best_witness,'native_completion_override':won,'exit_safe_override':best_exit_safe,'route_closure_points':max(0.,progress-sum(best_detail.values()))},
            'scope':'original native map candidate; full per-map qualification pending'}
    return result,{'protocol':PROTOCOL,'task_id':task['id'],'native_task_identity':task['entry'],'snapshots':snapshots,'native_exit':won}

def build_task(config,base):
    design=config['design'];t=copy.deepcopy(base);name=config['map']
    t.update(id=config['task_id'],base_task_id=base['id'],title=design['title'],difficulty=design['demand_hypothesis'],difficulty_reason=design['selection_reason'],
             objective='Complete this original '+design['title']+'. Begin at the original primary map spawn and retain the native equipment acquisition. Death reloads the same map without resetting evaluation budgets. Native final exit gives 100; the final exit safe side gives 80; other partial credit follows the published native effects.',
             entry={**base['entry'],**design['native'],'portal_gun':'native_map_equipment'},fixture={'type':'native_map_bootstrap','recipe':'integrations/native_portal/gradient_fixture.py','changes_geometry':False,'manifest':f'tasks/saves/portal-gradient/{name}/manifest.json','required':['bootstrap.json']},
             score=design['scoring']['formula'],scoring_protocol=PROTOCOL,design=copy.deepcopy(design),qualification='integration_candidate; per-map qualification pending',**design['budget'])
    return t
