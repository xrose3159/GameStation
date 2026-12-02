import copy
import json
import pytest
from integrations import task_sets as ts,suite
from integrations.task_set_execution import TaskSetExecution
from integrations.baba_insulation_scoring import evaluate,fingerprint,SPEC_PATH
from integrations.fine_scoring import EvidenceError

def evidence(*snapshots,won=False,moves=97):
    return {'level':'268level','progress_collector':'baba-insulation-causal-v1','won':won,
            'moves':moves,'undos':0,'restarts':0,'native_puzzle_actions':moves,
            'progress_attempts':[{'id':0,'snapshots':[{'revision':i,'milestones':list(m)} for i,m in enumerate(snapshots)]}]}
def score(e):return evaluate(e,fingerprint())

def test_semantic_partial_and_alternate_native_win():
    assert sum(m['points'] for m in json.loads(SPEC_PATH.read_text())['milestones'])==70
    assert score(evidence([]))['score']==0
    assert score(evidence(['walls_insulated']))['score']==10
    assert score(evidence(['mover_activated','wall_swapped']))['score']==35
    assert score(evidence([],won=True))['score']==99.353333
    assert score(evidence([],won=True,moves=2000))['score']==90

def test_single_coherent_snapshot_never_stitches_undo_or_restart_branches():
    e=evidence(['carrier_transported','walls_insulated'],[],['mover_activated','wall_swapped'])
    assert score(e)['score']==35
    e['restarts']=1;e['progress_attempts'].append({'id':1,'snapshots':[{'revision':4,'milestones':['walls_insulated']}]})
    assert score(e)['score']==35

@pytest.mark.parametrize('milestones',[['chamber_exited'],['goal_accessible'],['wall_swapped','goal_accessible'],['unknown'],['wall_swapped','wall_swapped']])
def test_invalid_or_noncausal_milestone_evidence_is_rejected(milestones):
    with pytest.raises(EvidenceError):score(evidence(milestones))

@pytest.mark.parametrize('key,value',[('level','65level'),('progress_collector','baba-prison-causal-v2'),('native_puzzle_actions',0),('won',1),('moves',-1),('restarts',1),('progress_attempts',[]),('infrastructure_error','timeout')])
def test_missing_or_inconsistent_evidence_is_not_a_zero_score(key,value):
    e=evidence([]);e[key]=value
    with pytest.raises(EvidenceError):score(e)

def test_original_task_entry_and_independent_task_set_score():
    task=ts.select(ts.load(ts.LEGACY_DEFAULT),'baba-insulation-v1')
    assert ts.validate(ts.load(ts.LEGACY_DEFAULT))['tasks_by_game']['baba_is_you']==3
    assert suite.task_start_options(task)['baba_level']=='insulation'
    assert suite.fixture_check(task)['ready']
    context=TaskSetExecution(ts.LEGACY_DEFAULT,task);raw=evidence([],won=True)
    scored,normalized=context.score(raw)
    assert scored['score']==score(raw)['score']
    assert scored['task_id']==task['id'] and scored['progress_points']==70 and scored['completion_points']==20
    assert normalized['native_task_identity']['collector']=='baba-insulation-causal-v1'
    assert normalized['native_win_event']=='level_win' and context.stamp('gui')['accepted'] is False

def test_identity_contract_and_scoring_fingerprint_are_locked():
    task=copy.deepcopy(ts.select(ts.load(ts.LEGACY_DEFAULT),'baba-insulation-v1'));task['max_calls']=1
    with pytest.raises(ValueError):ts.implementation(task)
    with pytest.raises(ValueError):ts.score_task(ts.LEGACY_DEFAULT,'baba-prison-v1',evidence([],won=True),ts.scoring_fingerprint(ts.LEGACY_DEFAULT))
    with pytest.raises(EvidenceError):evaluate(evidence([]),'old-fingerprint')
