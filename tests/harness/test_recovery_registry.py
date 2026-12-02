import json
import pytest

from harness.recovery_registry import discover_jobs, failure_kind


def record(tmp_path, name, managed=False):
    path = tmp_path/name
    path.mkdir()
    (path/'model-profile.json').write_text(json.dumps({'model': name}))
    (path/'launch.json').write_text(json.dumps({'command': ['python', 'run_local.py'],
                                               'automatic_recovery': managed}))
    (path/'run_local.py').write_text('pass')
    return {'id': name, 'agent': name, 'run_directory': str(path)}


def test_every_registered_model_is_discovered_and_duplicates_are_ignored(tmp_path):
    rows = [record(tmp_path, name) for name in ('minimax-m3', 'qwen-future', 'new-model')]
    rows.append({**rows[0], 'id': 'archived', 'archived': True})
    rows.append({**rows[1], 'id': 'duplicate'})
    rows.append({'id': 'viewer', 'run_directory': str(tmp_path/'missing')})
    jobs = []
    assert discover_jobs(rows, jobs) == ['minimax-m3', 'qwen-future', 'new-model']
    assert discover_jobs(rows, jobs) == [] and len(jobs) == 3
    later = record(tmp_path, 'arrived-after-start', managed=True)
    assert discover_jobs(rows+[later], jobs) == ['arrived-after-start']
    assert jobs[-1]['managed'] is True


def test_external_attempt_replacement_cancels_obsolete_dispatch(tmp_path):
    old = record(tmp_path, 'model')
    jobs = []
    discover_jobs([old], jobs)
    jobs[0].update(state='scheduled', due=123)
    new = record(tmp_path, 'replacement', managed=True)
    new['id'] = old['id']
    discover_jobs([new], jobs)
    assert len(jobs) == 1 and jobs[0]['directory'] == new['run_directory']
    assert jobs[0]['managed'] and jobs[0]['state'] == 'watching'
    assert 'due' not in jobs[0]


@pytest.mark.parametrize('status', ['stopped_by_user', 'game_terminal', 'call_budget', 'wall_budget'])
def test_terminal_and_user_stop_never_restart(status):
    assert failure_kind({'status': status, 'error': 'request_timeout 429 content_filter'}) is None


@pytest.mark.parametrize('error,kind', [
    ('request_timeout', 'transient'), ('TimeoutError: timeout', 'transient'),
    ('RuntimeError: Provider response incomplete (content_filter); discarded', 'content_filter'),
    ('RateLimitError: RPM', 'rate_limit'), ('Error code: 503', 'transient'),
    ('401 invalid key', None), ('404 model_not_found', None),
    ('Separate provider waiting allowance exhausted', None),
    ('Provider output token budget exhausted', None)])
def test_only_recoverable_api_failures_are_adopted(error, kind):
    assert failure_kind({'status': 'error', 'error': error}) == kind


def test_provider_unavailable_is_resumed_not_classified_by_message():
    assert failure_kind({'status': 'provider_unavailable', 'error': '401 invalid key'}) == 'provider_unavailable'
