"""Scientific denominator, native identity and budget counterexamples."""
import copy
import json
import pytest
from integrations import task_sets as ts
from integrations.native_spire import gradient as spire
from integrations.native_rally import gradient as rally
from integrations.rally_scenarios import expected_identity
from integrations.suite import task_start_options,fixture_check


def spire_raw(task):
    return {**{k:task['entry'][k] for k in ('character','ascension','seed')},
            'seed_set':True,'ascension_mode':task['entry']['ascension']>0,'locked_cards':0,'locked_relics':0,
            'native_run_count':1,'final_act_available':True,'progress_collector':'spire-room-net-hp-v4',
            'hp':10,'dead':False,'heart_defeated':False,'has_ruby_key':False,'has_emerald_key':False,'has_sapphire_key':False,'in_run':True,'act3_complete':False,'act3_bosses_defeated':0,'rooms':[],
            'native_clock':{'paused':True,'remaining_frames':0,'ticks_elapsed':0,'elapsed_game_seconds':0},
            'bosses':[{'id':k,'entered':False,'killed':False,'effective_damage_fraction':0.} for k in ('act1','act2','act3a','act3b','heart')]}


def test_spire_all_meaningful_factors_and_locked_entries():
    tasks=json.loads(spire.PATH.read_text())['tasks']
    assert len(tasks)==24
    assert {(t['entry']['character'],t['entry']['ascension'],t['entry']['seed']) for t in tasks}=={
        (c,a,s) for c in ('IRONCLAD','THE_SILENT','DEFECT','WATCHER') for a in (0,10,20) for s in ('20261013','88863375')}
    for task in tasks:
        ts.implementation(task)
        assert task_start_options(task)['spire_task_id']==task['id']
        altered=copy.deepcopy(task);altered['entry']['ascension']=5
        with pytest.raises(ValueError):ts.implementation(altered)


@pytest.mark.parametrize('ascension',[0,10,20])
def test_spire_depth_and_native_inspired_boss_weights(ascension):
    task=next(t for t in json.loads(spire.PATH.read_text())['tasks'] if t['entry']['ascension']==ascension)
    raw=spire_raw(task)
    raw['rooms']=[{'act':1,'row':0,'complete':True,'combat':False,'effective_damage_fraction':0},
                  {'act':1,'row':1,'complete':False,'combat':True,'effective_damage_fraction':.5}]
    result,_=spire.score(task,raw)
    assert result['score']==pytest.approx(40*1.4/45,abs=1e-6)
    raw['rooms']=[]
    raw['bosses'][0].update(entered=True,killed=True,effective_damage_fraction=1)
    assert spire.score(task,raw)[0]['score']==pytest.approx(40/3+5,abs=1e-6)
    raw['bosses'][0]['effective_damage_fraction']=.5
    with pytest.raises(ValueError):spire.score(task,raw)


@pytest.mark.parametrize('change',[{'native_run_count':2},{'final_act_available':False},{'locked_relics':1},
                                    {'progress_collector':'spire-room-hp-v2'},{'diagnostic':True}])
def test_spire_wrong_or_unavailable_native_evidence_never_becomes_zero(change):
    task=json.loads(spire.PATH.read_text())['tasks'][0]
    with pytest.raises(ValueError):spire.score(task,{**spire_raw(task),**change})

@pytest.mark.parametrize('clock',[None,{'paused':False,'remaining_frames':0,'ticks_elapsed':0,'elapsed_game_seconds':0},
    {'paused':True,'remaining_frames':0,'ticks_elapsed':1,'elapsed_game_seconds':0},
    {'paused':True,'remaining_frames':0,'ticks_elapsed':-1,'elapsed_game_seconds':-1/60}])
def test_spire_missing_or_inconsistent_clock_is_unavailable(clock):
    task=json.loads(spire.PATH.read_text())['tasks'][0]
    with pytest.raises(ValueError):spire.score(task,{**spire_raw(task),'native_clock':clock})


def rally_raw(s,**extra):
    return {**{k:s[k] for k in ('profile','scene','stage','car','weather')},
            'scenario_identity':expected_identity(s),'route_collector':'native-local-route-arc-v2',
            'native_time_ms':120000,'game_advance_ms':120000,'best_valid_route_fraction':.5,
            'finished':False,'terminal_damage':False,**extra}


def test_rally_fourteen_different_native_tracks_and_actual_weather_saves():
    rows=rally.load()['scenarios']
    assert len(rows)==16 and len({(s['scene'],s['stage']) for s in rows})==14
    assert {s['weather'] for s in rows}=={'Afternoon','Night'}
    for s in rows:
        task=s['task'];ts.implementation(task);assert fixture_check(task)['ready']
        season=json.loads((rally.ROOT/s['fixture_manifest']).with_name('season.json').read_text())
        stage=season['Rallies'][0]['StageList'][0]
        assert stage['Weather']=={'Morning':1,'Afternoon':2,'Sunset':3,'Night':4}[s['weather']]
        assert stage['Name']==s['stage'] and stage['SceneConstant']==s['scene_constant']
        # Unfinished runs use the registered full-budget denominator, even
        # when this snapshot was taken at 120s. Finishes retain native time.
        assert rally.score(task,rally_raw(s))[0]['score']==pytest.approx(
            s['route_length_m']*.5/max(120,task['game_seconds']),abs=1e-6)


def test_rally_penalty_time_does_not_invalidate_a_native_finish():
    s=rally.load()['scenarios'][0];budget=s['task']['game_seconds']
    result,_=rally.score(s['task'],rally_raw(s,finished=True,game_advance_ms=budget*1000,
                                          native_time_ms=(budget+60)*1000,best_valid_route_fraction=.99))
    assert result['won'] and result['score']==pytest.approx(s['route_length_m']/(budget+60),abs=1e-6)
    with pytest.raises(ValueError):rally.score(s['task'],rally_raw(s,game_advance_ms=(budget+1)*1000))


def test_rally_native_route_length_must_match_registered_length():
    for s in rally.load()['scenarios']:
        assert 2500<s['route_length_m']<6500
        same=rally.score(s['task'],rally_raw(s,route_length=s['route_length_m']))[0]['score']
        assert same==rally.score(s['task'],rally_raw(s))[0]['score']
        with pytest.raises(ValueError):rally.score(s['task'],rally_raw(s,route_length=s['route_length_m']+1))


def test_rally_budget_is_checked_in_integer_frames_not_float32_milliseconds():
    import numpy as np
    for s in rally.load()['scenarios']:
        frames=round(s['task']['game_seconds']*60)
        # Native float32 rendering of the exact budget may sit above budget+1/60 for large budgets.
        ms=float(np.float32(frames)*np.float32(1000)/np.float32(60))
        rally.score(s['task'],rally_raw(s,advanced_frames=frames,game_advance_ms=ms))
        with pytest.raises(ValueError):rally.score(s['task'],rally_raw(s,advanced_frames=frames+1,game_advance_ms=ms))
