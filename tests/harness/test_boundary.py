import json
from PIL import Image,ImageDraw
import pytest
from harness.contracts import Frame,Observation
from harness.memory import Memory
from harness.perception import perceive
from harness.adapters.spire import signature

def frame(id='a',at=0,y=100):
    image=Image.new('RGB',(1280,720));ImageDraw.Draw(image).rectangle((418,y,456,y+5),fill=(255,50,200))
    return Frame(id,at,image)

def test_pixel_motion_and_unknown_future():
    result=perceive((frame('a',0,100),frame('b',.1,150)))
    assert len(result['notes'])==1
    note=result['notes'][0];assert note['velocity_px_s']==500
    assert note['evidence']['frame_id']=='b' and note['motion_evidence']==['a','b']
    assert not result['future_notes_available']
    assert perceive((frame(),))['notes'][0]['eta_ms'] is None

def test_memory_isolation_bounded_and_crops():
    a=Memory(max_frames=2);b=Memory()
    for i in range(70):a.deliver(Observation(str(i),'osu','s',i,i,{},(frame(str(i),i),)))
    assert len(a.records)==64 and len(a.frames)==2
    with pytest.raises(ValueError):a.inspect('0',[0,0,10,10])
    with pytest.raises(ValueError):b.inspect('69',[0,0,10,10])
    crop=a.inspect('69',[20,20,10,10]);assert crop.derived_from==('69',)
    assert crop.captured_at==69
    a.write('guide','note');assert b.notes['guide']==''

def test_spire_scene_tracks_decisions_not_animation():
    a={'sampled_at_ms':1,'hand':[{'id':'a','xy':[1,2]}],'energy':3}
    b={'sampled_at_ms':2,'hand':[{'id':'a','xy':[3,4]}],'energy':3}
    assert signature(a)==signature(b)
    b['energy']=2;assert signature(a)!=signature(b)

def test_spire_public_source_never_serializes_draw_order_or_hidden_intents():
    from pathlib import Path
    source=Path('harness/native/PublicSpire.java').read_text()
    assert 'drawPile,false,true' in source
    assert 'hasRelic("Runic Dome")' in source
    for forbidden in ('nextMove','moveHistory','bossList','monsterRng','cardRng','getIntentBaseDmg'):
        assert forbidden not in source

def test_original_skin_chevrons_do_not_duplicate_heads():
    from pathlib import Path
    image=Image.open(Path('tests/fixtures/osu-entry/notes-visible.png'))
    from harness.perception import heads
    candidates=heads(Frame('fixture',0,image))
    assert len(candidates)==5
    assert all(n['kind']=='tap_candidate' for n in candidates)
    assert [n['lane'] for n in candidates]==[1,1,1,5,5]

def test_vista_bridge_exports_only_bytes_and_public_state():
    from types import SimpleNamespace
    from harness.vista_compat import VistaContracts
    def record(**kwargs):return SimpleNamespace(**kwargs)
    c=SimpleNamespace(EvidenceKind=SimpleNamespace(CURRENT='current',HISTORICAL='historical',DERIVED='derived'),
        Visual=record,Observation=record,ObservationBundle=record,PublicTask=record,ToolReply=record)
    obs=Observation('obs','osu','scene',.1,.1,{'visible':True},(frame('a',0),frame('b',.1)))
    task=VistaContracts(c).task(obs,'Play')
    assert task.observation.observations[0].kind=='historical'
    assert task.observation.observations[1].kind=='current'
    visual=task.observation.observations[1].views[0]
    assert isinstance(visual.data,bytes) and not hasattr(visual,'path')
    assert task.context['state']=={'visible':True}
