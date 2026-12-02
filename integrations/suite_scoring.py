"""Recomputable task scores. Inputs are private game receipts, never agent claims."""
import math
import json

class ScoreError(ValueError):pass


def number(data,key,low=0,high=math.inf,integer=False):
    value=data.get(key)
    if type(value) not in (int,float) or not math.isfinite(value) or not low<=value<=high or integer and int(value)!=value:
        raise ScoreError('Missing or invalid '+key)
    return value


def boolean(data,key):
    if type(data.get(key)) is not bool:raise ScoreError('Missing or invalid '+key)
    return data[key]


def score(game,evidence,task_id=None):
    e=evidence;quality=0.;progress=0.;won=False
    if 'diagnostic' in e and e['diagnostic'] is not False:raise ScoreError('Diagnostic gameplay mutations cannot receive benchmark scores')
    if game=='tower_defense':
        number(e,'waves_total',20,20,True);progress=number(e,'waves_cleared',0,20,True)/20
        hp=number(e,'hp_frac',0,1);won=e.get('result')=='won'
        if won and (progress!=1 or hp<=0):raise ScoreError('Contradictory tower-defense victory')
        quality=hp
    elif game=='overcooked':
        number(e,'target_served',8,8,True);progress=number(e,'served',0,8,True)/8
        won=e.get('result')=='won'
        if won:
            if progress!=1:raise ScoreError('Victory without all eight orders')
            elapsed=number(e,'completion_time_s',0,600)
            if not math.isclose(elapsed,number(e,'ticks_elapsed')/60,abs_tol=1e-6):raise ScoreError('Kitchen clock mismatch')
            quality=1-elapsed/600
    elif game=='baba_is_you':
        if e.get('level')!='142level':raise ScoreError('Wrong original Baba puzzle')
        won=boolean(e,'won')
        for k in ('moves','undos','restarts'):number(e,k,integer=True)
        return {'score':100. if won else 0.,'won':won,'progress':int(won),'quality':None}
    elif game=='art_of_rally':
        if task_id=='rally-germany-mini-afternoon-v2':
            expected=('hockweiler','Car_Mini','Afternoon','Germany1')
            if e.get('profile')!='bright':raise ScoreError('Bright benchmark requires its fixed task profile; practice evidence is separate')
        elif task_id in (None,'rally-finland-groupb-rain-v1'):
            expected=('noormarkku','Car_S1E2','Rain','Finland1')
        else:raise ScoreError('Unknown versioned rally task')
        if (e.get('stage'),e.get('car'),e.get('weather'),e.get('scene'))!=expected:
            raise ScoreError('Wrong original rally configuration')
        elapsed=number(e,'native_time_ms')/1000;advanced=number(e,'game_advance_ms')/1000
        won=boolean(e,'finished') and not boolean(e,'terminal_damage') and advanced<=600+1/60
        if won and elapsed<=0:raise ScoreError('Victory without a native finish time')
        progress=float(won);quality=max(0,1-elapsed/600)
    elif game=='spire':
        if e.get('character')!='IRONCLAD' or e.get('ascension')!=20:raise ScoreError('Wrong Spire profile')
        act1=boolean(e,'act1_complete');act2=boolean(e,'act2_complete');bosses=number(e,'act3_bosses_defeated',0,2,True)
        won=boolean(e,'act3_complete')
        if (act2 and not act1) or (bosses and not act2) or (won and bosses!=2):raise ScoreError('Invalid A20 boss sequence')
        progress=(int(act1)+int(act2)+bosses)/4
        hp=number(e,'hp');maximum=number(e,'max_hp',1)
        if hp>maximum or won and (hp<=0 or e.get('dead')):raise ScoreError('Invalid Spire HP')
        quality=hp/maximum
    elif game=='osu':
        accuracy=number(e,'accuracy',0,1)
        maximum=number(e,'maximum_base_score',1)
        earned=number(e,'earned_base_score',0,maximum)
        current_maximum=number(e,'current_maximum_base_score',0,maximum)
        effective=number(e,'minimum_accuracy',0,1)
        if not math.isclose(effective,earned/maximum,abs_tol=1e-9):raise ScoreError('Native full-chart accuracy mismatch')
        if earned>current_maximum or effective>accuracy+1e-9:raise ScoreError('Invalid native accuracy totals')
        finished=boolean(e,'finished');failed=boolean(e,'failed')
        if finished and not failed and not math.isclose(current_maximum,maximum,abs_tol=1e-6):
            raise ScoreError('Incomplete judgement totals at native results')
        won=finished and not failed and effective>=.95;progress=1. if won else effective;quality=max(0,(effective-.95)/.05)
    elif game=='terraria':
        if e.get('difficulty')!='master' or e.get('starting_max_hp')!=400:raise ScoreError('Wrong Terraria starting profile')
        defeated=e.get('bosses_defeated')
        if not isinstance(defeated,list) or len(set(defeated))!=len(defeated) or not set(defeated)<={'Retinazer','Spazmatism'}:
            raise ScoreError('Invalid original boss defeat records')
        progress=len(defeated)/2
        hp=number(e,'hp',0,400);elapsed=number(e,'elapsed_game_seconds')
        won=len(defeated)==2 and number(e,'deaths',integer=True)==0 and hp>0 and elapsed<=540
        quality=hp/400
    elif game=='portal':
        if e.get('judge_version')!='portal-native-v1' or e.get('fixture_id')!='portal-advanced18-v1' or boolean(e,'diagnostic'):raise ScoreError('Uncertified or diagnostic Portal evidence')
        ticks=number(e,'ticks_elapsed',0,36000,integer=True)
        if not math.isclose(number(e,'elapsed_game_seconds'),ticks/60,abs_tol=1e-7):raise ScoreError('Portal native clock mismatch')
        if boolean(e,'exit_reached') and e.get('exit_event')!='a14_a15_trigger_elevator_close:OnTrigger:bonus.Complete':raise ScoreError('Missing original Portal completion event')
        if e.get('map')!='testchmb_a_14_advanced':raise ScoreError('Wrong original Portal map')
        elapsed=number(e,'elapsed_game_seconds');number(e,'deaths',integer=True)
        won=boolean(e,'exit_reached') and elapsed<=600;progress=float(won);quality=max(0,1-elapsed/600)
    else:raise ScoreError('Not an active suite game')
    if game in ('tower_defense','overcooked'):
        if e.get('result') not in ('won','lost','running','incomplete'):raise ScoreError('Invalid authored game result')
        if number(e,'ticks_elapsed')>36000:won=False
    return {'score':round(60*progress+(20+20*quality if won else 0),6),
            'won':won,'progress':progress,'quality':quality if won else 0}


def aggregate(results):
    """Never omit unavailable games or replace infrastructure failures with zeros."""
    from integrations.suite import catalog
    expected={t['game'] for t in catalog()['tasks']}
    if len(results)!=len(expected) or {r.get('game') for r in results}!=expected:
        raise ScoreError('Exactly one valid result for each active game is required')
    modes={r.get('tool_mode','legacy') for r in results}
    if len(modes)!=1 or not modes<={'gui','hybrid','legacy'}:
        raise ScoreError('GUI, hybrid and legacy results must be aggregated separately')
    schemes={json.dumps(r.get('evaluation_scheme',{'name':'legacy-unlabelled'}),sort_keys=True) for r in results}
    if len(schemes)!=1:
        raise ScoreError('Evaluation schemes must be aggregated separately; historical results cannot be relabelled')
    protocols={r.get('protocol','integrations.suite_scoring-v2') for r in results}
    if len(protocols)!=1:raise ScoreError('Scoring protocol versions must be aggregated separately')
    if protocols=={'gamebench-fine-scoring-v3'}:
        from .scoring_protocol import fingerprint,FINE
        if any(r.get('scoring_fingerprint')!=fingerprint(FINE) for r in results):
            raise ScoreError('Missing or changed scoring rules fingerprint')
    declared=any('task_id' in r for r in results)
    task_ids={t['game']:t['id'] for t in catalog()['tasks']}
    if declared and any(r.get('task_id')!=task_ids[r['game']] for r in results):
        raise ScoreError('Task versions must match the active suite; archived tasks cannot be relabeled or mixed')
    budgets={t['game']:{k:t[k] for k in ('wall_seconds','max_calls')} for t in catalog()['tasks']}
    if any('evaluation_budget' in r for r in results):
        if any(r.get('evaluation_budget')!=budgets[r['game']] for r in results):
            raise ScoreError('Evaluation budgets must match the current standard task budgets; pilots and archived budgets cannot be mixed')
    values=[]
    for result in results:
        if result.get('error') or result.get('score') is None:raise ScoreError('Unavailable game result')
        values.append(number(result,'score',0,100))
    return {'games':len(expected),'evaluation_scheme':json.loads(next(iter(schemes))),'tool_mode':next(iter(modes)),'protocol':next(iter(protocols)),'task_ids':task_ids if declared else None,'mean_score':sum(values)/len(expected),'status':'development; difficulty calibration pending'}
