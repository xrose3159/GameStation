import hashlib
import zipfile
from pathlib import Path

import pytest
from integrations.native_osu import session as osu

def test_osu_visual_guard_rejects_real_menu_and_transition():
    from PIL import Image
    fixtures=Path(__file__).parent/'fixtures/osu-entry'
    # Actual receptor-region crops from the pinned client's entry smoke run.
    for name,expected in [('selection',False),('transition',False),('playing',True)]:
        frame=Image.new('RGB',(1280,720))
        with Image.open(fixtures/f'{name}-receptors.png') as crop:frame.paste(crop,(400,578))
        assert osu.playfield_visible(frame) is expected
    assert not osu.playfield_visible(Image.new('RGB',(640,360)))

def test_osu_requires_actual_selection_and_actual_gameplay():
    imported=f'Imported {osu.TITLE}'
    assert not osu.selected_chart_matches(imported)
    assert osu.selected_chart_matches(f'Game-wide working beatmap updated to {osu.TITLE}')
    assert not osu.selected_chart_matches(f'Game-wide working beatmap updated to {osu.TITLE}\nGame-wide working beatmap updated to another map')
    assert not osu.gameplay_started('GameplayClockContainer started via call to StartGameplayClock\nentered SoloPlayer#1')
    assert osu.gameplay_started('entered SoloPlayer#1\nGameplayClockContainer started via call to StartGameplayClock')

def test_single_chart_package_preserves_original_bytes(tmp_path,monkeypatch):
    chart=b'original chart bytes\r\n';audio=b'original audio bytes';archive=tmp_path/'source.osz'
    with zipfile.ZipFile(archive,'w') as z:
        z.writestr(osu.CHART,chart);z.writestr('another difficulty.osu',b'other');z.writestr('audio.mp3',audio)
    config={**osu.select(),'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
            'chart_sha256':hashlib.sha256(chart).hexdigest()}
    monkeypatch.setattr(osu,'select',lambda chart_id:config)
    target=tmp_path/'task.osz';osu.stage_chart(archive,target)
    with zipfile.ZipFile(target) as z:
        assert z.namelist()==[osu.CHART,'audio.mp3']
        assert z.read(osu.CHART)==chart and z.read('audio.mp3')==audio
    archive.write_bytes(b'changed')
    with pytest.raises(ValueError):osu.stage_chart(archive,target)

def test_osu_cannot_begin_before_preparation(tmp_path):
    session=osu.OsuSession(tmp_path/'episode')
    with pytest.raises(RuntimeError):session.begin()
    session.close();session.close()
