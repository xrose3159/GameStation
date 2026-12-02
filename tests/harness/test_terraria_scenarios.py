"""Prospective mechanical-task arithmetic; these tests do not certify native play."""
import copy
import pytest
from integrations import terraria_scenarios as ts
from integrations.fine_scoring import evaluate as prior_score


def receipt(name='twins', *, fraction=0, killed=False, hp=400, ticks=600, dead=False, day=False):
    spec=ts.select(name)
    pools=[dict(name=n['name'],spawned=True,max_hp=1000,min_hp=0 if killed else round(1000*(1-fraction)),killed=killed) for n in spec['core_npcs']]
    raw={'scenario_identity':{'scenario':spec['scenario'],'world_seed':20261014,
                             'summoning_item_type':spec['summoning_item_type'],'entry_validated':True,
                             'core_npc_types':[n['type'] for n in spec['core_npcs']]},
         'collector_version':'terraria-hp-pools-v1' if name=='twins' else 'terraria-core-hp-pools-v2',
         'difficulty':'master','starting_max_hp':400,'boss_pools':pools,
         'bosses_defeated':[p['name'] for p in pools if p['killed']],
         'elapsed_game_seconds':ticks/60,'ticks_elapsed':ticks,'hp':hp,'deaths':int(dead),
         'dead':dead,'day_time':day,'terminal':killed or dead or day,'summoned':True}
    return spec['task'],raw


def score(task,raw):return ts.evaluate(task,raw,ts.fingerprint())[0]


@pytest.mark.parametrize('name',['twins','destroyer','prime'])
def test_core_normalization_has_same_total_weight(name):
    task,raw=receipt(name,fraction=.4)
    s=score(task,raw)
    assert s['progress_points']==20 and s['score']==20 and not s['won']
    task,raw=receipt(name,killed=True,hp=200,ticks=16200)
    s=score(task,raw)
    assert s['progress_points']==70 and s['completion_points']==20 and s['quality_points']==5 and s['score']==95


def test_twins_arithmetic_matches_prior_scoring():
    for hp,ticks in [(400,60),(250,9000),(1,32399)]:
        for fractions,kills in [([.1,.9],[False,False]),([1,.4],[True,False]),([1,1],[True,True])]:
            task,raw=receipt(hp=hp,ticks=ticks)
            for pool,fraction,kill in zip(raw['boss_pools'],fractions,kills):pool.update(min_hp=round(1000*(1-fraction)),killed=kill)
            raw['bosses_defeated']=[p['name'] for p in raw['boss_pools'] if p['killed']];raw['terminal']=all(kills)
            s=score(task,raw)
            old=prior_score('terraria',{'protocol':'gamebench-fine-scoring-v3','task_id':task['id'],'diagnostic':False,'won':all(kills),
                           'boss_pools':raw['boss_pools'],'hp':hp,'deaths':0,'game_seconds':ticks/60})
            for key in ['score','progress_points','completion_points','quality_points','won']:assert s[key]==old[key]


@pytest.mark.parametrize('name,extra',[('destroyer','TheDestroyerBody'),('destroyer','TheDestroyerTail'),('prime','PrimeSaw')])
def test_segments_and_optional_arms_cannot_add_pools(name,extra):
    task,raw=receipt(name,fraction=.5);other=copy.deepcopy(raw['boss_pools'][0]);other['name']=extra;raw['boss_pools'].append(other)
    with pytest.raises(ValueError,match='unique core pools'):score(task,raw)


def test_duplicate_core_and_death_receipts_are_rejected():
    task,raw=receipt('destroyer',killed=True)
    raw['boss_pools'].append(copy.deepcopy(raw['boss_pools'][0]))
    with pytest.raises(ValueError,match='Duplicate'):score(task,raw)
    task,raw=receipt('destroyer',killed=True);raw['bosses_defeated']*=2
    with pytest.raises(ValueError,match='Duplicate'):score(task,raw)


@pytest.mark.parametrize('field,value',[('scenario','prime'),('world_seed',1),('summoning_item_type',557),('entry_validated',1),('core_npc_types',[134,135])])
def test_wrong_or_unvalidated_native_entry_is_rejected(field,value):
    task,raw=receipt('destroyer');raw['scenario_identity'][field]=value
    with pytest.raises(ValueError):score(task,raw)


def test_empty_hp_without_native_death_is_not_a_kill():
    task,raw=receipt('prime',fraction=1)
    s=score(task,raw);assert s['progress_points']==50 and not s['won'] and s['completion_points']==0
    raw['bosses_defeated']=['SkeletronPrime']
    with pytest.raises(ValueError,match='ledgers disagree'):score(task,raw)


@pytest.mark.parametrize('dead,day',[(True,False),(False,True)])
def test_death_or_daylight_cannot_receive_completion(dead,day):
    task,raw=receipt('prime',killed=True,dead=dead,day=day,hp=0 if dead else 400)
    s=score(task,raw);assert not s['won'] and s['score']==70


def test_unspawned_pool_cannot_earn_damage():
    task,raw=receipt('destroyer',fraction=.1);raw['boss_pools'][0]['spawned']=False
    with pytest.raises(ValueError,match='Unspawned'):score(task,raw)
    raw['boss_pools'][0]['min_hp']=1000
    assert score(task,raw)['score']==0


def test_budget_and_definition_are_bound():
    task,raw=receipt('prime');task['game_seconds']=600
    with pytest.raises(ValueError,match='definition'):score(task,raw)
    task,raw=receipt('prime');raw['ticks_elapsed']+=1
    with pytest.raises(ValueError,match='native ticks'):score(task,raw)
    task,raw=receipt('prime')
    with pytest.raises(ValueError,match='fingerprint'):ts.evaluate(task,raw,'old')
    with pytest.raises(ValueError,match='Unknown'):ts.select('unsupported')


def test_auxiliary_private_state_never_changes_score():
    task,raw=receipt('prime',fraction=.5);before=score(task,raw)
    raw['auxiliary_targets']=[{'type':129,'hp':0,'killed':True}]
    assert score(task,raw)==before


def test_registered_task_dispatch_and_private_scoring_agree():
    from integrations import task_sets, suite
    from integrations.task_set_execution import TaskSetExecution
    data=task_sets.load(task_sets.LEGACY_DEFAULT)
    with pytest.raises(ValueError,match='explicit task'):task_sets.select(data,'terraria')
    for name in ['twins','destroyer','prime']:
        task,raw=receipt(name,fraction=.4)
        registered=task_sets.select(data,task['id']);assert registered==task
        assert suite.task_start_options(task)['terraria_scenario']==name
        ctx=TaskSetExecution(task_sets.LEGACY_DEFAULT,task);ctx.validate_native(raw)
        s,e=ctx.score(raw);assert s['task_id']==task['id'] and s['score']==20 and e['native_task_identity']==raw['scenario_identity']
        changed=copy.deepcopy(task);changed['entry']['summoning_item']='Mechanical Eye x99'
        with pytest.raises(ValueError):task_sets.implementation(changed)
    task,raw=receipt('destroyer');other,_=receipt('prime')
    with pytest.raises(ValueError):TaskSetExecution(task_sets.LEGACY_DEFAULT,other).validate_native(raw)


def test_adapter_start_keeps_suite_objective_and_scoring(monkeypatch,tmp_path):
    import harness.adapters.terraria as module
    from harness.tool_modes import ToolModeAdapter
    class Session:
        def __init__(self,output,scenario='twins'):self.metadata={};self.scenario=scenario
        def start(self):return self
        def capture(self):return None
    monkeypatch.setattr(module,'TerrariaSession',Session)
    adapter=ToolModeAdapter(module.Terraria(),'gui')
    adapter.objective+='\nPublic task objective: defeat Skeletron Prime.\nPublic scoring: frozen candidate rule.'
    # Exercise the delegated objective setup without opening a physical display.
    adapter.inner.start(tmp_path,terraria_scenario='prime')
    assert 'Public scoring: frozen candidate rule.' in adapter.objective
    assert 'both Twins' not in adapter.objective and 'Mechanical Skull' in adapter.objective
    assert adapter.inner.session.scenario=='prime'


@pytest.mark.parametrize('name',['twins','destroyer','prime'])
@pytest.mark.parametrize('mode',['gui','hybrid'])
@pytest.mark.parametrize('binding',['explicit','request'])
def test_handbook_has_only_current_task_targets(name,mode,binding,monkeypatch,tmp_path):
    import harness.adapters.terraria as module
    from harness.tool_modes import ToolModeAdapter
    from harness.handbooks import agent_instructions
    class Session:
        def __init__(self,output,scenario='twins'):self.metadata={}
        def start(self):return self
        def capture(self):return None
    monkeypatch.setattr(module,'TerrariaSession',Session)
    adapter=ToolModeAdapter(module.Terraria(),mode);task=ts.select(name)['task']
    adapter.objective+='\nPublic task objective: '+task['objective']+'\nPublic scoring: '+task['score']
    adapter.inner.start(tmp_path,terraria_scenario=name)
    text=agent_instructions(adapter,observation_binding=binding)
    labels={'twins':['Twins','双子魔眼','Mechanical Eye','机械魔眼'],
            'destroyer':['The Destroyer','毁灭者','Mechanical Worm','机械蠕虫'],
            'prime':['Skeletron Prime','机械骷髅王','Mechanical Skull','机械骷髅头']}
    assert labels[name][0] in text and labels[name][2] in text and 'Public scoring:' in text
    for other,words in labels.items():
        if other!=name:assert not any(word in text for word in words)
    assert ('击败两只 Boss' not in text) or name=='twins'


@pytest.mark.parametrize('name',['twins','destroyer','prime'])
@pytest.mark.parametrize('marker,value',[('diagnostic',True),('diagnostic',1),('diagnostic','false'),('diagnostic',None),('infrastructure_error','native window failed')])
def test_diagnostic_and_infrastructure_receipts_cannot_be_task_scores(name,marker,value):
    from integrations import task_sets
    from integrations.task_set_execution import TaskSetExecution
    task,raw=receipt(name,killed=True)
    raw[marker]=value
    with pytest.raises(ValueError,match='not a task score'):score(task,raw)
    with pytest.raises(ValueError,match='not a task score'):
        task_sets.score_task(task_sets.LEGACY_DEFAULT,task['id'],raw,task_sets.scoring_fingerprint(task_sets.LEGACY_DEFAULT))
    with pytest.raises(ValueError,match='not a task score'):
        TaskSetExecution(task_sets.LEGACY_DEFAULT,task).score(raw)


@pytest.mark.parametrize('name',['twins','destroyer','prime'])
def test_explicit_nondiagnostic_native_receipt_preserves_score(name):
    task,raw=receipt(name,fraction=.4);before=score(task,raw)
    raw.update(diagnostic=False,infrastructure_error=None)
    assert score(task,raw)==before
