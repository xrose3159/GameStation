import copy
import json
import math
import pytest
from integrations.native_overcooked2 import tasks as oc
from integrations.native_overcooked2.design import tasks as designed_tasks
from integrations import task_sets


def evidence(task):
    entry=task['entry'];contract=task['native_contract']
    state={'scene':entry['scene'],'level_id':entry['level_index'],'directory':entry['directory'],
           'players':1,'chefs':2,'dlc':-1,'new_game_plus':False,'game_mode':'Campaign','config':contract['config'],
           **{k:contract[k] for k in ('one_star','two_star','three_star','four_star','time_limit')},
           'ready':True,'paused':True,'error':'','remaining_frames':0,'advanced_frames':0,
           'command_id':0,'base_score':0,'tips':0,'deductions':0,'deliveries':0,'points':0,
           'terminal':False,'in_round':True,'round_elapsed':0}
    return {'native_score_protocol':oc.PROTOCOL,'native_score_fingerprint':oc.fingerprint(),
            'task_id':task['id'],'original_assembly_sha256':task['original_assembly_sha256'],
            'setup':{'index':entry['level_index'],'dlc':-1,'rng_seed':entry['rng_seed']},
            'game_seconds':task['game_seconds'],'initial':state,'final':copy.deepcopy(state)}


def test_tasks_bind_distinct_original_single_player_kitchens_and_correct_scene_names():
    tasks=designed_tasks()
    assert 12<=len(tasks)<=20
    assert len({t['entry']['scene'] for t in tasks})==len(tasks)
    for task in tasks:
        assert task==oc.select(task['id'])
        assert task_sets.implementation(task)==task
    # Original internal filenames are NOT reliable menu level numbers.
    assert oc.select('overcooked2-3-3-v1')['entry']['scene']=='s_wizard_3_2'
    assert oc.select('overcooked2-6-4-v1')['entry']['scene']=='MovingPlatform3'


@pytest.mark.parametrize('native,expected',[(-100,0),(0,0),(20,15),(40,30),(80,45),(120,60),(140,75),(160,90),(525,95),(890,100),(10000,100)])
def test_continuous_score_distinguishes_partial_orders_and_has_headroom(native,expected):
    assert oc.normalized_score(native,[40,120,160,890])==pytest.approx(expected)


def test_final_deductions_count_and_timer_completion_has_no_free_points():
    task=oc.select();raw=evidence(task)
    raw['final'].update(terminal=True,in_round=False,advanced_frames=10800,command_id=36,round_elapsed=180)
    assert oc.score(task,raw)[0]['score']==0
    raw['final'].update(base_score=160,tips=20,deductions=40,points=140,deliveries=4)
    result=oc.score(task,raw)[0]
    assert result['score']==75
    assert not result['won']
    assert result['quality_points']==result['completion_points']==0


@pytest.mark.parametrize('change', ['missing_score','wrong_level','wrong_players','wrong_points','wrong_budget','wrong_fingerprint','not_paused'])
def test_invalid_native_evidence_is_unavailable_not_zero(change):
    task=oc.select();raw=evidence(task)
    if change=='missing_score':del raw['final']['base_score']
    elif change=='wrong_level':raw['final']['scene']='s_sushi_1_4'
    elif change=='wrong_players':raw['final']['players']=2
    elif change=='wrong_points':raw['final']['points']=100
    elif change=='wrong_budget':raw['final']['advanced_frames']=task['game_seconds']*60+1
    elif change=='wrong_fingerprint':raw['native_score_fingerprint']='changed'
    else:raw['final']['paused']=False
    with pytest.raises((ValueError,KeyError)):oc.score(task,raw)


@pytest.mark.parametrize('value',[True,float('nan'),float('inf')])
def test_non_numeric_or_nonfinite_scores_rejected(value):
    with pytest.raises(ValueError):oc.normalized_score(value,[40,120,160,890])


def test_previous_seven_game_bank_remains_valid_without_artificial_eighth_game():
    data=task_sets.load();data['tasks']=[t for t in data['tasks'] if t['game'] not in ('overcooked2','into_the_breach')]
    data['expected_games'].remove('overcooked2')
    data['expected_games'].remove('into_the_breach')
    assert len(task_sets.validate(data)['tasks_by_game'])==7


def test_unfinished_round_is_prorated_by_played_game_time():
    task=oc.select();raw=evidence(task);cap=task['game_seconds']*60
    targets=[task['native_contract'][k] for k in ('one_star','two_star','three_star','four_star')]
    raw['final'].update(advanced_frames=cap//4,command_id=20,round_elapsed=45.6,base_score=targets[2],points=targets[2],deliveries=4)
    result,evidence_=oc.score(task,raw)
    assert result['unprorated_score']==pytest.approx(90) and result['played_fraction']==pytest.approx(.25)
    assert result['score']==pytest.approx(22.5) and evidence_['truncation']['round_consumed'] is False
    raw['final'].update(advanced_frames=cap)
    assert oc.score(task,raw)[0]['score']==pytest.approx(90)
    raw['final'].update(advanced_frames=cap//2,terminal=True,in_round=False)
    assert oc.score(task,raw)[0]['score']==pytest.approx(90)
    raw['final'].update(terminal=False,advanced_frames=0,base_score=0,points=0,deliveries=0)
    assert oc.score(task,raw)[0]['score']==0
