"""Cave v4 adversarial reducer/registration tests; native GUI evidence is separate."""
import copy
import json
import math
import pytest
from integrations import task_sets,suite
from integrations.native_terraria import diverse_runtime as runtime
from integrations.native_terraria.diverse import designs


def state():
    return {'ticks_elapsed':600,'elapsed_game_seconds':10,'paused':True,'remaining_frames':0,
            'presented_ticks':600,'native_event_seq':0,'native_events':[],'deaths':0,
            'dead':False,'hp':100,'native_facts':{'inventory':[],
              'target':[1790,702],'position_tiles':[1792.625,703.6875],
              'traversal_stage':3,'cave_goal':{'schema':'terraria-cave-goal-v2',
                'sign_x':1790,'sign_y':701,'sign_id':0,'text':'Gamebench cave destination','valid_now':True}}}


def event(s,kind='cave_sign_opened',**changes):
    data={'x':1790,'y':701,'sign_id':0,'text':'Gamebench cave destination',
          'target_identity':True,'alive':True,'position_tiles':[1792.625,703.6875]} if kind=='cave_sign_opened' else {}
    data.update(changes)
    s['native_events'].append({'seq':len(s['native_events'])+1,'tick':600,'kind':kind,'data':data})
    s['native_event_seq']=len(s['native_events'])


def arrival(s, connected=True):
    p=s['native_facts']['position_tiles'];pixels=[x*16 for x in p]
    # A synthetic open-space witness; native collision behavior is tested in C#.
    path=[pixels];x,y=pixels
    if math.dist(p,[1790,702])>6:connected=False
    if connected:
        while not (x-10<1792*16 and x+10>1790*16 and y-21<703*16 and y+21>701*16):
            if x-10>=1792*16:x-=4
            elif x+10<=1790*16:x+=4
            elif y-21>=703*16:y-=4
            else:y+=4
            path.append([x,y])
    s['native_facts']['cave_goal']['arrival']={'schema':'cave-body-connectivity-4px-shapes-v1',
        'connected_now':connected,'position_pixels':pixels,'body_pixels':[20,42],
        'visited':len(path),'path_pixels':path if connected else []}


def score(s):
    if 'arrival' not in s['native_facts']['cave_goal']:arrival(s)
    return runtime.reduce_native('cave_exploration',s,36000)


def test_goal_completion_requires_interaction_and_ignores_old_progress():
    s=state();assert score(s)['score']==40
    event(s);s['native_facts']['traversal_stage']=0
    assert score(s)=={'score':100,'won':True,'success':True,'components':{'camp_arrival':40,'original_sign_confirmation':60}}


@pytest.mark.parametrize('change',[{'x':1793},{'y':700},{'sign_id':1},{'text':'Other camp'}])
def test_nearby_or_replaced_sign_is_not_original_goal(change):
    s=state();event(s,target_identity=False,**change)
    assert score(s)['score']==40
    # A forged positive identity inconsistent with anchor/text/slot is invalid.
    s['native_events'][0]['data']['target_identity']=True
    with pytest.raises(ValueError,match='Contradictory'):score(s)


def test_destroyed_or_replaced_original_sign_loses_score():
    s=state();event(s);assert score(s)['score']==100
    s['native_facts']['cave_goal']['valid_now']=False
    assert score(s)['score']==40


def test_death_clears_receipt_and_respawn_requires_reopening():
    s=state();event(s);event(s,'death',count=1);s.update(dead=True,deaths=1,hp=0)
    assert score(s)['score']==0
    event(s,'respawn',count=1);s.update(dead=False,hp=100)
    assert score(s)['score']==40
    event(s);assert score(s)['score']==100


@pytest.mark.parametrize('where',['current','interaction'])
@pytest.mark.parametrize('dx,expected',[(6,100),(6.001,0)])
def test_precise_arrival_radius_at_interaction_and_final_state(where,dx,expected):
    s=state();event(s)
    if where=='current':s['native_facts']['position_tiles']=[1790+dx,702]
    else:s['native_events'][0]['data']['position_tiles']=[1790+dx,702]
    assert score(s)['score']==(40 if where=='interaction' and expected==0 else expected)


def test_leaving_and_returning_same_life_preserves_valid_receipt():
    s=state();event(s);s['native_facts']['position_tiles']=[1810,702]
    assert score(s)['score']==0
    s['native_facts']['position_tiles']=[1790,702];arrival(s);assert score(s)['score']==100


@pytest.mark.parametrize('point',[[float('nan'),702],[1790,float('inf')],[1790],[True,702]])
def test_invalid_position_is_unavailable_not_a_score(point):
    s=state();event(s);arrival(s);s['native_facts']['position_tiles']=point
    with pytest.raises(ValueError,match='position'):score(s)


@pytest.mark.parametrize('field,value',[('sign_x',1793),('text','wrong'),('schema','wrong')])
def test_changed_goal_contract_rejected(field,value):
    s=state();event(s);s['native_facts']['cave_goal'][field]=value
    with pytest.raises(ValueError,match='registered cave goal'):score(s)


def test_incomplete_ledger_and_overspent_time_rejected():
    s=state();event(s);s['native_event_seq']=2
    with pytest.raises(ValueError,match='ledger'):score(s)
    s=state();event(s);s.update(ticks_elapsed=36001,presented_ticks=36001,elapsed_game_seconds=36001/60)
    with pytest.raises(ValueError):score(s)


def test_dead_open_receipt_is_not_valid_evidence():
    s=state();event(s,'death',count=1);s.update(dead=True,deaths=1,hp=0);event(s)
    with pytest.raises(ValueError,match='death history'):score(s)


def test_v4_catalog_fixture_and_public_goal_are_consistent():
    row=runtime.select('terraria-diverse-04-v5');t=row['task']
    bank=task_sets.load();assert t==task_sets.select(bank,t['id'])
    assert len(bank['tasks'])==142
    assert not any(x['id'] in ('terraria-diverse-04-v1','terraria-diverse-04-v2','terraria-diverse-04-v3','terraria-diverse-04-v4') for x in bank['tasks'])
    retired=[r['registration']['scenario'] for r in runtime.load()['retired_scenarios']]
    assert [r for r in retired if '-04-' in r]==['terraria-diverse-04-v1','terraria-diverse-04-v2','terraria-diverse-04-v3','terraria-diverse-04-v4']
    assert suite.fixture_check(t)['ready']
    assert t['score_components']=={'camp_arrival':40,'original_sign_confirmation':60}
    assert t['game_seconds']==600 and row['supersedes']=='terraria-diverse-04-v4'
    for text in ['左下方','Gamebench cave destination','死亡后须重新打开','得40分','矿工头盔']:
        assert text in t['objective']
    assert '左46格' not in t['objective'] and '格、下' not in t['objective']  # direction only
    d=next(x for x in designs() if x['runtime_task_id']==t['id'])
    assert d['kind_key']=='cave_exploration' and d['score']==t['score']
    survey=json.loads((runtime.ROOT/'tasks/saves/terraria-diverse/04-v5/survey.json').read_text())
    path=survey['geometry']['native_clearance_path']
    assert len(path)>=200 and survey['target']==row['goal_contract']['position_tiles']
    assert row['goal_contract']['sign_tiles']==[survey['target'][0],survey['target'][1]-1]
    v3=runtime.ROOT/'tasks/saves/terraria-diverse/04-v3/survey.json'
    assert len(json.loads(v3.read_text())['geometry']['native_clearance_path'])<len(path)


@pytest.mark.parametrize('valid_at_end,finished',[(True,True),(False,False)])
def test_auto_finish_waits_for_the_entire_gui_window(valid_at_end,finished):
    from types import SimpleNamespace
    from harness.adapters.terraria import Terraria
    from harness.tool_modes import ToolModeAdapter
    raw=state();arrival(raw);raw['terminal']=False
    inner=Terraria();inner.session=SimpleNamespace(state=lambda:raw)
    inner.diverse_task=('cave_exploration',runtime.select('terraria-diverse-04-v5')['task'])
    wrapped=ToolModeAdapter(inner,'gui')
    wrapped.gui_input=SimpleNamespace(keys=set(),buttons=set(),apply=lambda event:None,release=lambda:None)
    advances=[]
    def step(frames,hz):
        advances.append(frames)
        raw['ticks_elapsed']+=frames;raw['presented_ticks']=raw['ticks_elapsed'];raw['elapsed_game_seconds']=raw['ticks_elapsed']/60
        if len(advances)==1:event(raw)
        else:raw['native_facts']['cave_goal']['valid_now']=valid_at_end
    wrapped._step=step
    wrapped.staged_input={'_gui_events':[{'at_ms':0,'keys':[],'buttons':[]},{'at_ms':50,'keys':[],'buttons':[]}]}
    wrapped.advance_window(100)
    assert advances==[3,3]  # Transient completion must not skip the second half.
    assert inner.terminal() is False  # Original simulation was never modified.
    assert wrapped.terminal() is finished


def test_other_terraria_tasks_do_not_gain_a_new_terminal_condition():
    from types import SimpleNamespace
    from harness.adapters.terraria import Terraria
    from harness.tool_modes import ToolModeAdapter
    inner=Terraria();inner.session=SimpleNamespace(state=lambda:{'terminal':False})
    assert ToolModeAdapter(inner,'gui').terminal() is False


def test_wall_separated_nearby_body_gets_zero_even_after_sign_receipt():
    s=state();arrival(s,False);event(s)
    assert score(s)['score']==0


def test_partial_arrival_never_auto_finishes():
    from types import SimpleNamespace
    from harness.adapters.terraria import Terraria
    from harness.tool_modes import ToolModeAdapter
    raw=state();arrival(raw);raw['terminal']=False
    inner=Terraria();inner.session=SimpleNamespace(state=lambda:raw)
    inner.diverse_task=('cave_exploration',runtime.select('terraria-diverse-04-v5')['task'])
    assert score(raw)['score']==40
    assert ToolModeAdapter(inner,'gui').terminal() is False


@pytest.mark.parametrize('mutate',[
    lambda a:a.update(schema='old'),
    lambda a:a.update(body_pixels=[1,1]),
    lambda a:a.update(position_pixels=[0,0]),
    lambda a:a.update(connected_now=1),
    lambda a:a.update(path_pixels=[]),
    lambda a:a.update(connected_now=False),
    lambda a:a.update(visited=-1),
    lambda a:a['path_pixels'].append([0,0]),
    lambda a:a['path_pixels'].append([a['path_pixels'][-1][0]+4,a['path_pixels'][-1][1]+4]),
])
def test_malformed_or_stale_connectivity_evidence_is_unavailable(mutate):
    s=state();arrival(s);mutate(s['native_facts']['cave_goal']['arrival'])
    with pytest.raises(ValueError):score(s)


def test_no_hp_no_partial_credit():
    s=state();s['hp']=0
    assert score(s)['score']==0


def test_arrival_progress_and_confirmation_points_are_separate():
    s=state();arrival(s)
    row=runtime.select('terraria-diverse-04-v5');s.update(scenario_identity={'scenario':row['scenario'],'kind':row['kind'],'entry_validated':True},
        native_score_protocol=runtime.PROTOCOL,native_score_fingerprint=runtime.fingerprint(),
        original_assembly_sha256=runtime.load()['original_assembly_sha256'],collector_version='terraria-cave-exploration-events-v2')
    a,_=runtime.score(row['task'],s)
    assert (a['progress_points'],a['completion_points'],a['success'])==(40,0,False)
    event(s);a,_=runtime.score(row['task'],s)
    assert (a['progress_points'],a['completion_points'],a['success'])==(40,60,True)
