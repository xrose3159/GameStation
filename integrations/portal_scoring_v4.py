"""Versioned chamber 13 scoring from private native events, never agent claims."""
from .fine_scoring import EvidenceError, num, flag, milestone_progress
from .native_portal.task import configuration, CANDIDATE_TASK

PROTOCOL = 'gamebench-fine-scoring-v4'


def candidate(raw):
    spec = configuration(CANDIDATE_TASK)
    if (raw.get('fixture_id') != spec['task_id'] or raw.get('map') != spec['map']
            or raw.get('judge_version') != 'portal-native-v1'
            or raw.get('progress_collector') != spec['collector']):
        raise EvidenceError('Missing or incompatible chamber 13 native evidence')
    if flag(raw, 'diagnostic') or raw.get('infrastructure_error'):
        raise EvidenceError('Diagnostic/infrastructure record is not a score')
    ticks = num(raw, 'ticks_elapsed', 0, 36000, integer=True)
    elapsed = num(raw, 'elapsed_game_seconds', 0, spec['game_seconds'])
    deaths = num(raw, 'deaths', 0, 36000, integer=True)
    if abs(elapsed - ticks / 60) > 1e-6:
        raise EvidenceError('Inconsistent native task clock')
    won = flag(raw, 'exit_reached')
    if raw.get('exit_event') != (spec['exit']['receipt'] if won else None):
        raise EvidenceError('Missing or contradictory native exit receipt')
    evidence = dict(protocol=PROTOCOL, task_id=spec['task_id'], diagnostic=False,
                    attempts=raw.get('progress_attempts'), won=won,
                    total_game_seconds=elapsed, deaths=deaths,
                    native_win_event=raw['exit_event'])
    progress, detail = milestone_progress('portal', evidence, {'games': {'portal': spec}})
    attempts = evidence['attempts']
    if [a['id'] for a in attempts] != list(range(len(attempts))) or len(attempts) > deaths + 1:
        raise EvidenceError('Invalid native retry ledger')
    for attempt in attempts:
        for snapshot in attempt['snapshots']:
            if snapshot['revision'] > ticks:
                raise EvidenceError('Milestone occurs after final clock')
    # Valid alternative solutions can bypass optional mechanisms. Native exit
    # proves completion; do not prescribe one walkthrough as a prerequisite.
    if won:
        progress = 70
    completion = spec['completion_points'] if won else 0
    quality = spec['success_quality_points'] * (1 - elapsed / spec['game_seconds']) if won else 0
    result = dict(protocol=PROTOCOL, task_id=spec['task_id'], game='portal', won=won,
                  score=round(progress + completion + quality, 6),
                  progress_points=progress, completion_points=completion, quality_points=round(quality, 6),
                  detail=detail)
    return evidence, result
