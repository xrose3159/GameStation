import copy
import json
import pytest
from integrations.native_itb import tasks as itb
from integrations.native_itb.design import tasks


def battle(task_id='itb-train-v1'):
    task=itb.select(task_id)
    state=json.loads((itb.ROOT/'tasks/saves/itb-battles/itb-train-v1/initial.json').read_text())
    state.update(mission=task['entry']['mission'],difficulty=task['entry']['difficulty'],turn_limit=4,
                 bonus=[task['entry']['bonus']] if task['entry']['bonus'] else [],objectives=[{'earned':1,'possible':1,'category':0,'text':'original'}])
    state['entry_identity'].update({k:task['entry'][k] for k in ('map','mission','island','difficulty','seed')})
    return task,state,copy.deepcopy(state)


def test_original_battle_selection_is_content_driven_and_variable_count():
    selected=tasks()
    assert 12<=len(selected)<=20
    assert len({t['entry']['mission'] for t in selected})==len(selected)
    assert len({t['entry']['map'] for t in selected})==len(selected)
    assert {t['entry']['difficulty'] for t in selected}=={1,2}
    assert all(t['entry']['squad']==['PunchMech','TankMech','ArtiMech'] for t in selected)


def test_deployment_first_player_turn_and_early_failure_have_no_free_completion():
    task,a,b=battle()
    assert itb.reduce(task,a,b)['score']==0
    b.update(turn=1,player_turn=True,frames=60)
    assert itb.reduce(task,a,b)['score']==0
    b['ended']=True
    assert itb.reduce(task,a,b)['score']==0
    assert not itb.reduce(task,a,b)['won']
    assert not itb.reduce(task,a,b)['native_mission_survived']


def test_surviving_mission_and_completing_all_bonuses_are_distinct():
    task,a,b=battle();b.update(turn=4,completed_turns=4,ended=True,frames=600)
    b['objectives'][0]['earned']=0
    result=itb.reduce(task,a,b)
    assert result['native_mission_survived']
    assert not result['all_native_objectives_met'] and not result['won']
    assert result['score']==70


def test_completed_rounds_quality_losses_and_final_state_not_peak():
    task,a,b=battle();b.update(turn=3,completed_turns=2,frames=300)
    assert itb.reduce(task,a,b)['score']==50
    b['power']=4
    assert itb.reduce(task,a,b)['score']==44
    b['mechs'][0].update(alive=False,health=0)
    assert itb.reduce(task,a,b)['score']==pytest.approx(42.333333)
    b.update(turn=2,completed_turns=1)  # same native reset branch, no historical maximum
    assert itb.reduce(task,a,b)['score']==pytest.approx(21.166667)


def test_native_normal_end_settles_last_round_without_waiting_for_another_player_turn():
    task,a,b=battle();b.update(turn=4,completed_turns=4,ended=True,frames=600)
    assert itb.reduce(task,a,b)['score']==100
    b.update(turn=1,completed_turns=4)
    with pytest.raises(ValueError):itb.reduce(task,a,b)


@pytest.mark.parametrize('task_id,counter,target',[('itb-acid-tank-v1','acid_kills',4),('itb-lightning-v1','kills',7),('itb-freeze-mines-v1','blocks',3)])
def test_original_count_objectives_are_continuous_and_capped(task_id,counter,target):
    task,a,b=battle(task_id);a[counter]=b[counter]=0
    b.update(completed_turns=4,turn=5,frames=300)
    for value in range(target+2):
        b[counter]=value
        assert itb.reduce(task,a,b)['score']==pytest.approx(70+30*min(1,value/target),abs=1e-6)


def test_dam_partial_hp_does_not_drop_the_second_original_objective():
    task,a,b=battle('itb-dam-v1')
    a['objectives']*=2;b['objectives']*=2
    a['dam']={'health':2,'alive':True};b['dam']={'health':1,'alive':True};b['kills']=7
    b.update(completed_turns=4,turn=5,frames=300)
    assert itb.reduce(task,a,b)['score']==91  # .5*(.4 dam + 1 original bonus)
    b['dam']={'health':0,'alive':False}
    assert itb.reduce(task,a,b)['score']==100


def test_disposal_uses_original_initial_mountain_denominator():
    task,a,b=battle('itb-disposal-v1');a['objectives']*=2;b['objectives']*=2
    a['mountains']=8;b['mountains']=4;b.update(completed_turns=4,turn=5,frames=300)
    assert itb.reduce(task,a,b)['score']==92.5


def test_leader_net_hp_progress_and_headquarters_are_separate():
    task,a,b=battle('itb-scorpion-leader-v1');a['objectives']*=2;b['objectives']*=2
    a['boss']={'id':9,'health':6,'max_health':6,'alive':True}
    b['boss']={'id':9,'health':3,'max_health':6,'alive':True}
    b.update(completed_turns=4,turn=5,frames=300)
    assert itb.reduce(task,a,b)['score']==91
    b['boss']['health']=6  # healing must remove damage credit
    assert itb.reduce(task,a,b)['score']==85


def test_leader_denominator_is_actual_starting_hp_not_max_health():
    task,a,b=battle('itb-scorpion-leader-v1');a['objectives']*=2;b['objectives']*=2
    a['boss']={'id':9,'health':8,'max_health':7,'alive':True}  # original fixture starts above max
    b['boss']={'id':9,'health':8,'max_health':7,'alive':True}
    b.update(completed_turns=4,turn=5,frames=300)
    assert itb.reduce(task,a,b)['score']==85  # no damage credited before any hit
    b['boss']['health']=4
    assert itb.reduce(task,a,b)['score']==91
    b['boss'].update(health=0,alive=False)
    assert itb.reduce(task,a,b)['score']==100


def test_losing_the_whole_grid_scores_zero():
    task,a,b=battle();b.update(turn=3,completed_turns=2,frames=300,power=0)
    result=itb.reduce(task,a,b)
    assert result['score']==0 and result['mech_points']==0 and result['objective_points']==0
    assert result['normalized_score']==0


def test_normalized_score_subtracts_passive_baseline():
    task,a,b=battle();b.update(turn=4,completed_turns=4,ended=True,frames=600)
    base=itb.passive_baseline(task)
    assert base==pytest.approx(27.333333)
    assert itb.reduce(task,a,b)['normalized_score']==100
    b['objectives'][0]['earned']=0  # raw 70
    assert itb.reduce(task,a,b)['normalized_score']==pytest.approx((70-base)/(100-base)*100,abs=1e-5)
    b.update(power=1)  # raw below baseline is floored at zero
    assert itb.reduce(task,a,b)['score']<base and itb.reduce(task,a,b)['normalized_score']==0


def test_every_registered_battle_has_a_passive_baseline():
    assert {t['id'] for t in tasks()}==set(json.loads(itb.PASSIVE.read_text())['baselines'])
    assert all(0<=itb.passive_baseline(t)<100 for t in tasks())


@pytest.mark.parametrize('change',['map','power','turns','restart','paused','denominator','bonus','frames'])
def test_bad_native_state_is_rejected_instead_of_a_model_zero(change):
    task,a,b=battle()
    if change=='map':b['entry_identity']['map']='wrong-original-map'
    elif change=='power':b['power']=float('nan')
    elif change=='turns':b['completed_turns']=True
    elif change=='restart':b['invalid_restart']=True
    elif change=='paused':b['paused']=False
    elif change=='denominator':b['objectives'][0]['possible']=2
    elif change=='bonus':b['bonus']=[6]
    else:b['frames']=task['game_seconds']*60+1
    with pytest.raises(ValueError):itb.reduce(task,a,b)


def test_fixture_identity_binds_initial_terrain_and_unit_configuration():
    task=itb.select();fixture=itb.verify_fixture(task)
    a=json.loads((itb.ROOT/fixture['initial']).read_text())
    assert itb.initial_digest(a)==fixture['initial_sha256']
    a['tiles'][0]['terrain']+=1
    assert itb.initial_digest(a)!=fixture['initial_sha256']


def test_all_registered_battles_have_original_identity_and_canonical_reload():
    from integrations import task_sets
    registered={t['id']:t for t in task_sets.load()['tasks'] if t['game']=='into_the_breach'}
    assert set(registered)=={t['id'] for t in tasks()}
    for task in tasks():
        assert registered[task['id']]==itb.verify_task(task)
        fixture=itb.verify_fixture(task)
        state=json.loads((itb.ROOT/fixture['initial']).read_text())
        assert itb.reduce(task,state,state)['score']==0
        assert state['entry_identity']['map']==task['entry']['map']
        if task['entry']['bonus'] is not None:assert state['bonus']==[task['entry']['bonus']]


@pytest.mark.parametrize('changed',['save','rules','initial','protocol'])
def test_private_identity_cannot_relabel_other_content_as_this_task(changed):
    from integrations.native_itb.session import EXE_SHA
    task=itb.select();fixture=itb.verify_fixture(task)
    state=json.loads((itb.ROOT/fixture['initial']).read_text())
    raw={'task_id':task['id'],'native_score_protocol':itb.PROTOCOL,'native_score_fingerprint':itb.fingerprint(),
         'original_executable_sha256':EXE_SHA,'original_rules_sha256':itb.sha(itb.RULES),
         'fixture_sha256':fixture['save_sha256'],'initial':state,'final':copy.deepcopy(state)}
    assert itb.score(task,raw)[0]['score']==0
    if changed=='save':raw['fixture_sha256']='other-save'
    elif changed=='rules':raw['original_rules_sha256']='modified-rules'
    elif changed=='protocol':raw['native_score_protocol']='unversioned'
    else:raw['initial']['units'][0]['health']+=1
    with pytest.raises(ValueError):itb.score(task,raw)
