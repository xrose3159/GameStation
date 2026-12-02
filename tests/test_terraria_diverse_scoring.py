"""Prospective native-evidence contracts; these are not reference playthroughs."""
import copy
import pytest
from integrations.native_terraria.diverse import designs,design_score,admission_report,require_runtime,PROTOCOL


def run(kind,facts,**changes):
    design=next(d for d in designs() if d['kind_key']==kind)
    evidence={'protocol':PROTOCOL,'design_id':design['id'],'status':'valid','attempts':1,
              'reloaded':False,'ticks':600,'budget_ticks':3600,'paused':True,'deaths':0,'alive':True,'facts':facts,**changes}
    return design_score(design,evidence)


def house(key,resident,valid=True):
    return {'room_id':key,'valid_now':valid,'new_since_entry':True,'in_camp':True,
            'resident':resident,'resident_alive':True,'assigned_now':True}


def test_housing_accepts_alternate_shapes_and_loses_destroyed_room():
    rooms=[house('native-component-A','Guide'),house('native-component-B','Merchant')]
    assert run('housing',{'rooms':rooms})['score']==100
    rooms[0]['valid_now']=False
    assert run('housing',{'rooms':rooms})['score']==50
    rooms[0]['valid_now']=True;rooms[0]['new_since_entry']=False
    assert run('housing',{'rooms':rooms})['score']==50
    rooms[0]['resident']='Merchant'
    rooms[0]['new_since_entry']=True
    with pytest.raises(ValueError):run('housing',{'rooms':rooms})


def gold():
    return {'mined_tiles':[{'tile_id':f'{i},42','tile_type':'Gold','natural_at_entry':True,'in_survey':True,'ore_quantity':1} for i in range(32)],
            'crafts':[{'event_id':'smelt','recipe':'GoldBar','quantity':8,'task_ore_consumed':True},
                      {'event_id':'sword','recipe':'GoldBroadsword','quantity':1,'task_bars_consumed':True,'result_in_hotbar_now':True}]}


def test_gold_consumption_keeps_history_but_pickup_duplicates_do_not_count():
    facts=gold();assert run('gold_sword',facts)['score']==100
    facts['crafts'][1]['result_in_hotbar_now']=False
    assert run('gold_sword',facts)['score']==50
    facts['mined_tiles'].append(facts['mined_tiles'][0])
    with pytest.raises(ValueError):run('gold_sword',facts)
    facts=gold();facts['mined_tiles'][0]['tile_type']='Platinum'
    with pytest.raises(ValueError):run('gold_sword',facts)


def life():
    return {'initial_permanent_hp':100,'permanent_hp_now':160,
            'crystal_uses':[{'event_id':str(i),'source_tile':f'{i},99','natural_at_entry':True,'in_survey':True} for i in range(3)]}


def test_life_uses_permanent_growth_and_natural_source_not_current_hp():
    facts=life();assert run('life_crystals',facts,alive=False,deaths=1)['score']==100
    facts['crystal_uses'][0]['natural_at_entry']=False
    assert run('life_crystals',facts)['score']==pytest.approx(200/3,abs=1e-6)
    facts['permanent_hp_now']=120
    assert run('life_crystals',facts)['score']==pytest.approx(100/3,abs=1e-6)


def test_cave_v2_rejects_prospective_success_flags_without_native_identity():
    facts={'branches':[], 'in_target_now':True, 'target_sign_interacted':True}
    with pytest.raises(ValueError,match='native event reducer'):
        run('cave_exploration',facts)


def test_spelunker_requires_real_craft_and_underground_use():
    facts={'placed_bottle_station_valid_now':True,'crafts':[{'event_id':'c1','recipe':'SpelunkerPotion','quantity':1}],
           'uses':[{'event_id':'u1','craft_event_id':'c1','underground':True,'native_spelunker_buff':True}]}
    assert run('spelunker',facts)['score']==100
    facts['uses'][0]['craft_event_id']='picked_up_potion'
    assert run('spelunker',facts)['score']==75


def angler():
    return {'initial_quest':15,'current_quest':15,'initial_day':3,'current_day':3,
            'valid_quest_water_cast':True,'native_target_catch':True,'native_delivery':True,
            'quest_count_delta':1,'target_fish_consumed':True}


def test_angler_rejects_wrong_day_and_unproven_delivery():
    facts=angler();assert run('angler',facts)['score']==100
    facts['current_day']=4
    with pytest.raises(ValueError):run('angler',facts)
    facts=angler();facts['target_fish_consumed']=False
    with pytest.raises(ValueError):run('angler',facts)
    facts=angler();facts.update(native_delivery=False,quest_count_delta=0,target_fish_consumed=False)
    assert run('angler',facts)['score']==75


def test_rescue_requires_this_episodes_rescue_and_shop_purchase():
    facts={'native_rescue':True,'goblin_alive_housed_now':True,'native_rocket_boots_purchase':True,'purchased_boots_held_now':True}
    assert run('goblin_rescue',facts)['score']==100
    facts['native_rescue']=False
    with pytest.raises(ValueError):run('goblin_rescue',facts)


def happy():
    return {'initial_happiness_price':1,'happiness_price_now':.75,'other_discounts':False,
            'goblin_alive_housed_now':True,'relevant_neighbors_alive_housed_now':True,
            'underground_home':True,'interaction_biome_correct':True,'fresh_native_shop_calculation':True,
            'shop_confirmed_current_layout':True}


def test_happiness_rejects_stale_shop_cache_invalid_housing_and_discounts():
    facts=happy();assert run('happiness',facts)['score']==100
    facts['happiness_price_now']=.875
    assert run('happiness',facts)['score']==50
    facts['fresh_native_shop_calculation']=False
    assert run('happiness',facts)['score']==0
    facts=happy();facts['other_discounts']=True
    with pytest.raises(ValueError):run('happiness',facts)
    facts=happy();facts['happiness_price_now']=float('nan')
    with pytest.raises(ValueError):run('happiness',facts)


@pytest.mark.parametrize('condition',['relevant_neighbors_alive_housed_now','underground_home','interaction_biome_correct','shop_confirmed_current_layout'])
def test_happiness_partial_score_uses_valid_measurement_without_all_success_conditions(condition):
    facts=happy();facts['happiness_price_now']=.8;facts[condition]=False
    result=run('happiness',facts)
    assert result['score']==80 and not result['won']
    facts['goblin_alive_housed_now']=False
    assert run('happiness',facts)['score']==0


def test_pylons_require_native_ordered_roundtrip_and_current_network():
    facts={'forest_endpoint_valid_now':True,'desert_endpoint_valid_now':True,'trips':[
        {'event_id':'1','native_source':'pylon','from':'forest','to':'desert'},
        {'event_id':'2','native_source':'pylon','from':'desert','to':'forest'}]}
    assert run('pylons',facts)['score']==100
    facts['trips'][1]['native_source']='magic_mirror'
    assert run('pylons',facts)['score']==75
    facts['desert_endpoint_valid_now']=False
    assert run('pylons',facts)['score']==25


def wiring():
    states=[[False,False],[True,False],[True,True],[False,True],[False,False]]
    return {'current_wiring_revision':2,'pulses':[{
        'event_id':str(i),'wiring_revision':2,'source':'switch_A' if i%2==0 else 'switch_B',
        'manual_light_mutation':False,'before':states[i],'after':states[i+1]} for i in range(4)]}


def test_wiring_same_revision_truth_table_with_real_pulses_only():
    facts=wiring();assert run('wiring',facts)['score']==100
    facts['current_wiring_revision']=3
    assert run('wiring',facts)['score']==0
    facts=wiring();facts['pulses'][2]['manual_light_mutation']=True
    assert run('wiring',facts)['score']==25
    facts=wiring();facts['pulses']*=2
    with pytest.raises(ValueError):run('wiring',facts)


def test_invasion_respawn_keeps_native_progress_and_budget():
    facts={'native_started':True,'native_finished':False,'initial_invasion_size':120,'remaining_invasion_size':30}
    assert run('invasion',facts,alive=False,deaths=3)['score']==75
    with pytest.raises(ValueError):run('invasion',facts,deaths=3,ticks=3601)
    facts.update(native_finished=True,remaining_invasion_size=0)
    assert run('invasion',facts,deaths=3)['won']


def test_eye_single_life_and_mutual_defeat_match_existing_boss_rule():
    facts={'required_hp':2800,'net_remaining_hp':0,'native_defeated':True,'native_summoned':True,'terminal_reason':'victory'}
    assert run('eye',facts)['won']
    facts['terminal_reason']='mutual_defeat'
    result=run('eye',facts,alive=False,deaths=1)
    assert result['score']==100 and not result['won']
    with pytest.raises(ValueError):run('eye',facts,alive=True,deaths=1)


@pytest.mark.parametrize('change',[{'reloaded':True},{'attempts':2},{'status':'unavailable'},
                                   {'paused':False},{'deaths':True},{'diagnostic':True}])
def test_infrastructure_reload_and_wrong_types_never_become_zero(change):
    with pytest.raises(ValueError):run('life_crystals',life(),**change)


def test_registered_candidates_are_not_automatically_fully_qualified():
    assert len(designs())==12
    for task in designs():
        report=admission_report(task)
        assert not report['ready'] and report['score'] is None
        assert 'calibrated_budget' in report['missing']
        assert report['runtime_dispatch']=='registered_native_candidate'
        assert report['runtime_task_id']==task['runtime_task_id']
        with pytest.raises(RuntimeError,match='not admitted'):require_runtime(task['id'])
