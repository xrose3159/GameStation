"""Explicit task-set execution and recomputation; legacy suite records stay separate."""
import copy
import hashlib
import json
from pathlib import Path

from . import task_sets as ts
from .scoring_cache import read_bytes, fresh_reads
from .suite_scoring import ScoreError


def digest(path):
    return hashlib.sha256(read_bytes(path)).hexdigest()


class TaskSetExecution:
    def __init__(self, catalog, task):
        self.path = Path(catalog).resolve()
        root = ts.ROOT.resolve()
        if not self.path.is_relative_to(root/'tasks/sets'):
            raise ValueError('Execution catalog must be inside the source tasks/sets directory')
        self.relative = str(self.path.relative_to(root))
        self.catalog_hash = digest(self.path)
        data = ts.load(self.path)
        registered = ts.select(data, task['id'])
        if registered != task:
            raise ValueError('Task snapshot differs from registered task-set entry')
        ts.implementation(task)
        self.task = copy.deepcopy(task)
        self.fingerprint = ts.scoring_fingerprint(self.path)
        self.coverage = ts.validate(data)

    def stamp(self, mode):
        if mode not in ('gui', 'hybrid'):
            raise ValueError('Unknown task-set tool mode')
        return {'schema':'gamebench-task-set-execution-v1',
                'catalog_path':self.relative, 'catalog_sha256':self.catalog_hash,
                'task':copy.deepcopy(self.task), 'tool_mode':mode,
                'scoring':ts.PROTOCOL, 'scoring_fingerprint':self.fingerprint,
                'coverage':self.coverage, 'accepted':False}

    def validate_native(self, raw):
        ts.verify_native_identity(self.task, raw)

    def score(self, raw, *, fresh=False):
        if fresh:
            with fresh_reads():
                return self.score(raw)
        if digest(self.path) != self.catalog_hash:
            raise ValueError('Task-set catalog changed during execution')
        return ts.score_task(self.path, self.task['id'], raw, self.fingerprint)


def context_from_manifest(manifest):
    if 'active_suite' in manifest or 'active_task_set' not in manifest:
        raise ScoreError('Expected one unambiguous task-set execution stamp')
    stamp = manifest['active_task_set']
    if stamp.get('schema') != 'gamebench-task-set-execution-v1':
        raise ScoreError('Unknown task-set execution schema')
    relative = Path(stamp['catalog_path'])
    if relative.is_absolute() or '..' in relative.parts:
        raise ScoreError('Unsafe task-set catalog path')
    context = TaskSetExecution(ts.ROOT/relative, stamp['task'])
    if stamp != context.stamp(manifest.get('tool_mode')):
        raise ScoreError('Task-set execution or scoring stamp changed')
    if manifest.get('game') != context.task['game']:
        raise ScoreError('Task and actual game differ')
    if manifest.get('source_hashes', {}).get(context.relative) != context.catalog_hash:
        raise ScoreError('Task-set catalog is not bound to the recorded source')
    return context


def scorer_for_manifest(manifest):
    if 'active_task_set' in manifest:
        return context_from_manifest(manifest).score
    from .scoring_dispatch import evaluate
    stamp = manifest['active_suite']
    return lambda raw: evaluate(stamp['scoring'], stamp['task'], raw, stamp['scoring_fingerprint'])


def rescore(output):
    output = Path(output)
    manifest = json.loads((output/'manifest.json').read_text())
    context = context_from_manifest(manifest)
    summary = json.loads((output/'summary.json').read_text())
    if summary.get('error') or summary.get('status') not in ('game_terminal','wall_budget','call_budget'):
        raise ScoreError('Infrastructure-aborted or incomplete task-set evaluation')
    raw = json.loads((output/'private/outcome.json').read_text())
    result, _ = context.score(raw, fresh=True)
    budgets = {k:manifest['budgets'][k] for k in ('wall_seconds','max_calls')}
    inference = manifest.get('inference_budget', {}).get('policy', 'included')
    return {**result, 'task_id':context.task['id'], 'game':context.task['game'],
            'tool_mode':manifest['tool_mode'], 'protocol':ts.PROTOCOL,
            'evaluation_scheme':manifest.get('evaluation_scheme',{'name':'legacy-unlabelled'}),
            'scoring_fingerprint':context.fingerprint,
            'catalog_sha256':context.catalog_hash,
            'offline':manifest['provider'].get('transport') == 'offline',
            'evaluation_budget':budgets if inference == 'included' else {**budgets, 'inference_budget':inference},
            'standard_budget':budgets == {k:context.task[k] for k in budgets} and inference == 'included',
            'protocol_status':'development; full task-set qualification and model calibration pending'}


def doctor(task):
    from . import suite
    base = ts.implementation(task)
    # Seed variants intentionally share the same immutable unlock/save profile;
    # fixture ownership stays with its original task. Native seed is checked later.
    fixture_owner = base if task['game'] == 'spire' else task
    result = suite.doctor(fixture_owner)
    return dict(result, task_id=task['id'], fixture_owner_task_id=fixture_owner['id'])
