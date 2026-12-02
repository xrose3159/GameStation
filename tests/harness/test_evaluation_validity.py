import json

import pytest
from harness.evaluation_validity import serving_validity, require_clean_serving


def write_rows(root, name, rows):
    (root/name).write_text(''.join(json.dumps(row)+'\n' for row in rows))


def test_recovered_failure_is_not_a_clean_call_budget_trial(tmp_path):
    write_rows(tmp_path, 'provider-errors.jsonl', [{'call': 2, 'retry': 1}])
    write_rows(tmp_path, 'request-events.jsonl', [
        {'call': 2, 'event': 'provider_exception'}, {'call': 3, 'event': 'reply_received'}])
    result = serving_validity(tmp_path, {'status': 'call_budget', 'error': None})
    assert result['issues'] == [{'kind': 'provider_failure', 'affected_requests': 1}]
    with pytest.raises(ValueError, match='diagnostic score only'):
        require_clean_serving(tmp_path, {'status': 'call_budget'})


def test_valid_model_error_and_normal_wall_boundary_remain_evaluable(tmp_path):
    write_rows(tmp_path, 'tools.jsonl', [{'call': 1, 'error': 'Invalid game key'}])
    write_rows(tmp_path, 'request-events.jsonl', [{'call': 2, 'event': 'episode_deadline'}])
    assert require_clean_serving(tmp_path, {'status': 'wall_budget'})['clean_for_comparison']


def test_output_truncation_cannot_be_counted_as_a_clean_low_score(tmp_path):
    write_rows(tmp_path, 'responses.jsonl', [{'call': 1, 'response': {
        'choices': [{'finish_reason': 'length'}]}}])
    result = serving_validity(tmp_path, {'output_limit_rejections': 1})
    assert result['issues'] == [{'kind': 'output_token_limit', 'affected_requests': 1}]


def test_request_timeout_before_any_retry_is_serving_failure(tmp_path):
    write_rows(tmp_path, 'request-events.jsonl', [{'call': 1, 'event': 'request_deadline'}])
    assert not serving_validity(tmp_path, {})['clean_for_comparison']


def test_malformed_evidence_is_not_treated_as_clean(tmp_path):
    (tmp_path/'provider-errors.jsonl').write_text('{bad json')
    with pytest.raises(ValueError):serving_validity(tmp_path, {})
