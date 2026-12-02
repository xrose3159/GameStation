"""Difficulty changes must alter original starts and keep unrelated presets fixed."""
import json
from pathlib import Path
import pytest
from integrations.native_spire.protocol import verify_start
from integrations.native_spire.tasks import GRADIENT_PROTOCOL
from integrations.native_kingdom.session import KingdomSession

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('character,maximum,loss,deck',[('IRONCLAD',80,5,10),('THE_SILENT',70,4,12),('DEFECT',75,4,10),('WATCHER',72,4,10)])
@pytest.mark.parametrize('ascension',[0,10,20])
def test_native_character_ascension_openings(character,maximum,loss,deck,ascension):
    # Values checked independently against original 2.3.2 entry probes.
    maximum-=loss if ascension==20 else 0
    hp=int(maximum*.9+.5) if ascension else maximum
    state=dict(in_run=True,seed_set=True,seed='20261013',character=character,ascension=ascension,act=1,floor=0,
               hp=hp,max_hp=maximum,screen='NONE',room='NeowRoom',dead=False,deck_size=deck+int(ascension>0),
               ascension_mode=ascension>0,ascenders_bane=ascension>0,locked_cards=0,locked_relics=0,
               final_act_available=True,native_run_count=1,progress_collector='spire-room-net-hp-v4')
    verify_start(state,'20261013',GRADIENT_PROTOCOL,character,ascension)
    with pytest.raises(RuntimeError):verify_start({**state,'ascenders_bane':not state['ascenders_bane']},'20261013',GRADIENT_PROTOCOL,character,ascension)


def test_six_normal_entries_preserve_fixed_hero_and_upgrades(tmp_path):
    tasks=json.loads((ROOT/'tasks/kingdom-frontiers/gradient-campaign-v1.json').read_text())['tasks']
    assert {t['entry']['level'] for t in tasks if t['entry']['difficulty']==2}=={4,5,7,8,9,10}
    assert len(tasks)==16
    for task in tasks:
        e=task['entry']
        assert (e['hero'],e['hero_level'],e['stars'],e['upgrade_cost'])==('hero_alric',10,66,65)
        if e['difficulty']==2:assert '-normal-' in task['id']
    assert KingdomSession(tmp_path,level=4,gradient=True,difficulty=2).difficulty==2
    for value in (True,1,4):
        with pytest.raises(ValueError):KingdomSession(tmp_path,level=4,gradient=True,difficulty=value)
