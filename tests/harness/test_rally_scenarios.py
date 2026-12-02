import copy,json,hashlib
from pathlib import Path
import pytest
from integrations import rally_scenarios as rs,task_sets as ts
from integrations.native_rally.profiles import profile_fixture,validate_profile_state
from integrations.native_rally.session import RallySession
from integrations.suite import fixture_check,task_start_options,task_for
from integrations.scoring_dispatch import evaluate,V4,fingerprint
from integrations.suite_scoring import ScoreError
from harness.runner import hashes

def raw(s,**extra):
    return {**{k:s[k] for k in ('profile','stage','scene','car','weather')},
            'scenario_identity':rs.expected_identity(s),'route_collector':'native-local-route-arc-v2',
            'game_advance_ms':120000,'native_time_ms':117000,'best_valid_route_fraction':.375,
            'finished':False,'terminal_damage':False,**extra}

def test_three_original_stages_keep_common_conditions_and_separate_fixtures():
    scenes=rs.load()['scenarios'];assert len({(s['stage'],s['scene']) for s in scenes})==3
    assert {s['car'] for s in scenes}=={'Car_Mini'} and {s['weather'] for s in scenes}=={'Afternoon'}
    cars=[]
    for s in scenes:
        task=ts.select(ts.load(ts.LEGACY_DEFAULT),s['task_id']);ts.implementation(task)
        assert task_start_options(task)['rally_profile']==s['profile']
        assert fixture_check(profile_fixture(s['profile']))['ready']
        path=rs.ROOT/s['fixture_manifest'];manifest=json.loads(path.read_text());season_file=path.parent/'season.json'
        assert hashlib.sha256(season_file.read_bytes()).hexdigest()==manifest['files']['season.json']
        season=json.loads(season_file.read_text());cars.append(season['SelectedCar'])
        assert season['RestartsRemaining']==season['InitialRestarts']==season['CurrentRallyIndex']==0
        assert len(season['Rallies'])==len(season['Rallies'][0]['StageList'])==1
        stage=season['Rallies'][0]['StageList'][0]
        assert stage['Name']==s['stage'] and stage['SceneConstant']==s['scene_constant'] and stage['Area']==s['area']
        assert stage['Weather']==2 and stage['IsForwardStage'] is True and stage['Distance']==s['distance_km']
        assert stage['RoadSurfacePrimary']==s['road_primary'] and stage['RoadSurfaceSecondary']==s['road_secondary']
        assert str(season_file.relative_to(rs.ROOT)) in hashes() and s['fixture_manifest'] in hashes()
    assert cars[0]==cars[1]==cars[2]
    assert ts.validate(ts.load())['tasks_by_game']['art_of_rally']==16
    assert ts.validate(ts.load(),require_complete=True)['tasks_by_game']['art_of_rally']==16

@pytest.mark.parametrize('field,value',[('profile','easy'),('stage','hockweiler'),('scene','Germany1'),('car','Car_S1E2'),('weather','Rain'),('forward',False),('area',True),('scene_constant',33),('distance_km',9),('road_primary',2)])
def test_wrong_actual_native_scenario_is_rejected(field,value):
    s=rs.select('bright-norway-grunnfor');data=raw(s);data['scenario_identity'][field]=value
    with pytest.raises(ValueError,match='Native rally'):rs.verify_identity(s,data)

@pytest.mark.parametrize('field',['profile','stage','scene','car','weather'])
def test_public_and_private_native_identity_must_agree(field):
    s=rs.select('bright-finland-lassila');data=raw(s);data[field]='wrong'
    with pytest.raises(ValueError,match='Native rally public'):rs.verify_identity(s,data)

def test_same_formula_for_all_stages_and_original_bright_score_unchanged():
    fp=ts.scoring_fingerprint(ts.LEGACY_DEFAULT)
    for s in rs.load()['scenarios']:
        task=ts.select(ts.load(ts.LEGACY_DEFAULT),s['task_id']);data=raw(s)
        result,evidence=ts.score_task(ts.LEGACY_DEFAULT,task['id'],data,fp)
        assert result['score']==26.25 and evidence['native_task_identity']==data['scenario_identity']
        validate_profile_state(s['profile'],data)
        if s['profile']=='bright':
            old,_=evaluate(V4,task_for(rs.BASE_ID),data,fingerprint(V4))
            assert {k:v for k,v in result.items() if k!='protocol'}=={k:v for k,v in old.items() if k!='protocol'}
        won=raw(s,finished=True,native_time_ms=300000,game_advance_ms=310000)
        assert rs.score(task,won)[0]['score']==95

@pytest.mark.parametrize('extra',[{'diagnostic':True},{'infrastructure_error':'disk full'},{'finished':True,'native_time_ms':0},{'route_collector':'waypoint-count'},{'best_valid_route_fraction':float('nan')},{'game_advance_ms':700000}])
def test_invalid_or_missing_evidence_is_never_a_zero_score(extra):
    s=rs.select('bright-norway-grunnfor');task=ts.select(ts.load(ts.LEGACY_DEFAULT),s['task_id'])
    with pytest.raises((ScoreError,ValueError)):rs.score(task,raw(s,**extra))

@pytest.mark.parametrize('field',['fixture','objective','entry','max_calls'])
def test_task_edits_cannot_alias_a_different_stage(field):
    task=copy.deepcopy(ts.select(ts.load(ts.LEGACY_DEFAULT),'rally-norway-grunnfor-mini-afternoon-v1'))
    task[field]=None
    with pytest.raises(ValueError):ts.implementation(task)

def test_unknown_profile_rejected_without_launch(tmp_path):
    with pytest.raises(ValueError,match='Unknown rally'):RallySession(tmp_path,profile='unknown')


@pytest.mark.parametrize('profile',['bright','bright-finland-lassila','bright-norway-grunnfor'])
@pytest.mark.parametrize('mode',['gui','hybrid'])
@pytest.mark.parametrize('binding',['explicit','request'])
def test_task_handbook_matches_native_stage_car_and_weather(profile,mode,binding,monkeypatch,tmp_path):
    import harness.adapters.rally as module
    from harness.tool_modes import ToolModeAdapter
    from harness.handbooks import agent_instructions
    class Session:
        def __init__(self,output,profile):self.metadata={};self.profile=profile
        def start(self):return self
        def capture(self):return None
    monkeypatch.setattr(module,'RallySession',Session)
    adapter=ToolModeAdapter(module.Rally(),mode);spec=rs.select(profile)
    task=ts.select(ts.load(ts.LEGACY_DEFAULT),spec['task_id'])
    adapter.objective+='\nPublic task objective: '+task['objective']+'\nPublic scoring: '+task['score']
    adapter.inner.start(tmp_path,rally_profile=profile)
    text=agent_instructions(adapter,observation_binding=binding)
    assert spec['stage'].title() in text and spec['country'] in text and 'Car_Mini' in text and 'Afternoon' in text
    assert 'Noormarkku' not in text and 'Car_S1E2' not in text and 'Group B' not in text and 'Public scoring:' in text
    for other in rs.load()['scenarios']:
        if other['profile']!=profile:assert other['stage'].title() not in text
