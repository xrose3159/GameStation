import copy
import json
import pytest
from integrations.baba_prison_scoring import evaluate,fingerprint,SPEC_PATH
from integrations.fine_scoring import EvidenceError

def raw(*snapshots,won=False,moves=100):
    return {'level':'65level','progress_collector':'baba-prison-causal-v2','won':won,
        'moves':moves,'undos':0,'restarts':0,'native_puzzle_actions':moves,
        'progress_attempts':[{'id':0,'snapshots':[{'revision':i,'milestones':list(m)} for i,m in enumerate(snapshots)]}]}

def score(e):return evaluate(e,fingerprint())

def test_initial_and_partial_rubric():
    assert sum(m['points'] for m in json.loads(SPEC_PATH.read_text())['milestones'])==70
    assert score(raw([]))['score']==0
    assert score(raw(['walls_released']))['score']==20
    assert score(raw(['carrier_transported','carrier_overlap','control_transferred']))['score']==30

def test_undo_and_restart_never_stitch_different_branches():
    e=raw(['carrier_transported','carrier_overlap','control_transferred'],[],['walls_released'])
    assert score(e)['score']==30
    e['progress_attempts'].append({'id':1,'snapshots':[{'revision':4,'milestones':['walls_released','win_transported']}]})
    e['restarts']=1
    assert score(e)['score']==30

def test_alternative_native_win_does_not_require_reference_route():
    assert score(raw([],won=True,moves=117))['score']==99.22
    assert score(raw([],won=True,moves=1501))['score']==90

@pytest.mark.parametrize('milestones',[
    ['carrier_overlap'],['control_transferred'],['win_transported'],['wall_win_formed'],
    ['carrier_transported','carrier_transported'],['open_transportable'],['unknown']])
def test_invalid_or_foreign_ledger_rejected(milestones):
    with pytest.raises(EvidenceError):score(raw(milestones))

@pytest.mark.parametrize('key,value',[
    ('level','142level'),('progress_collector','baba-native-causal-v1'),
    ('native_puzzle_actions',0),('won',1),('moves',-1),('restarts',1),
    ('progress_attempts',[]),('infrastructure_error','timeout')])
def test_missing_or_inconsistent_telemetry_is_not_zero(key,value):
    e=raw([]);e[key]=value
    with pytest.raises(EvidenceError):score(e)

def test_changed_rules_and_duplicate_revisions_rejected():
    with pytest.raises(EvidenceError):evaluate(raw([]),'obsolete')
    e=raw([],[]);e['progress_attempts'][0]['snapshots'][1]['revision']=0
    with pytest.raises(EvidenceError):score(e)

def test_repeat_achievement_does_not_farm():
    e=raw(['walls_released'],[],['walls_released'],[],['walls_released'])
    assert score(e)['score']==20


def test_retrieved_goal_word_is_independent_of_reference_rule_column():
    assert score(raw(['walls_released','win_transported']))['score']==30
    assert score(raw(['carrier_transported','carrier_overlap','control_transferred','walls_released','win_transported','wall_win_formed']))['score']==70
    with pytest.raises(EvidenceError):score(raw(['walls_released','win_delivered']))
