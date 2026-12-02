"""Original filters, temporal occupancy and per-attempt scoring counterexamples."""
import copy
from pathlib import Path
import pytest
from integrations.native_portal import gradient as g
from integrations import task_sets as ts,suite

def raw(name='testchmb_a_08'):
    t=g.select(name)['task'];c=g.select(name)['config']
    return t,{'map':name,'fixture_id':t['id'],'progress_collector':c['collector'],
       'native_score_protocol':g.PROTOCOL,'native_score_fingerprint':g.fingerprint(),'source_bsp_sha256':c['source_bsp_sha256'],
       'diagnostic':False,'paused':True,'remaining_frames':0,'tick_interval':1/60,'ticks_elapsed':60,'elapsed_game_seconds':1.,
       'native_attempt':0,'deaths':0,'dead':False,'exit_reached':False,'native_output_events':[],'native_event_seq':0}

def add(r,signal,value=True,tick=1,attempt=0):
    r['native_output_events'].append({'seq':len(r['native_output_events'])+1,'signal':signal,'value':value,'alive':True,'tick':tick,'attempt':attempt})
    r['native_event_seq']=len(r['native_output_events'])

def test_fourteen_actual_maps_and_independent_frozen_advanced_filters():
    from integrations.native_portal import session
    try:session.game_path()
    except FileNotFoundError:pytest.skip('requires a locally installed Portal copy')
    rows=g.load()['scenarios'];assert len(rows)==14
    for row in rows:
        t=row['task'];c=row['config'];ts.implementation(t)
        assert suite.fixture_check(t)['ready']
        assert suite.task_start_options(t)['portal_task_id']==t['id']
        assert c['exit']['hammerid']!=c['primary_spawn']['hammerid']
        assert g.score(*raw(c['map']))[0]['score']==0
    for number in (8,9,10,11,13,14):
        ordinary=g.select(f'testchmb_a_{number:02d}')['config'];advanced=g.select(f'testchmb_a_{number:02d}_advanced')['config']
        assert ordinary['source_bsp_sha256']!=advanced['source_bsp_sha256']

@pytest.mark.parametrize('name',[r['config']['map'] for r in g.load()['scenarios']])
def test_early_native_receipts_separate_some_progress_from_none(name):
    t,r=raw(name);c=g.select(name)['config']
    assert [s for s in c['signals'] if s['id'] in ('left_spawn','portal_placed','portal_pair','portal_traversal')]==[{'id':x,'latch':True} for x in ('portal_placed','portal_traversal')]
    assert sum(m['points'] for m in c['design']['scoring']['milestones'])==80
    add(r,'portal_placed',tick=2);assert g.score(t,r)[0]['score']==5
    add(r,'portal_traversal',tick=3);assert g.score(t,r)[0]['score']==10
    # Early receipts are per attempt; a death reload does not merge them.
    r.update(native_attempt=1,deaths=1);add(r,'portal_placed',tick=4,attempt=1)
    assert g.score(t,r)[0]['score']==10
    with pytest.raises(ValueError):
        t,r=raw(name);add(r,'portal_placed',False);g.score(t,r)


def test_public_scoring_text_names_no_milestones():
    for row in g.load()['scenarios']:
        text=row['task']['score']
        assert not any(m['id'] in text for m in row['config']['design']['scoring']['milestones'])


def test_switches_must_coexist_not_union_across_time_or_tick_order():
    t,r=raw();add(r,'button_box_9958',tick=1);add(r,'button_box_9958',False,tick=2);add(r,'button_box_9952',tick=2)
    score,_=g.score(t,r);assert score['score']==0  # no standalone button reward
    # Same native tick activation-before-release is not a real acknowledged state.
    t,r=raw();add(r,'button_box_9958',tick=1);add(r,'button_box_9952',tick=2);add(r,'button_box_9958',False,tick=2)
    assert g.score(t,r)[0]['score']==0
    t,r=raw();add(r,'button_box_9958',tick=1);add(r,'button_box_9952',tick=2)
    assert g.score(t,r)[0]['score']==20

def test_native_receiver_fraction_is_continuous_and_full_set_required():
    t,r=raw('testchmb_a_13');add(r,'catcher_1')
    assert g.score(t,r)[0]['score']==pytest.approx(40/3,abs=1e-6)
    add(r,'catcher_2',tick=2);assert g.score(t,r)[0]['score']==pytest.approx(80/3,abs=1e-6)
    add(r,'catcher_3',tick=3);assert g.score(t,r)[0]['score']==40

def test_death_reload_cannot_merge_distinct_milestones():
    t,r=raw('testchmb_a_06');add(r,'first_platform',tick=1)
    r.update(native_attempt=1,deaths=1);add(r,'second_fling',tick=3,attempt=1)
    assert g.score(t,r)[0]['score']==35  # second_fling alone, not 5 + 35


def test_same_tick_death_cannot_mint_a_new_living_progress_peak():
    t,r=raw('testchmb_a_06');add(r,'first_platform',tick=1)
    add(r,'second_fling',tick=2);add(r,'rear_fling',tick=2)
    r['native_output_events'][-1]['alive']=False
    result,_=g.score(t,r)
    assert result['score']==5
    assert result['diagnostics']['coherent_partial_witness']['tick']==1
    t,r=raw('testchmb_a_06');add(r,'native_exit',tick=1);add(r,'first_platform',tick=1)
    r['native_output_events'][-1]['alive']=False
    r.update(exit_reached=True,exit_event=g.select(t['id'])['config']['exit']['receipt'])
    with pytest.raises(ValueError,match='exit receipt'):g.score(t,r)

def test_native_exit_overrides_reference_route_but_wrong_exit_is_unavailable():
    t,r=raw('testchmb_a_13');add(r,'native_exit');r.update(exit_reached=True,exit_event=g.select(t['id'])['config']['exit']['receipt'])
    assert g.score(t,r)[0]['score']==100
    r['exit_event']='incoming_elevator'
    with pytest.raises(ValueError):g.score(t,r)

@pytest.mark.parametrize('change',[{'diagnostic':True},{'native_event_seq':1},{'remaining_frames':1},{'native_score_fingerprint':'wrong'},{'map':'testchmb_a_14'}])
def test_missing_or_changed_evidence_cannot_receive_zero(change):
    t,r=raw();r.update(change)
    with pytest.raises(ValueError):g.score(t,r)

@pytest.mark.parametrize('name',[r['config']['map'] for r in g.load()['scenarios']])
def test_exit_side_closure_keeps_skipped_facts_false(name):
    from integrations.rule_scoring import explain
    t,r=raw(name);add(r,'exit_access')
    result,evidence=g.score(t,r)
    assert result['score']==80 and not result['won']
    assert result['diagnostics']['exit_safe_override']
    detail=result['diagnostics']['milestones'];assert sum(detail.values())<=80
    rules=explain(t,r,result,evidence)
    assert sum(c['points'] for c in rules['components'])+sum(a['points'] for a in rules['adjustments'])==pytest.approx(80)
    add(r,'native_exit',tick=2);r.update(exit_reached=True,exit_event=g.select(name)['config']['exit']['receipt'])
    assert g.score(t,r)[0]['score']==100

@pytest.mark.parametrize('name',['testchmb_a_13','testchmb_a_13_advanced'])
def test_object_transport_requires_coexistence_and_correct_identity(name):
    t,r=raw(name)
    add(r,'object_to_main_player_0');assert g.score(t,r)[0]['score']==0
    add(r,'object_to_main_player_0',False,tick=2);add(r,'object_to_main_object_0',tick=2)
    assert g.score(t,r)[0]['score']==0
    add(r,'object_to_main_player_0',tick=3);assert g.score(t,r)[0]['score']==10
    add(r,'object_to_main_object_0',False,tick=4);add(r,'catcher_1',tick=4)
    assert g.score(t,r)[0]['score']==pytest.approx(10+(10 if name.endswith('advanced') else 40/3),abs=1e-6)
    # Each BSP freezes the real name filter; advanced is a sphere, not a box model filter.
    c=g.select(name)['config'];assert c['original_filters']['filter_boxes']['filtername']=='box'


def test_document_examples_and_advanced_ball_hole():
    t,r=raw('testchmb_a_08_advanced')
    for x in ['main_room','catcher_effect','cube_acquired','button_box_9958','button_player_9949']:add(r,x)
    assert g.score(t,r)[0]['score']==60
    t,r=raw('testchmb_a_13')
    for x in ['object_to_main_player_0','object_to_main_object_0','catcher_1','catcher_2']:add(r,x)
    assert g.score(t,r)[0]['score']==pytest.approx(36.666667)
    add(r,'catcher_3',tick=2);assert g.score(t,r)[0]['score']==50
    t,r=raw('testchmb_a_13_advanced');add(r,'ball_through_hole_player_0')
    assert g.score(t,r)[0]['score']==0
    add(r,'ball_through_hole_object_1',tick=2);assert g.score(t,r)[0]['score']==20


def test_cube_route_is_an_upgrade_and_advanced_has_no_receiver_requirement():
    t,r=raw('testchmb_a_14');add(r,'cube_receiver');assert g.score(t,r)[0]['score']==10
    add(r,'cube_acquired',tick=2);assert g.score(t,r)[0]['score']==20
    t,r=raw('testchmb_a_14_advanced');add(r,'cube_acquired');assert g.score(t,r)[0]['score']==20
    assert 'cube_receiver' not in {s['id'] for s in g.select(t['id'])['config']['signals']}

@pytest.mark.parametrize('suffix',['','_advanced'])
def test_finale_sequential_crossings_and_retry_isolation(suffix):
    t,r=raw('testchmb_a_14'+suffix)
    add(r,'fling_touch_3');add(r,'fling_touch_3',False,tick=2)
    assert g.score(t,r)[0]['score']==0
    add(r,'finale_entry',tick=3)
    for i in range(1,5):
        add(r,'fling_touch_'+str(i),tick=3+i)
        assert g.score(t,r)[0]['score']==20+5*i
    r.update(native_attempt=1,deaths=1);add(r,'cube_acquired',tick=20,attempt=1)
    assert g.score(t,r)[0]['score']==40


def test_receivers_correctly_mapped_to_first_middle_and_final_lifts():
    for name in ['testchmb_a_10','testchmb_a_10_advanced']:
        c=g.select(name)['config'];bindings={m['id']:m['hammerid'] for m in c['milestones']}
        assert [bindings[x] for x in ['first_receiver','middle_receiver','final_receiver']]==['524356','382456','381371']
        t,r=raw(name);add(r,'first_receiver');assert g.score(t,r)[0]['score']==10
        add(r,'middle_receiver',tick=2);assert g.score(t,r)[0]['score']==20
        add(r,'final_receiver',tick=3);assert g.score(t,r)[0]['score']==35


def test_observers_preserve_original_geometry_outputs_and_filters(tmp_path):
    import struct
    from integrations.native_portal.gradient_fixture import instrument
    from integrations.native_portal.gradient_design import original_entities
    from integrations.native_portal.session import game_path
    try:game_path('testchmb_a_08')
    except FileNotFoundError:pytest.skip('requires a locally installed Portal copy')
    for row in g.load()['scenarios']:
        c=row['config'];source=game_path(c['map'])/'portal/maps'/(c['map']+'.bsp');dest=tmp_path/(c['map']+'.bsp')
        instrument(source,dest,c);a=source.read_bytes();b=dest.read_bytes()
        for i in range(1,64):
            ao,an=struct.unpack_from('<ii',a,8+i*16);bo,bn=struct.unpack_from('<ii',b,8+i*16)
            assert a[ao:ao+an]==b[bo:bo+bn]
        originals=original_entities(source);changed=original_entities(dest)
        for (_,before),(_,after) in zip(originals,changed):
            assert after[:len(before)]==before
            assert all('gamebench_exit_observer,Command,echo GAMEBENCH_' in v for _,v in after[len(before):])
        extras=[v for v,_ in changed[len(originals):]]
        assert all(e['classname'] in ('trigger_multiple','point_servercommand') for e in extras)
        assert all(e.get('spawnflags') in ('1','8') for e in extras if e['classname']=='trigger_multiple')
