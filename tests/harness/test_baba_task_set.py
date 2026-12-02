import copy
import pytest
from integrations import task_sets as ts, suite
from integrations.task_set_execution import TaskSetExecution
from integrations.baba_prison_scoring import fingerprint, evaluate


def evidence(won=False):
    return {'level':'65level','progress_collector':'baba-prison-causal-v2','won':won,
            'moves':117 if won else 0,'undos':0,'restarts':0,
            'native_puzzle_actions':117 if won else 0,
            'progress_attempts':[{'id':0,'snapshots':[{'revision':1,'milestones':[]}]}]}


def test_prison_registered_with_actual_entry_and_independent_score():
    task=ts.select(ts.load(ts.LEGACY_DEFAULT),'baba-prison-v1')
    assert ts.validate(ts.load(ts.LEGACY_DEFAULT))['tasks_by_game']['baba_is_you']==3
    assert suite.task_start_options(task)['baba_level']=='prison'
    assert suite.fixture_check(task)['ready']
    context=TaskSetExecution(ts.LEGACY_DEFAULT,task)
    raw=evidence(True);scored,normalized=context.score(raw)
    assert scored['score']==evaluate(raw,fingerprint())['score']==99.22
    assert scored['task_id']=='baba-prison-v1' and scored['progress_points']==70
    assert scored['completion_points']==20 and scored['quality_points']==pytest.approx(9.22)
    assert normalized['native_task_identity']['level']=='65level'
    assert normalized['native_win_event']=='level_win'
    assert context.stamp('gui')['accepted'] is False
    with pytest.raises(ValueError,match='ambiguous'):ts.select(ts.load(ts.LEGACY_DEFAULT),'baba')


@pytest.mark.parametrize('level,collector',[('142level','baba-native-causal-v1'),('268level','baba-prison-causal-v2'),('65level','baba-native-causal-v1')])
def test_native_level_and_collector_cannot_be_relabelled(level,collector):
    raw=evidence();raw.update(level=level,progress_collector=collector)
    with pytest.raises(ValueError,match='native level'):
        ts.score_task(ts.LEGACY_DEFAULT,'baba-prison-v1',raw,ts.scoring_fingerprint(ts.LEGACY_DEFAULT))
    with pytest.raises(ValueError):
        ts.score_task(ts.LEGACY_DEFAULT,'baba-out-at-sea-v1',evidence(True),ts.scoring_fingerprint(ts.LEGACY_DEFAULT))


@pytest.mark.parametrize('change',[{'max_calls':1},{'wall_seconds':1},{'score':'Win for moving right'}, {'objective':'A different puzzle'}, {'fixture':None}])
def test_task_contract_cannot_change_without_implementation(change):
    task=copy.deepcopy(ts.select(ts.load(ts.LEGACY_DEFAULT),'baba-prison-v1'));task.update(change)
    with pytest.raises(ValueError):ts.implementation(task)


@pytest.mark.parametrize('flag',['diagnostic','infrastructure_error'])
def test_developer_or_infrastructure_record_cannot_score(flag):
    raw=evidence(True);raw[flag]=True
    with pytest.raises(ValueError):ts.score_task(ts.LEGACY_DEFAULT,'baba-prison-v1',raw,ts.scoring_fingerprint(ts.LEGACY_DEFAULT))


def test_prison_does_not_accept_insulation_or_old_scoring_stamp():
    task=copy.deepcopy(ts.select(ts.load(ts.LEGACY_DEFAULT),'baba-prison-v1'))
    task['id']='baba-insulation-v1';task['entry']['level']='268level'
    with pytest.raises(ValueError,match='locked definition'):ts.implementation(task)
    with pytest.raises(ValueError,match='fingerprint'):
        ts.score_task(ts.LEGACY_DEFAULT,'baba-prison-v1',evidence(True),fingerprint())
