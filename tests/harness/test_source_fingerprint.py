import hashlib
from pathlib import Path

import pytest

from harness import runner


@pytest.fixture
def source_tree(tmp_path, monkeypatch):
    for folder in ('harness', 'integrations', 'bench'):
        (tmp_path / folder).mkdir()
    # Minimal recorded source tree; hashing must not import or execute these files.
    required = (
        'harness/runner.py', 'bench/graphics.py', 'integrations/suite.py',
        'tasks/active-suite.json', 'tasks/legacy-active-suite-v2.json', 'tasks/task_list.yaml', 'pyproject.toml',
        'scripts/setup_harness_runtime.py',
        'scripts/setup_vista_runtime.py',
    )
    for name in required:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('original source\n')
    monkeypatch.setattr(runner, '__file__', str(tmp_path / 'harness/runner.py'))
    return tmp_path


@pytest.mark.parametrize('name', (
    'bench/graphics.py', 'integrations/suite.py', 'tasks/task_list.yaml',
))
def test_changed_authored_dependency_changes_recorded_source(source_tree, name):
    before = runner.hashes()
    path = source_tree / name
    path.write_text('changed launch, prompt or scenario\n')
    after = runner.hashes()
    assert before[name] != after[name]
    assert after[name] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert {key for key in before if before[key] != after[key]} == {name}


def test_missing_task_registry_cannot_produce_a_source_identity(source_tree):
    (source_tree / 'tasks/task_list.yaml').unlink()
    with pytest.raises(FileNotFoundError):
        runner.hashes()


def test_missing_runtime_sources_cannot_produce_a_source_identity(source_tree):
    (source_tree / 'bench/graphics.py').unlink()
    (source_tree / 'bench').rmdir()
    with pytest.raises(FileNotFoundError, match='bench'):
        runner.hashes()


def test_environment_files_and_bytecode_are_outside_source_manifest(source_tree):
    before = runner.hashes()
    (source_tree / 'harness/.env.fixture.json').write_text('not a source asset')
    cache = source_tree / 'bench/__pycache__'
    cache.mkdir()
    (cache / 'stale.py').write_text('not loaded source')
    assert runner.hashes() == before


def test_current_authored_runtime_and_prompt_dependencies_are_recorded():
    root = Path(runner.__file__).resolve().parents[1]
    source = runner.hashes()
    for name in (
        'bench/__init__.py', 'bench/config.py', 'bench/environment.py',
        'bench/graphics.py', 'integrations/suite.py', 'harness/runner.py',
        'harness/adapters/__init__.py', 'tasks/task_list.yaml',
    ):
        assert source[name] == hashlib.sha256((root / name).read_bytes()).hexdigest()
