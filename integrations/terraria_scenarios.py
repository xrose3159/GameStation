"""Prospective native mechanical-boss task selection and unique-core scoring.

The draft scenarios are not registered or qualified by importing this module.
Destroyer segments share a core health pool; Prime arms are optional targets.
Neither can create extra scored pools or required kills.
"""
import copy
import hashlib
import json
import math
from pathlib import Path
from .fine_scoring import EvidenceError, num, flag, rows, unique, hp_fraction

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'tasks/terraria/mechanical-candidate-v1.json'
PROTOCOL = 'terraria-mechanical-candidate-v1'


def load():
    return json.loads(SPEC.read_text())


def select(name='twins'):
    found = [s for s in load()['scenarios'] if name in (s['scenario'], s['task']['id'])]
    if len(found) != 1:
        raise ValueError('Unknown Terraria mechanical-boss scenario')
    return found[0]


def verify_task(task):
    spec = select(task['id'])
    if task != spec['task']:
        raise ValueError('Terraria task differs from its registered candidate definition')
    return spec


def fingerprint():
    paths = [SPEC, Path(__file__), ROOT/'integrations/native_terraria/GamebenchTerraria.cs',
             ROOT/'integrations/native_terraria/InstrumentTerraria.cs', ROOT/'integrations/native_terraria/GradientTerraria.cs', ROOT/'integrations/fine_scoring.py']
    paths += [ROOT/s['task']['fixture']['manifest'] for s in load()['scenarios']]
    return hashlib.sha256(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                                     for p in paths},sort_keys=True).encode()).hexdigest()


def verify_identity(task, raw):
    spec = verify_task(task)
    identity = raw.get('scenario_identity')
    expected = {'scenario':spec['scenario'], 'world_seed':int(task['entry']['world_seed']),
                'summoning_item_type':spec['summoning_item_type'], 'entry_validated':True,
                'core_npc_types':[n['type'] for n in spec['core_npcs']]}
    if not isinstance(identity,dict) or set(identity)!=set(expected):
        raise EvidenceError('Missing native Terraria scenario identity')
    if any(type(identity[k]) is not type(v) or identity[k]!=v for k,v in expected.items()):
        raise EvidenceError('Native Terraria scenario identity mismatch')
    if any(type(t) is not int for t in identity['core_npc_types']):
        raise EvidenceError('Invalid native core NPC identity')
    collector = 'terraria-hp-pools-v1' if spec['scenario']=='twins' else 'terraria-core-hp-pools-v2'
    if raw.get('collector_version')!=collector or raw.get('difficulty')!='master' or raw.get('starting_max_hp')!=400:
        raise EvidenceError('Wrong native Terraria collector/difficulty/initial HP')
    return copy.deepcopy(identity)


def evaluate(task, raw, expected_fingerprint):
    if expected_fingerprint != fingerprint():
        raise EvidenceError('Missing or changed Terraria candidate scoring fingerprint')
    if 'diagnostic' in raw and raw['diagnostic'] is not False:
        raise EvidenceError('Diagnostic record is not a task score')
    if raw.get('infrastructure_error'):
        raise EvidenceError('Infrastructure failure is not a task score')
    identity = verify_identity(task,raw)
    spec = select(task['id'])
    pools = rows(raw,'boss_pools'); names=[p.get('name') for p in pools]
    unique(names,'native core pool')
    if set(names)!={n['name'] for n in spec['core_npcs']}:
        raise EvidenceError('Expected precisely the unique core pools; no arms/segments')
    for p in pools:
        spawned=flag(p,'spawned'); killed=flag(p,'killed')
        num(p,'max_hp',1,integer=True);num(p,'min_hp',0,p['max_hp'],integer=True)
        if not spawned and (killed or p['min_hp']!=p['max_hp']):
            raise EvidenceError('Unspawned core cannot earn progress')
        hp_fraction(p)
    kills=[p['name'] for p in pools if p['killed']]
    native_kills=raw.get('bosses_defeated')
    if not isinstance(native_kills,list):raise EvidenceError('Missing native core kill ledger')
    unique(native_kills,'native core kill')
    if set(native_kills)!=set(kills):raise EvidenceError('Core HP and native death ledgers disagree')
    elapsed=num(raw,'elapsed_game_seconds',0,540)
    ticks=num(raw,'ticks_elapsed',0,32400,integer=True)
    if not math.isclose(elapsed,ticks/60,rel_tol=0,abs_tol=.00001):
        raise EvidenceError('Terraria elapsed time differs from native ticks')
    hp=num(raw,'hp',0,400,integer=True);deaths=num(raw,'deaths',0,1,integer=True)
    dead=flag(raw,'dead');day=flag(raw,'day_time');terminal=flag(raw,'terminal')
    if dead != bool(deaths):raise EvidenceError('Native death fields disagree')
    won=len(kills)==len(pools) and hp>0 and not deaths and not day
    if won and not terminal:raise EvidenceError('Core victory must be a native terminal state')
    damage_points=50*sum(hp_fraction(p) for p in pools)/len(pools)
    kill_points=20*len(kills)/len(pools)
    progress=damage_points+kill_points;completion=20 if won else 0
    quality=5*hp/400+5*(1-elapsed/540) if won else 0
    score={'protocol':PROTOCOL,'task_id':task['id'],'game':'terraria','won':won,
           'progress_points':round(progress,6),'completion_points':completion,
           'quality_points':round(quality,6),'score':round(progress+completion+quality,6),
           'breakdown':{'core_health_depletion':damage_points,'native_core_kills':kill_points},
           'scope':'Prospective scoring; task comparability/native qualification/model discrimination pending'}
    evidence={'task_id':task['id'],'native_task_identity':identity,'boss_pools':copy.deepcopy(pools),
              'bosses_defeated':list(native_kills),'hp':hp,'deaths':deaths,'day_time':day,
              'ticks_elapsed':ticks,'elapsed_game_seconds':elapsed,'terminal':terminal,
              'scoring_fingerprint':expected_fingerprint}
    return score,evidence
