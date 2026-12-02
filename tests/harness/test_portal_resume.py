"""Portal replay fingerprint: native judge state minus render-interpolated camera fields."""
import json

from harness import episode_checkpoint
from harness.adapters.portal import fingerprint


STATE = {'ready': True, 'paused': True, 'command_id': 7, 'ticks_elapsed': 120, 'x': 1.5, 'deaths': 0,
         'camera_projection': {'available': True, 'world_to_clip': [1.0]}, 'progress_attempts': [{'id': 0}]}


def test_fingerprint_ignores_camera_and_acknowledgements():
    other = {**STATE, 'command_id': 9, 'camera_projection': {'available': True, 'world_to_clip': [2.0]}}
    assert fingerprint(STATE) == fingerprint(other)
    assert 'camera_projection' not in fingerprint(STATE)
    assert fingerprint({**STATE, 'x': 1.6}) != fingerprint(STATE)
    assert fingerprint({**STATE, 'ready': False}) is None


def episode(tmp_path, status=None, game='portal'):
    (tmp_path/'private/progress-evidence').mkdir(parents=True)
    rows = []
    for call, x in ((1, 1.0), (2, 2.0)):
        path = f'private/progress-evidence/{call}.json'
        (tmp_path/path).write_text(json.dumps({**STATE, 'x': x}))
        rows.append({'call': call, 'phase': 'action', 'evidence': {'path': path}})
    (tmp_path/'private/progress.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    (tmp_path/'tools.jsonl').write_text(''.join(json.dumps({'call': c})+'\n' for c in (1, 2)))
    checkpoint = {'schema': episode_checkpoint.VERSION, 'status': status, 'resumable': False,
                  'not_resumable_reason': 'adapter has no deterministic replay fingerprint',
                  'game': game, 'eval_scheme': 'pure_gui', 'tool_receipts': 2, 'native_fingerprint': None,
                  'budgets': {'wall_seconds': 100, 'max_calls': 10}, 'remaining_active_seconds': 50}
    (tmp_path/'checkpoint.json').write_text(json.dumps(checkpoint))
    return tmp_path


def test_old_portal_checkpoint_is_backfilled_from_last_receipt_evidence(tmp_path):
    loaded = episode_checkpoint.load(episode(tmp_path))
    assert loaded['resumable'] and loaded['native_fingerprint'] == fingerprint({**STATE, 'x': 2.0})


def test_backfill_never_reopens_final_or_other_games(tmp_path):
    import pytest
    with pytest.raises(episode_checkpoint.ResumeError):
        episode_checkpoint.load(episode(tmp_path/'a', status='call_budget'))
    with pytest.raises(episode_checkpoint.ResumeError):
        episode_checkpoint.load(episode(tmp_path/'b', game='art_of_rally'))
