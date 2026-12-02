"""Storage checks and atomic evidence writes; failures never become game scores."""
import json
import os
from pathlib import Path
import shutil
import tempfile

START_RESERVE_BYTES = 2 * 1024**3
REQUEST_RESERVE_BYTES = 128 * 1024**2


class StorageUnavailable(OSError):
    """The episode cannot safely record further evaluation evidence."""


def ensure_free_space(path, minimum_bytes):
    existing = Path(path).resolve()
    while not existing.exists():
        existing = existing.parent
    free = shutil.disk_usage(existing).free
    if free < minimum_bytes:
        raise StorageUnavailable(
            f'Insufficient storage for {path}: {free} bytes free; '
            f'{minimum_bytes} bytes required. Infrastructure failure, not a game score.')
    return free


def write_json_atomic(path, value):
    """Keep the previous valid file intact if serialization or writing fails."""
    data = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    write_text_atomic(path, data)


def write_text_atomic(path, data):
    """Persist already serialized text without serializing or changing it again."""
    path = Path(path)
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
