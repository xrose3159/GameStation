"""Discover registered real-model trials without model-specific allowlists."""
import json
from pathlib import Path
from .provider_policy import disabled_provider


def failure_kind(result):
    if result.get('status') in ('stopped_by_user', 'game_terminal', 'call_budget', 'wall_budget'):
        return None
    if result.get('status') == 'provider_unavailable':
        # The episode saved a checkpoint; continue it instead of restarting.
        return 'provider_unavailable'
    detail = str(result.get('error') or result.get('score_unavailable_reason') or '')
    if '429' in detail or 'RateLimitError' in detail:
        return 'rate_limit'
    if 'content_filter' in detail:
        return 'content_filter'
    if any(value in detail for value in ('APIConnectionError', 'APITimeoutError',
            'TimeoutError', 'request_timeout', 'IncompleteStreamError', 'channel_not_found',
            'Provider response incomplete (incomplete)')):
        return 'transient'
    if any('Error code: '+str(status) in detail for status in (500, 502, 503, 504)):
        return 'transient'
    return None


def discover_jobs(rows, jobs):
    """Append new current rows; observe external replacements without duplicating.

    A launcher and an explicit model profile distinguish API evaluations from
    viewer-only or scripted records. Managed trials have already retried within
    their budget and must never be relaunched indefinitely by this supervisor.
    """
    jobs[:] = [job for job in jobs if not disabled_provider(row=job)]
    indexed = {job['id']: job for job in jobs}
    seen = {job['directory'] for job in jobs}
    added = []
    for row in rows:
        if row.get('archived') or not row.get('run_directory') or not row.get('id'):
            continue
        if disabled_provider(row=row):
            continue
        path = Path(row['run_directory'])
        try:
            launch = json.loads((path/'launch.json').read_text())
            profile = json.loads((path/'model-profile.json').read_text())
            if disabled_provider(profile=profile, row=row):
                jobs[:] = [job for job in jobs if job['id'] != row['id']]
                continue
            if not (path/'run_local.py').is_file() or not profile.get('model'):
                continue
            if not launch.get('command'):
                continue
        except (OSError, ValueError, TypeError):
            continue
        existing = indexed.get(row['id'])
        if existing and existing['directory'] == str(path):
            continue
        if str(path) in seen:
            continue
        managed = bool(row.get('automatic_recovery') or launch.get('automatic_recovery'))
        update = {'id': row['id'], 'agent': row.get('agent'), 'directory': str(path),
                  'state': 'watching', 'managed': managed}
        if existing:
            # The public route was changed by another launcher. Follow its current
            # attempt; never dispatch an obsolete queued attempt on that route.
            existing.clear()
            existing.update(update)
        else:
            jobs.append(update)
            indexed[row['id']] = update
            added.append(row['id'])
        seen.add(str(path))
    return added
