"""Locked original campaign entries and equal-wave/boss scoring."""
import copy,hashlib,json
from pathlib import Path
from .. import scoring_cache
from ..designed_scoring import score as reduce_score,PROTOCOL as DESIGN_PROTOCOL
from .gradient_scoring import evaluate,BOSSES
from .tasks import event_stream

ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
PATH=ROOT/'tasks/kingdom-frontiers/gradient-campaign-v1.json'
LOCKS=ROOT/'tasks/kingdom-frontiers/gradient-contract-locks-v1.json'
PROTOCOL='kingdom-gradient-wave-lineage-v1'


def digest(path):return hashlib.sha256(scoring_cache.read_bytes(path)).hexdigest()


def select(task_id):
    rows=[t for t in json.loads(scoring_cache.read_text(PATH))['tasks'] if t['id']==task_id]
    if len(rows)!=1:raise ValueError('Unknown locked original Kingdom Rush gradient task')
    return rows[0]


def verify_task(task):
    if task!=select(task['id']):raise ValueError('Original Kingdom Rush gradient task changed')
    return task


def fingerprint():
    def compute():
        paths=list(HERE.glob('*.py'))+list(HERE.glob('*.lua'))+list(HERE.glob('*.json'))+[PATH,LOCKS,ROOT/'integrations/designed_scoring.py']
        return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):digest(p) for p in sorted(paths)},sort_keys=True).encode()).hexdigest()
    return scoring_cache.fingerprint(('kingdom-gradient',str(PATH)),compute,roots=(HERE,PATH.parent),files=(ROOT/'integrations/designed_scoring.py',))


def verify_identity(task,raw):
    verify_task(task)
    from .session import MOUNT_SCRIPT
    manifest=json.loads(scoring_cache.read_text(HERE/'manifest.json'))
    receipt=raw['source_receipt'];entry=task['entry']
    expected={'archive':manifest['executable']['sha256'],
              'main.lua':hashlib.sha256((MOUNT_SCRIPT+scoring_cache.read_text(HERE/'observer.lua')).encode()).hexdigest(),
              'conf.lua':manifest['native_entry_hashes']['conf.lua'],
              'gamebench_original_main.lua':manifest['native_entry_hashes']['main.lua'],
              'profile':json.loads(scoring_cache.read_text(HERE/'gradient-profile-receipt.json'))['profile_sha256'],
              'bundled_libraries':manifest['bundled_libraries']}
    if any(receipt.get(k)!=v for k,v in expected.items()):raise ValueError('Native Kingdom Rush source/profile changed')
    if raw.get('native_score_protocol')!=PROTOCOL or raw.get('native_score_fingerprint')!=fingerprint():
        raise ValueError('Native Kingdom Rush gradient scoring changed')
    contract=raw['contract'];lock=json.loads(scoring_cache.read_text(LOCKS))['sha256'][f"{entry['level']}:{entry['difficulty']}"]
    if hashlib.sha256(json.dumps(contract,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=lock:
        raise ValueError('Original native wave/template contract changed')
    if contract['level']!=entry['level'] or contract['mode']!=1 or contract['difficulty']!=entry['difficulty']:raise ValueError('Native level identity mismatch')
    initial=raw['initial'];state=initial['state'];final=raw['final'];budget=raw['task_budget']
    expected_state=(entry['level'],1,entry['difficulty'],120,0,20,manifest['levels'][str(entry['level'])]['initial_gold'])
    if tuple(state.get(k) for k in ('level_idx','level_mode','level_difficulty','tick','wave_group_number','lives','player_gold'))!=expected_state:
        raise ValueError('Changed native initial defense')
    if state['selected_hero']!='hero_alric' or initial['progression']['native_progress']!=66 or set(initial['progression']['upgrades'].values())!={5}:
        raise ValueError('Changed native progression')
    gui=initial.get('gui')
    if not isinstance(gui,dict) or gui.get('notification_visible') is not False or gui.get('pause_visible') is not False:
        raise ValueError('Native initial defense is blocked by a GUI modal')
    if budget['game_seconds']!=task['game_seconds'] or budget['initial_frame']!=initial['frame'] or budget['advanced_frames']!=final['frame']-initial['frame'] or not 0<=budget['advanced_frames']<=task['game_seconds']*60:
        raise ValueError('Invalid native task budget')
    if initial['episode']!=final['episode'] or len(raw.get('attempts',[initial]))!=1:
        raise ValueError('One original attempt required; restart makes evidence unavailable')
    return entry


def score(task,raw):
    verify_identity(task,raw)
    if raw.get('diagnostic',False) is not False or raw.get('infrastructure_error'):raise ValueError('Unavailable native evidence')
    native=evaluate(raw['contract'],raw['initial'],raw['final'],event_stream(raw))
    spec=task['design'];evidence={'protocol':DESIGN_PROTOCOL,'status':'valid','task_id':spec['id'],
        'identity':spec['native'],**{k:native[k] for k in ('waves','bosses','won','lives')}}
    result=reduce_score(spec,evidence);c=result['components']
    result.update(task_id=task['id'],protocol=PROTOCOL,scope='registered native campaign candidate',
                  progress_points=round(c['wave_progress']+c['boss_progress'],6),
                  completion_points=c['native_completion'],quality_points=c['lives_preserved'])
    return result,dict(evidence,task_id=task['id'],protocol=PROTOCOL,wave_hp=native['wave_hp'],group_net_hp=native['group_net_hp'])


def build_task(design,base):
    task=copy.deepcopy(base);d=copy.deepcopy(design)
    level=d['native']['level'];d['scoring']['boss_slots']=[BOSSES[level]] if level in BOSSES else []
    task.update(id=f"krf-campaign-{level}{'-normal' if d['native']['difficulty']==2 else ''}-gradient-v1",base_task_id=base['id'],
                title=d['title'],objective=f"Defend this original {'Normal' if d['native']['difficulty']==2 else 'Veteran'} campaign level in ONE attempt. Use the native towers, Alric, reinforcements and meteors. No restart or paid consumables. Protect lives and defeat the original final wave and boss.", 
                difficulty=d['demand_hypothesis'],difficulty_reason=d['selection_reason'],
                entry={**base['entry'],**d['native']},score=d['scoring']['formula'],scoring_protocol=PROTOCOL,
                qualification='integration_candidate; full per-level execution qualification pending',design=d,**d['budget'])
    return task
