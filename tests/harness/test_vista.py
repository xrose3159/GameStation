"""Exercise the real upstream VISTA core, across its Python 3.12 process boundary."""
import base64
import io
import json
from pathlib import Path
import time

from PIL import Image
import pytest

from harness.adapters import create
from harness.vista_backend import VistaProcess, VistaRunner, python_path, wire_observation, verify_source
from test_runner import Fake, Provider
from test_observation_timing import call


pytestmark = pytest.mark.skipif(not python_path().is_file(), reason='Run scripts/setup_vista_runtime.py')


def configuration(adapter, output, *, memory=True, max_calls=30):
    runner = VistaRunner(adapter, Provider(lambda m: None), output)
    return {'game': adapter.game, 'objective': adapter.objective, 'game_tools': runner._game_tools(),
            'artifact_dir': str(output), 'model': 'offline', 'effort': 'none',
            'memory': memory, 'structured': True, 'async_input': True, 'max_calls': max_calls}


def test_real_upstream_source_and_process():
    assert verify_source()['runtime'] == 'vista.core.runtime.TaskRuntime'
    process = VistaProcess()
    try:
        assert process.metadata['python'].startswith('3.12.')
        assert process.metadata['official_cli'] is False
    finally:
        process.close()
    assert process.process.poll() is not None


@pytest.mark.parametrize('game', ['spire', 'osu'])
def test_real_runtime_registers_game_tools_and_timing(game, tmp_path):
    adapter = create(game)
    obs = Fake().observation()
    process = VistaProcess()
    try:
        prepared = process.request({'method': 'prepare', 'config': configuration(adapter, tmp_path/'vista'),
                                    'observation': wire_observation(obs)})
        specs = {t['function']['name']: t['function']['parameters'] for t in prepared['tools']}
        assert {'observe', 'cancel', 'inspect', 'read_pixels', 'history', 'write_guide',
                'read_guide', 'read_working', 'write_working'} <= specs.keys()
        assert 'wait' not in specs and 'write_note' not in specs and 'inspect_frame' not in specs
        for spec in specs.values():
            assert 'observe_after_ms' in spec['required']
        assert {t['function']['name'] for t in adapter.tools()} <= specs.keys()
    finally:
        process.close()


def test_upstream_memory_inspection_pixels_history_and_invalid_write(tmp_path):
    adapter = Fake()
    obs = adapter.observation()
    obs.frames[0].image.paste((255, 0, 0), (0, 0, 4, 4))
    process = VistaProcess()
    seq = 0
    config = configuration(adapter, tmp_path/'vista')

    def prepare():
        return process.request({'method': 'prepare', 'config': config, 'observation': wire_observation(obs)})

    def execute(name, arguments):
        nonlocal seq
        seq += 1
        return process.request({'method': 'execute', 'name': name, 'arguments': arguments,
                                'call_id': str(seq)})

    try:
        prepare()
        assert execute('write_guide', {'content': 'Remember red.', 'observe_after_ms': 0})['success']
        assert prepare()['notes']['guide'] == 'Remember red.\n'
        assert not execute('write_guide', {'content': 'INVALID', 'observe_after_ms': -1})['success']
        assert prepare()['notes']['guide'] == 'Remember red.\n'
        selected = {'event': 0, 'moment': 0, 'view': 'screen', 'label': 'red',
                    'region': {'x': 0, 'y': 0, 'width': 2, 'height': 2}}
        assert execute('inspect', {'question': 'What color?', 'views': [selected],
                                   'observe_after_ms': 0})['success']
        prepared = prepare()
        assert len(prepared['inspection_images']) == 1
        crop = Image.open(io.BytesIO(base64.b64decode(prepared['inspection_images'][0]['data'])))
        assert crop.size == (4, 4) and crop.getpixel((0, 0)) == (255, 0, 0)
        assert 'kind="derived"' in prepared['inspection_images'][0]['steer_text']
        result = execute('read_pixels', {'question': 'Which RGB?',
                         'views': [{**selected, 'rows': 1, 'columns': 1}], 'observe_after_ms': 0})
        assert result['success'] and json.loads(result['text'])['palette'] == {'0': '#FF0000'}
        prepare()
        history = execute('history', {'limit': 3, 'observe_after_ms': 0})
        assert history['success'] and json.loads(history['text'])['events'][0]['event'] == 0
        prepare()
        assert not execute('inspect', {'question': 'Unseen?', 'views': [{**selected, 'event': 999}],
                                       'observe_after_ms': 0})['success']
    finally:
        process.close()
    manifest = json.loads((tmp_path/'vista/manifest.json').read_text())
    assert manifest['backend'] == 'api' and manifest['profile']['context'] == 'fresh'


def test_vista_end_to_end_notes_delay_and_private_boundary(tmp_path):
    adapter = Fake()
    requests = []

    def choose(messages):
        payload = json.loads(messages[-1]['content'][0]['text'])
        requests.append(payload)
        if len(requests) == 1:
            return call('write_working', {'content': 'Keep this.', 'observe_after_ms': 120})
        assert payload['notes']['working'] == 'Keep this.\n'
        return call('history', {'limit': 2, 'observe_after_ms': 0})

    output = tmp_path/'episode'
    provider = Provider(choose)
    result = VistaRunner(adapter, provider, output, wall_seconds=8, max_calls=2).run()
    assert result['status'] == 'call_budget', result
    assert result['model_calls'] == 2 and result['paid_model_calls'] == 0
    receipt = json.loads((output/'tools.jsonl').read_text().splitlines()[0])
    assert requests[1]['observation']['observed_at'] >= receipt['observation_timing']['scheduled_observation_at']
    assert 'PRIVATE_SENTINEL' not in json.dumps(provider.requests)
    assert 'PRIVATE_SENTINEL' not in (output/'vista/manifest.json').read_text()
    assert 'PRIVATE_SENTINEL' in (output/'private/outcome.json').read_text()
    assert json.loads((output/'manifest.json').read_text())['backend'] == 'vista'


def test_vista_inputs_run_during_observation_wait_and_cancel(tmp_path):
    adapter = Fake()
    count = 0
    seen = []

    def choose(messages):
        nonlocal count
        count += 1
        obs = json.loads(messages[-1]['content'][0]['text'])['observation']
        if count == 1:
            return call('timed_keys', {'observation_id': obs['observation_id'],
                        'events': [{'at_ms': 400, 'keys': ['s']}], 'valid_for_ms': 1800,
                        'observe_after_ms': 500})
        seen.extend(adapter.sent)
        return call('cancel', {'observe_after_ms': 0})

    output = tmp_path/'episode'
    result = VistaRunner(adapter, Provider(choose), output, wall_seconds=8, max_calls=2).run()
    assert result['status'] == 'call_budget', result
    assert seen == [('s', True)]
    assert adapter.sent == [('s', True), ('s', False)]
    assert not adapter.scheduler.held


def test_vista_stale_action_and_disabled_memory(tmp_path):
    adapter = Fake()
    provider = Provider(lambda messages: call('timed_keys', {
        'observation_id': 'old', 'events': [{'at_ms': 400, 'keys': ['s']}],
        'valid_for_ms': 1000, 'observe_after_ms': 0}))
    output = tmp_path/'episode'
    result = VistaRunner(adapter, provider, output, wall_seconds=8, max_calls=1, variant='no_memory').run()
    assert result['status'] == 'call_budget' and not adapter.sent, result
    assert 'stale observation' in (output/'tools.jsonl').read_text()
    request = json.loads((output/'requests.jsonl').read_text().splitlines()[0])
    assert 'inspect' not in {item['function']['name'] for item in request['tools']}


def test_vista_process_failure_cleans_up_native_input(tmp_path):
    adapter = Fake()
    runner = None

    def choose(messages):
        runner.vista.process.kill()
        runner.vista.process.wait()
        return call('observe', {'observe_after_ms': 0})

    runner = VistaRunner(adapter, Provider(choose), tmp_path/'episode', wall_seconds=8, max_calls=1)
    result = runner.run()
    assert result['status'] == 'error' and adapter.scheduler.closed, result
    assert runner.vista.closed


def test_wall_deadline_during_rpc_is_budget_stop_and_keeps_judge(tmp_path):
    class SlowAction(Fake):
        def execute(self, name, args, obs):
            time.sleep(.8)
            return {'delivered': True}

    adapter = SlowAction()

    def choose(messages):
        obs = json.loads(messages[-1]['content'][0]['text'])['observation']
        return call('timed_keys', {'observation_id': obs['observation_id'],
                    'events': [{'at_ms': 400, 'keys': ['s']}], 'valid_for_ms': 1800,
                    'observe_after_ms': 0})

    output = tmp_path/'episode'
    result = VistaRunner(adapter, Provider(choose), output, wall_seconds=.6, max_calls=2).run()
    assert result['status'] == 'wall_budget' and result['error'] is None, result
    assert adapter.scheduler.closed
    assert 'PRIVATE_SENTINEL' in (output/'private/outcome.json').read_text()


def test_schema_rejection_reports_field_to_next_context_without_game_input(tmp_path):
    from harness.task_clock import TaskVistaRunner

    class ClockGUI(Fake):
        game = 'portal'
        native_decision_clock = True

        def __init__(self):
            super().__init__()
            self.windows = []

        def tools(self):
            return create('portal', tool_mode='gui').tools()

        def execute(self, name, args, obs):
            self.sent.append((name, args))
            return {'staged': True}

        def advance_window(self, ms):
            self.windows.append(ms)
            return {'paused': True}

    adapter = ClockGUI()
    turns = []

    def choose(messages):
        payload = json.loads(messages[-1]['content'][0]['text'])
        turns.append(payload)
        if len(turns) == 2:
            previous = payload['recent_receipts'][-1]
            assert previous['tool'] == 'gui_input'
            assert previous['arguments']['events'][0]['dy'] == 5000
            assert 'events/0/dy' in previous['error'] and '4096' in previous['error']
            assert 'No action was executed' in previous['error']
            assert not adapter.sent and not adapter.windows
        return call('gui_input', {'observation_id': payload['observation']['observation_id'],
                    'events': [{'at_ms': 0, 'keys': [], 'buttons': [],
                                'dy': 5000 if len(turns) == 1 else 100}], 'advance_ms': 100})

    result = TaskVistaRunner(adapter, Provider(choose), tmp_path/'repair',
                             wall_seconds=10, max_calls=2).run()
    assert result['status'] == 'call_budget' and result['completed_calls'] == 2
    assert adapter.windows == [100] and len(adapter.sent) == 1
