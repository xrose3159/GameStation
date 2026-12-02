"""Metadata-validated, process-local caches for scoring source files.

Every lookup checks source metadata; there is no time-to-live or unchecked
episode snapshot. Content fingerprints remain SHA256 of the original payload.
The tree dependency set deliberately over-approximates scoring inputs so a new
collector/fixture cannot silently escape invalidation. Evidence is never cached.
"""
from collections import OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
import os
import threading

_fresh = ContextVar('scoring_fresh_reads', default=False)


@contextmanager
def fresh_reads():
    """Re-read all content for final/offline checks, including nested scorers."""
    token = _fresh.set(True)
    try:
        yield
    finally:
        _fresh.reset(token)


def signature(path):
    s = Path(path).stat()
    # ctime detects same-size edits even when an editor restores mtime; inode
    # and device detect atomic replacement. Missing/unreadable files must fail.
    return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


class SourceCache:
    def __init__(self, limit=16):
        self.limit = limit
        self.values = OrderedDict()
        self.directories = {}
        self.lock = threading.RLock()

    def _tree(self, path, ancestors=()):
        stamp = signature(path)
        identity = stamp[:2]
        if identity in ancestors:
            raise ValueError('Scoring source directory cycle: ' + str(path))
        def scan():
            with os.scandir(path) as entries:
                return tuple(sorted((Path(e.path), e.is_dir()) for e in entries
                                    if e.name != '__pycache__' and not e.name.endswith('.pyc')))
        # Enumerate even when metadata matches: some mounted filesystems can
        # add a file without changing the directory stamp within one clock tick.
        children = scan()
        after = signature(path)
        if after != stamp:
            # First imports may create excluded bytecode during enumeration.
            if after[:3] != stamp[:3] or scan() != children:
                raise ValueError('Scoring source directory changed while reading: ' + str(path))
            stamp = after
        # Excluded bytecode changes directory size/timestamps too. Watched
        # child paths and signatures detect actual additions/removals/edits.
        result = [(str(path), stamp[:3])]
        for child, is_dir in children:
            if is_dir:
                result.extend(self._tree(child, (*ancestors, identity)))
            else:
                result.append((str(child), signature(child)))
        return result

    def snapshot(self, roots, files):
        result = []
        for root in roots:
            result.extend(self._tree(Path(root).absolute()))
        result.extend((str(Path(p).absolute()), signature(p)) for p in files)
        return tuple(result)

    def get(self, key, compute, *, roots=(), files=()):
        if _fresh.get():
            return compute()
        with self.lock:
            before = self.snapshot(roots, files)
            old = self.values.get(key)
            if old is not None and old[0] == before:
                self.values.move_to_end(key)
                return old[1]
            value = compute()
            if self.snapshot(roots, files) != before:
                raise ValueError('Scoring sources changed during fingerprint/read')
            self.values[key] = (before, value)
            self.values.move_to_end(key)
            while len(self.values) > self.limit:
                self.values.popitem(last=False)
            return value


_fingerprints = SourceCache()
_contents = SourceCache(limit=32)


def fingerprint(key, compute, *, roots=(), files=()):
    return _fingerprints.get(key, compute, roots=roots, files=files)


def read_bytes(path):
    path = Path(path).absolute()
    return _contents.get(('bytes', str(path)), path.read_bytes, files=(path,))


def read_text(path):
    return read_bytes(path).decode('utf-8')
