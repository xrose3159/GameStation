"""Checkpoint/resume: an API outage ends the episode resumably; a new segment replays and continues."""
import json
from types import SimpleNamespace

import pytest

from harness import batch_resume, episode_checkpoint
from harness.private_progress import PrivateProgress
from harness.task_clock import TaskRunner
from harness.tool_modes import ToolModeAdapter
from test_gui_actions import Inner
from test_runner import Provider


class Native(Inner):
    """Deterministic native game: state is the frame count and the keys sampled each frame."""
    def resume_fingerprint(self):
        return {'ticks': self.ticks, 'pressed_frames': sum(bool(keys) for keys in self.sampled)}


class OutageRunner(TaskRunner):
    def recover_provider_error(self, exc):
        self.provider_unavailable = 'offline outage'
        return False


def adapter(native=None):
    inner = native or Native()
    a = ToolModeAdapter(inner, 'gui')
    a.gui_input = inner.input
    a.start = lambda *args, **kwargs: a
    a.metadata = {}
    inner.judge = lambda: {'ticks': inner.ticks}
    a.last_game_clock = inner.state()
    return inner, a


def key(ms):
    return {'choices': [{'message': {'tool_calls': [{'function': {'name': 'key_sequence',
            'arguments': json.dumps({'segments': [{'keys': ['s'], 'duration_ms': ms}]})}}]}}]}


def scripted(*steps):
    steps = iter(steps)
    def reply(messages):
        step = next(steps)
        if isinstance(step, Exception):
            raise step
        return key(step)
    return reply


def first_segment(tmp_path, max_calls=4):
    inner, a = adapter()
    output = tmp_path/'segment1'
    result = OutageRunner(a, Provider(scripted(100, 50, ConnectionError('down'))), output,
                          eval_scheme='pure_gui', max_calls=max_calls, wall_seconds=60).run()
    return inner, output, result


def test_outage_ends_resumable_with_checkpoint(tmp_path):
    inner, output, result = first_segment(tmp_path)
    assert result['status'] == 'provider_unavailable' and result['resumable']
    checkpoint = json.loads((output/'checkpoint.json').read_text())
    assert checkpoint['resumable'] and checkpoint['tool_receipts'] == 2
    assert checkpoint['native_fingerprint'] == inner.resume_fingerprint()
    assert 0 < checkpoint['remaining_active_seconds'] <= 60
    assert episode_checkpoint.load(output)['counters']['completed_calls'] == 2


def test_resume_replays_inputs_verifies_and_continues_remaining_budget(tmp_path):
    inner, previous, _ = first_segment(tmp_path)
    before = inner.resume_fingerprint()
    resumed, a = adapter()
    seen = []
    def reply(messages):
        seen.append(resumed.resume_fingerprint())
        return key(100)
    output = tmp_path/'segment2'
    result = TaskRunner(a, Provider(reply), output, eval_scheme='pure_gui', max_calls=4, wall_seconds=60,
                        resume_from=previous).run()
    # The first model request of the new segment sees exactly the old game state.
    assert seen[0] == before
    assert result['status'] == 'call_budget'
    assert len(result['resume_segments']) == 1
    segment = result['resume_segments'][0]
    assert segment['replayed_actions'] == 2 and segment['previous_status'] == 'provider_unavailable'
    rows = [json.loads(line) for line in (output/'tools.jsonl').read_text().splitlines()]
    old = [json.loads(line) for line in (previous/'tools.jsonl').read_text().splitlines()]
    assert rows[:2] == old
    manifest = json.loads((output/'manifest.json').read_text())
    assert manifest['resume']['previous_output'] == str(previous)
    assert not json.loads((output/'checkpoint.json').read_text())['resumable']


def test_divergent_replay_is_refused(tmp_path):
    _, previous, _ = first_segment(tmp_path)
    resumed, a = adapter()
    resumed.resume_fingerprint = lambda: {'ticks': -1, 'pressed_frames': 0}
    monkey = episode_checkpoint.VERIFY_SECONDS
    episode_checkpoint.VERIFY_SECONDS = 0
    try:
        result = TaskRunner(a, Provider(scripted()), tmp_path/'segment2', eval_scheme='pure_gui',
                            max_calls=4, wall_seconds=60, resume_from=previous).run()
    finally:
        episode_checkpoint.VERIFY_SECONDS = monkey
    assert result['status'] == 'error' and 'diverged' in result['error']


def test_scored_outcomes_and_changed_budgets_cannot_resume(tmp_path):
    _, previous, _ = first_segment(tmp_path)
    _, a = adapter()
    with pytest.raises(episode_checkpoint.ResumeError, match='budgets'):
        TaskRunner(a, Provider(scripted()), tmp_path/'other', eval_scheme='pure_gui', max_calls=5,
                   wall_seconds=60, resume_from=previous).run()
    assert not (tmp_path/'other').exists()
    _, a = adapter()
    finished = tmp_path/'finished'
    TaskRunner(a, Provider(scripted(100)), finished, eval_scheme='pure_gui', max_calls=1, wall_seconds=60).run()
    with pytest.raises(episode_checkpoint.ResumeError, match='not resumable'):
        episode_checkpoint.load(finished)


def test_crash_without_checkpoint_is_reconstructed_from_logs(tmp_path):
    inner, previous, _ = first_segment(tmp_path)
    checkpoint = json.loads((previous/'checkpoint.json').read_text())
    (previous/'checkpoint.json').unlink()
    (previous/'summary.json').unlink()
    # Pre-checkpoint runs verify replay with the private progress receipts.
    evidence = previous/'private/progress-evidence'
    evidence.mkdir(parents=True, exist_ok=True)
    rows = []
    for call in (None, 1, 2):
        value = {'level': 'l', 'won': False, 'moves': call or 0, 'undos': 0, 'restarts': 0}
        (evidence/f'{call}.json').write_text(json.dumps(value))
        rows.append({'call': call, 'phase': 'initial' if call is None else 'action',
                     'evidence': {'path': f'private/progress-evidence/{call}.json'}})
    (previous/'private/progress.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    (tmp_path/'live').mkdir()
    (tmp_path/'live/live.json').write_text(json.dumps({'elapsed_seconds': 5, 'calls': 2}))
    rebuilt = episode_checkpoint.load(previous)
    assert rebuilt['reconstructed_from_logs'] and rebuilt['tool_receipts'] == 2
    assert rebuilt['native_fingerprint']['moves'] == 2
    assert rebuilt['counters']['completed_calls'] == checkpoint['counters']['completed_calls']
    assert rebuilt['remaining_active_seconds'] < 60


def test_private_progress_chain_continues_without_final_row(tmp_path):
    for name in 'ab':
        (tmp_path/name/'private').mkdir(parents=True)
    first = PrivateProgress(tmp_path/'a', lambda evidence: {'score': evidence['n']})
    for n, phase in ((0, 'initial'), (1, 'action'), (2, 'final')):
        first.record({'n': n}, call=n, completed_calls=n, prompt_tokens=0, completion_tokens=0, phase=phase)
    second = PrivateProgress(tmp_path/'b', lambda evidence: {'score': evidence['n']})
    second.continue_from(tmp_path/'a')
    rows = [json.loads(line) for line in (tmp_path/'b/private/progress.jsonl').read_text().splitlines()]
    assert [row['phase'] for row in rows] == ['initial', 'action']
    assert rows[1]['previous_sha256'] == rows[0]['sha256'] and second.rows == 2


def test_batch_classifies_and_prepares_resume_segment(tmp_path):
    _, episode, _ = first_segment(tmp_path)
    run = tmp_path/'baba-model-attempt1'
    run.mkdir()
    episode.rename(run/'episode')
    source, new_source = tmp_path/'old-source', tmp_path/'new-source'
    native = '/dev/shm/baba-model-a1/native-game'
    (run/'run_local.py').write_text(f"SOURCE='{source}'\nnative='{native}'\n")
    (run/'model-profile.json').write_text('{}')
    (run/'launch.json').write_text(json.dumps({'source': str(source), 'native_work': native, 'cwd': str(source),
        'command': ['python', str(run/'run_local.py'), '--output', str(run/'episode'), '--max-calls', '4']}))
    assert batch_resume.classify(run) == ('resumable', 'provider_unavailable')
    new = batch_resume.prepare_resume_attempt(run, new_source)
    assert new.name == 'baba-model-attempt1-r1'
    launch = json.loads((new/'launch.json').read_text())
    assert launch['command'][-2:] == ['--resume', str(run/'episode')]
    assert str(new/'episode') in launch['command'] and launch['native_work'] == '/dev/shm/baba-model-a1-r1/native-game'
    assert str(new_source) in (new/'run_local.py').read_text()
    # A second interruption resumes from the newest segment only.
    (new/'episode').mkdir()
    again = batch_resume.prepare_resume_attempt(new, new_source)
    command = json.loads((again/'launch.json').read_text())['command']
    assert again.name == 'baba-model-attempt1-r2' and command.count('--resume') == 1
    assert command[-1] == str(new/'episode')


def test_recovery_funding_is_capped_then_checkpoints(tmp_path):
    run = tmp_path/'run'
    (run/'episode').mkdir(parents=True)
    source = tmp_path/'source'
    (source/'harness').mkdir(parents=True)
    (source/'harness/episode_checkpoint.py').write_text('')
    (run/'launch.json').write_text(json.dumps({'source': str(source)}))
    audits = []
    actions = []
    for pause in range(batch_resume.MAX_EXTENSIONS+1):
        (run/'episode/provider-pause.json').write_text(json.dumps({
            'pause_id': str(pause), 'state': 'suspended', 'reason': 'provider_recovery_allowance_exhausted',
            'required_seconds': 10, 'recovery_seconds_used': 100, 'recovery_seconds_limit': 100}))
        actions.append(batch_resume.fund_or_checkpoint(run, audits.append))
        assert batch_resume.fund_or_checkpoint(run, audits.append) is None  # one control per pause
    assert actions == ['resume']*batch_resume.MAX_EXTENSIONS+['stop']
    control = json.loads((run/'episode/provider-control.json').read_text())
    assert control['reason'] == 'provider_unavailable' and len(audits) == len(actions)


def test_scheduler_stop_control_ends_provider_unavailable(tmp_path, monkeypatch):
    from harness.automatic_recovery import AutomaticRecovery
    from harness.runner import ProviderUnavailable
    from test_provider_recovery import ClockFake
    monkeypatch.setenv('GAMEBENCH_API_GATE_ROOT', str(tmp_path/'gate'))
    class Runner(AutomaticRecovery, TaskRunner):
        pass
    provider = Provider(None)
    provider.metadata = {'model': 'test', 'transport': 'offline'}
    runner = Runner(ClockFake(), provider, tmp_path/'episode', wall_seconds=10, provider_wait_budget='separate')
    runner.output.mkdir()
    runner.deadline = 1e12
    runner.maximum_provider_wait_seconds = 0
    def suspended(event):
        (runner.output/'provider-control.json').write_text(json.dumps(
            {'pause_id': event['pause_id'], 'action': 'stop', 'reason': 'provider_unavailable'}))
    runner.provider_suspended = suspended
    with pytest.raises(ProviderUnavailable):
        runner._provider_suspended(60)
    assert not runner.stop.is_set()
    assert json.loads((runner.output/'provider-pause.json').read_text())['state'] == 'provider_unavailable'


def test_consecutive_failure_cap_ends_resumable(tmp_path, monkeypatch):
    from harness.automatic_recovery import AutomaticRecovery, CONSECUTIVE_LIMITS
    from test_provider_recovery import ClockFake
    monkeypatch.setenv('GAMEBENCH_API_GATE_ROOT', str(tmp_path/'gate'))
    class Runner(AutomaticRecovery, TaskRunner):
        pass
    failure = type('APIConnectionError', (Exception,), {})
    provider = Provider(lambda messages: (_ for _ in ()).throw(failure('down')))
    provider.metadata = {'model': 'test', 'transport': 'offline'}
    runner = Runner(ClockFake(), provider, tmp_path/'episode', wall_seconds=1000, max_calls=3,
                    provider_wait_budget='separate')
    runner._wait_for_provider = lambda seconds: None
    runner.before_model_request = lambda: None
    runner.maximum_provider_wait_seconds = 1e9
    result = runner.run()
    assert result['status'] == 'provider_unavailable'
    assert result['provider_failed_calls'] == CONSECUTIVE_LIMITS['transient']+1
    assert result['evaluation_calls_used'] == 0


def test_baba_fingerprint_accepts_board_without_units():
    # Every unit can be destroyed (e.g. Fragile Existence); the empty board is still checkable.
    from harness.adapters.baba import Baba
    baba = Baba.__new__(Baba)
    state = {'level': '245level', 'won': False, 'moves': 52, 'undos': 8, 'restarts': 0, 'objects': []}
    baba.session = SimpleNamespace(state=lambda: state)
    assert baba.resume_fingerprint()['moves'] == 52
    state.pop('objects')
    assert baba.resume_fingerprint() is None


def test_wall_budget_episode_continues_with_raised_budget(tmp_path):
    inner, a = adapter()
    previous = tmp_path/'segment1'
    TaskRunner(a, Provider(scripted(100, 50)), previous, eval_scheme='pure_gui', max_calls=4, wall_seconds=60).run()
    checkpoint = json.loads((previous/'checkpoint.json').read_text())
    # Simulate the budget running out after two receipts.
    checkpoint.update(status='wall_budget', resumable=False, remaining_active_seconds=0)
    (previous/'checkpoint.json').write_text(json.dumps(checkpoint))
    before = inner.resume_fingerprint()
    with pytest.raises(episode_checkpoint.ResumeError, match='not resumable'):
        episode_checkpoint.load(previous)
    extended = episode_checkpoint.load(previous, 120)
    assert extended['budgets']['wall_seconds'] == 120 and extended['remaining_active_seconds'] == 60
    resumed, a = adapter()
    seen = []
    def reply(messages):
        seen.append(resumed.resume_fingerprint())
        return key(100)
    result = TaskRunner(a, Provider(reply), tmp_path/'segment2', eval_scheme='pure_gui', max_calls=4,
                        wall_seconds=120, resume_from=previous).run()
    assert seen[0] == before and result['status'] == 'call_budget'
    assert result['resume_segments'][0]['budget_extensions'][0]['wall_seconds'] == [60, 120]


def test_round_budget_and_game_end_are_not_extended(tmp_path):
    _, a = adapter()
    finished = tmp_path/'finished'
    TaskRunner(a, Provider(scripted(100)), finished, eval_scheme='pure_gui', max_calls=1, wall_seconds=60).run()
    with pytest.raises(episode_checkpoint.ResumeError, match='not resumable'):
        episode_checkpoint.load(finished, 120)
