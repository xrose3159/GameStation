"""Versioned scoring dispatch and immutable run contracts."""
import hashlib
import json
from pathlib import Path

from . import fine_scoring
from .suite_scoring import ScoreError, score as legacy_score

LEGACY = 'integrations.suite_scoring-v2'
FINE = fine_scoring.PROTOCOL


def fingerprint(protocol):
    if protocol == LEGACY:
        return None
    if protocol != FINE:
        raise ScoreError('Unknown scoring protocol: ' + str(protocol))
    spec = json.loads(fine_scoring.SPEC_PATH.read_text())
    # Audit notes may evolve; weights, predicates and executable rules may not.
    rules = {k: v for k, v in spec.items()
             if k not in ('status', 'active_suite_scoring_changed')}
    rules['games'] = {game: {k: v for k, v in item.items()
                            if k not in ('collector_gaps', 'collector_validation')}
                      for game, item in spec['games'].items()}
    root = Path(__file__).parent
    payload = {'rules': rules,
               'hp_budget': json.loads((fine_scoring.SPEC_PATH.parent / 'td-dock60-hp-budget.json').read_text()),
               'code': {name: (root / name).read_text() for name in
                        ('fine_scoring.py', 'collector_scoring.py', 'suite_scoring.py', 'scoring_protocol.py')}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def evaluate(protocol, task, raw, expected_fingerprint=None):
    if protocol == LEGACY:
        return legacy_score(task['game'], raw, task_id=task['id']), None
    if protocol != FINE:
        raise ScoreError('Unknown scoring protocol: ' + str(protocol))
    if not expected_fingerprint or expected_fingerprint != fingerprint(protocol):
        raise ScoreError('Missing or changed scoring rules fingerprint')
    from .collector_scoring import candidate
    try:
        evidence, result = candidate(task['game'], raw)
    except (fine_scoring.EvidenceError, KeyError, TypeError) as exc:
        raise ScoreError('Fine scoring evidence unavailable: ' + str(exc)) from exc
    if result['task_id'] != task['id']:
        raise ScoreError('Task does not match versioned scoring rules')
    return result, evidence
