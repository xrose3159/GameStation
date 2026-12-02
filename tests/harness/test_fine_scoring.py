"""Synthetic receipts test rule arithmetic/anti-gaming, not native collector readiness."""
import copy
import json
import pytest
from integrations.fine_scoring import evaluate,kitchen_snapshot,EvidenceError,SPEC_PATH,PROTOCOL

SPEC=json.loads(SPEC_PATH.read_text())

def base(game,**values):
    return dict(protocol=PROTOCOL,task_id=SPEC['games'][game]['task_id'],diagnostic=False,won=False,**values)

def pool(name,minimum=100,killed=False):
    return dict(name=name,max_hp=100,min_hp=minimum,killed=killed)

def food(id,kind,*,chopped=0,cooked=0,plate=None,burnt=False):
    return dict(id=id,food=kind,chopped=chopped,cooked=cooked,plate=plate,burnt=burnt)

def snap(items=(),deliveries=(),tick=0):return dict(tick=tick,items=list(items),deliveries=list(deliveries))

def delivery(i):return {'order_id':i,'ingredient_ids':[f'{i}:rice',f'{i}:filling',f'{i}:tortilla']}

def attempt(i,*milestones):return {'id':i,'snapshots':[{'revision':0,'milestones':list(milestones)}]}


def test_spec_covers_eight_fixed_tasks_and_bounded_milestones():
    assert len(SPEC['games'])==8
    from integrations.suite import ROOT
    assert SPEC['active_suite_scoring_changed']
    archived=json.loads((ROOT/'tasks/archive/active-suite-before-portal13-v3.json').read_text())
    assert archived['scoring_protocol']==PROTOCOL
    for game in ('baba_is_you','portal'):
        milestones=SPEC['games'][game]['milestones']
        assert sum(m['points'] for m in milestones)==70
        assert len({m['id'] for m in milestones})==len(milestones)


def test_tower_damage_is_finite_unique_and_includes_unspawned_budget():
    e=base('tower_defense',fixed_enemy_hp_budget=595720,enemy_pools=[dict(lineage_id='w0:0',wave=1,max_hp=130,min_hp=65,killed=False)],completed_waves=0,remaining_hp_fraction=1,game_seconds=10)
    assert evaluate('tower_defense',e)['score']==.208333
    e['enemy_pools'][0].update(min_hp=0,killed=True)
    assert evaluate('tower_defense',e)['score']==.416667
    e['enemy_pools'].append(copy.deepcopy(e['enemy_pools'][0]))
    with pytest.raises(EvidenceError):evaluate('tower_defense',e)


def test_tower_leaks_do_not_turn_unspent_hp_into_damage_credit():
    e=base('tower_defense',fixed_enemy_hp_budget=595720,enemy_pools=[],completed_waves=2,remaining_hp_fraction=.5,game_seconds=60)
    assert evaluate('tower_defense',e)['score']==2
    e['enemy_pools']=[dict(lineage_id='x',wave=1,max_hp=2000,min_hp=0,killed=True)]
    with pytest.raises(EvidenceError):evaluate('tower_defense',e)


def test_kitchen_work_is_continuous_and_bounded_by_order_demand():
    e=base('overcooked',snapshots=[snap([food('rice','rice',cooked=.5)])],game_seconds=5)
    assert evaluate('overcooked',e)['score']==.875
    e['snapshots'][0]['items']=[food(str(i),'rice',cooked=1) for i in range(30)]
    assert evaluate('overcooked',e)['score']==14


def test_kitchen_single_plate_cannot_supply_two_orders():
    items=[food('r','rice',cooked=1,plate='p'),food('b','beef',chopped=1,cooked=1,plate='p'),food('t','tortilla',plate='p')]
    assert kitchen_snapshot(snap(items))[0]==pytest.approx(.7)
    assert evaluate('overcooked',base('overcooked',snapshots=[snap(items)],game_seconds=10))['score']==6.125


def test_kitchen_does_not_sum_disjoint_historical_inventory_peaks():
    a=[food('r','rice',cooked=1)];b=[food('b','beef',chopped=1,cooked=1)]
    e=base('overcooked',snapshots=[snap(a,tick=1),snap(b,tick=2)],game_seconds=10)
    assert evaluate('overcooked',e)['score']==2.625 # max(.2,.3)*70/8, not (.2+.3)*70/8


def test_kitchen_wrong_plate_and_burnt_food_not_credited():
    wrong=[food('b','beef',chopped=1,cooked=1,plate='p'),food('m','mushroom',chopped=1,cooked=1,plate='p')]
    assert kitchen_snapshot(snap(wrong))[0]==0
    assert kitchen_snapshot(snap([food('r','rice',cooked=1,burnt=True)]))[0]==0


def test_kitchen_rejects_reused_consumed_food_and_rewritten_deliveries():
    with pytest.raises(EvidenceError):kitchen_snapshot(snap([food('1:rice','rice',cooked=1)],[delivery(1)]))
    e=base('overcooked',snapshots=[snap(deliveries=[delivery(1)],tick=1),snap(deliveries=[delivery(2)],tick=2)],game_seconds=10)
    with pytest.raises(EvidenceError):evaluate('overcooked',e)


def test_kitchen_eight_correct_deliveries_and_quality():
    e=base('overcooked',snapshots=[snap(deliveries=[delivery(i) for i in range(1,9)])],game_seconds=300);e['won']=True
    assert evaluate('overcooked',e)['score']==95


@pytest.mark.parametrize('game,extra', [('baba_is_you',{'native_puzzle_actions':100}),('portal',{'total_game_seconds':100})])
def test_puzzle_cannot_union_progress_across_restarts(game,extra):
    milestones=SPEC['games'][game]['milestones']
    first=milestones[0];second=next(m for m in milestones[1:] if not m.get('requires'))
    e=base(game,attempts=[attempt(0,first['id']),attempt(1,second['id'])],**extra)
    assert evaluate(game,e)['score']==max(first['points'],second['points'])
    e['attempts'][0]['snapshots'][0]['milestones']*=2
    with pytest.raises(EvidenceError):evaluate(game,e)


def test_baba_undo_keeps_best_whole_snapshot_without_stitching_branches():
    e=base('baba_is_you',native_puzzle_actions=30,attempts=[{'id':0,'snapshots':[
        {'revision':1,'milestones':['open_transportable','open_belt_entry']},
        {'revision':2,'milestones':[]},
        {'revision':3,'milestones':['hot_transportable']}]}])
    assert evaluate('baba_is_you',e)['score']==10
    e['attempts'][0]['snapshots'][2]['milestones']=['flag_accessible']
    with pytest.raises(EvidenceError):evaluate('baba_is_you',e)


@pytest.mark.parametrize('game,extra,event,expected',[
    ('baba_is_you',{'native_puzzle_actions':300},'level_win',98),
    ('portal',{'total_game_seconds':300},'a14_a15_trigger_elevator_close:bonus.Complete',95)])
def test_native_alternative_solution_gets_full_progress(game,extra,event,expected):
    e=base(game,attempts=[attempt(0)],native_win_event=event,**extra);e['won']=True
    assert evaluate(game,e)['score']==expected
    e['native_win_event']='agent said success'
    with pytest.raises(EvidenceError):evaluate(game,e)


def test_rally_partial_route_and_penalized_finish():
    e=base('art_of_rally',best_valid_route_fraction=.4,game_seconds=200,native_finish_seconds_including_penalties=0,terminal_damage=False,native_finish=False)
    assert evaluate('art_of_rally',e)['score']==28
    e.update(won=True,native_finish=True,native_finish_seconds_including_penalties=300)
    assert evaluate('art_of_rally',e)['score']==95
    e['terminal_damage']=True
    with pytest.raises(EvidenceError):evaluate('art_of_rally',e)


def spire(**changes):
    return base('spire',rooms=[],bosses=[dict(id=k,killed=False,effective_damage_fraction=0) for k in ('act1','act2','act3a','act3b')],hp=40,max_hp=80,**changes)


def test_spire_distinguishes_pre_boss_and_partial_boss_failures():
    e=spire();e['rooms']=[dict(act=1,row=i,complete=True,combat=False,effective_damage_fraction=0) for i in range(5)]
    assert evaluate('spire',e)['score']==5
    e['bosses'][0]['effective_damage_fraction']=.5
    assert evaluate('spire',e)['score']==7.5
    e['rooms'].append(dict(act=1,row=5,complete=False,combat=True,effective_damage_fraction=.5))
    assert evaluate('spire',e)['score']==7.9
    e['rooms'].append(copy.deepcopy(e['rooms'][0]))
    with pytest.raises(EvidenceError):evaluate('spire',e)


def test_spire_legal_secret_portal_skip_does_not_lose_win_credit():
    e=spire();e['won']=True
    for b in e['bosses']:b.update(killed=True,effective_damage_fraction=1)
    assert evaluate('spire',e)['score']==95


@pytest.mark.parametrize('earned,judged,finished,failed,won,expected',[
    (100,100,False,False,False,.7),(9000,10000,True,False,False,63),
    (9500,10000,True,False,True,86.5),(9800,10000,True,False,True,94.6),
    (10000,10000,True,False,True,100)])
def test_osu_full_chart_weights(earned,judged,finished,failed,won,expected):
    e=base('osu',full_chart_maximum_base_score=10000,earned_base_score=earned,judged_maximum_base_score=judged,native_finished=finished,failed=failed);e['won']=won
    assert evaluate('osu',e)['score']==expected


def test_twins_partial_hp_persists_without_kill_and_no_survival_farming():
    e=base('terraria',boss_pools=[pool('Retinazer',20),pool('Spazmatism',50)],hp=0,game_seconds=250,deaths=1)
    assert evaluate('terraria',e)['score']==32.5
    e.update(hp=400,game_seconds=500,deaths=0)
    assert evaluate('terraria',e)['score']==32.5
    e['boss_pools'][0].update(min_hp=0,killed=True)
    assert evaluate('terraria',e)['score']==47.5
    e['boss_pools'][1].update(min_hp=0,killed=True);e.update(won=True,hp=200,game_seconds=270)
    assert evaluate('terraria',e)['score']==95


@pytest.mark.parametrize('change',[{'diagnostic':True},{'infrastructure_error':'renderer failed'},{'protocol':'old'},{'task_id':'other'},{'won':1}])
def test_bad_or_infrastructure_receipts_never_silently_score_zero(change):
    e=base('portal',attempts=[attempt(0)],total_game_seconds=0);e.update(change)
    with pytest.raises(EvidenceError):evaluate('portal',e)


def test_missing_and_nonfinite_progress_rejected():
    e=base('art_of_rally',game_seconds=0,native_finish_seconds_including_penalties=0,terminal_damage=False,native_finish=False)
    with pytest.raises(EvidenceError):evaluate('art_of_rally',e)
    for value in (-.1,1.1,True,float('nan'),float('inf')):
        e['best_valid_route_fraction']=value
        with pytest.raises(EvidenceError):evaluate('art_of_rally',e)
