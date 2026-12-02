import json

import pytest

from integrations import run_bank


def cell(game, task_id, score, unit='points', output='o'):
    return {'game': game, 'task_id': task_id, 'score': score, 'unit': unit,
            'output': output, 'status': 'game_terminal', 'reason': None if score is not None else 'x'}


def test_summary_weights_tasks_within_game_and_never_zero_fills():
    summary = run_bank.summarize([
        cell('baba_is_you', 'b1', 100.), cell('baba_is_you', 'b1', 0., output='o2'),
        cell('baba_is_you', 'b2', 20.),
        cell('portal', 'p1', 80.), cell('portal', 'p2', None),
        cell('art_of_rally', 'r1', 12.5, unit='m/s'),
    ])
    assert summary['games']['baba_is_you']['mean'] == 35.
    assert summary['games']['portal']['mean'] == 80.
    assert summary['games']['portal']['complete'] is False
    assert summary['games']['art_of_rally']['unit'] == 'm/s'
    # Rally speed is never mixed into the 0-100 mean.
    assert summary['overall_points_mean'] == 57.5
    assert summary['complete'] is False


def write_result(path, **report):
    path.mkdir(parents=True)
    (path/'task-result.json').write_text(json.dumps(report))


def test_read_cell_rejects_foreign_task_and_out_of_range_scores(tmp_path):
    task = {'id': 't', 'game': 'portal'}
    write_result(tmp_path/'a', task_id='t', purpose='agent-evaluation',
                 formal_score={'score': 42.}, summary={'status': 'game_terminal'})
    assert run_bank.read_cell(tmp_path/'a', task) == (42., 'game_terminal', None)
    write_result(tmp_path/'b', task_id='other', purpose='agent-evaluation', formal_score={'score': 42.})
    assert run_bank.read_cell(tmp_path/'b', task)[0] is None
    write_result(tmp_path/'c', task_id='t', purpose='agent-evaluation', formal_score={'score': 420.})
    assert run_bank.read_cell(tmp_path/'c', task)[0] is None
    write_result(tmp_path/'d', task_id='t', purpose='agent-evaluation', formal_score=None,
                 score_unavailable_reason='provider_unavailable')
    assert run_bank.read_cell(tmp_path/'d', task) == (None, 'unknown', 'provider_unavailable')
    assert run_bank.read_cell(tmp_path/'missing', task)[0] is None


def test_registered_bank_selection():
    tasks = run_bank.load_tasks(run_bank.DEFAULT)
    assert len(tasks) == 142
    assert {t['game'] for t in run_bank.select(tasks, None, ['baba'])} == {'baba_is_you'}
    with pytest.raises(SystemExit):
        run_bank.select(tasks, ['no-such-task'], None)
