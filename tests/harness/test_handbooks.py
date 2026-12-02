import json
import re
import time
from types import SimpleNamespace

from PIL import Image
import pytest
from harness.handbooks import agent_instructions, GAMES, VERSION
from harness.contracts import Frame
from harness.adapters.rally import Rally
from harness.runner import Runner
from harness.vista_backend import VistaProcess, VistaRunner, python_path
from test_runner import Fake, Provider, reply


@pytest.mark.parametrize('game', GAMES)
def test_public_manual_is_attached_without_replacing_task(game):
    text=agent_instructions(SimpleNamespace(game=game, objective='TASK_SENTINEL'))
    assert text.startswith('TASK_SENTINEL') and VERSION in text
    assert len(text)>300


@pytest.mark.parametrize('game,facts',[
    ('baba_is_you',('X HAS Y','X ON Y IS Z','SHIFT','HOT','MELT')),
])
def test_two_tracks_receive_the_same_gameplay_rules(game,facts):
    for mode in ('gui','hybrid'):
        text=agent_instructions(SimpleNamespace(game=game,objective='task',tool_mode=mode))
        assert all(fact in text for fact in facts)
        if mode=='gui':assert 'inspect_board(' not in text and 'inspect_kitchen(' not in text


def test_game_instructions_freeze_on_first_request():
    adapter=SimpleNamespace(game='baba_is_you',objective='initial task',tool_mode='gui')
    first=agent_instructions(adapter)
    adapter.objective='changed during run'
    assert agent_instructions(adapter)==first


def test_native_request_contains_manual(tmp_path):
    provider=Provider(reply)
    Runner(Fake(),provider,tmp_path/'run',max_calls=1,wall_seconds=3).run()
    assert VERSION in provider.requests[0][0]['content']
    assert '长条音符' in provider.requests[0][0]['content']


def rally_fixture():
    adapter=Rally()
    image=Image.new('RGB',(1280,720),'blue');image.putpixel((640,400),(255,0,0))
    holder=[Frame('first',time.monotonic(),image)]
    adapter.capture=SimpleNamespace(latest=lambda *a,**kw:(holder[0],))
    state=dict(stage='hockweiler',car='Car_Mini',weather='Afternoon',status='UNDERWAY',
               native_time_ms=1000,game_advance_ms=1000,speed_kmh=42,paused=True,
               scene='Germany1',finished=False,terminal_damage=False,hud_speed=42,
               hud_speed_unit='kmh',hud_speed_valid=True,screen_fade_alpha=0,x='PRIVATE_POSITION')
    adapter.session=SimpleNamespace(state=lambda:state)
    return adapter,holder,state


def test_rally_crop_is_current_pixels_and_full_frame_stays_last():
    adapter,holder,state=rally_fixture()
    first=adapter.observation();detail,full=first.frames
    assert detail.derived_from==(full.id,) and detail.captured_at==full.captured_at
    assert full.image.size==(1280,720) and detail.source=='car_detail'
    x,y=detail.origin
    assert detail.image.getpixel((640-x,400-y))==(255,0,0)
    adapter.last_game_clock={'game_advance_ms':1000,'paused':True}
    holder[0]=Frame('second',time.monotonic(),holder[0].image)
    second=adapter.observation()
    assert [f.id for f in second.frames]==['first','second-car-detail','second']
    assert 'PRIVATE_POSITION' not in json.dumps(second.public())
    assert second.state['hud_speed']=={'value':42,'unit':'kmh','source':'native HUD text'}


@pytest.mark.skipif(not python_path().is_file(),reason='VISTA runtime absent')
def test_vista_delivers_current_crop_manual_and_full_screenshot(tmp_path):
    adapter,holder,state=rally_fixture()
    runner=VistaRunner(adapter,Provider(lambda m:None),tmp_path)
    (tmp_path/'frames').mkdir();runner.deadline=time.monotonic()+30
    runner.vista=VistaProcess()
    try:
        messages=runner.messages(adapter.observation())
        assert VERSION in messages[0]['content'] and '原版仪表' in messages[0]['content']
        labels=[p['text'] for p in messages[1]['content'][1:] if p['type']=='text']
        assert len(labels)==2 and all('kind="current"' in label for label in labels)
        assert 'view="car_detail"' in labels[0] and 'view="screen"' in labels[1]
        assert len([p for p in messages[1]['content'] if p['type']=='image_url'])==2
        assert 'PRIVATE_POSITION' not in json.dumps(messages)
        adapter.last_game_clock={'paused':True,'game_advance_ms':1000}
        holder[0]=Frame('second',time.monotonic(),holder[0].image)
        again=runner.messages(adapter.observation())
        next_labels=[p['text'] for p in again[1]['content'][1:] if p['type']=='text']
        assert len(next_labels)==3
        assert 'kind="historical"' in next_labels[0]
        assert all('kind="current"' in label for label in next_labels[1:])
        selected={key:int(re.search(key+'="([0-9]+)"',next_labels[1]).group(1)) for key in ('event','moment')}
        selected.update(view='car_detail',label='archived car detail',region={'x':0,'y':0,'width':20,'height':20})
        inspected=runner.vista.request({'method':'execute','name':'inspect','arguments':{'question':'Inspect archived crop','views':[selected],'observe_after_ms':0},'call_id':'inspect-crop'})
        assert inspected['success'] and inspected['inspection_image_count']==1
    finally:runner.vista.close()


def test_spire_missing_potion_popup_does_not_use_string_as_coordinates():
    from harness.adapters.spire import Spire
    adapter=Spire();sent=[];released=[]
    adapter.staged_input={'potion':True,'potion_target':[10,20],'events':[]}
    adapter.input=SimpleNamespace(apply=lambda event:sent.append(event),release=lambda:released.append(True))
    adapter.clock=SimpleNamespace(advance_frames=lambda *args:None,step=lambda frames:None,state=lambda:{'paused':True,'ticks_elapsed':0})
    adapter.player=lambda:({},None)
    result=adapter.advance_window(400)
    assert 'Potion menu unavailable' in result['input_warning'] and not sent and released
