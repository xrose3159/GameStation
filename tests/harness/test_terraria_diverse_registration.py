"""The new main portfolio and original combat extension remain independent."""
import copy
import json
from pathlib import Path
import pytest
from integrations import task_sets, suite
from integrations.native_terraria import diverse_runtime as runtime, gradient


def test_main_portfolio_is_diverse_and_regeneration_does_not_restore_bosses():
    bank=task_sets.load()
    tasks=[t for t in bank['tasks'] if t['game']=='terraria']
    assert tasks==[r['task'] for r in runtime.load()['scenarios']]
    assert len(tasks)==12
    assert sum(t['capability_group']=='combat' for t in tasks)==2
    from scripts.refresh_native_gradient_catalog import SOURCES
    assert SOURCES['terraria']==('tasks/terraria/diverse-runtime-v1.json','scenarios')
    for task in tasks:
        task_sets.implementation(task)
        assert suite.task_start_options(task)['terraria_scenario']==task['id']
        assert suite.fixture_check(task)['ready']
        assert sum(task['score_components'].values())==100
        changed=copy.deepcopy(task);changed['entry']['fixture_id']='different-world'
        with pytest.raises(ValueError):task_sets.implementation(changed)


def test_combat_extension_preserves_native_hp_contracts_and_specification():
    extension=json.loads((runtime.ROOT/'tasks/terraria/combat-extension-v1.json').read_text())
    main_ids={r['task']['id'] for r in runtime.load()['scenarios']}
    assert len(extension['scenarios'])==12
    assert not main_ids&{r['task']['id'] for r in extension['scenarios']}
    assert extension['scenarios']==gradient.load()['scenarios']
    for row in extension['scenarios']:
        gradient.verify_task(row['task'])
        assert row['native_contract']
    spec=(runtime.ROOT/extension['scoring_spec']).read_text()
    assert '取消原来的“伤害 70 分 + 击杀 20 分 + 存活获胜 10 分”' in spec
    assert 'mutual_defeat' in spec


def test_eye_and_service_fallback_have_unambiguous_public_policy():
    eye=runtime.select('terraria-diverse-12-v2')['task']
    assert eye['entry']['one_life'] and eye['game_seconds']==360
    assert '首次死亡结束' in eye['objective']
    assert all(r['task']['wall_seconds']==43200 for r in runtime.load()['scenarios'])
    gold=runtime.select('terraria-diverse-02-v3')
    assert gold['supersedes']=='terraria-diverse-02-v2' and '铁镐' in gold['task']['objective']
    service=runtime.select('terraria-diverse-07-v1')
    assert 'no rescue' in service['task']['score'].lower()
    assert service['task']['score_components']=={'housing':50,'rocket_boots_purchase':50}


def test_trajectory_review_versions_disclose_loadout_and_requirements():
    retired={r['registration']['scenario'] for r in runtime.load()['retired_scenarios']}
    for old,new in [('02-v2','02-v3'),('03-v1','03-v2'),('04-v4','04-v5'),('05-v1','05-v2'),('08-v1','08-v2'),('11-v1','11-v2'),('12-v1','12-v2')]:
        row=runtime.select('terraria-diverse-'+new)
        assert row['supersedes']=='terraria-diverse-'+old and 'terraria-diverse-'+old in retired
    for n in ('02-v3','03-v2','04-v5','05-v2'):assert '矿工头盔' in runtime.select('terraria-diverse-'+n)['task']['objective']
    spelunker=runtime.select('terraria-diverse-05-v2')['task']['objective']
    assert all(w in spelunker for w in ('探矿药水','瓶装水','闪耀根','月光草','金矿','玻璃瓶'))
    happiness=runtime.select('terraria-diverse-08-v2')['task']['objective']
    assert all(w in happiness for w in ('机械师','染料商','地下'))
    for n in ('11-v2','12-v2'):
        o=runtime.select('terraria-diverse-'+n)['task']['objective']
        assert all(w in o for w in ('1 金弓','3 金镐','4 铁斧','烈焰箭'))
