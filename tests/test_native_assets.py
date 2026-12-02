from pathlib import Path
from integrations.assets import asset_path, runtime_path


def test_bundle_paths_follow_checkout(monkeypatch):
    monkeypatch.delenv('GAMEBENCH_ASSET_ROOT', raising=False)
    monkeypatch.delenv('GAMEBENCH_RUNTIME_ROOT', raising=False)
    expected = Path(__file__).resolve().parents[2]
    assert asset_path('osu-lazer') == expected / 'osu-lazer'
    assert runtime_path('mesa-compat/root') == expected / 'gamebench-runtime/mesa-compat/root'


def test_explicit_resource_roots(monkeypatch, tmp_path):
    monkeypatch.setenv('GAMEBENCH_ASSET_ROOT', str(tmp_path / 'games'))
    monkeypatch.setenv('GAMEBENCH_RUNTIME_ROOT', str(tmp_path / 'tools'))
    assert asset_path('baba-is-you/Baba Is You') == tmp_path / 'games/baba-is-you/Baba Is You'
    assert runtime_path('jdk') == tmp_path / 'tools/jdk'


def test_osu_tmp_assets_remain_visible_in_private_namespace(monkeypatch):
    from integrations.native_osu.session import namespace_path
    monkeypatch.setattr('integrations.native_osu.session.os.getpid', lambda: 1234)
    assert namespace_path('/tmp/cache/osu!') == Path('/proc/1234/root/tmp/cache/osu!')
    assert namespace_path('/srv/games/osu!') == Path('/srv/games/osu!')

