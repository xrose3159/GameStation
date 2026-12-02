"""Archive a closed episode's disposable runtime clone without losing evidence."""
import hashlib
from pathlib import Path
import shutil
import subprocess
from harness.storage import write_json_atomic


def archive_runtime(output, archive_root):
    """Caller must wait for the episode process to exit before calling this."""
    source = Path(output)/'game/private/game'
    if not source.is_dir() or source.is_symlink():
        return None
    archive_root = Path(archive_root).resolve()
    if archive_root.is_relative_to(source.resolve()):
        raise ValueError('Archive destination must be outside the runtime clone')
    archive_root.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(str(source.resolve()).encode()).hexdigest()[:24]
    target = archive_root/(key + '.tar.gz')
    if target.exists():
        raise FileExistsError(f'Archive already exists; preserve source for review: {target}')
    temporary = target.with_suffix('.partial')
    try:
        subprocess.run(['tar', '-czf', str(temporary), '-C', str(source.parent), source.name], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(['tar', '-dzf', str(temporary), '-C', str(source.parent), source.name], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        digest = hashlib.sha256()
        with temporary.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024**2), b''):
                digest.update(chunk)
        temporary.replace(target)
        record = {'original_runtime_clone': str(source.resolve()), 'archive': str(target),
                  'sha256': digest.hexdigest(), 'verified_with': 'tar --compare',
                  'restore': ['tar', '-xzf', str(target), '-C', str(source.parent.resolve())]}
        # Leave the durable restoration instructions before removing only this clone.
        write_json_atomic(source.parent/'game.ARCHIVED.json', record)
        shutil.rmtree(source)
        return record
    finally:
        if temporary.exists():
            temporary.unlink()
