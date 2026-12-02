"""Locked supported Baba task definitions; registration is not qualification."""
import json
from pathlib import Path
from . import suite
from .native_baba.session import original_level_spec

PRISON_TASK = Path(__file__).resolve().parents[1]/'tasks/baba/prison-task-v1.json'
INSULATION_TASK = Path(__file__).resolve().parents[1]/'tasks/baba/insulation-task-v1.json'

def verify_task(task):
    base = suite.task_for('baba_is_you')
    if task['id'] == base['id']:
        expected = dict(base, base_task_id=base['id'])
        key = 'out-at-sea'
    elif task['id'] == 'baba-prison-v1':
        expected = json.loads(PRISON_TASK.read_text())
        key = 'prison'
    elif task['id'] == 'baba-insulation-v1':
        expected = json.loads(INSULATION_TASK.read_text())
        key = 'insulation'
    else:
        raise ValueError('Baba task has no qualified entry/scoring implementation')
    if json.dumps(task, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError('Baba task, budget, entry or scoring description differs from locked definition')
    spec = original_level_spec(key)
    if task['entry']['level'] != spec['level'] or task['entry']['world'] != spec['world']:
        raise ValueError('Baba original level differs from registered task')
    if key in ('prison','insulation'):
        fixture = suite.ROOT/task['fixture']['manifest']
        if not suite.fixture_check(task)['ready'] or json.loads((fixture.parent/'original-level.json').read_text()) != spec:
            raise ValueError('Baba original-level fixture differs from locked native asset definition')
    return key

def verify_identity(task, raw):
    key = verify_task(task)
    collector = {'prison':'baba-prison-causal-v2','insulation':'baba-insulation-causal-v1','out-at-sea':'baba-native-causal-v1'}[key]
    if raw.get('level') != task['entry']['level'] or raw.get('progress_collector') != collector:
        raise ValueError('Baba native level or causal collector does not match selected task')
    if raw.get('diagnostic') or raw.get('infrastructure_error'):
        raise ValueError('Baba diagnostic/infrastructure record cannot receive a task score')
    return {'world':task['entry']['world'], 'level':raw['level'], 'collector':collector}
