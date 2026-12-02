"""Counterexamples for finite encounter denominators and physical NPC provenance."""
import copy
import pytest
from integrations.native_terraria import gradient as g
from integrations import task_sets as ts,suite

@pytest.fixture
def native(monkeypatch):
    monkeypatch.setattr(g,'fingerprint',lambda:'locked-test-source')
    def make(key='eye-expert'):
        row=copy.deepcopy(g.select(key));row.pop('native_contract',None)
        monkeypatch.setattr(g,'verify_task',lambda t:row)
        templates={str(t):1000 if t not in (14,15,267) else 100 for t in g.TYPES[row['encounter']]}
        raw={'scenario_identity':{'scenario':row['scenario'],'encounter':row['encounter'],'tier':row['tier'],
             'mode':row['mode'],'world_seed':20261014,'entry_validated':True,'summoning_item_type':g.SUMMONS[row['encounter']]},
             'difficulty':row['task']['entry']['mode'],'starting_max_hp':row['hp'],'collector_version':'terraria-native-lineages-v4',
             'native_score_protocol':g.PROTOCOL,'native_score_fingerprint':g.fingerprint(),'original_assembly_sha256':g.load()['original_assembly_sha256'],
             'native_contract':{'template_hp':templates,'eater_bodies':70,'brain_creepers':20},
             'ticks_elapsed':0,'elapsed_game_seconds':0.,'paused':True,'remaining_frames':0,'encounter_events':[],
             'native_event_seq':0,'native_pools':[],'dead':False,'won':False,'hp':row['hp'],'terminal':False}
        return row['task'],raw
    return make

def event(raw,kind,ident,typ,*,hp=None,parent=None,killed=False,active=True):
    old=next((p for p in raw['native_pools'] if p['id']==ident),None)
    p=copy.deepcopy(old) if old else {'id':ident,'type':typ,'npc_slot':ident-1,'initial_hp':raw['native_contract']['template_hp'][str(typ)],'parent':parent}
    p.update(type=typ,max_hp=raw['native_contract']['template_hp'][str(typ)],hp=raw['native_contract']['template_hp'][str(typ)] if hp is None else hp,killed=killed,active=active)
    raw['ticks_elapsed']+=1;raw['elapsed_game_seconds']=raw['ticks_elapsed']/60
    raw['encounter_events'].append({'seq':len(raw['encounter_events'])+1,'tick':raw['ticks_elapsed'],'kind':kind,'pool':copy.deepcopy(p)})
    raw['native_event_seq']=len(raw['encounter_events'])
    if old:raw['native_pools'].remove(old)
    raw['native_pools'].append(p)
    return p

def points(t,raw):
    killed=bool(raw['native_pools']) and all(p['killed'] for p in raw['native_pools'])
    raw['termination_reason']=('mutual_defeat' if killed and raw['dead'] else 'victory' if raw['won'] else 'player_death' if raw['dead'] or raw['hp']<=0 else 'simulation_budget' if raw['ticks_elapsed']==t['game_seconds']*60 else 'boss_despawn' if raw['terminal'] else 'in_progress')
    return g.score(t,raw)[0]['score']

def test_twelve_distinct_native_encounters_are_dispatched():
    rows=g.load()['scenarios'];assert len(rows)==12
    assert {r['task']['entry']['mode'] for r in rows}=={'classic','expert','master'}
    for row in rows:
        ts.implementation(row['task'])
        assert suite.task_start_options(row['task'])['terraria_scenario']==row['task']['id']
    assert g.select('skeletron-expert')['summoning_item_type']==0

def test_untouched_entry_and_unspawned_twins_keep_full_denominator(native):
    t,r=native('twins-expert');assert points(t,r)==0
    event(r,'birth',1,125);event(r,'health',1,125,hp=500)
    assert points(t,r)==25

def test_healing_debits_previous_damage(native):
    t,r=native();event(r,'birth',1,4);event(r,'health',1,4,hp=200)
    assert points(t,r)==80
    event(r,'health',1,4,hp=700);assert points(t,r)==30

def test_native_kill_and_one_life_completion_are_separate(native):
    t,r=native();event(r,'birth',1,4);event(r,'death',1,4,hp=0,killed=True,active=False)
    r.update(terminal=True,dead=True,hp=0);assert points(t,r)==100
    r.update(dead=False,hp=1,won=True);assert points(t,r)==100

def test_full_creeper_budget_reserved_before_phase_births(native):
    t,r=native('brain-expert');event(r,'birth',1,266);event(r,'birth',2,267,parent=1)
    event(r,'death',2,267,hp=0,killed=True,active=False)
    assert points(t,r)==pytest.approx(100*100/3000,abs=1e-6)

@pytest.mark.parametrize('key,typ,parent',[('eye-expert',4,1),('brain-expert',267,None),('eater-expert',14,None)])
def test_child_identity_cannot_mint_denominator(native,key,typ,parent):
    t,r=native(key)
    if parent:event(r,'birth',1,typ)
    event(r,'birth',2,typ,parent=parent)
    with pytest.raises(ValueError):points(t,r)

def test_extra_summon_and_incomplete_ledger_unavailable(native):
    t,r=native();event(r,'birth',1,4);event(r,'birth',2,4)
    with pytest.raises(ValueError):points(t,r)
    r['encounter_events'].pop(0)
    with pytest.raises(ValueError):points(t,r)

def test_split_preserves_initial_mass_and_ignores_transform_rounding(native):
    t,r=native('eater-expert');event(r,'birth',1,13);event(r,'birth',2,14,parent=1)
    event(r,'health',2,14,hp=55)
    before=points(t,r);event(r,'transform-before',2,14,hp=55)
    event(r,'transform-after',2,13,hp=550)
    assert points(t,r)==before
    event(r,'health',2,13,hp=500)
    assert points(t,r)==pytest.approx(100*50/(1000+70*100+100),abs=1e-6)

def test_transform_refresh_and_unpaired_transform_unavailable(native):
    t,r=native('eater-expert');event(r,'birth',1,13);event(r,'birth',2,14,parent=1)
    event(r,'health',2,14,hp=50);event(r,'transform-before',2,14,hp=50)
    event(r,'transform-after',2,13,hp=1000)
    with pytest.raises(ValueError):points(t,r)

def test_despawn_retains_damage_without_kill_or_win(native):
    t,r=native();event(r,'birth',1,4);event(r,'health',1,4,hp=500)
    event(r,'activity',1,4,hp=500,active=False);r['terminal']=True
    assert points(t,r)==50


def test_twins_weight_unequal_native_initial_hp_and_preserve_killed_eye(native):
    t,r=native('twins-expert');r['native_contract']['template_hp'].update({'125':20000,'126':30000})
    event(r,'birth',1,125);event(r,'birth',2,126)
    event(r,'death',1,125,hp=0,killed=True,active=False)
    assert points(t,r)==40
    event(r,'health',2,126,hp=15000)
    assert points(t,r)==70
    r['terminal']=True;event(r,'activity',2,126,hp=15000,active=False)
    assert points(t,r)==70


def test_brain_full_required_guard_phase_has_native_hp_weight(native):
    t,r=native('brain-expert');event(r,'birth',1,266)
    for i in range(20):
        event(r,'birth',i+2,267,parent=1)
        event(r,'death',i+2,267,hp=0,killed=True,active=False)
    assert points(t,r)==pytest.approx(100*2000/3000,abs=1e-6)
    event(r,'health',1,266,hp=500)
    assert points(t,r)==pytest.approx(100*2500/3000,abs=1e-6)


def test_mutual_defeat_scores_all_required_hp_but_never_success(native):
    t,r=native();event(r,'birth',1,4);event(r,'death',1,4,hp=0,killed=True,active=False)
    r.update(terminal=True,dead=True,hp=0)
    assert points(t,r)==100
    scored,_=g.score(t,r)
    assert not scored['success'] and not scored['won'] and scored['termination_reason']=='mutual_defeat'
    r['won']=True
    with pytest.raises(ValueError):points(t,r)

@pytest.mark.parametrize('change',[{'native_score_fingerprint':'other'},{'diagnostic':True},{'lineage_error':'missing source'},{'starting_max_hp':999}])
def test_identity_and_infrastructure_faults_unavailable(native,change):
    t,r=native();r.update(change)
    with pytest.raises(ValueError):points(t,r)
