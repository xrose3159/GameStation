"""Host-side API backend for the vendored VISTA runtime.

Native games remain in the GPU Python environment. The fixed upstream core
executes in Python 3.12 over a private stdio channel, without model credentials.
"""
import base64
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import select
import subprocess
import time

from .handbooks import agent_instructions
from . import eval_schemes
from .contracts import encode
from .observation_timing import CONTRACT, split_timing, with_timing
from .runner import Runner, WallBudgetExpired, append, common_tools


ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / 'third_party' / 'vista'
COMMIT = 'c97c354f0a8948256545a3e8850a1848f8e5b8c1'


def python_path():
    return Path(os.environ.get('GAMEBENCH_VISTA_PYTHON',
                               str(Path.home() / '.cache/gamebench-vista/python/bin/python')))


def verify_source():
    lock_path = UPSTREAM / 'GAMEBENCH.lock.json'
    lock = json.loads(lock_path.read_text())
    if lock['commit'] != COMMIT:
        raise RuntimeError('Unexpected VISTA upstream commit')
    if hashlib.sha256((UPSTREAM/'GAMEBENCH.patch').read_bytes()).hexdigest() != lock['patch_sha256']:
        raise RuntimeError('VISTA patch differs from its lock')
    for name, expected in lock['files'].items():
        path = UPSTREAM / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected['sha256']:
            raise RuntimeError('VISTA source differs from its lock: ' + name)
    return {'repository': lock['repository'], 'commit': COMMIT,
            'source_lock_sha256': hashlib.sha256(lock_path.read_bytes()).hexdigest(),
            'patches': lock['patches'], 'runtime': 'vista.core.runtime.TaskRuntime',
            'context': 'vista.core.support.TaskContext + TimedTaskContext',
            'transport': 'api', 'context_mode': 'fresh', 'official_cli': False}


class VistaProcess:
    def __init__(self, *, timeout=30):
        self.metadata = verify_source()
        interpreter = python_path()
        if not interpreter.is_file():
            raise RuntimeError('VISTA Python 3.12 is missing; run scripts/setup_vista_runtime.py')
        self.timeout = timeout
        self.closed = False
        # Avoid inherited PYTHONHOME/LD_LIBRARY_PATH from the native GPU bundle,
        # and do not pass the parent API credentials to the evidence process.
        env = {'PATH': os.defpath, 'LANG': 'C.UTF-8', 'PYTHONNOUSERSITE': '1',
               'PYTHONPATH': os.pathsep.join((str(UPSTREAM / 'src'), str(ROOT)))}
        import tempfile
        self.stderr = tempfile.TemporaryFile(mode='w+b')
        self.process = subprocess.Popen(
            [str(interpreter), '-u', '-m', 'harness.vista_worker'], cwd=ROOT, env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.stderr,
            text=True, encoding='utf-8', bufsize=1,
        )
        try:
            ready = self._read(time.monotonic() + timeout)
            if ready.get('kind') != 'ready':
                raise RuntimeError('VISTA failed its startup handshake')
            self.metadata['python'] = ready['python']
            self.metadata['dependencies'] = ready['dependencies']
        except BaseException:
            self.close()
            raise

    def _read(self, deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([self.process.stdout], [], [], max(0, remaining))[0]:
            raise TimeoutError('VISTA host RPC timed out')
        line = self.process.stdout.readline()
        if not line:
            self.stderr.seek(0)
            detail = self.stderr.read().decode('utf-8', errors='replace')[-4000:]
            raise RuntimeError('VISTA process exited: ' + detail)
        return json.loads(line)

    def request(self, request, *, action=None, timeout=None):
        if self.closed:
            raise RuntimeError('VISTA process is closed')
        deadline = time.monotonic() + (self.timeout if timeout is None else timeout)
        self.process.stdin.write(json.dumps(request, ensure_ascii=False, allow_nan=False) + '\n')
        self.process.stdin.flush()
        while True:
            reply = self._read(deadline)
            if reply.get('kind') == 'result':
                return reply['result']
            if reply.get('kind') == 'error':
                raise RuntimeError('VISTA: ' + reply['error'])
            if reply.get('kind') != 'action' or action is None:
                raise RuntimeError('Unexpected VISTA RPC response')
            try:
                result = action(reply['name'], reply['arguments'])
                response = {'kind': 'action_result', 'result': result}
            except (ValueError, KeyError, TypeError, IndexError) as exc:
                response = {'kind': 'action_result', 'error': str(exc)}
            except Exception as exc:
                response = {'kind': 'action_result', 'error': f'{type(exc).__name__}: {exc}', 'fatal': True}
            self.process.stdin.write(json.dumps(response, ensure_ascii=False, allow_nan=False) + '\n')
            self.process.stdin.flush()

    def close(self):
        if self.closed:
            return
        try:
            if self.process.poll() is None:
                try:
                    self.request({'method': 'close'}, timeout=2)
                except Exception:
                    pass
            if self.process.poll() is None:
                self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
        finally:
            self.closed = True
            for stream in (self.process.stdin, self.process.stdout, self.stderr):
                try:
                    stream.close()
                except OSError:
                    pass


def wire_observation(observation):
    return {'public': observation.public(), 'frames': [
        {**frame.metadata(), 'data': base64.b64encode(encode(frame.image)).decode('ascii')}
        for frame in observation.frames]}


class VistaRunner(Runner):
    """Keep native realtime orchestration; delegate the harness core to VISTA."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.eval_scheme not in ('legacy', 'vista_gui'):
            raise ValueError('The VISTA backend runs legacy or vista_gui; '
                             'pure_gui and gui_harness use --backend native')
        if self.eval_scheme == 'vista_gui' and not self.simple_actions:
            raise ValueError('vista_gui requires a game with physical GUI actions')
        # VISTA notes and evidence history live in its worker and are not rebuilt by input replay.
        self.replayable = self.eval_scheme != 'vista_gui'
        self.vista = None
        self._vista_tools = []

    def backend_metadata(self):
        return {'backend': 'vista', 'vista': self.vista.metadata,
                'memory_contract': 'upstream-vista-event-moment-view-guide-working',
                'observation_timing': CONTRACT}

    def _game_tools(self):
        definitions = self.adapter.tools()
        if self.eval_scheme == 'vista_gui':
            # Same physical tools as pure_gui; every screenshot is already current, so no observe/cancel.
            return with_timing(definitions)
        if not self.flags['structured'] and self.adapter.game == 'spire':
            definitions = [item for item in definitions if item['function']['name'].startswith('mouse_')]
        return with_timing(common_tools(False) + definitions)

    def tools(self):
        return self.public_tools(self._vista_tools)

    def _rpc(self, request, *, action=None):
        remaining = self.deadline-time.monotonic()
        if remaining <= 0:
            raise WallBudgetExpired('Episode deadline reached before VISTA operation')
        try:
            return self.vista.request(request, action=action, timeout=min(30, remaining))
        except TimeoutError as exc:
            if time.monotonic() >= self.deadline:
                raise WallBudgetExpired('Episode deadline interrupted VISTA operation') from exc
            raise

    def messages(self, observation):
        public = replace(observation, state=observation.state if self.flags['structured'] else
                         {'input': observation.state.get('input', {})})
        if self.eval_scheme == 'vista_gui':
            # One current full screenshot, as in pure_gui; VISTA archives it for later inspection.
            public = replace(public, frames=observation.frames[-1:])
        wire = wire_observation(public)
        config = {'game': self.adapter.game, 'objective': agent_instructions(self.adapter,observation_binding=self.observation_binding),
                  'binding_instruction':self.binding_instruction(),
                  'decision_paused':getattr(self.adapter,'decision_paused',False),
                  'timing_instruction':getattr(self.adapter,'timing_instruction',None),
                  'game_tools': self._game_tools(), 'max_calls': self.max_calls,
                  'artifact_dir': str((self.output / 'vista').resolve()),
                  'model': self.provider.metadata.get('model', 'unspecified-api-model'),
                  'effort': self.provider.metadata.get('effort') or 'provider-default',
                  'eval_scheme':self.eval_scheme, **self.flags}
        prepared = self._rpc({'method': 'prepare', 'config': config, 'observation': wire})
        self._vista_tools = prepared['tools']
        payload = {'observation': public.public(), 'notes': prepared['notes'],
                   **({'public_plan': self.public_plan, 'public_plan_history': self.public_plan_history} if self.plan_memory else {}),
                   'recent_receipts': self.receipts[-8:] if self.flags['memory'] else self.receipts[-1:],
                   'remaining': self.remaining_budget(),
                   'vista': {'phase_prompt': prepared['phase_prompt'], 'usage': prepared['usage']}}
        content = [{'type': 'text', 'text': json.dumps(payload, ensure_ascii=False)}]
        audit_content = [dict(content[0])]
        images = [(frame['data'], 'image/png', label, {k: v for k, v in frame.items() if k != 'data'})
                  for frame, label in zip(wire['frames'], prepared['labels'])]
        images.extend((item['data'], item['mime_type'], item['steer_text'], {'source': 'vista_inspection'})
                      for item in prepared['inspection_images'])
        for index, (data, mime, label, metadata) in enumerate(images):
            raw = base64.b64decode(data, validate=True)
            path = self.output / 'frames' / f'{self.calls:05d}-{index}.png'
            path.write_bytes(raw)
            self.images += 1
            self.image_bytes += len(raw)
            content.append({'type': 'text', 'text': label})
            content.append({'type': 'image_url', 'image_url': {'url': f'data:{mime};base64,{data}'}})
            audit_content.append({'type': 'text', 'text': label})
            audit_content.append({'type': 'image_url', 'image_url': {'artifact': {
                'path': str(path.relative_to(self.output)), **metadata,
                'sha256': hashlib.sha256(raw).hexdigest()}}})
        system=prepared['system']
        messages = [{'role': 'system', 'content': system + self.public_note_instruction()}, {'role': 'user', 'content': content}]
        append(self.output/'requests.jsonl', {'call': self.calls+1,
               'messages': [messages[0], {'role': 'user', 'content': audit_content}], 'tools': self.tools(),
               'scheduled_observation_at': self.next_observation_at, 'at': time.monotonic()})
        return messages

    def dispatch(self, name, args, observation):
        if name not in {item['function']['name'] for item in self.tools()}:
            raise ValueError('Tool not available in this evaluation scheme')
        # Validate cadence before forwarding anything, including memory writes.
        _, delay = split_timing(args)
        result = self._rpc(
            {'method': 'execute', 'name': name, 'arguments': args, 'call_id': f'api-{self.calls}'},
            action=lambda action, arguments: self._native_action(action, arguments, observation),
        )
        if result['status'] in {'failed', 'budget_exhausted'}:
            raise RuntimeError(f'VISTA runtime {result["status"]}: {result["failure"]}')
        if not result['success']:
            raise ValueError(result['text'])
        completed_at = time.monotonic()
        self.next_observation_at = completed_at + delay / 1000
        self.observation_timing = {'observe_after_ms': delay, 'tool_completed_at': completed_at,
                                   'scheduled_observation_at': self.next_observation_at}
        try:
            value = json.loads(result['text'])
        except ValueError:
            value = result['text']
        return {'reply': value, 'vista_usage': result['usage'],
                'inspection_image_count': result['inspection_image_count']}

    def _native_action(self, name, arguments, observation):
        if name not in {item['function']['name'] for item in self._game_tools()}:
            raise ValueError('Tool is not in the native action interface')
        if time.monotonic() >= self.deadline or self.adapter.terminal():
            raise ValueError('Episode ended before the action could execute')
        return self._dispatch(name, arguments, observation)

    def run(self, **start_options):
        self.vista = VistaProcess()
        try:
            return super().run(**start_options)
        finally:
            self.vista.close()


def doctor():
    process = VistaProcess()
    try:
        return {'ready': True, **process.metadata}
    finally:
        process.close()


class VistaSmokeProvider:
    """Exercise upstream evidence/notes before the existing fixed GUI smoke."""

    def __init__(self, delegate):
        self.delegate = delegate
        self.index = 0
        self.retry_stage = None
        self.metadata = {**delegate.metadata, 'policy': 'vista-memory-then-fixed-native-actions'}

    def complete(self, messages, tools, timeout):
        self.index += 1
        available = {item['function']['name'] for item in tools}
        if self.index > 5 or 'inspect' not in available:
            payload = json.loads(messages[-1]['content'][0]['text'])
            receipts = payload.get('recent_receipts', [])
            if self.retry_stage is not None and receipts and receipts[-1].get('error'):
                self.delegate.stage = self.retry_stage
            stage = self.delegate.stage
            result = self.delegate.complete(messages, tools, timeout)
            self.retry_stage = stage if self.delegate.stage > stage else None
            return result
        import re
        labels = [item['text'] for item in messages[-1]['content'] if item['type'] == 'text'
                  and item['text'].startswith('<visual kind="current"')]
        label = labels[-1]
        ref = {name: int(re.search(name + r'="(\d+)"', label).group(1)) for name in ('event', 'moment')}
        region = {'x': 0, 'y': 0, 'width': 32, 'height': 32}
        view = {**ref, 'view': 'screen', 'label': 'offline pixel sample', 'region': region}
        steps = [
            ('write_guide', {'content': 'Offline engineering smoke. Inputs are explicitly scripted.'}),
            ('write_working', {'content': 'Checking VISTA memory and native input wiring.'}),
            ('inspect', {'question': 'Return two explicit regions for the offline test.',
                         'views': [view, {**view, 'label': 'second region',
                                         'region': {**region, 'x': 32}}]}),
            ('read_pixels', {'question': 'Sample this supplied region.',
                             'views': [{**view, 'rows': 2, 'columns': 2}]}),
            ('history', {'limit': 4}),
        ]
        name, arguments = steps[self.index-1]
        arguments['observe_after_ms'] = 100
        return {'choices': [{'message': {'tool_calls': [{'id': f'vista-smoke-{self.index}',
                'type': 'function', 'function': {'name': name, 'arguments': json.dumps(arguments)}}]}}]}

    def close(self):
        self.delegate.close()
