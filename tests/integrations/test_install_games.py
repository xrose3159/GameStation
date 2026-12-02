"""The installer must map each original game to its exact GAME_DIR layout."""
import io
import json
from pathlib import Path
import sys
import tarfile
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import install_games as ig  # noqa: E402


def make_tar(path, members):
    with tarfile.open(path, 'w:gz') as archive:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(data))


def test_game_dir_differs_from_the_archive_target_for_nested_layouts():
    assert ig.GAMES['baba_is_you'].target('/x') == Path('/x/baba-is-you')
    assert ig.GAMES['baba_is_you'].game_dir('/x') == Path('/x/baba-is-you/Baba Is You')
    assert ig.GAMES['portal'].game_dir('/x') == Path('/x/portal/Portal/game')
    assert ig.GAMES['terraria'].game_dir('/x') == Path('/x/terraria')


def test_readiness_accepts_file_or_directory_markers(tmp_path):
    spec = ig.GAMES['terraria']
    base = spec.game_dir(tmp_path)
    (base / 'Content/Images').mkdir(parents=True)
    assert not spec.ready(tmp_path)
    (base / 'Terraria.exe').write_bytes(b'MZ')
    assert spec.ready(tmp_path)
    assert spec.reason(tmp_path) == ''


def test_every_game_exposes_a_distinct_environment_variable():
    envs = [spec.env for spec in ig.GAMES.values()]
    assert len(envs) == len(set(envs)) == 9
    assert {spec.key: spec.env for spec in ig.GAMES.values()}['slay_the_spire'] == 'SPIRE_GAME_DIR'


def test_aliases_and_unknown_games(tmp_path):
    assert ig.wanted_keys(['baba,rally']) == ['baba_is_you', 'art_of_rally']
    assert ig.wanted_keys([]) == list(ig.GAMES)
    with pytest.raises(SystemExit, match='Unknown game'):
        ig.wanted_keys(['doom'])


def test_tar_extraction_rejects_escaping_members(tmp_path):
    archive = tmp_path / 'bad.tar.gz'
    make_tar(archive, {'../escape': b'x'})
    with pytest.raises(ValueError, match='Unsafe archive path'):
        ig.extract_tar(archive, tmp_path / 'out')


def test_zip_prefix_extraction_skips_debug_and_keeps_modes(tmp_path):
    archive = tmp_path / 'game.sh'
    with zipfile.ZipFile(archive, 'w') as bundle:
        executable = zipfile.ZipInfo('data/noarch/game/artofrally.x64')
        executable.external_attr = 0o755 << 16
        bundle.writestr(executable, 'ELF')
        bundle.writestr('data/noarch/game/data/notes.debug', 'debug')
        bundle.writestr('data/noarch/other.txt', 'outside the game prefix')
    target = tmp_path / 'out'
    target.mkdir()
    assert ig.extract_zip_prefix(archive, target) == 1
    assert (target / 'artofrally.x64').stat().st_mode & 0o111
    assert not (target / 'data/notes.debug').exists()
    assert not (target / 'other.txt').exists()


def test_zstd_payload_offset_finds_the_frame_behind_an_installer_header(tmp_path):
    package = tmp_path / 'package.sh'
    package.write_bytes(b'prefix' * 100 + b'\x28\xb5\x2f\xfd' + b'tail')
    assert ig._zstd_payload_offset(package) == 600


def test_zstd_extraction_requires_a_safe_member(tmp_path):
    zstandard = pytest.importorskip('zstandard')
    tar_bytes = io.BytesIO()
    with tarfile.open(fileobj=tar_bytes, mode='w') as archive:
        info = tarfile.TarInfo('../escape')
        info.size = 1
        archive.addfile(info, io.BytesIO(b'x'))
    package = tmp_path / 'package.sh'
    package.write_bytes(b'H' * 16 + zstandard.ZstdCompressor().compress(tar_bytes.getvalue()))
    target = tmp_path / 'out'
    target.mkdir()
    with pytest.raises(ValueError, match='Unsafe archive path'):
        ig.extract_zst(package, target, header_bytes=16)


def test_lock_rejects_unknown_games_and_wrong_schema(tmp_path):
    path = tmp_path / 'lock.json'
    path.write_text(json.dumps({'schema': 'wrong', 'games': {}}))
    with pytest.raises(ValueError, match='gamebench-games-lock-v1'):
        ig.load_lock(path)
    path.write_text(json.dumps({'schema': ig.LOCK_SCHEMA, 'games': {'doom': {}}}))
    with pytest.raises(ValueError, match='Unknown game'):
        ig.load_lock(path)


def test_shipped_lock_covers_every_game():
    lock = ig.load_lock(ROOT / 'docker/games.lock.json')
    assert set(lock) == set(ig.GAMES)
    for key, entry in lock.items():
        assert entry.get('sha256') or entry.get('format') == 'manual' or key in ('osu',), key


def test_readiness_honors_declared_env_dir(tmp_path, monkeypatch):
    root = tmp_path / 'osu-lazer'
    (root / 'app/usr/bin').mkdir(parents=True)
    (root / 'app/usr/bin/osu.Game.dll').write_text('client')
    monkeypatch.setenv('OSU_GAME_ROOT', str(root))
    assert ig.GAMES['osu'].ready(tmp_path / 'cache') is True
    assert ig.GAMES['osu'].installed(tmp_path / 'cache') == root
