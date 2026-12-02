"""New evaluation tracks: capability enforcement, fresh context and evidence parity."""
import json
import time
from dataclasses import replace

import pytest
from PIL import Image
from harness.adapters import create
from harness.contracts import Frame
from harness.eval_schemes import resolve_tool_mode
from harness.task_clock import TaskRunner, TaskVistaRunner
from harness.tool_modes import KEYS
from test_runner import Fake, Provider
from test_observation_timing import call

SCHEMES = ('pure_gui', 'gui_harness')
BASIC = {'wait', 'release_all'}
FORBIDDEN = {'inspect_frame', 'inspect', 'read_pixels'}


def names(definitions):
    return {t['function']['name'] for t in definitions}


class GUI(Fake):
    tool_mode = 'gui'
    native_decision_clock = True

    def __init__(self, scheme='pure_gui'):
        super().__init__()
        self.tool_mode=resolve_tool_mode(scheme)
        self.windows = []
        self.observations = 0
        self.last_game_clock={'paused':True,'elapsed_game_seconds':0}

    def tools(self):
        adapter=create(self.game, tool_mode=self.tool_mode)
        adapter.simple_actions=getattr(self,'simple_actions',False)
        return adapter.tools()

    def observation(self, **kwargs):
        self.observations += 1
        frame = Frame('current-'+str(self.observations), time.monotonic(), Image.new('RGB', (4, 4)))
        frames = (frame,) if self.observations == 1 else (self.previous, frame)
        self.previous = frame
        return replace(super().observation(**kwargs), state={'game_clock':{'paused':True}}, frames=frames)

    def advance_window(self, ms):
        self.windows.append(ms)
        return {'paused':True}

    def run_gui_action(self, plan):
        self.windows.append(plan.frames*1000/60)
        if plan.events:self.sent.append(('key_sequence', plan.public_trace(60)))
        return {'paused':True,'elapsed_game_seconds':sum(self.windows)/1000}

    def execute(self, name, args, obs):
        self.sent.append((name, args))
        return {'staged':True}


@pytest.mark.parametrize('game', __import__('harness.gui_actions',fromlist=['PROFILES']).PROFILES)
@pytest.mark.parametrize('scheme', SCHEMES)
def test_all_games_expose_scheme_specific_tools(game, scheme, tmp_path):
    adapter=create(game, tool_mode=resolve_tool_mode(scheme))
    runner = TaskRunner(adapter, Provider(None), tmp_path, eval_scheme=scheme)
    surface = names(runner.tools())
    from harness.gui_actions import names as action_names
    assert surface == (set(action_names(game)) if scheme=='pure_gui' else names(adapter.tools()) | {'history','write_note'})
    assert not surface & FORBIDDEN
    assert all('advance_ms' not in t['function']['parameters']['required'] for t in runner.tools() if t['function']['name'] in action_names(game))
    assert not any('public_note' in t['function']['parameters']['properties'] for t in runner.tools())
    meta = runner.configuration_metadata()
    assert meta['evaluation_scheme']['name'] == scheme
    assert meta['public_plan_memory'] == {'enabled':False}
    assert meta['flags']['structured'] and meta['flags']['async_input']


@pytest.mark.parametrize('scheme', SCHEMES)
def test_fresh_context_one_current_image_recent_text_rounds_notes_and_history(scheme, tmp_path):
    adapter = GUI(scheme)
    output = tmp_path/'episode'
    requests = []
    runner = None
    harness = scheme=='gui_harness'

    def choose(messages):
        payload = json.loads(messages[-1]['content'][0]['text'])
        requests.append(payload)
        n = len(requests)
        assert 'public_plan' not in payload and 'public_plan_history' not in payload
        assert 'recent_receipts' not in payload
        assert 'frames/000' not in json.dumps(messages)
        current = {'frame_id':'current-'+str(n),'kind':'current_screenshot','width':4,'height':4}
        # Current screenshot plus one per recent round (each round's own request screenshot).
        assert sum(p['type']=='image_url' for p in messages[-1]['content']) == 1+min(n-1, 10)
        assert payload['observation']['frames'] == [current]
        assert 'previous_screenshot' not in json.dumps(payload)
        assert set(payload['observation']['state']) <= {'game_clock','gui_held'}
        rounds = payload['recent_rounds']
        assert len(rounds) == min(n-1, 10)
        assert payload['earlier_rounds_text_only'] == []
        assert all(r['assistant_text']=='VISIBLE_REASONING_'+str(r['call']) for r in rounds)
        surface = names(runner.tools())
        assert not surface & FORBIDDEN
        assert surface == names(adapter.tools()) | ({'history','write_note'} if harness else set())
        if not harness:
            assert 'notes' not in payload
        elif n >= 2:
            assert payload['notes']['working'].strip()=='SAVED_NOTE'
        if n == 1:
            name,args = ('write_note',{'section':'working','text':'SAVED_NOTE'}) if harness else ('release_all',{})
        elif n == 2:
            # Attempt the removed tool directly, even though absent from the schema.
            name,args='inspect_frame',{'frame_id':'current-1','region':[0,0,2,2]}
        elif n == 3:
            assert 'error' in rounds[-1]
            name,args='read_pixels',{}
        elif n == 4:
            assert 'error' in rounds[-1] and [r['call'] for r in rounds]==[1,2,3]
            labels=[json.loads(p['text'][len('Image evidence: '):]) for p in messages[-1]['content']
                    if p['type']=='text' and p['text'].startswith('Image evidence: ')]
            assert [l.get('call') for l in labels[:-1]]==[1,2,3] and labels[-1]['kind']=='current_screenshot'
            name,args='release_all',{}
        elif n == 5:
            name,args='history',{'limit':5}
        elif n == 6:
            if harness:
                # Every earlier round is already shown; history has nothing older.
                assert rounds[-1]['result']['returned']==0
            else:assert 'error' in rounds[-1]
            name,args='release_all',{}
        else:
            if harness:assert 'omitted' in rounds[-2]['result']  # older history output is compacted
            name,args='key_sequence',{'segments':[{'keys':[],'duration_ms':50}]}
        result = call(name,args)
        result['choices'][0]['message']['content']='VISIBLE_REASONING_'+str(n)
        return result

    runner = TaskRunner(adapter,Provider(choose),output,wall_seconds=20,max_calls=7,eval_scheme=scheme)
    result=runner.run()
    assert result['status']=='call_budget', result
    assert adapter.windows == pytest.approx([0,0,200/3] if harness else [0,0,0,200/3])
    assert len(adapter.sent)==len(adapter.windows) and adapter.sent[-1][0]=='key_sequence'
    assert not (output/'public-plans.jsonl').exists()
    assert runner.public_plan is None and runner.public_plan_history==[]
    assert 'PRIVATE_SENTINEL' not in json.dumps(requests)
    manifest=json.loads((output/'manifest.json').read_text())
    assert manifest['evaluation_scheme']['name']==scheme
    assert manifest['public_plan_memory']=={'enabled':False}
    assert manifest['memory_contract']==('recent-10-rounds-with-screenshots+100-text-rounds'+('+notes+history-v2' if harness else '-v2'))


@pytest.mark.parametrize('scheme', SCHEMES)
def test_only_current_full_image_survives_old_frames_crops_and_zero_advance(scheme,tmp_path):
    import base64
    import io
    adapter=GUI(scheme)
    runner=TaskRunner(adapter,Provider(None),tmp_path,eval_scheme=scheme)
    (tmp_path/'frames').mkdir()
    runner.deadline=time.monotonic()+10
    for n,seconds in enumerate((0.0,0.5,0.5,1.25)):
        now=time.monotonic()
        old=Frame('historical-'+str(n),now,Image.new('RGB',(4,4),'red'))
        current=Frame('fresh-'+str(n),now,Image.new('RGB',(4,4),'blue'))
        crop=Frame('detail-'+str(n),now,Image.new('RGB',(2,2),'green'),source='car_detail',
                   origin=(1,1),derived_from=(current.id,))
        obs=replace(GUI.observation(adapter),state={'hidden_state':'UNAPPROVED_STATE','gui_held':{'keys':[],'buttons':[]}},
                    frames=(old,crop,current))
        adapter.last_game_clock={'paused':True,'elapsed_game_seconds':seconds,'frame_game_interval_ms':500}
        messages=runner.messages(obs)
        content=messages[-1]['content']
        images=[part for part in content if part['type']=='image_url']
        assert len(images)==1
        pixels=Image.open(io.BytesIO(base64.b64decode(images[0]['image_url']['url'].split(',',1)[1])))
        assert pixels.size==(4,4) and pixels.getpixel((0,0))==(0,0,255)
        payload=json.loads(content[0]['text'])
        assert payload['observation']['frames']==[{'frame_id':current.id,'kind':'current_screenshot','width':4,'height':4}]
        for hidden in ('UNAPPROVED_STATE','historical-','detail-','frame_game_interval_ms','previous_screenshot'):
            assert hidden not in json.dumps(payload)
        assert set(payload['observation']['state'])=={'game_clock','gui_held'}
        runner.calls+=1


@pytest.mark.parametrize('scheme', SCHEMES)
def test_incompatible_configurations_fail_before_execution(scheme, tmp_path):
    with pytest.raises(ValueError, match='requires --tool-mode'):
        resolve_tool_mode(scheme,'hybrid' if scheme=='pure_gui' else 'gui')
    with pytest.raises(ValueError, match='requires an adapter'):
        TaskRunner(Fake(),Provider(None),tmp_path,eval_scheme=scheme)
    with pytest.raises(ValueError, match='automatic public plan'):
        TaskRunner(GUI(scheme),Provider(None),tmp_path,eval_scheme=scheme,public_note_channel='tool_argument')
    with pytest.raises(ValueError, match='variants require legacy'):
        TaskRunner(GUI(scheme),Provider(None),tmp_path,eval_scheme=scheme,variant='baseline')
    assert resolve_tool_mode(scheme)==('gui' if scheme=='pure_gui' else 'hybrid')


@pytest.mark.parametrize('scheme', SCHEMES)
def test_vista_backend_is_legacy_only(scheme, tmp_path):
    with pytest.raises(ValueError, match='backend native'):
        TaskVistaRunner(GUI(scheme),Provider(None),tmp_path,eval_scheme=scheme)


def test_aggregation_separates_new_schemes_and_unlabelled_history():
    from integrations.suite import catalog
    from integrations.suite_scoring import aggregate, ScoreError
    from harness.eval_schemes import metadata
    rows=[{'game':t['game'],'tool_mode':'gui','score':50,'evaluation_scheme':metadata('pure_gui')}
          for t in catalog()['tasks']]
    assert aggregate(rows)['evaluation_scheme']['name']=='pure_gui'
    rows[0]['evaluation_scheme']=metadata('gui_harness')
    with pytest.raises(ScoreError,match='Evaluation schemes'):aggregate(rows)
    del rows[0]['evaluation_scheme']
    with pytest.raises(ScoreError,match='historical results'):aggregate(rows)


def test_suite_cli_defaults_and_explicit_profiles(monkeypatch, capsys, tmp_path):
    from integrations import suite
    import sys
    seen=[]
    monkeypatch.setattr(suite,'task_for',lambda game:{'id':game})
    monkeypatch.setattr(suite,'doctor',lambda task:{'ready_for_smoke':True})
    monkeypatch.setattr(suite,'run_task',lambda task,args,**kwargs:seen.append((args.eval_scheme,args.tool_mode)) or {})
    base=['game-suite','smoke','--game','baba','--output',str(tmp_path/'unused')]
    for extra,expected in (([],('gui_harness','hybrid')), (['--eval-scheme','pure_gui'],('pure_gui','gui')),
                           (['--eval-scheme','legacy'],('legacy','hybrid'))):
        monkeypatch.setattr(sys,'argv',base+extra)
        assert suite.main()==0 and seen[-1]==expected
    for bad in (['--eval-scheme','pure_gui','--tool-mode','hybrid'],['--backend','vista']):
        monkeypatch.setattr(sys,'argv',base+bad)
        with pytest.raises(SystemExit) as error:suite.main()
        assert error.value.code==2


@pytest.mark.parametrize('scheme', SCHEMES)
@pytest.mark.parametrize('targeted', [True, False])
def test_spire_semantic_tools_take_positions_and_state_is_never_shown(scheme,targeted,tmp_path):
    from harness.adapters.spire import signature
    from harness.contracts import Observation
    adapter=create('spire',tool_mode=resolve_tool_mode(scheme))
    inner=adapter.inner
    public={'screen':'NONE','end_turn_enabled':True,'end_turn_xy':[1100,640],
            'hand':[{'id':'card-a','name':'Defend','target':'SELF','xy':[200,650]},
                    {'id':'card-b','name':'Strike','target':'ENEMY','xy':[300,650]}],
            'enemies':[{'id':'enemy-right','name':'Louse','xy':[1000,300]},
                       {'id':'enemy-left','name':'Cultist','xy':[800,300]}]}
    inner.player=lambda:(public,time.monotonic())
    def observation(**kwargs):
        now=time.monotonic()
        return Observation('obs-visible','spire',signature(public),now,now,public,
                           (Frame('frame-visible-'+str(now),now,Image.new('RGB',(4,4))),))
    inner.observation=observation
    inner.terminal=lambda:False
    inner.judge=lambda:{'hidden':'PRIVATE_SENTINEL'}
    inner.resume_fingerprint=lambda:None
    inner.close=lambda:None
    adapter.cancel_input=lambda:{'cancelled':True}
    def start(*args,**kwargs):
        adapter.metadata={};return adapter
    adapter.start=start
    windows=[]
    def advance(ms):
        windows.append((ms,dict(inner.staged_input)));return {'paused':True}
    adapter.advance_window=advance
    turns=[]
    runner=None
    def choose(messages):
        payload=json.loads(messages[-1]['content'][0]['text']);turns.append(payload)
        specs=names(runner.tools())
        assert not specs & (FORBIDDEN|{'inspect_object'})
        semantic={'play_card','end_turn','choose_option','use_potion'}
        assert specs >= semantic if scheme=='gui_harness' else not specs & semantic
        for leaked in ('card-a','card-b','enemy-left','enemy-right','end_turn_xy','PRIVATE_SENTINEL'):
            assert leaked not in json.dumps(messages)
        game=payload['observation']['state'].get('game')
        if scheme=='gui_harness':
            assert [c['name'] for c in game['hand']]==['Defend','Strike'] and [e['name'] for e in game['enemies']]==['Cultist','Louse']
            assert [e['target'] for e in game['enemies']]==[1,2]
        else:assert game is None
        if len(turns)==3:
            return call('inspect_object',{'object_id':'card-b','advance_ms':0})
        return call('play_card',{**({'observation_id':'stale'} if len(turns)>1 else {}),
                    'card':2 if targeted else 1,**({'target':1} if targeted else {}),'advance_ms':150})
    runner=TaskRunner(adapter,Provider(choose),tmp_path/'episode',eval_scheme=scheme,max_calls=3,wall_seconds=15)
    result=runner.run()
    assert result['status']=='call_budget',result
    rows=[json.loads(x) for x in (tmp_path/'episode/tools.jsonl').read_text().splitlines()]
    assert 'error' in rows[1] and 'error' in rows[2]  # stale binding and removed inspection never execute
    if scheme=='pure_gui':
        assert windows==[] and all('error' in row for row in rows)
    else:
        assert rows[0]['result']['card']==('Strike' if targeted else 'Defend')
        assert rows[0]['result'].get('target')==('Cultist' if targeted else None)
        assert [x[0] for x in windows]==[150]
        assert windows[0][1]['events']==[(0,{'xy':[300,650] if targeted else [200,650]}),(2,{'button':(1,True)}),
                                       (4,{'xy':[800,300] if targeted else [640,320]}),(8,{'button':(1,False)})]


def test_spire_positions_follow_screen_reading_order():
    from harness.adapters.spire import screen_options, living_enemies, Spire
    state={'choices':[{'id':'b','text':'B','xy':[600,410]},{'id':'a','text':'A','xy':[300,400]},
                      {'id':'c','text':'C','xy':[100,600]},{'id':'map:0:0','xy':[50,50]}],
           'enemies':[{'id':'r','xy':[900,0]},{'id':'l','xy':[700,0]}]}
    assert [o['text'] for o in screen_options(state)]==['A','B','C']
    assert [e['id'] for e in living_enemies(state)]==['l','r']
    with pytest.raises(ValueError,match='does not exist'):Spire()._target(state,3)


def test_spire_receipt_text_drops_game_colour_markup():
    from harness.adapters.spire import plain
    assert plain('[ #gUpgrade #ga #gCard ]')=='[ Upgrade a Card ]'
    assert plain('[ #rLose #ryour NL #gObtain ]')=='[ Lose your Obtain ]'
    assert plain('Gain 5 Gold #1')=='Gain 5 Gold #1' and plain(None) is None


@pytest.mark.parametrize('scheme', SCHEMES)
def test_single_image_contract_is_consistent_with_all_game_handbooks(scheme,tmp_path):
    from harness.handbooks import agent_instructions
    from harness import eval_schemes
    for game in KEYS:
        adapter=create(game,tool_mode=resolve_tool_mode(scheme))
        runner=TaskRunner(adapter,Provider(None),tmp_path,eval_scheme=scheme)
        instructions=agent_instructions(adapter)+eval_schemes.instruction(scheme)
        for obsolete in ('previous_screenshot','game_ms_before_current','previous decision screenshot','car_detail'):
            assert obsolete not in instructions,(game,obsolete)
        assert runner.configuration_metadata()['evaluation_scheme']['contract']=='gui-eval-schemes-v12'


@pytest.mark.parametrize('scheme', SCHEMES)
def test_recent_rounds_carry_their_screenshots_and_older_rounds_are_text_only(scheme,tmp_path):
    import base64
    import io
    from harness.runner import RECENT_ROUNDS, OLDER_TEXT_ROUNDS, KEPT_ROUNDS
    adapter=GUI(scheme)
    runner=TaskRunner(adapter,Provider(None),tmp_path,eval_scheme=scheme)
    (tmp_path/'frames').mkdir()
    runner.deadline=time.monotonic()+10
    total=150
    for call in range(1,total+1):
        # Request `call` showed frames/{call-1}-0.png; color encodes the call number.
        Image.new('RGB',(4,4),(call,0,0)).save(tmp_path/'frames'/f'{call-1:05d}-0.png')
        runner.record_tool_receipt({'call':call,'tool':'wait','arguments':{'duration_ms':100},'result':{'ok':True}})
        runner.rounds[-1]['assistant_text']='T'*900 if call==10 else 'SAID_'+str(call)
    assert len(runner.rounds)==min(total,KEPT_ROUNDS)
    runner.calls=total
    messages=runner.messages(GUI.observation(adapter))
    content=messages[-1]['content']
    payload=json.loads(content[0]['text'])
    assert [r['call'] for r in payload['recent_rounds']]==list(range(total-RECENT_ROUNDS+1,total+1))
    older=payload['earlier_rounds_text_only']
    assert [r['call'] for r in older]==list(range(total-RECENT_ROUNDS-OLDER_TEXT_ROUNDS+1,total-RECENT_ROUNDS+1))
    assert len(older[0]['assistant_text'])<600 and 'observation_id' not in older[0]
    images=[p for p in content if p['type']=='image_url']
    assert len(images)==RECENT_ROUNDS+1
    for call,image in zip(range(total-RECENT_ROUNDS+1,total+1),images):
        assert image['image_url']['url'].startswith('data:image/jpeg;base64,')
        pixels=Image.open(io.BytesIO(base64.b64decode(image['image_url']['url'].split(',',1)[1])))
        assert abs(pixels.getpixel((0,0))[0]-call)<=3
    assert images[-1]['image_url']['url'].startswith('data:image/png;base64,')
    audit=[json.loads(line) for line in (tmp_path/'requests.jsonl').read_text().splitlines()][-1]
    artifacts=[p['image_url']['artifact'] for p in audit['messages'][1]['content'] if p['type']=='image_url']
    import hashlib
    first=f'frames/{total-RECENT_ROUNDS:05d}-0.png'
    assert artifacts[0]=={'path':first,'sha256':hashlib.sha256((tmp_path/first).read_bytes()).hexdigest(),
                          'kind':'recent_round_screenshot','call':total-RECENT_ROUNDS+1,
                          'sent_encoding':'jpeg','sent_quality':85}
    assert artifacts[-1]['path']==f'frames/{total:05d}-0.png'
    assert (tmp_path/'frames'/f'{total:05d}-0.png').is_file()
    if scheme=='gui_harness':
        older_history=runner.older_rounds(64)
        assert [r['call'] for r in older_history]==list(range(total-RECENT_ROUNDS-OLDER_TEXT_ROUNDS-39,total-RECENT_ROUNDS-OLDER_TEXT_ROUNDS+1))
