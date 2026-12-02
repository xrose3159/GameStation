"""New protocols wrap the immutable v3 implementation; historical hashes survive."""
import hashlib
import json
from pathlib import Path
from . import scoring_protocol as old
from .suite_scoring import ScoreError
from .portal_scoring_v4 import PROTOCOL as V4

LEGACY, FINE = old.LEGACY, old.FINE


def fingerprint(protocol):
    if protocol != V4:
        return old.fingerprint(protocol)
    root = Path(__file__).resolve().parent
    files = ['portal_scoring_v4.py', 'scoring_dispatch.py', 'native_portal/task.py',
             '../tasks/portal/chamber13-v1.json']
    from .native_kingdom.tasks import fingerprint as kingdom_fingerprint
    payload = {'kingdom':kingdom_fingerprint(), 'v3': old.fingerprint(FINE),
               'code_and_rules': {p: (root / p).read_text() for p in files}}
    from .native_overcooked2.tasks import fingerprint as overcooked_fingerprint
    payload['overcooked2']=overcooked_fingerprint()
    from .native_itb.tasks import fingerprint as itb_fingerprint
    payload['into_the_breach']=itb_fingerprint()
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def evaluate(protocol, task, raw, expected_fingerprint=None):
    if task['game'] == 'into_the_breach':
        if protocol != V4 or expected_fingerprint != fingerprint(V4):
            raise ScoreError('Into the Breach requires the current scoring fingerprint')
        from .native_itb.tasks import score
        try:
            result,evidence=score(task,raw)
        except (ValueError,KeyError,TypeError) as exc:
            raise ScoreError('Into the Breach native evidence unavailable: '+str(exc)) from exc
        return dict(result,protocol=protocol),dict(evidence,protocol=protocol)
    if task['game'] == 'overcooked2':
        if protocol != V4 or expected_fingerprint != fingerprint(V4):
            raise ScoreError('Overcooked requires the current scoring fingerprint')
        from .native_overcooked2.tasks import score
        try:
            result,evidence=score(task,raw)
        except (ValueError,KeyError,TypeError) as exc:
            raise ScoreError('Overcooked native evidence unavailable: '+str(exc)) from exc
        return dict(result,protocol=protocol),dict(evidence,protocol=protocol)
    if task['game'] == 'kingdom_rush_frontiers':
        if not expected_fingerprint or expected_fingerprint != fingerprint(protocol):
            raise ScoreError('Missing or changed scoring rules fingerprint')
        from .native_kingdom.tasks import score
        try:
            result, evidence = score(task, raw)
        except (ValueError, KeyError, TypeError) as exc:
            raise ScoreError('Kingdom Rush native evidence unavailable: '+str(exc)) from exc
        return dict(result, protocol=protocol), dict(evidence, protocol=protocol)
    if protocol != V4:
        return old.evaluate(protocol, task, raw, expected_fingerprint)
    if not expected_fingerprint or expected_fingerprint != fingerprint(V4):
        raise ScoreError('Missing or changed scoring rules fingerprint')
    if task['game'] != 'portal':
        result, evidence = old.evaluate(FINE, task, raw, old.fingerprint(FINE))
        return dict(result, protocol=V4), dict(evidence, protocol=V4)
    from .portal_scoring_v4 import candidate
    try:
        evidence, result = candidate(raw)
    except (ValueError, KeyError, TypeError) as exc:
        raise ScoreError('Portal v4 evidence unavailable: ' + str(exc)) from exc
    if result['task_id'] != task['id']:
        raise ScoreError('Task does not match versioned scoring rules')
    return result, evidence
