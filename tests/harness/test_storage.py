import json
import subprocess
from types import SimpleNamespace

import pytest
from harness import storage
from harness.runner import Runner
from integrations.episode_archive import archive_runtime
from test_runner import Fake, Provider, reply


@pytest.mark.parametrize('before_start', [True, False])
def test_low_disk_stops_without_request_or_action(tmp_path, monkeypatch, before_start):
    checks = []
    def usage(path):
        checks.append(path)
        return SimpleNamespace(free=0 if before_start or len(checks)>1 else 4*1024**3)
    monkeypatch.setattr(storage.shutil, 'disk_usage', usage)
    adapter=Fake();provider=Provider(reply);output=tmp_path/'episode'
    result=Runner(adapter,provider,output,wall_seconds=2,max_calls=2).run()
    assert result['status']=='error' and 'Insufficient storage' in result['error']
    assert not provider.requests and not adapter.sent
    assert result['model_calls']==0
    assert json.loads((output/'summary.json').read_text())==result
    assert json.loads((output/'manifest.json').read_text())['game']=='osu'
    assert (adapter.scheduler is None)==before_start
    if adapter.scheduler:assert adapter.scheduler.closed


def test_atomic_failure_preserves_previous_evidence(tmp_path,monkeypatch):
    path=tmp_path/'result.json'
    storage.write_json_atomic(path,{'score':17})
    def full(fd):raise OSError(28,'No space left on device')
    monkeypatch.setattr(storage.os,'fsync',full)
    with pytest.raises(OSError):storage.write_json_atomic(path,{'score':0})
    assert json.loads(path.read_text())=={'score':17}
    assert list(tmp_path.iterdir())==[path]


def test_archive_preserves_bytes_and_private_result(tmp_path):
    output=tmp_path/'episode';source=output/'game/private/game';source.mkdir(parents=True)
    (source/'engine.bin').write_bytes(b'example runtime\x00\xff')
    (source/'config').symlink_to('engine.bin')
    (output/'task-result.json').write_text('{"score":17}')
    record=archive_runtime(output,tmp_path/'archive')
    assert not source.exists()
    assert json.loads((output/'task-result.json').read_text())=={'score':17}
    subprocess.run(record['restore'],check=True)
    assert (source/'engine.bin').read_bytes()==b'example runtime\x00\xff'
    assert (source/'config').is_symlink()


def test_archive_verification_failure_keeps_source(tmp_path,monkeypatch):
    output=tmp_path/'episode';source=output/'game/private/game';source.mkdir(parents=True)
    (source/'engine.bin').write_bytes(b'runtime')
    run=subprocess.run
    def failing_compare(cmd,**kwargs):
        if '-dzf' in cmd:raise subprocess.CalledProcessError(1,cmd)
        return run(cmd,**kwargs)
    monkeypatch.setattr('integrations.episode_archive.subprocess.run',failing_compare)
    with pytest.raises(subprocess.CalledProcessError):archive_runtime(output,tmp_path/'archive')
    assert (source/'engine.bin').read_bytes()==b'runtime'
    assert not list((tmp_path/'archive').iterdir())
