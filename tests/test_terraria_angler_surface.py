import copy
import pytest
from integrations.native_terraria.diverse_runtime import reduce_native

def state():
 return {'ticks_elapsed':60,'elapsed_game_seconds':1,'paused':True,'remaining_frames':0,'presented_ticks':60,'native_event_seq':1,'native_events':[{'seq':1,'tick':20,'kind':'valid_cast','data':{'projectile':0,'x':2117.168,'y':316.0625,'quest':29,'native_water_tiles':500,'native_water_needed':300,'native_height_level':1,'native_quest_fish':2479}}],'deaths':0,'dead':False,'native_facts':{'inventory':[],'quest':29,'initial_quest':29,'quest_item':2479,'initial_quest_count':0,'quest_count_delta':0,'day_count':0,'camp':[2098,317]}}

def test_valid_surface_bobber_inside_pool_earns_only_cast_credit():
 s=state();r=reduce_native('angler',s,72000);assert r['score']==25 and not r['won']

def test_valid_natural_water_outside_authored_pool_counts():
 s=state();s['native_events'][0]['data'].update(x=2085.5,y=315.8,native_water_tiles=608)
 s['native_events'].append({'seq':2,'tick':40,'kind':'fish_caught','data':{'item':2479,'quest':29,'projectile':0}});s['native_event_seq']=2
 assert reduce_native('angler',s,72000)['score']==75

@pytest.mark.parametrize('change',[{'native_height_level':2},{'native_height_level':0},{'native_quest_fish':2478},{'native_water_tiles':299}])
def test_wrong_pool_depth_quest_or_insufficient_water_cannot_earn_cast(change):
 s=state();s['native_events'][0]['data'].update(change);assert reduce_native('angler',s,72000)['score']==0

def test_target_catch_requires_original_valid_context():
 s=state();s['native_events'].append({'seq':2,'tick':40,'kind':'fish_caught','data':{'item':2479,'quest':29,'projectile':0}});s['native_event_seq']=2;assert reduce_native('angler',s,72000)['score']==75
 s['native_events'][0]['data']['native_height_level']=2
 with pytest.raises(ValueError,match='provenance'):reduce_native('angler',s,72000)
