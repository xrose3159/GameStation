"""Explicit native Portal fixture selection; archived challenge remains runnable."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEGACY_TASK = 'portal-advanced18-v1'
CANDIDATE_TASK = 'portal-chamber13-v1'


def configuration(task_id=LEGACY_TASK):
    if task_id.endswith('-gradient-v1'):
        from .gradient import select
        return select(task_id)['config']
    if task_id == CANDIDATE_TASK:
        return json.loads((ROOT / 'tasks/portal/chamber13-v1.json').read_text())
    if task_id != LEGACY_TASK:
        raise ValueError('Unknown Portal fixture: ' + str(task_id))
    return dict(task_id=LEGACY_TASK, map='testchmb_a_14_advanced',
                collector='portal-native-milestones-v1', stage='advanced_chamber_18',
                bootstrap='tasks/saves/portal-advanced18/bootstrap.json', game_seconds=600,
                exit={'receipt': 'a14_a15_trigger_elevator_close:OnTrigger:bonus.Complete'},
                milestones=json.loads((ROOT / 'tasks/scoring/fine-v3.json').read_text())['games']['portal']['milestones'])
