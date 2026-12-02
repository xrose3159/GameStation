"""Full-chart weighting, hold tails and native aggregate reconciliation."""
import copy
import pytest
from integrations.native_osu import gradient as g
from integrations import suite,task_sets

@pytest.fixture
def native(monkeypatch):
    monkeypatch.setattr(g,'fingerprint',lambda:'test-frozen-source')
    row=g.select('renatus-normal-7k');task=row['task'];c=row['native_contract']
    raw={'native_chart':c['native_chart'],'native_score_protocol':g.PROTOCOL,'native_score_fingerprint':g.fingerprint(),
         'native_chart_contract':copy.deepcopy(c),'native_judgement_details':[],'failed':False,'finished':False,
         'score':0,'earned_base_score':0,'current_maximum_base_score':0,'maximum_base_score':c['maximum_base_score'],
         'native_clock':{'paused':True,'remaining_frames':0,'ticks_elapsed':0,'elapsed_game_seconds':0}}
    return task,raw

def hit(raw,obj,value):
    raw['native_judgement_details'].append({'event':'judgement_detail','seq':len(raw['native_judgement_details'])+1,
        'object_id':obj['id'],'earned_weight':value,'maximum_weight':obj['maximum_weight']})
    raw['earned_base_score']+=value;raw['current_maximum_base_score']+=obj['maximum_weight'];raw['score']+=1000*value

def objects(raw):return [o for o in raw['native_chart_contract']['objects'] if o['maximum_weight']>0]

def test_twelve_original_full_charts_have_native_frozen_denominators():
    rows=g.load()['scenarios'];assert len(rows)==12
    slots=[r['task']['design']['chart_selection'] for r in rows]
    assert len({(s['style'],tuple(s['mean_heads_per_second'])) for s in slots})==12
    for r in rows:
        t=r['task'];task_sets.implementation(t);assert suite.fixture_check(t)['ready']
        assert suite.task_start_options(t)['osu_gradient']
        config=g.chart_select(r['chart_id']);c=r['native_contract']
        assert len([o for o in c['objects'] if o['maximum_weight']>0])==config['note_heads']+config['hold_notes']
        assert sum(t['design']['scoring']['block_maximum_weights'].values())==c['maximum_base_score']

def test_original_selection_covers_native_pattern_bands_and_song_diversity():
    from collections import Counter
    configs=[g.chart_select(r['chart_id']) for r in g.load()['scenarios']]
    assert len({c['beatmap_id'] for c in configs})==12
    songs=Counter(c['beatmap_set_id'] for c in configs)
    assert len(songs)==10 and max(songs.values())==3
    for c in configs:
        assert c['keys']==7 and c['mode']==3 and 60<=c['active_seconds']<=240
        slot=c['selection_slot'];low,high={'low':(1.5,5),'medium':(5,9),'high':(9,15)}[slot['band']]
        assert low<=c['mean_heads_per_second']<high
        h,q=c['hold_fraction'],c['chord_note_fraction']
        if slot['style']=='tap':assert h<.1 and q<.35
        elif slot['style']=='chord':assert h<.1 and q>=.35
        elif slot['style']=='hold':assert h>=.25
        else:assert .1<=h<.25 and c['heads_during_other_lane_hold']>0

@pytest.mark.parametrize('chart_id',[
    'renatus-normal-7k','renatus-hyper-7k','renatus-another-7k',
    'original-5261216-7k','original-4489967-7k','original-5020788-7k',
    'original-5206064-7k','original-5574911-7k','original-4964415-7k',
    'original-5603941-7k','original-5387905-7k','original-4599962-7k',
])
def test_each_full_original_native_contract_scores_zero_and_perfect(monkeypatch,chart_id):
    monkeypatch.setattr(g,'fingerprint',lambda:'test-frozen-source')
    row=g.select(chart_id);c=row['native_contract']
    raw={'native_chart':c['native_chart'],'native_score_protocol':g.PROTOCOL,
         'native_score_fingerprint':'test-frozen-source','native_chart_contract':copy.deepcopy(c),
         'native_judgement_details':[],'failed':False,'finished':False,
         'score':0,'earned_base_score':0,'current_maximum_base_score':0,'maximum_base_score':c['maximum_base_score'],
         'native_clock':{'paused':True,'remaining_frames':0,'ticks_elapsed':0,'elapsed_game_seconds':0}}
    assert g.score(row['task'],raw)[0]['score']==0
    for obj in objects(raw):hit(raw,obj,obj['maximum_weight'])
    raw['finished']=True
    assert g.score(row['task'],raw)[0]['score']==raw['score']

def test_initial_accuracy_one_and_survival_earn_no_points(native):
    t,r=native;r['accuracy']=1;assert g.score(t,r)[0]['score']==0

def test_unplayed_suffix_stays_in_denominator_and_hold_tail_counts(native):
    t,r=native;head=next(o for o in objects(r) if '/0' in o['id']);root=head['id'].split('/')[0]
    tail=next(o for o in objects(r) if o['id']==root+'/2')
    hit(r,head,head['maximum_weight']);s1=g.score(t,r)[0]['score']
    hit(r,tail,tail['maximum_weight']);s2=g.score(t,r)[0]['score']
    assert 0<s1<s2 and s2==r['score']

def test_full_perfect_chart_100_and_pass95_is_diagnostic(native):
    t,r=native
    for obj in objects(r):hit(r,obj,obj['maximum_weight'])
    r['finished']=True;assert g.score(t,r)[0]['score']==r['score']
    for e in r['native_judgement_details']:e['earned_weight']*=.94
    r['earned_base_score']=sum(e['earned_weight'] for e in r['native_judgement_details'])
    r['score']=123456
    s=g.score(t,r)[0];assert s['score']==123456 and s['won'] and not s['pass_95']

def test_equal_accuracy_does_not_override_different_native_scores(native):
    t,r=native;uniform=copy.deepcopy(r)
    for obj in objects(uniform):hit(uniform,obj,obj['maximum_weight']*.5)
    first=t['design']['scoring']['block_maximum_weights'];target=sum(first.values())*.5;remaining=target
    for obj in objects(r):
        value=min(remaining,obj['maximum_weight']);hit(r,obj,value);remaining-=value
    uniform['score']=543210;r['score']=123456
    a=g.score(t,uniform)[0];b=g.score(t,r)[0]
    assert a['full_chart_accuracy']==b['full_chart_accuracy']==.5
    assert a['score']==543210 and b['score']==123456
    assert a['quality_points']==b['quality_points']==0

def test_missing_or_duplicate_native_judgements_are_unavailable(native):
    t,r=native;obj=objects(r)[0];hit(r,obj,obj['maximum_weight']);hit(r,obj,0)
    with pytest.raises(ValueError):g.score(t,r)
    r['native_judgement_details'].pop();r['current_maximum_base_score']-=obj['maximum_weight'];r['earned_base_score']+=1
    with pytest.raises(ValueError):g.score(t,r)

@pytest.mark.parametrize('change',[{'native_score_fingerprint':'wrong'},{'diagnostic':True},{'infrastructure_error':'clock missing'},{'maximum_base_score':10},{'finished':True}])
def test_wrong_source_denominator_and_false_results_unavailable(native,change):
    t,r=native;r.update(change)
    with pytest.raises(ValueError):g.score(t,r)

@pytest.mark.parametrize('clock',[
    None,{'paused':False,'remaining_frames':0,'ticks_elapsed':0,'elapsed_game_seconds':0},
    {'paused':True,'remaining_frames':1,'ticks_elapsed':0,'elapsed_game_seconds':0},
    {'paused':True,'remaining_frames':0,'ticks_elapsed':1,'elapsed_game_seconds':0},
    {'paused':True,'remaining_frames':0,'ticks_elapsed':10**8,'elapsed_game_seconds':10**8/240},
])
def test_missing_unpaused_or_over_budget_chart_time_is_unavailable(native,clock):
    t,r=native;r['native_clock']=clock
    with pytest.raises(ValueError):g.score(t,r)


@pytest.mark.parametrize("value",[None,True,-1,float("nan"),float("inf")])
def test_missing_or_invalid_native_total_score_is_unavailable(native,value):
    t,r=native;r["score"]=value
    with pytest.raises(ValueError):g.score(t,r)
