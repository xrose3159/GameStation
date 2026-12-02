import copy
import json
from types import SimpleNamespace
import pytest
from integrations.suite import catalog,task_for,fixture_check,doctor
from integrations.suite_scoring import score,ScoreError
from harness.task_clock import TaskRunner
from test_runner import Fake,Provider,reply


def test_active_roster_uses_original_replacements():
    data=catalog()
    assert {t['game'] for t in data['tasks']}=={'into_the_breach','overcooked2','kingdom_rush_frontiers','baba_is_you','art_of_rally','spire','osu','terraria','portal'}
    assert data['default_racing_game']=='art_of_rally'
    with pytest.raises(ValueError):task_for('polytrack')
    assert task_for('Portal')['origin']=='external'
    assert task_for('kitchen')['game']=='overcooked2'
    for task in data['tasks']:
        assert task['objective'] and task['score'] and task['difficulty_reason']
        assert task['entry'] and task['max_calls']>0 and task['wall_seconds']>0


def test_paused_osu_budget_and_aggregation_cannot_reuse_realtime_limit():
    from integrations.suite_scoring import aggregate
    task=task_for('osu')
    assert task['wall_seconds']==7200 and task['max_calls']==1000
    rows=[{'game':t['game'],'task_id':t['id'],'tool_mode':'gui','score':50,
           'evaluation_budget':{k:t[k] for k in ('wall_seconds','max_calls')}} for t in catalog()['tasks']]
    assert aggregate(rows)['mean_score']==50
    next(r for r in rows if r['game']=='osu')['evaluation_budget']['wall_seconds']=240
    with pytest.raises(ScoreError,match='Evaluation budgets'):aggregate(rows)


def test_missing_external_games_never_claim_ready(monkeypatch):
    import integrations.native_terraria.session as terraria
    def missing():raise FileNotFoundError('fixture test: assets absent')
    monkeypatch.setattr(terraria,'game_path',missing)
    import integrations.native_portal.session as portal
    monkeypatch.setattr(portal,'game_path',missing)
    for game in ('terraria','portal'):
        result=doctor(task_for(game))
        assert not result['ready_for_smoke']
        with pytest.raises(ScoreError):score(game,{'won':True})


def test_fixture_rejects_escape_and_checksum_changes(tmp_path,monkeypatch):
    import integrations.suite as suite
    monkeypatch.setattr(suite,'ROOT',tmp_path)
    path=tmp_path/'fixture';path.mkdir()
    task={'id':'test','fixture':{'manifest':'fixture/manifest.json','required':['player.plr']}}
    assert not fixture_check(task)['ready']
    manifest={'task_id':'test','files':{'player.plr':'bad','../escape':'bad'}}
    (path/'manifest.json').write_text(json.dumps(manifest))
    with pytest.raises(ValueError):fixture_check(task)
    (path/'player.plr').write_text('test')
    with pytest.raises(ValueError):fixture_check(task)


def test_baba_only_native_win_gets_credit():
    e={'level':'142level','won':False,'moves':900,'undos':300,'restarts':20}
    assert score('baba_is_you',e)['score']==0
    assert score('baba_is_you',{**e,'won':True})['score']==100
    with pytest.raises(ScoreError):score('baba_is_you',{**e,'level':'0level','won':True})


def test_rally_no_distance_farming_or_terminal_damage_victory():
    e={'stage':'noormarkku','car':'Car_S1E2','weather':'Rain','scene':'Finland1',
       'native_time_ms':300000,'game_advance_ms':300000,'finished':False,'terminal_damage':False,'distance':999999}
    assert score('art_of_rally',e)['score']==0
    assert score('art_of_rally',{**e,'finished':True})['score']==90
    assert score('art_of_rally',{**e,'finished':True,'terminal_damage':True})['score']==0
    with pytest.raises(ScoreError):score('art_of_rally',{**e,'finished':True,'native_time_ms':0})


def test_spire_requires_both_a20_bosses():
    e={'character':'IRONCLAD','ascension':20,'act1_complete':True,'act2_complete':True,
       'act3_bosses_defeated':1,'act3_complete':False,'hp':35,'max_hp':70}
    assert score('spire',e)['score']==45
    with pytest.raises(ScoreError):score('spire',{**e,'act3_complete':True})
    assert score('spire',{**e,'act3_complete':True,'act3_bosses_defeated':2})['score']==90


def test_osu_unplayed_chart_cannot_be_perfect_score():
    e={'accuracy':1.,'minimum_accuracy':.01,'earned_base_score':100,'current_maximum_base_score':100,
       'maximum_base_score':10000,'finished':False,'failed':True}
    assert score('osu',e)['score']<1
    assert score('osu',{**e,'minimum_accuracy':1.,'earned_base_score':10000,'current_maximum_base_score':10000,'finished':True,'failed':False})['score']==100
    with pytest.raises(ScoreError):score('osu',{**e,'finished':True,'failed':False})
    with pytest.raises(ScoreError):score('osu',{**e,'minimum_accuracy':1.})


def test_authored_partial_and_full_scores():
    td={'waves_total':20,'waves_cleared':10,'hp_frac':0,'result':'lost','ticks_elapsed':18000}
    assert score('tower_defense',td)['score']==30
    with pytest.raises(ScoreError):score('tower_defense',{**td,'result':'won'})
    kitchen={'target_served':8,'served':8,'result':'won','completion_time_s':300,'ticks_elapsed':18000}
    assert score('overcooked',kitchen)['score']==90
    with pytest.raises(ScoreError):score('overcooked',{**kitchen,'ticks_elapsed':100})


def test_task_clock_stages_once_and_preserves_explicit_time(tmp_path):
    class ClockFake(Fake):
        native_decision_clock=True
        def __init__(self):super().__init__();self.windows=[]
        def advance_window(self,ms):self.windows.append(ms);return {'paused':True}
    def action(messages):
        return {'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":125}'}}]}}]}
    adapter=ClockFake();runner=TaskRunner(adapter,Provider(action),tmp_path/'run',wall_seconds=2,max_calls=1)
    defs=runner.tools()
    assert all('advance_ms' in t['function']['parameters']['required'] for t in defs)
    assert all('observe_after_ms' not in t['function']['parameters']['properties'] for t in defs)
    result=runner.run()
    assert result['completed_calls']==1 and adapter.windows==[125]
    for value in (-1,float('nan'),6000):
        with pytest.raises(ValueError):runner.dispatch('observe',{'advance_ms':value},None)
    with pytest.raises(ValueError):runner.dispatch('observe',{'observe_after_ms':100},None)
    assert adapter.windows==[125]


def test_pending_game_scoring_contracts_are_defined_but_require_evidence():
    e={'difficulty':'master','starting_max_hp':400,'bosses_defeated':['Retinazer'],
       'hp':0,'elapsed_game_seconds':200,'deaths':1}
    assert score('terraria',e)['score']==30
    assert score('terraria',{**e,'bosses_defeated':['Retinazer','Spazmatism'],'hp':200,'deaths':0})['score']==90
    portal={'map':'testchmb_a_14_advanced','elapsed_game_seconds':300,'ticks_elapsed':18000,'deaths':2,'exit_reached':True,
        'judge_version':'portal-native-v1','fixture_id':'portal-advanced18-v1','diagnostic':False,
        'exit_event':'a14_a15_trigger_elevator_close:OnTrigger:bonus.Complete'}
    assert score('portal',portal)['score']==90
    with pytest.raises(ScoreError):score('portal',{**portal,'elapsed_game_seconds':601})
    assert score('portal',{**portal,'elapsed_game_seconds':600,'ticks_elapsed':36000})['score']==80


def test_suite_average_cannot_omit_missing_games():
    from integrations.suite_scoring import aggregate
    games=[t['game'] for t in catalog()['tasks']]
    with pytest.raises(ScoreError):aggregate([{'game':g,'score':100} for g in games[:6]])
    assert aggregate([{'game':g,'score':50} for g in games])['mean_score']==50
    with pytest.raises(ScoreError,match='aggregated separately'):
        aggregate([{'game':g,'score':50,'tool_mode':'gui' if i else 'hybrid'} for i,g in enumerate(games)])
    assert aggregate([{'game':g,'score':50,'tool_mode':'gui'} for g in games])['tool_mode']=='gui'
    with pytest.raises(ScoreError,match='protocol versions'):
        aggregate([{'game':g,'score':50,**({'protocol':'gamebench-fine-scoring-v3'} if i else {})} for i,g in enumerate(games)])
    with pytest.raises(ScoreError):aggregate([{'game':g,'score':None} for g in games])
