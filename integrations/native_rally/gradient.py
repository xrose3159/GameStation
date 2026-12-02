"""Fourteen locked original tracks, native lighting, and length-scaled budgets."""
import copy
import hashlib
import json
from pathlib import Path
from .. import scoring_cache
from ..suite_scoring import number,boolean,ScoreError

ROOT=Path(__file__).resolve().parents[2]
PATH=ROOT/'tasks/rally/gradient-stages-v1.json'
PROTOCOL='rally-gradient-native-route-v1'
SPEED_POLICY='rally-distance-over-penalized-time-v4'
SCORE_FORMULA=('Score = effective forward route distance in meters / charged seconds. '
    'Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. '
    'A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). '
    'A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), '
    'so crashing or stopping early never raises the score. '
    'Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. '
    'Score unit: m/s, higher is better; no fixed score cap.')
TIME_POLICY=('Valid finish: native driving time plus original penalties (already in the native clock; do not add them twice). '
    'No valid finish: max(that time, simulation budget).')


def speed_metrics(fraction, won, elapsed, budget, route_m):
    """Distance/charged-time ratio in m/s. Unfinished runs are charged at least the whole budget."""
    fraction=number({'v':fraction},'v',0,1)
    won=boolean({'v':won},'v')
    elapsed=number({'v':elapsed},'v')
    budget=number({'v':budget},'v')
    route_m=number({'v':route_m},'v')
    if budget<=0 or route_m<=0 or (won and elapsed<=0):
        raise ScoreError('Invalid effective-speed denominator')
    if elapsed>=3599:
        raise ScoreError('Native stage clock reached its clamp; exact penalized time is unavailable')
    progress=1. if won else fraction
    if progress>0 and elapsed<=0:raise ScoreError('Positive route distance without native time')
    # A crash or timeout must not freeze a high early average: any finish within budget beats any DNF.
    charged=elapsed if won else max(elapsed,budget)
    speed=route_m*progress/charged if charged>0 else 0.
    return {'policy':SPEED_POLICY,'effective_route_fraction':progress,
        'route_length_m':route_m,'effective_distance_m':route_m*progress,'effective_distance_km':route_m*progress/1000,
        'charged_seconds':charged,'native_time_with_penalties':elapsed,'simulation_budget':budget,
        'charged_budget_floor':not won and budget>elapsed,
        'effective_speed_mps':speed,'effective_speed_kmh':3.6*speed,
        'score_unit':'m/s','score_maximum':None,'penalties_in_native_clock':True,
        'score':speed}


def load():return json.loads(scoring_cache.read_text(PATH))


def select(value):
    rows=[s for s in load()['scenarios'] if value in (s['profile'],s['task_id'])]
    if len(rows)!=1:raise ValueError('Unknown original rally gradient stage')
    return rows[0]


def verify_task(task):
    s=select(task['id'])
    if task!=s['task']:raise ValueError('Rally gradient task differs from locked definition')
    return s


def score(task,raw):
    from ..rally_scenarios import verify_identity
    s=verify_task(task);verify_identity(s,raw)
    if raw.get('diagnostic',False) is not False or raw.get('infrastructure_error'):
        raise ScoreError('Unavailable rally evidence cannot receive a score')
    if raw.get('route_collector')!='native-local-route-arc-v2':raise ScoreError('Missing directed native route ledger')
    budget=task['game_seconds'];advanced=number(raw,'game_advance_ms')/1000
    # Integer frames are exact; float32 game_advance_ms is only the fallback.
    over=raw['advanced_frames']>round(budget*60) if 'advanced_frames' in raw else advanced>budget+1/60+1e-6
    if over:raise ScoreError('Rally simulation exceeded its locked task budget')
    elapsed=number(raw,'native_time_ms')/1000
    fraction=number(raw,'best_valid_route_fraction',0,1)
    finished=boolean(raw,'finished');damaged=boolean(raw,'terminal_damage')
    # The native arc is fixed at the first countdown sample (0 before); it must equal the registered length.
    measured=number(raw,'route_length') if 'route_length' in raw else 0
    if measured and abs(measured-s['route_length_m'])>.01:raise ScoreError('Native route length differs from registered stage')
    won=finished and not damaged
    if finished and elapsed<=0:raise ScoreError('Native finish without original time')
    metrics=speed_metrics(fraction,won,elapsed,budget,s['route_length_m'])
    result={'protocol':PROTOCOL,'game':'art_of_rally','task_id':task['id'],'score':round(metrics['score'],6),
            'won':won,'score_unit':'m/s','score_maximum':None,'components':{'effective_speed':round(metrics['score'],6)},
            'diagnostics':{**metrics,'finish_time_comparable':won,'time_policy':SCORE_FORMULA}}
    evidence={'protocol':PROTOCOL,'task_id':task['id'],'native_task_identity':raw['scenario_identity'],
              'best_valid_route_fraction':fraction,'game_seconds':advanced,'native_time_with_penalties':elapsed,
              'native_finish':finished,'terminal_damage':damaged,'simulation_budget':budget,
              'route_length_m':s['route_length_m'],'speed_metrics':metrics}
    return result,evidence


def build_scenario(design,base,scene):
    native=design['native'];key=f"gradient-{native['area']}-{native['scene_constant']}-{native['weather'].lower()}"
    task_id=design['id'].replace('-design-v1','-v1')
    s={**native,'profile':key,'scene':scene,'task_id':task_id,
       'country':scene.rstrip('0123456789'),'fixture_manifest':f'tasks/saves/rally-gradient/{key}/manifest.json'}
    task=copy.deepcopy(base)
    task.update(id=task_id,base_task_id=base['id'],title=design['title'],
                objective=f"Drive the original {s['country']} {s['stage']} forward stage with the 1960s Car_Mini, {s['weather']}. Standing start, native damage and recovery penalties, no stage restart. Simulation budget: {design['budget']['game_seconds']} seconds.",
                difficulty=design['demand_hypothesis'],difficulty_reason=design['selection_reason'],
                entry={**base['entry'],**{k:s[k] for k in ('stage','scene','car','weather','forward','profile')}},
                fixture={**base['fixture'],'manifest':s['fixture_manifest']},
                score=design['scoring']['formula'],scoring_protocol=PROTOCOL,
                qualification='integration_candidate; full per-stage execution qualification pending',**design['budget'])
    s['task']=task
    return s


def fingerprint():
    paths=[PATH,Path(__file__),ROOT/'integrations/rally_scenarios.py',ROOT/'harness/adapters/rally.py',
           ROOT/'integrations/native_rally/profiles.py',ROOT/'integrations/native_rally/GamebenchRally.cs']
    paths.extend((ROOT/'tasks/saves/rally-gradient').rglob('*.json'))
    return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(scoring_cache.read_bytes(p)).hexdigest()
        for p in sorted(paths)},sort_keys=True).encode()).hexdigest()
