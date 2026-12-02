"""Native ledger counterexamples, separate from GUI qualification evidence."""
import copy
import pytest
from integrations.native_terraria.diverse_runtime import reduce_native
from harness.tool_modes import validate_events,KEYS


def state():
    return {'ticks_elapsed':600,'elapsed_game_seconds':10,'paused':True,'remaining_frames':0,'presented_ticks':600,
            'native_event_seq':0,'native_events':[],'deaths':0,'dead':False,'native_facts':{
                'inventory':[], 'armor':[], 'mouse_item':{'type':0,'stack':0}, 'initial_hp':100,'permanent_hp':100,'rooms':[],
                'bottle_station':False,'wire_revision':0,'lights':[False,False],
                'invasion_started':False,'invasion_finished':False,'invasion_max':0,'invasion_remaining':0}}


def event(s,kind,**data):
    s['native_event_seq']+=1
    s['native_events'].append({'seq':s['native_event_seq'],'tick':0,'kind':kind,'data':data})


def score(kind,s):return reduce_native(kind,s,3600)


def test_native_gui_can_search_craft_map_and_grapple():
    keys=['e','m','Tab','Shift_L','Control_L','b','r','Return','BackSpace']
    assert set(keys)<=set(KEYS['terraria'])
    for key in keys:
        assert validate_events([{'at_ms':0,'keys':[key],'buttons':[]}],'terraria',60,60)


def test_gold_uses_current_native_recipe_ids_order_and_hotbar():
    s=state()
    for i in range(32):event(s,'natural_gold_mined',tile=f'{i},100')
    event(s,'gold_pickup',quantity=32)
    for i in range(8):event(s,'craft',recipe=19,quantity=1)
    event(s,'craft',recipe=3520,quantity=1)
    s['native_facts']['inventory']=[{'type':3520,'stack':1,'slot':5}]
    assert score('gold_sword',s)['score']==100
    s['native_facts']['inventory'][0]['slot']=10
    assert score('gold_sword',s)['score']==50
    duplicate=copy.deepcopy(s);event(duplicate,'natural_gold_mined',tile='0,100')
    with pytest.raises(ValueError,match='Repeated'):score('gold_sword',duplicate)
    # Native crafting after a lost/unrelated source must not mint more conserved
    # stage credit than the mining budget, even across repeated crafting events.
    s['native_events'][:],old=s['native_events'][33:]+s['native_events'][:33],s['native_events']
    for i,e in enumerate(s['native_events'],1):e['seq']=i
    assert score('gold_sword',s)['score']==25


def test_gold_mining_requires_picking_up_broken_ore():
    s=state()
    for i in range(32):event(s,'natural_gold_mined',tile=f'{i},100')
    assert score('gold_sword',s)['components']['mining']==0
    event(s,'gold_pickup',quantity=40)  # Pickups beyond broken natural tiles add nothing.
    assert score('gold_sword',s)['components']['mining']==25
    s=state();event(s,'gold_pickup',quantity=16)
    for i in range(32):event(s,'natural_gold_mined',tile=f'{i},100')
    assert score('gold_sword',s)['components']['mining']==12.5


def test_softcore_respawn_preserves_growth_and_uses_cumulative_clock():
    s=state()
    event(s,'natural_crystal_mined',tile='50,90');event(s,'life_crystal_use',permanent_hp=120)
    event(s,'death',count=1);event(s,'respawn',count=1)
    s['deaths']=1;s['native_facts']['permanent_hp']=120
    assert score('life_crystals',s)['score']==pytest.approx(100/3,abs=1e-6)
    s['ticks_elapsed']=3601;s['elapsed_game_seconds']=3601/60;s['presented_ticks']=3601
    with pytest.raises(ValueError):score('life_crystals',s)


def test_permanent_growth_cannot_come_from_current_hp_or_buff():
    s=state();s['hp']=160
    assert score('life_crystals',s)['score']==0
    s['native_facts']['permanent_hp']=160
    with pytest.raises(ValueError,match='Unobserved'):score('life_crystals',s)


def test_spelunker_requires_craft_before_consumption():
    s=state();s['native_facts']['bottle_station']=True
    assert score('spelunker',s)['score']==0  # A placed bottle alone earns nothing.
    event(s,'spelunker_buff',underground=True,time=18000)
    event(s,'craft',recipe=296,quantity=1)
    assert score('spelunker',s)['score']==75
    event(s,'spelunker_buff',underground=False,time=18000)
    assert score('spelunker',s)['score']==75
    event(s,'spelunker_buff',underground=True,time=18000)
    assert score('spelunker',s)['score']==100


def test_service_fallback_does_not_award_free_rescue_points():
    s=state();s['native_facts']['goblin']={'goblin_housed':False}
    assert score('goblin_services',s)['score']==0
    event(s,'shop_purchase',item=128,npc=107,quantity=1)
    s['native_facts']['inventory']=[{'type':128,'stack':1,'slot':20}]
    assert score('goblin_services',s)['score']==50
    s['native_facts']['goblin']['goblin_housed']=True
    assert score('goblin_services',s)['score']==100


@pytest.mark.parametrize('location',['inventory','armor','vanity','mouse_item'])
def test_purchased_boots_still_count_when_equipped_or_dragged(location):
    s=state();s['native_facts']['goblin']={'goblin_housed':True}
    event(s,'shop_purchase',item=128,npc=107,quantity=1)
    item={'type':128,'stack':1,'slot':3 if location!='vanity' else 13}
    if location=='mouse_item':s['native_facts']['mouse_item']=item
    else:s['native_facts']['inventory' if location=='inventory' else 'armor']=[item]
    assert score('goblin_services',s)['score']==100
    # Possession alone cannot replace the original shop purchase.
    s['native_events']=[];s['native_event_seq']=0
    assert score('goblin_services',s)['score']==50


def test_sold_or_dropped_boots_lose_purchase_component():
    s=state();s['native_facts']['goblin']={'goblin_housed':True}
    event(s,'shop_purchase',item=128,npc=107,quantity=1)
    assert score('goblin_services',s)['score']==50


def happy_state(price=.8):
    s=state();s['native_facts']['goblin']={'initial':1.,'current':price,
        'goblin_housed':True,'neighbors_housed':True,'underground_home':True,
        'interaction_underground':True,'talking':False,'shop_confirmed':False}
    return s


@pytest.mark.parametrize('condition',['neighbors_housed','underground_home','interaction_underground','talking'])
def test_happiness_partial_improvement_does_not_require_completed_layout(condition):
    s=happy_state();s['native_facts']['goblin'][condition]=False
    result=score('happiness',s)
    assert result['score']==80 and not result['success']


def test_happiness_shop_confirmation_and_current_conditions_govern_success():
    s=happy_state(.75);g=s['native_facts']['goblin']
    result=score('happiness',s)
    assert result['score']==100 and not result['success']
    g['shop_confirmed']=True
    assert score('happiness',s)['success']  # dialogue may already be closed
    g['neighbors_housed']=False
    assert not score('happiness',s)['success']
    g['goblin_housed']=False
    assert score('happiness',s)['score']==0


def test_happiness_recomputes_progress_instead_of_retaining_best_price():
    s=happy_state(.75);s['native_facts']['goblin']['shop_confirmed']=True
    assert score('happiness',s)['success']
    s['native_facts']['goblin']['current']=.9
    result=score('happiness',s)
    assert result['score']==40 and not result['success']
    s['native_facts']['goblin']['current']=1.2
    assert score('happiness',s)['score']==0
    s['native_facts']['goblin']['current']=float('nan')
    with pytest.raises(ValueError):score('happiness',s)


def test_missing_goblin_loses_happiness_credit_without_infrastructure_failure():
    s=state();s['native_facts']['goblin']={'initial':1.0,'current':0,
        'goblin_housed':False,'neighbors_housed':False,'underground_home':False,
        'interaction_underground':True,'talking':False,'shop_confirmed':False}
    assert score('happiness',s)['score']==0


def test_eye_uses_frozen_denominator_and_keeps_mutual_defeat_separate():
    s=state();s['native_facts'].update(eye_max=2800,eye_remaining=2800,
                                     eye_summoned=True,eye_killed=False)
    event(s,'eye_birth',maximum=2800,hp=2800)
    assert score('eye',s)['score']==0
    s['native_events'][0]['data']['maximum']=5600
    with pytest.raises(ValueError,match='frozen'):score('eye',s)
    s['native_events'][0]['data']['maximum']=2800
    event(s,'eye_death',hp=0);event(s,'death',count=1)
    s.update(dead=True,deaths=1,hp=0)
    s['native_facts'].update(eye_remaining=0,eye_killed=True)
    result=score('eye',s)
    assert result['score']==100 and not result['success']


def wired():
    s=state();last=[False,False]
    for key,out in [('switch_A',[True,False]),('switch_B',[True,True]),('switch_A',[False,True]),('switch_B',[False,False])]:
        event(s,'switch_pulse',source=key,before=last,after=out,revision=0);last=out
    return s


def test_wiring_requires_current_topology_and_unaltered_final_outputs():
    s=wired();assert score('wiring',s)['score']==100
    s['native_facts']['wire_revision']=1
    assert score('wiring',s)['score']==0
    s=wired();s['native_facts']['lights']=[True,False]
    assert score('wiring',s)['score']==0
    s=wired();s['native_events'][1]['data']['source']='other'
    assert score('wiring',s)['score']==50


@pytest.mark.parametrize('change',[{'native_event_seq':1},{'presented_ticks':599},{'paused':False},
    {'unavailable':'native_daily_quest_rollover'},{'diagnostic':True},{'deaths':1},{'dead':True}])
def test_missing_or_inconsistent_native_evidence_is_not_zero(change):
    s=state();s.update(change)
    with pytest.raises(ValueError):score('life_crystals',s)


def test_diverse_success_ends_the_episode_so_the_win_is_latched():
    from types import SimpleNamespace
    from harness.adapters.terraria import Terraria
    from harness.tool_modes import ToolModeAdapter
    from integrations.native_terraria.diverse_runtime import select
    raw=state();raw['terminal']=False
    inner=Terraria();inner.session=SimpleNamespace(state=lambda:raw)
    inner.diverse_task=('spelunker',select('terraria-diverse-05-v2')['task'])
    wrapped=ToolModeAdapter(inner,'gui')
    event(raw,'craft',recipe=296,quantity=1)
    assert wrapped.terminal() is False
    event(raw,'spelunker_buff',underground=True,time=18000)
    assert wrapped.terminal() is True
    inner.session=SimpleNamespace(state=lambda:{})  # Missing first state is not success.
    assert wrapped.terminal() is False
