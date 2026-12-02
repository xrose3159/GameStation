"""Resumable episodes: exact runner state plus deterministic replay of executed physical input.

A checkpoint is written after every tool receipt and when the episode closes.
Resuming starts a fresh native game, replays every recorded executed_events
timeline through the same paused frame clock, verifies the native state against
the checkpoint, then restores runner budgets, rounds and notes. Replay never
consults the model and advances only the frames the original episode advanced.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import time

from .storage import write_json_atomic

VERSION = 'episode-checkpoint-v1'
FINAL_STATUSES = ('game_terminal', 'wall_budget', 'call_budget')
COUNTERS = ('calls', 'completed_calls', 'input_tokens', 'output_tokens', 'usage_missing', 'usage_known',
            'images', 'image_bytes', 'output_limit_rejections', 'request_timeout_rejections',
            'observation_wait_seconds', 'checkpoint_seconds', 'excluded_recording_seconds',
            'charged_inference_seconds', 'excluded_inference_seconds', 'inference_timing_invalid_calls')
PROVIDER_COUNTERS = ('provider_failed_calls', 'provider_failed_request_seconds',
                     'excluded_provider_failure_seconds', 'provider_wait_seconds',
                     'excluded_provider_wait_seconds', 'admission_wait_seconds',
                     'provider_suspended_seconds', 'provider_retries')
# Audit logs are copied whole; tools.jsonl is cut at the checkpoint receipt count.
COPIED_LOGS = ('requests.jsonl', 'responses.jsonl', 'request-events.jsonl', 'provider-errors.jsonl',
               'provider-pauses.jsonl', 'provider-pacing.jsonl', 'shared-api-waits.jsonl',
               'public-plans.jsonl')
VERIFY_SECONDS = 10
# Host time between replayed actions. The native clock reproduces game ticks
# exactly, but some UI transitions (e.g. Spire's Neow -> map -> room) also need
# real time between inputs, which the original run had while the model thought.
REPLAY_SETTLE_SECONDS = 1.0


class ResumeError(RuntimeError):
    """The previous episode cannot be continued exactly; start a new attempt instead."""


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def native_fingerprint(adapter):
    method = getattr(adapter, 'resume_fingerprint', None)
    return method() if callable(method) else None


def capture(runner, status=None, error=None):
    """Serializable runner state at a decision boundary. Contains no private judge evidence."""
    now = time.monotonic()
    deadline = getattr(runner, 'deadline', None)
    started = getattr(runner, 'episode_started', None)
    fingerprint = runner.checkpoint_native
    replayable = getattr(runner, 'replayable', True)
    resumable = (status not in FINAL_STATUSES and fingerprint is not None and runner.simple_actions
                 and replayable)
    return {
        'schema': VERSION, 'status': status, 'error': error, 'resumable': resumable,
        'not_resumable_reason': None if resumable else (
            'final status' if status in FINAL_STATUSES else
            'adapter has no deterministic replay fingerprint' if fingerprint is None else
            'VISTA notes and evidence history are not restored by replay' if not replayable else
            'only physical-action schemes are replayable'),
        'game': runner.adapter.game, 'variant': runner.variant, 'eval_scheme': runner.eval_scheme,
        'budgets': {'wall_seconds': runner.wall_seconds, 'max_calls': runner.max_calls},
        'inference_budget': runner.inference_budget,
        'model': runner.provider.metadata.get('model'),
        'tool_receipts': runner.tool_receipt_count,
        'remaining_active_seconds': max(0, deadline-now) if deadline is not None else runner.wall_seconds,
        'elapsed_wall_seconds': max(0, now-started) if started is not None else 0,
        'counters': {key: getattr(runner, key, 0) for key in COUNTERS},
        'provider_counters': {key: getattr(runner, key) for key in PROVIDER_COUNTERS if hasattr(runner, key)},
        'rounds': copy.deepcopy(runner.rounds), 'receipts': copy.deepcopy(runner.receipts),
        'notes': dict(runner.memory.notes),
        'public_plan': runner.public_plan, 'public_plan_history': runner.public_plan_history,
        'last_game_clock': runner.checkpoint_clock, 'native_fingerprint': fingerprint,
        'segments': runner.resume_segments, 'written_at_epoch': time.time()}


def write(runner, status=None, error=None):
    write_json_atomic(runner.output/'checkpoint.json', capture(runner, status, error))


def lines(path):
    try:
        return [line for line in Path(path).read_text().splitlines() if line.strip()]
    except FileNotFoundError:
        return []


def extend(checkpoint, wall_seconds):
    """Raise the active-time budget of an episode; the added time is appended to what remains.

    An episode that ended on wall_budget continues (the game was only paused); round
    budgets and scored game outcomes are never reopened.
    """
    wall = checkpoint['budgets']['wall_seconds']
    if wall_seconds is None or wall_seconds <= wall or checkpoint.get('native_fingerprint') is None:
        return checkpoint
    if not (checkpoint.get('resumable') or checkpoint.get('status') == 'wall_budget'):
        return checkpoint
    checkpoint = {**checkpoint, 'budgets': {**checkpoint['budgets'], 'wall_seconds': wall_seconds},
                  'remaining_active_seconds': checkpoint['remaining_active_seconds']+wall_seconds-wall,
                  'budget_extensions': [*checkpoint.get('budget_extensions', []),
                                        {'wall_seconds': [wall, wall_seconds], 'previous_status': checkpoint.get('status')}]}
    if checkpoint.get('status') == 'wall_budget':
        checkpoint.update(status=None, resumable=True, not_resumable_reason=None)
    return checkpoint


def load(previous, wall_seconds=None):
    """Read checkpoint.json, or rebuild an equivalent one from logs of pre-checkpoint runs.

    wall_seconds above the recorded budget extends the episode (see extend).
    """
    previous = Path(previous)
    path = previous/'checkpoint.json'
    checkpoint = json.loads(path.read_text()) if path.exists() else reconstruct(previous)
    if checkpoint.get('schema') != VERSION:
        raise ResumeError('Unknown checkpoint schema')
    checkpoint = backfill_fingerprint(previous, checkpoint)
    checkpoint = extend(checkpoint, wall_seconds)
    if not checkpoint.get('resumable'):
        raise ResumeError('Episode is not resumable: '+str(checkpoint.get('not_resumable_reason')
                                                          or checkpoint.get('status')))
    if len(lines(previous/'tools.jsonl')) < checkpoint['tool_receipts']:
        raise ResumeError('tools.jsonl is shorter than the checkpoint')
    return checkpoint


# Games whose replay fingerprint is a pure function of the recorded native judge state.
EVIDENCE_FINGERPRINTS = {'portal': 'harness.adapters.portal'}


def backfill_fingerprint(previous, checkpoint):
    """Fingerprint for checkpoints written before the adapter had one, from private progress evidence."""
    module = EVIDENCE_FINGERPRINTS.get(checkpoint.get('game'))
    if (module is None or checkpoint.get('native_fingerprint') is not None
            or checkpoint.get('status') in FINAL_STATUSES or checkpoint.get('eval_scheme') == 'legacy'):
        return checkpoint
    count = checkpoint['tool_receipts']
    receipts = lines(previous/'tools.jsonl')
    if len(receipts) < count:
        return checkpoint
    call = json.loads(receipts[count-1])['call'] if count else None
    rows = [json.loads(line) for line in lines(previous/'private/progress.jsonl')]
    rows = [row for row in rows if (row.get('phase') == 'initial' if call is None else
                                    row.get('call') == call and row.get('phase') not in ('initial', 'final'))]
    if not rows:
        return checkpoint
    try:
        evidence = json.loads((previous/rows[-1]['evidence']['path']).read_text())
    except (OSError, ValueError):
        return checkpoint
    import importlib
    fingerprint = importlib.import_module(module).fingerprint(evidence)
    if fingerprint is None:
        return checkpoint
    return {**checkpoint, 'native_fingerprint': fingerprint, 'resumable': True, 'not_resumable_reason': None,
            'fingerprint_backfilled_from': rows[-1]['evidence']['path']}


def reconstruct(previous):
    """Checkpoint for episodes recorded before checkpoints existed.

    Rounds, notes, counters and the consumed active time are rebuilt from the
    audit logs. The native check uses the private progress receipt recorded
    after the last action, so replay is still verified before continuing.
    """
    from .runner import assistant_text, KEPT_ROUNDS
    manifest = json.loads((previous/'manifest.json').read_text())
    summary_path = previous/'summary.json'
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else None
    status = summary['status'] if summary else None
    receipts = [json.loads(line) for line in lines(previous/'tools.jsonl')]
    # A process killed between tools.jsonl and its private receipt resumes
    # from the last receipt whose native state was recorded.
    count = len(receipts)
    while True:
        fingerprint, clock = progress_fingerprint(previous, receipts[count-1]['call'] if count else None)
        if fingerprint is not None or count == 0:
            break
        count -= 1
    trimmed = count < len(receipts)
    receipts = receipts[:count]
    # Calls end at the last kept receipt, or at failed attempts after it. A
    # request in flight at process death is reissued by the resumed segment.
    calls = receipts[-1]['call'] if receipts else 0
    failures = [json.loads(line) for line in lines(previous/'request-events.jsonl')]
    failures = [row for row in failures
                if row.get('event') in ('provider_exception', 'request_deadline', 'invalid_provider_reply')]
    if not trimmed:
        calls = max([calls, *(row['call'] for row in failures)])
    failures = [row for row in failures if row['call'] <= calls]
    requests = {}
    for line in lines(previous/'requests.jsonl'):
        row = json.loads(line)
        if row['call'] <= calls:
            requests[row['call']] = row
    responses = {}
    for line in lines(previous/'responses.jsonl'):
        row = json.loads(line)
        if row['call'] <= calls:
            responses[row['call']] = row
    # Filtered or incomplete replies arrive normally but are provider failures.
    filtered = [{'elapsed_seconds': row['latency_ms']/1000} for row in responses.values()
                if row['response']['choices'][0].get('finish_reason') in ('content_filter', 'incomplete')]
    provider = {'provider_failed_calls': len(failures)+len(filtered),
                'provider_failed_request_seconds': sum(row.get('elapsed_seconds') or 0 for row in failures+filtered)}
    provider['excluded_provider_failure_seconds'] = provider['provider_failed_request_seconds']
    counters = dict.fromkeys(COUNTERS, 0)
    counters['calls'] = calls
    for row in responses.values():
        usage = row['response'].get('usage') or {}
        if usage.get('prompt_tokens') is None or usage.get('completion_tokens') is None:
            counters['usage_missing'] += 1
        else:
            counters['usage_known'] += 1
        counters['input_tokens'] += usage.get('prompt_tokens') or 0
        counters['output_tokens'] += usage.get('completion_tokens') or 0
        if 'charged_inference_seconds' in row:
            counters['charged_inference_seconds'] += row['charged_inference_seconds']
            counters['excluded_inference_seconds'] += row['latency_ms']/1000-row['charged_inference_seconds']
        finish = row['response']['choices'][0].get('finish_reason')
        if finish not in ('length', 'content_filter', 'incomplete'):
            counters['completed_calls'] += 1
    counters['output_limit_rejections'] = sum(r.get('error_kind') == 'output_token_limit' for r in receipts)
    for row in requests.values():
        for part in row['messages'][1]['content']:
            if part.get('type') == 'image_url':
                artifact = part['image_url'].get('artifact', {})
                if artifact.get('kind') == 'recent_round_screenshot':
                    continue  # re-sent earlier capture; the runner counts new captures only
                counters['images'] += 1
                try:
                    counters['image_bytes'] += (previous/artifact['path']).stat().st_size
                except (KeyError, OSError):
                    pass
    notes = {'guide': '', 'working': ''}
    rounds = []
    for receipt in receipts:
        if receipt.get('tool') == 'write_note' and 'error' not in receipt:
            notes[receipt['arguments']['section']] = receipt['arguments']['text']
        request = requests.get(receipt.get('call'), {})
        try:
            presented = json.loads(request['messages'][1]['content'][0]['text'])['observation']
        except (KeyError, IndexError, ValueError):
            presented = {}
        response = responses.get(receipt.get('call'))
        text = ''
        if response and response['response']['choices'][0].get('finish_reason') != 'length':
            text = assistant_text(response['response']['choices'][0].get('message', {}))
        record = {'call': receipt.get('call'), 'observation_id': presented.get('observation_id'),
                  'game_clock_at_observation': presented.get('state', {}).get('game_clock'),
                  'assistant_text': text}
        for key in ('tool', 'arguments', 'result', 'error'):
            if key in receipt:
                record[key] = copy.deepcopy(receipt[key])
        rounds.append(record)
    wall = manifest['budgets']['wall_seconds']
    if summary:
        consumed = summary.get('budget_wall_seconds_used', wall)
    else:
        # The spectator publishes consumed active time before each request;
        # add the accepted reply latency of that request.
        live = json.loads((previous.parent/'live/live.json').read_text())
        consumed = live['elapsed_seconds']
        last = responses.get(live.get('calls'))
        if last:
            consumed += last.get('charged_inference_seconds', last['latency_ms']/1000)
    simple = 'physical_actions' in manifest
    resumable = status not in FINAL_STATUSES and fingerprint is not None and simple
    return {'schema': VERSION, 'status': status, 'error': summary.get('error') if summary else None,
            'resumable': resumable,
            'not_resumable_reason': None if resumable else 'final status or missing replay evidence',
            'reconstructed_from_logs': True,
            'game': manifest['game'], 'variant': manifest['variant'],
            'eval_scheme': manifest['evaluation_scheme']['name'],
            'budgets': {'wall_seconds': wall, 'max_calls': manifest['budgets']['max_calls']},
            'inference_budget': manifest.get('inference_budget', {}).get('policy', 'included'),
            'model': manifest['provider'].get('model'), 'tool_receipts': len(receipts),
            'remaining_active_seconds': max(0, wall-consumed),
            'elapsed_wall_seconds': summary['wall_seconds'] if summary else consumed,
            'counters': counters, 'provider_counters': provider,
            'rounds': rounds[-KEPT_ROUNDS:], 'receipts': receipts[-64:], 'notes': notes,
            'public_plan': None, 'public_plan_history': [],
            'last_game_clock': clock, 'native_fingerprint': fingerprint, 'segments': [],
            'written_at_epoch': time.time()}


def progress_fingerprint(previous, call):
    """Judge fields and clock recorded privately right after a receipt (or at start)."""
    rows = [json.loads(line) for line in lines(previous/'private/progress.jsonl')]
    if call is None:
        rows = [row for row in rows if row.get('phase') == 'initial']
    else:
        rows = [row for row in rows if row.get('call') == call and row.get('phase') not in ('initial', 'final')]
    if not rows:
        return None, None
    try:
        evidence = json.loads((previous/rows[-1]['evidence']['path']).read_text())
    except (OSError, ValueError):
        return None, None
    keys = ('level', 'won', 'moves', 'undos', 'restarts')
    if not all(key in evidence for key in keys):
        return None, None
    return {key: evidence[key] for key in keys}, rows[-1].get('game_clock')


def validate(runner, checkpoint):
    expected = {'game': runner.adapter.game, 'variant': runner.variant, 'eval_scheme': runner.eval_scheme,
                'budgets': {'wall_seconds': runner.wall_seconds, 'max_calls': runner.max_calls},
                'model': runner.provider.metadata.get('model')}
    for key, value in expected.items():
        if checkpoint.get(key) != value:
            raise ResumeError(f'Resume {key} differs: checkpoint {checkpoint.get(key)!r}, run {value!r}')
    # Checkpoints from before the policy existed always charged measured latency.
    if checkpoint.get('inference_budget', 'included') != runner.inference_budget:
        raise ResumeError(f"Resume inference_budget differs: checkpoint {checkpoint.get('inference_budget', 'included')!r}, "
                          f'run {runner.inference_budget!r}')
    if not runner.simple_actions:
        raise ResumeError('Only physical-action evaluation schemes can be replayed')


def link_or_copy(source, destination):
    try:
        os.link(source, destination)
    except OSError:
        shutil.copy2(source, destination)


def copy_evidence(previous, output, checkpoint):
    """Continue the public audit logs in the new segment directory."""
    receipts = lines(previous/'tools.jsonl')[:checkpoint['tool_receipts']]
    (output/'tools.jsonl').write_text(''.join(line+'\n' for line in receipts))
    calls = checkpoint['counters']['calls']
    for name in COPIED_LOGS:
        if (previous/name).exists():
            # A request in flight when the process died is not part of the
            # checkpoint; the resumed segment issues that call number again.
            kept = [line for line in lines(previous/name)
                    if not isinstance(json.loads(line).get('call'), int) or json.loads(line)['call'] <= calls]
            (output/name).write_text(''.join(line+'\n' for line in kept))
    for frame in sorted((previous/'frames').glob('*')):
        # Frame k-1 belongs to request k. Later frame names will be rewritten
        # by the resumed segment and must never be hard links to old evidence.
        try:
            request = int(frame.name.split('-', 1)[0])+1
        except ValueError:
            continue
        if frame.is_file() and request <= calls and not (output/'frames'/frame.name).exists():
            link_or_copy(frame, output/'frames'/frame.name)
    return [json.loads(line) for line in receipts]


def replay(runner, receipts):
    """Re-execute recorded physical input on a fresh native game; no model involved."""
    from .gui_actions import Plan, names
    adapter = runner.adapter
    physical = set(names(adapter.game)) | set(getattr(adapter, 'semantic_replay_tools', ()))
    replayed = 0
    for receipt in receipts:
        trace = receipt.get('physical_input')
        if not trace:
            if receipt.get('tool') in physical and 'error' not in receipt:
                raise ResumeError(f'Receipt {receipt.get("call")} executed a physical action without a replay trace')
            continue
        if adapter.terminal():
            raise ResumeError('Native game became terminal during replay')
        time.sleep(REPLAY_SETTLE_SECONDS)
        if trace.get('protocol') == 'physical-actions-v4':
            events = [(event['frame'], {k: v for k, v in event.items() if k != 'frame'})
                      for event in trace['executed_events']]
            clock = adapter.run_gui_action(Plan(trace['frames'], events, trace['requested_ms'],
                                                trace.get('keep_held', False)))
        elif callable(getattr(adapter, 'replay_trace', None)):
            # Game-specific semantic windows (e.g. rally joystick axes) carry their exact executed input.
            try:
                clock = adapter.replay_trace(trace)
            except ValueError as exc:
                raise ResumeError(str(exc)) from exc
        else:
            raise ResumeError('Unsupported physical input protocol: '+str(trace.get('protocol')))
        if clock.get('paused') is not True:
            raise ResumeError('Native game did not acknowledge pause during replay')
        adapter.last_game_clock = clock
        replayed += 1
    adapter.last_action_trace = None
    return replayed


def verify(runner, checkpoint):
    expected = checkpoint['native_fingerprint']
    deadline = time.monotonic()+VERIFY_SECONDS
    while True:
        actual = native_fingerprint(runner.adapter) or {}
        mismatch = {key: (value, actual.get(key)) for key, value in expected.items() if actual.get(key) != value}
        if not mismatch:
            break
        if time.monotonic() >= deadline:
            raise ResumeError('Replay diverged from checkpoint (expected, actual): '+json.dumps(mismatch)[:2000])
        time.sleep(.2)
    previous = checkpoint.get('last_game_clock') or {}
    current = runner.adapter.last_game_clock or {}
    for key in ('ticks_elapsed', 'elapsed_game_seconds'):
        if key in previous and current.get(key) != previous[key]:
            raise ResumeError(f'Replay clock differs: {key} {current.get(key)} != {previous[key]}')
    return actual


def restore(runner, checkpoint):
    for key, value in checkpoint['counters'].items():
        setattr(runner, key, value)
    for key, value in checkpoint['provider_counters'].items():
        setattr(runner, key, value)
    runner.rounds = copy.deepcopy(checkpoint['rounds'])
    runner.receipts = copy.deepcopy(checkpoint['receipts'])
    runner.memory.notes.update(checkpoint['notes'])
    runner.public_plan = checkpoint.get('public_plan')
    runner.public_plan_history = checkpoint.get('public_plan_history') or []
    runner.tool_receipt_count = checkpoint['tool_receipts']
    if hasattr(runner, 'maximum_provider_wait_seconds'):
        # A resume is an explicit operator decision after an outage: the new
        # segment receives a fresh recovery allowance; used time stays visible.
        runner.maximum_provider_wait_seconds = (getattr(runner, 'provider_wait_seconds', 0)
            + getattr(runner, 'provider_failed_request_seconds', 0) + 4*runner.wall_seconds)


def resume(runner, previous, checkpoint):
    """Called after adapter.start and before the episode clock starts."""
    started = time.monotonic()
    receipts = copy_evidence(previous, runner.output, checkpoint)
    replayed = replay(runner, receipts)
    actual = verify(runner, checkpoint)
    restore(runner, checkpoint)
    runner.checkpoint_native = actual
    runner.checkpoint_clock = copy.deepcopy(runner.adapter.last_game_clock)
    segment = {'previous_output': str(previous), 'previous_status': checkpoint.get('status'),
               'previous_error': checkpoint.get('error'),
               'reconstructed_from_logs': bool(checkpoint.get('reconstructed_from_logs')),
               'resumed_at_call': checkpoint['counters']['calls'], 'tool_receipts': checkpoint['tool_receipts'],
               'replayed_actions': replayed, 'replay_seconds': time.monotonic()-started,
               'remaining_active_seconds': checkpoint['remaining_active_seconds'],
               'budget_extensions': checkpoint.get('budget_extensions', []),
               'native_fingerprint_sha256': digest(actual), 'resumed_at_epoch': time.time()}
    runner.resume_segments = [*checkpoint.get('segments', []), segment]
    return segment
