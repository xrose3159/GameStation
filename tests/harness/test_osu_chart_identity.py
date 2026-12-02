import copy
import pytest
from integrations.native_osu.charts import select,verify_identity
from integrations import task_sets


def identity(config):
    return {'native_chart':{'beatmap_id':config['beatmap_id'],'sha256':config['chart_sha256'],
        'md5':config['chart_md5'],'difficulty_name':config['version'],'keys':7,
        'original_ruleset_id':3,'live_ruleset_type':'osu.Game.Rulesets.Mania.ManiaRuleset',
        'note_heads':config['note_heads'],'mods':[],'rate':1}}


@pytest.mark.parametrize('field',list(identity(select())['native_chart']))
def test_missing_native_binding_rejected(field):
    config=select();raw=identity(config);del raw['native_chart'][field]
    with pytest.raises(ValueError,match=field):verify_identity(config,raw)


@pytest.mark.parametrize('field,value',[('mods',['osu.Game.Rulesets.Mania.Mods.ManiaModAutoplay']),
    ('rate',1.5),('rate',True),('keys',4),('original_ruleset_id',0),
    ('live_ruleset_type','osu.Game.Rulesets.Osu.OsuRuleset'),('note_heads',1)])
def test_changed_native_mode_mods_rate_or_denominator_identity_rejected(field,value):
    config=select();raw=identity(config);raw['native_chart'][field]=value
    with pytest.raises(ValueError,match=field):verify_identity(config,raw)


def test_different_actual_chart_cannot_score_as_normal():
    normal=select();hyper=select('renatus-hyper-7k')
    verify_identity(normal,identity(normal))
    verify_identity(hyper,identity(hyper))
    with pytest.raises(ValueError):verify_identity(normal,identity(hyper))
    task=task_sets.select(task_sets.load(task_sets.LEGACY_DEFAULT),'osu-renatus-7k-v2')
    with pytest.raises(ValueError):task_sets.verify_native_identity(task,identity(hyper))
    with pytest.raises(ValueError):task_sets.verify_native_identity(task,{})


def test_diagnostic_charts_do_not_count_as_registered_tasks():
    data=task_sets.load(task_sets.LEGACY_DEFAULT)
    assert len([t for t in data['tasks'] if t['game']=='osu'])==1
    task=copy.deepcopy(task_sets.select(data,'osu-renatus-7k-v2'))
    task['entry']['beatmap_id']=select('renatus-hyper-7k')['beatmap_id']
    with pytest.raises(ValueError):task_sets.implementation(task)
