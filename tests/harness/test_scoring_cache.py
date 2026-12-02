"""Cache hits must not hide changed scoring inputs or change score semantics."""
import os
import time
from pathlib import Path

import pytest

from integrations.scoring_cache import SourceCache, fresh_reads, read_text


def test_unchanged_files_reuse_content_but_same_size_restored_mtime_edit_invalidates(tmp_path):
    path = tmp_path/'rules.json'
    path.write_text('1234')
    previous = path.stat()
    cache = SourceCache()
    reads = []
    def compute():
        reads.append(True)
        return path.read_text()
    assert cache.get('rules', compute, files=(path,)) == '1234'
    assert cache.get('rules', compute, files=(path,)) == '1234'
    assert len(reads) == 1
    # Some mounted filesystems assign timestamps at a coarser clock tick than
    # nanoseconds. This test exercises a changed ctime, not an identical stamp.
    time.sleep(.02)
    path.write_text('5678')
    os.utime(path, ns=(previous.st_atime_ns, previous.st_mtime_ns))
    assert cache.get('rules', compute, files=(path,)) == '5678'
    assert len(reads) == 2


def test_atomic_replacement_and_missing_source_never_reuse_old_value(tmp_path):
    path = tmp_path/'rules.json';path.write_text('old')
    cache = SourceCache()
    def get():return cache.get('rules', path.read_text, files=(path,))
    assert get() == 'old'
    replacement = tmp_path/'replacement';replacement.write_text('new')
    replacement.replace(path)
    assert get() == 'new'
    path.unlink()
    with pytest.raises(FileNotFoundError):get()


def test_tree_detects_new_and_removed_fixtures_and_nested_edits(tmp_path):
    directory = tmp_path/'fixtures';directory.mkdir()
    path = directory/'a.json';path.write_text('a')
    cache = SourceCache();calls = []
    def compute():
        calls.append(True)
        return sorted(p.read_text() for p in tmp_path.rglob('*.json'))
    def get():return cache.get('tree', compute, roots=(tmp_path,))
    assert get() == ['a']
    assert get() == ['a'] and len(calls) == 1
    added = directory/'b.json';added.write_text('b')
    assert get() == ['a','b']
    path.write_text('c')
    assert get() == ['b','c']
    added.unlink()
    assert get() == ['c']


def test_edit_during_computation_is_rejected_and_not_cached(tmp_path):
    path = tmp_path/'rules';path.write_text('old')
    cache = SourceCache()
    def unstable():
        value = path.read_text();time.sleep(.02);path.write_text('new');return value
    with pytest.raises(ValueError, match='changed during'):
        cache.get('rules', unstable, files=(path,))
    assert cache.get('rules', path.read_text, files=(path,)) == 'new'


def test_cold_import_bytecode_creation_does_not_look_like_source_drift(tmp_path):
    source = tmp_path/'rules.py';source.write_text('VALUE = 1\n')
    cache = SourceCache();calls = []
    def compute():
        calls.append(True)
        bytecode = tmp_path/'__pycache__';bytecode.mkdir()
        (bytecode/'rules.cpython-310.pyc').write_bytes(b'ignored cache')
        (tmp_path/'legacy.pyc').write_bytes(b'also ignored')
        return source.read_text()
    assert cache.get('rules', compute, roots=(tmp_path,)) == 'VALUE = 1\n'
    (tmp_path/'__pycache__'/'rules.cpython-310.pyc').unlink()
    assert cache.get('rules', compute, roots=(tmp_path,)) == 'VALUE = 1\n'
    assert len(calls) == 1


def test_watched_file_created_during_tree_computation_is_rejected(tmp_path):
    source = tmp_path/'rules.py';source.write_text('original')
    cache = SourceCache()
    def compute():
        (tmp_path/'new-fixture.json').write_text('{}')
        return source.read_text()
    with pytest.raises(ValueError, match='changed during'):
        cache.get('rules', compute, roots=(tmp_path,))


def test_empty_directory_replacement_invalidates_tree_snapshot(tmp_path):
    empty = tmp_path/'fixtures';empty.mkdir()
    cache = SourceCache();calls = []
    def compute():calls.append(True);return len(calls)
    assert cache.get('rules', compute, roots=(tmp_path,)) == 1
    replacement = tmp_path/'replacement';replacement.mkdir()
    empty.rmdir();replacement.rename(empty)
    assert cache.get('rules', compute, roots=(tmp_path,)) == 2


def test_full_verification_bypasses_even_nested_caches(tmp_path):
    path = tmp_path/'rules';path.write_text('value')
    cache = SourceCache();calls = []
    def compute():calls.append(True);return read_text(path)
    cache.get('rules', compute, files=(path,))
    with fresh_reads():
        assert cache.get('rules', compute, files=(path,)) == 'value'
    assert len(calls) == 2
    assert cache.get('rules', compute, files=(path,)) == 'value'
    assert len(calls) == 2


def test_overcooked_cached_scoring_matches_full_read_and_keeps_evidence_validation():
    from integrations import task_sets as ts
    from integrations.native_overcooked2 import tasks as oc
    from integrations.task_set_execution import TaskSetExecution
    from test_native_overcooked2 import evidence
    task = oc.select();context = TaskSetExecution(ts.DEFAULT, task)
    assert ts.scoring_fingerprint() == ts._scoring_fingerprint(ts.DEFAULT)
    assert oc.fingerprint() == oc._fingerprint()
    raw = evidence(task)
    for points in (0, 20, 160, 525, 140):
        raw['final'].update(points=points, base_score=points)
        assert context.score(raw) == context.score(raw, fresh=True)
    raw['final']['scene'] = 'wrong-kitchen'
    with pytest.raises(ValueError, match='identity'):context.score(raw)


def test_overcooked_changed_registered_task_rejected_on_next_score(tmp_path, monkeypatch):
    from integrations.native_overcooked2 import tasks as oc
    from test_native_overcooked2 import evidence
    path = tmp_path/'tasks.json';path.write_bytes(oc.TASKS.read_bytes())
    monkeypatch.setattr(oc, 'TASKS', path)
    # Use the native verification path without changing global source files.
    monkeypatch.setattr(oc, 'fingerprint', lambda: 'test-fingerprint')
    task = oc.select();raw = evidence(task)
    assert oc.score(task, raw)[0]['score'] == 0
    path.write_text(path.read_text().replace('"max_calls": 2400', '"max_calls": 2401'))
    with pytest.raises(ValueError, match='locked task'):oc.score(task, raw)


def test_warm_scoring_avoids_opens_and_full_check_reads_only_watched_dependencies(monkeypatch):
    from integrations import task_sets as ts
    from integrations.native_overcooked2 import tasks as oc
    from integrations.task_set_execution import TaskSetExecution
    from test_native_overcooked2 import evidence
    task = oc.select();context = TaskSetExecution(ts.DEFAULT, task);raw = evidence(task)
    expected = context.score(raw)
    opened = set();original = Path.open
    def track(path, *args, **kwargs):
        opened.add(os.path.abspath(path))
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'open', track)
    assert context.score(raw) == expected
    assert not opened  # Performance property, independent of machine speed.
    assert context.score(raw, fresh=True) == expected
    assert opened  # Final verification really bypasses the warm cache.
    watched = {path for path, _ in SourceCache().snapshot(
        (ts.ROOT/'integrations', ts.ROOT/'tasks', ts.ROOT/'harness/native',ts.ROOT/'harness/adapters'),
        (ts.DEFAULT, ts.suite.CATALOG))}
    assert opened <= watched
