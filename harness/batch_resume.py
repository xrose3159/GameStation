"""Batch scheduling helpers: classify finished owners and continue interrupted episodes.

An interrupted episode is never restarted from zero. A new run directory is
prepared that replays the old episode's executed physical input (see
episode_checkpoint) and continues with the remaining rounds and active time.
"""
import json
import math
from pathlib import Path
import re
import shutil
import time

from . import episode_checkpoint
from .storage import write_json_atomic

VERSION = 'batch-resume-v1'
# Exhausted API recovery allowance is renewed at most this often per segment;
# afterwards the episode is checkpointed and resumed after a cooldown.
MAX_EXTENSIONS = 2
EXTENSION_SECONDS = 14400
# Episode errors that are infrastructure failures, not agent outcomes.
RESUMABLE_STATUSES = ('provider_unavailable', 'error')


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def checkpoint_ready(episode):
    """None if the episode can be continued exactly, otherwise the reason."""
    try:
        episode_checkpoint.load(Path(episode))
    except episode_checkpoint.ResumeError as exc:
        return str(exc)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        return f'{type(exc).__name__}: {exc}'
    return None


def classify(run):
    """State of a run whose owner process has exited.

    finished: a scored outcome (game end, wall or round budget).
    stopped: explicit user stop; never continued automatically.
    resumable: API outage, infrastructure error or crash with a valid checkpoint.
    failed / owner_missing: cannot be continued exactly; needs a human decision.
    Returns (state, detail).
    """
    episode = Path(run)/'episode'
    summary = read_json(episode/'summary.json')
    if summary is not None:
        status = summary.get('status')
        if status in episode_checkpoint.FINAL_STATUSES:
            return 'finished', status
        if status == 'stopped_by_user':
            return 'stopped', status
        if status not in RESUMABLE_STATUSES:
            return 'failed', f'unexpected status {status}'
    elif not (episode/'manifest.json').exists():
        return 'owner_missing', 'no episode manifest'
    reason = checkpoint_ready(episode)
    if reason is None:
        return 'resumable', summary.get('status') if summary else 'owner_exited_without_summary'
    return ('failed' if summary is not None else 'owner_missing'), reason


def segment_base(name):
    return re.sub(r'-r\d+$', '', name)


def replace_required(text, old, new, what):
    if old not in text:
        raise ValueError(f'{what} does not reference {old}')
    return text.replace(old, new)


def retarget(run, source):
    """Point a not-yet-started run at a new frozen source (same task, model and budgets)."""
    run = Path(run)
    if (run/'episode').exists() or (run/'episode').is_symlink():
        raise ValueError('Run already started; it must be resumed instead')
    launch = read_json(run/'launch.json')
    old = launch['source']
    if old == str(source):
        return False
    script = replace_required((run/'run_local.py').read_text(), old, str(source), 'run_local.py')
    compile(script, str(run/'run_local.py'), 'exec')
    (run/'run_local.py').write_text(script)
    launch.update(source=str(source), cwd=str(source),
                  command=[arg.replace(old, str(source)) for arg in launch['command']],
                  retargeted_from_source=old)
    write_json_atomic(run/'launch.json', launch)
    return True


def prepare_resume_attempt(old_run, source, index=None):
    """Create the next segment directory for an interrupted run; returns its path."""
    old_run = Path(old_run)
    prior = read_json(old_run/'launch.json')
    index = index or int(prior.get('resume_index', 0))+1
    new_run = old_run.parent/f'{segment_base(old_run.name)}-r{index}'
    native_old = Path(prior['native_work'])
    native = Path('/dev/shm')/f'{segment_base(native_old.parent.name)}-r{index}'/native_old.name
    script = (old_run/'run_local.py').read_text()
    script = replace_required(script, prior['source'], str(source), 'run_local.py')
    script = replace_required(script, str(native_old), str(native), 'run_local.py')
    compile(script, str(new_run/'run_local.py'), 'exec')
    command = [arg.replace(str(old_run), str(new_run)).replace(prior['source'], str(source))
               for arg in prior['command']]
    if '--resume' in command:
        position = command.index('--resume')
        del command[position:position+2]
    command += ['--resume', str(old_run/'episode')]
    new_run.mkdir(exist_ok=False)
    (new_run/'live').mkdir()
    (new_run/'run_local.py').write_text(script)
    shutil.copyfile(old_run/'model-profile.json', new_run/'model-profile.json')
    if (old_run/'live/index.html').exists():
        shutil.copyfile(old_run/'live/index.html', new_run/'live/index.html')
    launch = {**prior, 'pid': None, 'source': str(source), 'cwd': str(source), 'command': command,
              'output': str(new_run/'episode'), 'native_work': str(native),
              'resume_of': str(old_run), 'resume_index': index, 'batch_resume': VERSION,
              'recovery_extensions': 0,
              'segments': [*prior.get('segments', []), str(old_run)]}
    launch.pop('started_at', None)
    write_json_atomic(new_run/'launch.json', launch)
    live = read_json(old_run/'live/live.json', {})
    live = {key: live[key] for key in ('game', 'game_title', 'task_id', 'model', 'max_calls', 'calls',
                                       'evaluation_calls_used', 'budget_seconds', 'elapsed_seconds',
                                       'clock_note') if key in live}
    live.update(phase='接口恢复后续测：重放已执行的操作，从断点继续', provider_state='resume_queued',
                events=[], scheduled_at=time.time(), resume_of=str(old_run))
    write_json_atomic(new_run/'live/live.json', live)
    return new_run


def source_supports_resume(source):
    return (Path(source)/'harness/episode_checkpoint.py').exists()


def fund_or_checkpoint(run, audit):
    """Renew an exhausted API recovery allowance a bounded number of times.

    Afterwards the paused episode is asked to stop as provider_unavailable,
    which saves its checkpoint for a later resume. Legacy runs whose source
    cannot resume keep the previous unlimited funding policy.
    Returns the written control action or None.
    """
    run = Path(run)
    episode = run/'episode'
    event = read_json(episode/'provider-pause.json')
    if not isinstance(event, dict):
        return None
    if event.get('state') != 'suspended' or event.get('reason') != 'provider_recovery_allowance_exhausted':
        return None
    control = read_json(episode/'provider-control.json', {})
    if control.get('pause_id') == event.get('pause_id') and control.get('action') in ('resume', 'stop'):
        return None
    launch = read_json(run/'launch.json', {})
    capped = source_supports_resume(launch.get('source', ''))
    granted = int(launch.get('recovery_extensions', 0))
    if capped and granted >= MAX_EXTENSIONS:
        value = {'pause_id': event['pause_id'], 'action': 'stop', 'reason': 'provider_unavailable',
                 'authority': 'batch_resume_extension_cap', 'extensions_granted': granted}
    else:
        required = event['required_seconds']+event['recovery_seconds_used']-event['recovery_seconds_limit']
        if not math.isfinite(required):
            return None
        value = {'pause_id': event['pause_id'], 'action': 'resume',
                 'recovery_budget_extension_seconds': max(EXTENSION_SECONDS, required+1),
                 'authority': 'user_requested_model_independent_automatic_api_retry',
                 'game_active_time_and_round_budgets_unchanged': True}
        launch['recovery_extensions'] = granted+1
        write_json_atomic(run/'launch.json', launch)
    audit({'at': time.time(), 'run': str(run), **value})
    write_json_atomic(episode/'provider-control.json', value)
    return value['action']
