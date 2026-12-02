"""Native boundary tests: budgets, evidence isolation and failure classification."""
import json
from pathlib import Path

import pytest
from PIL import Image

from integrations.native_spire.protocol import outcome, verify_start
from integrations.native_spire.runner import ScriptedProvider, run_episode, validate_config
from integrations.native_spire.session import validate_action
from integrations.native_spire.tasks import FULL_RUN_PROTOCOL


def test_responses_preserves_public_history_and_usage():
    from integrations.native_spire.runner import responses_input, normalize_response
    calls = [{'id': 'call-1', 'type': 'function', 'function': {
        'name': 'mouse_click', 'arguments': '{"x": 300, "y": 660}'}}]
    messages = [{'role': 'system', 'content': 'Only use screenshots'},
                {'role': 'user', 'content': [{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,abc'}}]},
                {'role': 'assistant', 'tool_calls': calls},
                {'role': 'tool', 'tool_call_id': 'call-1', 'content': '{"ok": true}'}]
    converted = responses_input(messages)
    assert converted[1]['content'][0] == {'type': 'input_image', 'image_url': 'data:image/png;base64,abc'}
    assert 'mouse_click' in converted[2]['content'] and '"ok": true' in converted[3]['content']
    raw = {'status': 'completed', 'output': [{'type': 'function_call', 'call_id': 'call-1',
            'name': 'mouse_click', 'arguments': '{"x": 300, "y": 660}'}],
           'usage': {'input_tokens': 100, 'output_tokens': 20, 'total_tokens': 120}}
    response = normalize_response(raw)
    assert response['choices'][0]['message']['tool_calls'] == calls
    assert response['usage'] == {'prompt_tokens': 100, 'completion_tokens': 20, 'total_tokens': 120}
    assert response['native_response'] is raw
    assert normalize_response({**raw, 'status': 'incomplete', 'incomplete_details': {'reason': 'max_output_tokens'}})['choices'][0]['finish_reason'] == 'length'
    with pytest.raises(RuntimeError): normalize_response({**raw, 'status': 'failed'})


@pytest.mark.parametrize('name,args', [
    ('mouse_click', {'x': True, 'y': 5}), ('mouse_click', {'x': 1280, 'y': 0}),
    ('mouse_click', {'x': 0, 'y': 720}), ('mouse_click', {'x': 0, 'y': 0, 'state': {}}),
    ('wait', {'seconds': float('nan')}), ('wait', {'seconds': 0}),
    ('mouse_scroll', {'x': 2, 'y': 2, 'delta': 0}), ('key_press', {'key': 'F12'}),
    ('screenshot', []), ('shell', {'command': 'cat private/judge.json'}),
])
def test_action_boundary_rejects(name, args):
    with pytest.raises(ValueError):
        validate_action(name, args)


def test_action_boundary_accepts_edges():
    assert validate_action('mouse_click', {'x': 1279, 'y': 719}) == {'x': 1279, 'y': 719}
    assert validate_action('mouse_scroll', {'x': 0, 'y': 0, 'delta': -10})['delta'] == -10


def test_terminal_death_precedes_success():
    assert outcome({'in_run': True, 'hp': 0, 'act1_complete': True}) == 'dead'
    assert outcome({'in_run': True, 'hp': 1, 'act1_complete': True}) == 'act1_complete'
    assert outcome({'in_run': False, 'hp': 0}) is None


def test_seed_and_character_must_match():
    state = {'in_run': True, 'seed_set': True, 'seed': '20261013', 'character': 'IRONCLAD',
             'ascension': 0, 'act': 1, 'floor': 0, 'hp': 80, 'max_hp': 80, 'screen': 'MAP', 'dead': False}
    verify_start(state, '20261013')
    for key, value in [('seed', '202610133'), ('character', 'THE_SILENT'), ('ascension', 1), ('floor', 1)]:
        with pytest.raises(RuntimeError):
            verify_start({**state, key: value}, '20261013')


class FakeSession:
    instances = []

    def __init__(self, output, **kwargs):
        self.output = Path(output)
        self.executed = []
        self.closed = False
        self.metadata = {'test_session': True}
        self.state = {'in_run': True, 'hp': 80, 'act': 1, 'floor': 0, 'secret': 'NEVER_SEND_JUDGE'}
        self.instances.append(self)

    def start(self):
        (self.output / 'private').mkdir()

    def capture(self, path):
        Image.new('RGB', (1280, 720)).save(path)
        return Path(path)

    def judge(self):
        return dict(self.state)

    def execute(self, name, args):
        self.executed.append((name, args))
        return {'ok': True, 'meaning': 'input delivered'}

    def close(self):
        self.closed = True


def run(tmp_path, provider, **config):
    return run_episode(tmp_path / 'episode', {'max_requests': 3, **config}, provider,
                       session_factory=FakeSession, setup=lambda session, seed: session.judge())


def test_public_request_has_no_private_judge(tmp_path):
    class Inspect(ScriptedProvider):
        def complete(self, messages, tools, timeout):
            assert json.loads((tmp_path/'episode/handoff.json').read_text())['status']=='ready'
            payload = json.dumps(messages)
            assert 'NEVER_SEND_JUDGE' not in payload
            assert 'image/png;base64,' in payload
            return super().complete(messages, tools, timeout)
    provider = Inspect([{'tool': 'screenshot', 'args': {}}] * 3)
    result = run(tmp_path, provider, history_images=2)
    assert result['outcome'] == 'budget_exhausted' and result['valid']
    assert result['requests'] == result['actions'] == 3
    assert result['images_sent'] == 5
    request = json.loads((tmp_path / 'episode/requests/00002.json').read_text())
    assert 'base64' not in json.dumps(request)  # Persist references to exact screenshot bytes.
    assert FakeSession.instances[-1].closed

def test_native_setup_failure_does_not_call_model(tmp_path):
    def fail_setup(session,seed):raise RuntimeError('Wrong opening')
    provider=ScriptedProvider([])
    result=run_episode(tmp_path/'failed-setup',{},provider,session_factory=FakeSession,setup=fail_setup)
    assert provider.index==0 and result['requests']==0
    assert result['success'] is None
    assert not (tmp_path/'failed-setup/handoff.json').exists()


def test_api_failure_never_becomes_game_failure(tmp_path):
    class Fails(ScriptedProvider):
        def complete(self, *args):
            raise ConnectionError('SECRET_FROM_GATEWAY')
    result = run(tmp_path, Fails([]))
    assert result['status'] == 'infrastructure_error'
    assert result['success'] is None and not result['valid']
    assert result['serving_errors'] == 1 and result['requests'] == 1
    assert result['usage_missing_requests'] == 1
    assert 'SECRET_FROM_GATEWAY' not in (tmp_path / 'episode/summary.json').read_text()
    assert FakeSession.instances[-1].closed


def test_explicit_serving_retry_is_visible_and_charged(tmp_path, monkeypatch):
    monkeypatch.setattr('integrations.native_spire.runner.time.sleep', lambda _: None)
    class Transient(ScriptedProvider):
        attempted = 0
        def complete(self, *args):
            self.attempted += 1
            if self.attempted <= 2:
                raise ConnectionError('not persisted')
            return super().complete(*args)
    result = run(tmp_path, Transient([{'tool': 'screenshot', 'args': {}}]), serving_error_retries=2)
    assert result['requests'] == 3 and result['actions'] == 1
    assert result['serving_errors'] == 2 and result['usage_missing_requests'] == 3
    records = [json.loads(line) for line in (tmp_path/'episode/trajectory.jsonl').read_text().splitlines()]
    assert all(r['retry_scheduled'] for r in records[:2])
    assert records[2]['executed']


@pytest.mark.parametrize('kind', ['multiple', 'truncated', 'missing', 'bad_json'])
def test_bad_responses_consume_budget_without_executing(tmp_path, kind):
    class Bad(ScriptedProvider):
        def complete(self, *args):
            response = super().complete(*args)
            choice = response['choices'][0]
            calls = choice['message']['tool_calls']
            if kind == 'multiple':
                calls.append({**calls[0], 'id': 'second'})
            elif kind == 'truncated':
                choice['finish_reason'] = 'length'
            elif kind == 'missing':
                choice['message'].pop('tool_calls')
            else:
                calls[0]['function']['arguments'] = '{'
            return response
    result = run(tmp_path, Bad([{'tool': 'screenshot', 'args': {}}] * 3))
    assert result['invalid_responses'] == 3
    assert result['actions'] == 0 and result['requests'] == 3
    assert result['outcome'] == 'budget_exhausted' and result['valid']
    assert not FakeSession.instances[-1].executed


def test_real_terminal_stops_before_next_request(tmp_path):
    class Wins(ScriptedProvider):
        def complete(self, *args):
            FakeSession.instances[-1].state['act1_complete'] = True
            return super().complete(*args)
    result = run(tmp_path, Wins([{'tool': 'screenshot', 'args': {}}]))
    assert result['success'] and result['requests'] == 1


def test_invalid_budgets_rejected():
    for config in ({'max_requests': 0}, {'max_actions': True}, {'history_images': 0},
                   {'max_wall_seconds': float('inf')}, {'seed': '020261013'}):
        with pytest.raises(ValueError):
            validate_config(config)


def test_action_budget_stops_independent_of_request_budget(tmp_path):
    result = run(tmp_path, ScriptedProvider([{'tool': 'screenshot', 'args': {}}] * 3), max_actions=1)
    assert result['requests'] == result['actions'] == 1
    assert result['outcome'] == 'budget_exhausted'


def test_late_reply_is_logged_but_not_executed(tmp_path, monkeypatch):
    from integrations.native_spire import runner
    clock = [100.0]
    monkeypatch.setattr(runner.time, 'monotonic', lambda: clock[0])

    class Late(ScriptedProvider):
        def complete(self, *args):
            clock[0] += 10
            return super().complete(*args)

    result = run(tmp_path, Late([{'tool': 'screenshot', 'args': {}}]), max_wall_seconds=5)
    assert result['requests'] == 1 and result['actions'] == 0
    assert result['outcome'] == 'budget_exhausted' and result['valid']
    assert not FakeSession.instances[-1].executed
    assert (tmp_path / 'episode/requests/00000.response.json').is_file()


def test_interrupt_keeps_evidence_and_closes_session(tmp_path):
    class Interrupted(ScriptedProvider):
        def complete(self, *args):
            raise KeyboardInterrupt
    result = run(tmp_path, Interrupted([]))
    assert result['status'] == 'interrupted' and result['success'] is None
    assert not result['valid'] and FakeSession.instances[-1].closed
    assert (tmp_path / 'episode/screenshots/final.png').is_file()


def test_diagnostic_terminal_is_not_a_model_score(tmp_path):
    class Wins(ScriptedProvider):
        def complete(self, *args):
            FakeSession.instances[-1].state['act1_complete'] = True
            return super().complete(*args)
    result = run_episode(tmp_path / 'episode', {}, Wins([{'tool': 'screenshot', 'args': {}}]),
                         session_factory=FakeSession, setup=lambda s, seed: s.judge(), diagnostic=True)
    assert result['outcome'] == 'act1_complete' and not result['valid']
    assert result['success'] is None


def test_request_deadline_at_episode_end_is_budget_not_serving_error(tmp_path, monkeypatch):
    from integrations.native_spire import runner
    clock = [100.0]
    monkeypatch.setattr(runner.time, 'monotonic', lambda: clock[0])

    class Timeout(ScriptedProvider):
        def complete(self, messages, tools, timeout):
            assert timeout <= 5
            clock[0] += 5
            raise TimeoutError

    result = run(tmp_path, Timeout([]), max_wall_seconds=5)
    assert result['outcome'] == 'budget_exhausted' and result['valid']
    assert result['serving_errors'] == 0 and result['actions'] == 0
    assert result['usage_missing_requests'] == 1


def test_a20_opening_requires_real_difficulty_and_unlocked_pool():
    state = {'in_run': True, 'seed_set': True, 'seed': '20261013', 'character': 'IRONCLAD',
             'ascension': 20, 'ascension_mode': True, 'act': 1, 'floor': 0, 'hp': 68, 'max_hp': 75,
             'screen': 'NONE', 'room': 'NeowRoom', 'dead': False, 'ascenders_bane': True,
             'deck_size': 11, 'locked_cards': 0, 'locked_relics': 0}
    verify_start(state, '20261013', FULL_RUN_PROTOCOL)
    for key, value in [('ascension', 0), ('ascenders_bane', False), ('hp', 80),
                       ('locked_cards', 3), ('locked_relics', 1), ('floor', 1), ('screen', 'MAP')]:
        with pytest.raises(RuntimeError):
            verify_start({**state, key: value}, '20261013', FULL_RUN_PROTOCOL)


def test_a20_does_not_stop_at_earlier_bosses():
    state = {'in_run': True, 'hp': 1, 'act1_complete': True, 'act2_complete': True,
             'act3_bosses_defeated': 1, 'act3_complete': False}
    assert outcome(state, FULL_RUN_PROTOCOL) is None
    state.update(act3_complete=True, act3_bosses_defeated=2)
    assert outcome(state, FULL_RUN_PROTOCOL) == 'act3_complete'
    assert outcome({**state, 'dead': True}, FULL_RUN_PROTOCOL) == 'dead'
    with pytest.raises(RuntimeError):
        outcome({**state, 'act3_bosses_defeated': 1}, FULL_RUN_PROTOCOL)


def test_a20_objective_and_full_run_progress(tmp_path):
    class Climb(ScriptedProvider):
        def complete(self, messages, *args):
            assert 'Ascension 20' in messages[0]['content']
            assert 'BOTH consecutive Act 3 bosses' in messages[0]['content']
            assert 'NEVER_SEND_JUDGE' not in json.dumps(messages)
            s = FakeSession.instances[-1].state
            s.update(act1_complete=True, act2_complete=True, max_floor_reached=52,
                     max_floor_completed=51, max_act_reached=3, act3_bosses_defeated=1)
            if self.index == 1:
                s.update(act3_complete=True, act3_bosses_defeated=2, max_floor_completed=52)
            return super().complete(messages, *args)
    result = run(tmp_path, Climb([{'tool': 'screenshot', 'args': {}}] * 2), protocol=FULL_RUN_PROTOCOL)
    assert result['requests'] == 2 and result['success']
    assert result['progress']['max_floor_reached'] == 52
    assert result['progress']['act3_bosses_defeated'] == 2
    assert not result['censored']


def test_a20_budget_stop_is_censored_not_dead(tmp_path):
    result = run(tmp_path, ScriptedProvider([{'tool': 'screenshot', 'args': {}}]),
                 protocol=FULL_RUN_PROTOCOL, max_requests=1)
    assert result['outcome'] == 'budget_exhausted' and result['valid']
    assert result['censored'] and result['success'] is None


@pytest.mark.parametrize('config', [{'ascension': 0}, {'ascension': True}, {'goal': 'act1_complete'},
                                   {'character': 'WATCHER'}, {'opening': 'map'}])
def test_versioned_a20_task_cannot_silently_change(config):
    with pytest.raises(ValueError):
        validate_config({'protocol': FULL_RUN_PROTOCOL, **config})
