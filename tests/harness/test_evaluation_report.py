import copy
import json

import pytest

from integrations import evaluation_report as report
from integrations.scoring_dispatch import fingerprint
from integrations.suite import catalog
from integrations.suite_scoring import ScoreError

FINE = catalog()['scoring_protocol']


@pytest.fixture
def runs(tmp_path, monkeypatch):
    paths = []
    rows = {}
    stamp = fingerprint(FINE)
    for task in catalog()['tasks']:
        path = tmp_path / task['game']
        path.mkdir()
        paths.append(path)
        manifest = dict(version='test', game=task['game'], variant='full', flags={'memory': True},
                        provider={'model': 'synthetic-unit-fixture', 'transport': 'responses/native-tools'},
                        source_hashes={'runner.py': 'same-source'}, backend='vista', clock_mode='decision_pause',
                        tool_mode='gui', public_plan_memory={'enabled': True}, observation_timing={'simulation_hz': 60},
                        provider_recovery={'policy': 'test', 'maximum_retries_per_episode': task['max_calls'] - 1},
                        speed=1, latency_injection_ms=0,
                        budgets={**{k: task[k] for k in ('wall_seconds', 'max_calls')}, 'request_timeout': 240},
                        active_suite={'task': task, 'scoring': FINE, 'scoring_fingerprint': stamp, 'tool_mode': 'gui'})
        score = dict(score=10, won=False, progress_points=10, completion_points=0, quality_points=0)
        result = dict(purpose='agent-evaluation', game=task['game'], task_id=task['id'], protocol=FINE,
                      scoring_fingerprint=stamp, tool_mode='gui', summary={'status': 'call_budget', 'error': None},
                      formal_score=score)
        rows[path] = dict(game=task['game'], task_id=task['id'], protocol=FINE, scoring_fingerprint=stamp,
                          tool_mode='gui', offline=False, evaluation_budget={k: task[k] for k in ('wall_seconds', 'max_calls')}, **score)
        for name, data in (('manifest.json', manifest), ('task-result.json', result)):
            (path / name).write_text(json.dumps(data))
    monkeypatch.setattr(report, 'rescore', lambda path: copy.deepcopy(rows[path]))
    return paths, rows


def edit(path, filename, change):
    file = path / filename
    data = json.loads(file.read_text())
    change(data)
    file.write_text(json.dumps(data))


def test_full_standard_replicate_keeps_calibration_separate(runs):
    paths, _ = runs
    result = report.summarize(paths)
    assert result['mean_score'] == 10 and result['games'] == len(catalog()['tasks'])
    assert result['accepted'] is False and len(result['runs']) == len(catalog()['tasks'])


@pytest.mark.parametrize('change,match', [
    (lambda d: d['provider'].update(transport='offline'), 'offline'),
    (lambda d: d['provider'].update(transport='scripted-gui-smoke'), 'real API'),
    (lambda d: d['budgets'].update(max_calls=24), 'Short pilots'),
    (lambda d: d['source_hashes'].update({'runner.py': 'changed'}), 'configurations differ'),
    (lambda d: d['public_plan_memory'].update(enabled=False), 'configurations differ'),
    (lambda d: d['provider'].update(model='another-model'), 'configurations differ'),
    (lambda d: d['budgets'].update(request_timeout=360), 'configurations differ'),
    (lambda d: d.update(provider_pacing={'minimum_interval_seconds':60}), 'configurations differ'),
    (lambda d: d.update(action_binding={'mode':'request'}), 'configurations differ'),
    (lambda d: d['active_suite']['task'].update(max_calls=24), 'Task snapshot'),
    (lambda d: d.update(tool_mode='hybrid'), 'Tool mode'),
])
def test_provenance_budget_and_configuration_mismatches_are_rejected(runs, change, match):
    paths, _ = runs
    edit(paths[0], 'manifest.json', change)
    with pytest.raises(ScoreError, match=match):
        report.summarize(paths)


def test_offline_rescore_and_infrastructure_failures_are_not_zero_filled(runs):
    paths, rows = runs
    rows[paths[0]]['offline'] = True
    with pytest.raises(ScoreError, match='Offline'):
        report.summarize(paths)
    rows[paths[0]]['offline'] = False
    edit(paths[0], 'task-result.json', lambda d: d['summary'].update(status='error', error='429'))
    with pytest.raises(ScoreError, match='Infrastructure'):
        report.summarize(paths)


def test_no_duplicates_or_partial_suite(runs):
    paths, _ = runs
    for invalid in (paths[:-1], paths[:-1] + paths[:1]):
        with pytest.raises(ScoreError, match='distinct run directories'):
            report.summarize(invalid)


def test_recorded_score_must_match_private_evidence(runs):
    paths, _ = runs
    edit(paths[0], 'task-result.json', lambda d: d['formal_score'].update(score=100))
    with pytest.raises(ScoreError, match='scores disagree'):
        report.summarize(paths)


def test_native_game_tick_rate_is_not_a_different_harness(runs):
    paths, _ = runs
    edit(paths[0], 'manifest.json', lambda d: d['observation_timing'].update(simulation_hz=240))
    assert report.summarize(paths)['mean_score'] == 10


def test_recovered_serving_fault_does_not_enter_game_mean(runs):
    paths, _ = runs
    (paths[0]/'provider-errors.jsonl').write_text(json.dumps({'call': 1, 'retry': 1})+'\n')
    with pytest.raises(ScoreError, match='Serving affected'):
        report.summarize(paths)
