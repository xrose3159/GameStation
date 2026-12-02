"""Locked task identity and original-score normalization; evidence is private."""
import hashlib
import json
import math
from pathlib import Path
from .design import ROOT, PROTOCOL
from .. import scoring_cache

HERE = Path(__file__).parent
TASKS = ROOT / 'tasks/overcooked2/campaign-tasks-v1.json'
SCORE_POINTS = (0, 30, 60, 90, 100)


def fingerprint():
    return scoring_cache.fingerprint(('overcooked2', str(HERE), str(TASKS)),
        _fingerprint, roots=(HERE,),
        files=(TASKS, ROOT/'tasks/overcooked2/original-level-catalog-v1.json',
               ROOT/'integrations/scoring_cache.py'))


def _fingerprint():
    paths = [*HERE.glob('*.py'), *HERE.glob('*.cs'), TASKS,
             ROOT/'tasks/overcooked2/original-level-catalog-v1.json',
             ROOT/'integrations/scoring_cache.py']
    payload = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sorted(paths)}
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def select(task_id='overcooked2-1-3-v1'):
    choices = [t for t in json.loads(scoring_cache.read_text(TASKS))['tasks'] if t['id']==task_id]
    require(len(choices)==1, 'Unknown original Overcooked task')
    return choices[0]


def verify_task(task):
    require(task == select(task['id']), 'Overcooked task differs from locked task')
    return task


def verify_state(task, state, *, initial=False):
    e = task['entry']; c = task['native_contract']
    for key, expected in {'scene':e['scene'], 'level_id':e['level_index'],
                          'directory':e['directory'], 'players':1, 'chefs':2,
                          'dlc':-1, 'new_game_plus':False, 'game_mode':'Campaign', 'config':c['config'],
                          **{k:c[k] for k in ('one_star','two_star','three_star','four_star')}}.items():
        require(type(state.get(key)) is type(expected) and state[key]==expected, 'Wrong native Overcooked identity: '+key)
    require(state.get('ready') is True and state.get('paused') is True and not state.get('error'), 'Native kitchen not ready/paused or has an error')
    require(state.get('remaining_frames')==0, 'Unacknowledged native frames')
    require(type(state.get('time_limit')) in (int,float) and state['time_limit']==c['time_limit'], 'Native duration changed')
    for key in ('advanced_frames','command_id','base_score','tips','deductions','deliveries'):
        require(type(state.get(key)) is int and state[key]>=0, 'Invalid native counter: '+key)
    require(type(state.get('points')) is int and state['points']==state['base_score']+state['tips']-state['deductions'], 'Native net score and components disagree')
    require(type(state.get('terminal')) is bool and type(state.get('in_round')) is bool, 'Missing native round outcome')
    require(type(state.get('round_elapsed')) in (int,float) and math.isfinite(state['round_elapsed']) and state['round_elapsed']>=0, 'Invalid native timer')
    require(state['advanced_frames']<=task['game_seconds']*60, 'Simulation budget exceeded')
    if initial:
        require(state['advanced_frames']==0 and state['command_id']==0 and not state['terminal'] and state['in_round'], 'Wrong initial native round boundary')
        require(all(state[k]==0 for k in ('base_score','tips','deductions','deliveries','points')), 'Nonempty initial score')


def verify_identity(task, raw):
    verify_task(task)
    require(raw.get('native_score_protocol')==PROTOCOL, 'Missing native Overcooked score protocol')
    require(raw.get('native_score_fingerprint')==fingerprint(), 'Overcooked scorer/observer changed')
    require(raw.get('original_assembly_sha256')==task['original_assembly_sha256'], 'Original Overcooked assembly changed')
    require(raw.get('task_id')==task['id'], 'Wrong Overcooked task')
    require(raw.get('setup')=={'index':task['entry']['level_index'],'dlc':-1,'rng_seed':task['entry']['rng_seed']}, 'Native bootstrap identity changed')
    require(raw.get('game_seconds')==task['game_seconds'], 'Wrong simulation budget')
    verify_state(task,raw['initial'],initial=True)
    verify_state(task,raw['final'])
    return task['entry']


def normalized_score(net, thresholds):
    require(type(net) in (int,float) and math.isfinite(net), 'Invalid net score')
    require(len(thresholds)==4 and all(type(t) in (int,float) and math.isfinite(t) for t in thresholds)
            and 0<thresholds[0]<thresholds[1]<thresholds[2]<thresholds[3], 'Invalid score boundaries')
    knots = list(zip([0,*thresholds],SCORE_POINTS))
    net = max(0,net)
    for (x0,y0),(x1,y1) in zip(knots,knots[1:]):
        if net <= x1:
            return y0+(y1-y0)*(net-x0)/(x1-x0)
    return 100.0


def round_consumed(task, final):
    """The budget is game time: the round ended natively or used its whole simulation cap."""
    return final.get('terminal') is True or final.get('advanced_frames',0)>=task['game_seconds']*60


def played_fraction(task, final):
    """Share of the game-time budget actually played; unplayed time scores zero."""
    return 1.0 if round_consumed(task,final) else final['advanced_frames']/(task['game_seconds']*60)


def score(task, raw):
    identity = verify_identity(task,raw)
    s = raw['final']
    targets = [task['native_contract'][k] for k in ('one_star','two_star','three_star','four_star')]
    played = normalized_score(s['points'],targets)
    fraction = played_fraction(task,s)
    value = played*fraction
    result = {'task_id':task['id'], 'game':'overcooked2', 'score':round(value,6),
              'progress_points':round(value,6), 'completion_points':0, 'quality_points':0,
              'won':s['terminal'] and s['points']>=targets[2], 'native_round_finished':s['terminal'],
              'native_net_score':s['points'], 'successful_deliveries':s['deliveries'],
              'base_meal_points':s['base_score'], 'tips':s['tips'],
              'expired_order_deductions':s['deductions'],
              'reference_thresholds_reached':sum(s['points']>=t for t in targets),
              'simulated_seconds':s['advanced_frames']/60,
              'played_fraction':round(fraction,6), 'unprorated_score':round(played,6),
              'scoring_protocol':PROTOCOL}
    evidence = {'native_task_identity':identity,'normalization_knots':list(zip([0,*targets],SCORE_POINTS)),
                'truncation':{'round_consumed':fraction==1.0,'played_frames':s['advanced_frames'],
                              'budget_frames':task['game_seconds']*60,'played_fraction':fraction},
                'final_net_score_components':{k:s[k] for k in ('points','base_score','tips','deductions','deliveries')},
                'native_score_fingerprint':raw['native_score_fingerprint'],
                'four_star_reference_policy':'Normal campaign run; fourth threshold is a score reference, not a claimed native NG+ star.'}
    return result,evidence
