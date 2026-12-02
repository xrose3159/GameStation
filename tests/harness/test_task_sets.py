"""Task identity and incomplete-release counterexamples, no native qualification claims."""
import copy
import json
import pytest
from integrations import task_sets as ts

@pytest.fixture
def data():return ts.load(ts.LEGACY_DEFAULT)

def spires(data):return [t for t in data['tasks'] if t['game']=='spire']

def native(seed):
    return dict(seed=seed,seed_set=True,character='IRONCLAD',ascension=20,
        ascension_mode=True,locked_cards=0,locked_relics=0,
        act1_complete=False,act2_complete=False,act3_complete=False,
        act3_bosses_defeated=0,hp=68,max_hp=75,dead=False,diagnostic=False,
        progress_collector='spire-room-hp-v2',rooms=[],
        bosses=[dict(id=k,killed=False,effective_damage_fraction=0) for k in ('act1','act2','act3a','act3b')])

def test_partial_is_not_complete_or_frozen(data):
    assert ts.validate(data)['tasks_by_game']['spire']==3
    assert not ts.validate(data)['structurally_complete']
    with pytest.raises(ValueError,match='24'):ts.validate(data,require_complete=True)
    data['status']='frozen'
    with pytest.raises(ValueError,match='24'):ts.validate(data)

def test_explicit_seed_selection_no_first_task_fallback(data):
    with pytest.raises(ValueError,match='ambiguous'):ts.select(data,'spire')
    with pytest.raises(ValueError,match='ambiguous'):ts.select(data,'杀戮尖塔')
    for t in spires(data):assert ts.select(data,t['id'])==t

def test_duplicate_scenario_cannot_be_another_task(data):
    tasks=spires(data);tasks[1]['entry']['seed']=tasks[0]['entry']['seed']
    with pytest.raises(ValueError,match='Duplicate scenario'):ts.validate(data)

def test_changed_scene_must_have_implementation(data):
    task=copy.deepcopy(ts.select(data,'baba-out-at-sea-v1'));task['entry']['level']='268level'
    task['id']='baba-insulation-candidate-v1'
    with pytest.raises(ValueError,match='implementation'):ts.implementation(task)

def test_changed_profile_budget_and_rules_cannot_reuse_implementation(data):
    task=spires(data)[0]
    for field,value in [('score','100 for any click'),('max_calls',1),('fixture',None)]:
        bad=copy.deepcopy(task);bad[field]=value
        with pytest.raises(ValueError):ts.implementation(bad)
    bad=copy.deepcopy(task);bad['entry']['ascension']=0
    with pytest.raises(ValueError):ts.implementation(bad)

def test_wrong_seed_cannot_score_under_another_task(data):
    a,b=spires(data)[:2];fp=ts.scoring_fingerprint(ts.LEGACY_DEFAULT)
    result,evidence=ts.score_task(ts.LEGACY_DEFAULT,a['id'],native(a['entry']['seed']),fp)
    assert result['score']==0 and result['task_id']==a['id']
    assert evidence['native_task_identity']['seed']==a['entry']['seed']
    with pytest.raises(ValueError,match='seed'):
        ts.score_task(ts.LEGACY_DEFAULT,b['id'],native(a['entry']['seed']),fp)

@pytest.mark.parametrize('field,value',[('seed',None),('seed_set',False),('ascension_mode',False),('locked_cards',1),('locked_relics',2),('locked_cards',False)])
def test_missing_or_different_native_identity(data,field,value):
    task=spires(data)[0];raw=native(task['entry']['seed']);raw[field]=value
    with pytest.raises(ValueError):ts.verify_native_identity(task,raw)

def test_fingerprint_locks_catalog_and_legacy_rules(data,tmp_path):
    path=tmp_path/'tasks.json';path.write_text(json.dumps(data))
    fp=ts.scoring_fingerprint(path);task=spires(data)[0]
    data['selection']['spire']['seeds'].reverse();path.write_text(json.dumps(data))
    with pytest.raises(ValueError,match='fingerprint'):
        ts.score_task(path,task['id'],native(task['entry']['seed']),fp)
