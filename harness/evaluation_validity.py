"""Serving faults are separate from valid game scores and agent mistakes.

A recovered request can still consume time/calls. Its final native score stays
useful for diagnostics, but is not a clean measure of GUI gaming ability.
"""
import json
from pathlib import Path


def _rows(path):
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError('Malformed serving evidence: ' + str(path))
    return rows


def serving_validity(output, summary=None):
    output = Path(output)
    if summary is None:
        summary = json.loads((output/'summary.json').read_text())
    failures = set()
    for row in _rows(output/'provider-errors.jsonl'):
        failures.add(row.get('call', 'unidentified'))
    for row in _rows(output/'request-events.jsonl'):
        if row.get('event') in ('provider_exception', 'request_deadline'):
            failures.add(row.get('call', 'unidentified'))
    limited = set()
    incomplete = set()
    for row in _rows(output/'responses.jsonl'):
        for choice in row.get('response', {}).get('choices', []):
            if choice.get('finish_reason') == 'length':
                limited.add(row.get('call', 'unidentified'))
            if choice.get('finish_reason') in ('content_filter', 'incomplete'):
                incomplete.add(row.get('call', 'unidentified'))
    issues = []
    if failures:
        issues.append({'kind': 'provider_failure', 'affected_requests': len(failures)})
    limit_count = max(len(limited), summary.get('output_limit_rejections', 0))
    if limit_count:
        issues.append({'kind': 'output_token_limit', 'affected_requests': limit_count})
    if incomplete:
        issues.append({'kind': 'incomplete_provider_response', 'affected_requests': len(incomplete)})
    return {'schema': 'gamebench-serving-validity-v1',
            'clean_for_comparison': not issues, 'issues': issues,
            'scope': 'Recorded serving faults and output truncation only; does not certify '
                     'visual capability, gameplay, evidence completeness or task qualification. '
                     'Ordinary invalid agent actions do not invalidate an episode.'}


def require_clean_serving(output, summary=None):
    result = serving_validity(output, summary)
    if not result['clean_for_comparison']:
        raise ValueError('Serving affected the evaluation budget; diagnostic score only: ' +
                         ', '.join(item['kind'] for item in result['issues']))
    return result
