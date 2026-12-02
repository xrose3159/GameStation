import pytest
from integrations.native_rally.profiles import practice_score, validate_profile_state
from integrations.suite_scoring import score, ScoreError


def evidence():
    return dict(profile='easy', stage='hockweiler', car='Car_Mini', weather='Afternoon',
                scene='Germany1', native_time_ms=300000, game_advance_ms=300000,
                finished=True, terminal_damage=False)


def test_practice_score_is_separate_from_benchmark():
    e=evidence()
    result=practice_score(e)
    assert result['score']==90 and result['practice_only']
    with pytest.raises(ScoreError):score('art_of_rally',e)
    with pytest.raises(ValueError):validate_profile_state('benchmark',e)


@pytest.mark.parametrize('change', [dict(finished=False),dict(terminal_damage=True),dict(game_advance_ms=601000)])
def test_practice_requires_valid_finish(change):
    assert practice_score({**evidence(),**change})['score']==0


def test_practice_rejects_wrong_scene():
    with pytest.raises(ValueError):practice_score({**evidence(),'scene':'Finland1'})


def test_bright_benchmark_cannot_relabel_practice_or_rain_evidence():
    from integrations.suite import task_for,task_start_options,fixture_check
    task=task_for('art_of_rally')
    assert task['id']=='rally-germany-mini-afternoon-v2'
    assert task_start_options(task)['rally_profile']=='bright'
    assert fixture_check(task)['ready']
    current={**evidence(),'profile':'bright'}
    assert score('art_of_rally',current,task_id=task['id'])['score']==90
    with pytest.raises(ScoreError):score('art_of_rally',evidence(),task_id=task['id'])
    with pytest.raises(ScoreError):score('art_of_rally',current,task_id='rally-finland-groupb-rain-v1')
    with pytest.raises(ScoreError):score('art_of_rally',current,task_id='unknown')


def test_versioned_aggregate_rejects_old_rally_task():
    from integrations.suite import catalog
    from integrations.suite_scoring import aggregate
    rows=[{'game':t['game'],'task_id':t['id'],'score':50,'tool_mode':'hybrid'} for t in catalog()['tasks']]
    assert aggregate(rows)['mean_score']==50
    next(r for r in rows if r['game']=='art_of_rally')['task_id']='rally-finland-groupb-rain-v1'
    with pytest.raises(ScoreError,match='Task versions'):aggregate(rows)
