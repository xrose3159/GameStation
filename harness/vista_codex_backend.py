"""Host side of the upstream VISTA Codex harness (harness/vista_codex_worker.py).

The native game, judge, live view, receipts and private progress stay in this
process, as with the other backends. The episode's agent loop is upstream
VISTA's: Codex app-server with continuous context and checkpoint compaction,
driven by the AI GameStore play loop in the Python 3.12 worker. Every game
tool call is executed here as one physical action on the paused game.
"""
import base64
import copy
import json
import os
from pathlib import Path
import select
import subprocess
import time

from . import action_binding
from .contracts import encode
from .handbooks import render_binding
from .responses_namespace_proxy import ResponsesNamespaceProxy
from .runner import Runner, append
from .vista_backend import ROOT, UPSTREAM, python_path, verify_source

PROXY_KEY = 'local-proxy'
HANDBOOKS = Path(__file__).with_name('handbooks') / 'vista_codex'
# Self-hosted vLLM max-model-len for the served model.
CONTEXT_WINDOW = 262144
# Experiments may declare a smaller window to force earlier checkpoint handoffs.
CONTEXT_WINDOW_OVERRIDE = 'GAMEBENCH_VCX_CONTEXT_WINDOW'
# A stream silent this long is treated as stalled; Codex reconnects instead of waiting out --timeout.
STREAM_IDLE_TIMEOUT_S = 120
# Model-chosen in-action screenshots: each game tool takes optional
# screenshots_at_ms; the final frame is always returned (AI GameStore returns
# in-action frames as historical evidence and the last as current).
SHOTS = 'screenshots_at_ms'
# Lower bound on the game time between consecutive screenshots, counting the
# previous action's end screenshot (offset 0) and this action's end screenshot.
# The game is paused at each screenshot, so any interval can be captured; this
# only keeps a single action from spending its images on nearly equal frames.
MIN_SHOT_INTERVAL_MS = 50
# Per action, so a few actions fit under a provider's per-request image cap.
MAX_SHOTS = 9
SHOTS_SCHEMA = {'type': 'array', 'maxItems': MAX_SHOTS, 'uniqueItems': True,
                'items': {'type': 'number', 'minimum': MIN_SHOT_INTERVAL_MS, 'maximum': 10000},
                'description': ('Optional. Game-time offsets in ms from the start of this action at which the paused '
                                'game is also screenshotted, in addition to the screenshot at the action end. '
                                f'Consecutive screenshots must be at least {MIN_SHOT_INTERVAL_MS} ms apart, counting '
                                'the action start and the action end. Rounded up to native frames. Held input is '
                                f'unchanged. At most {MAX_SHOTS} (including the one observe_after_ms adds); omit for '
                                'the end screenshot only.')}
# The game keeps running after the input ends, then the current screenshot is
# taken; a screenshot at the input end is added. Lets a short input (a click, a
# key press) be followed by a look at its result in the same tool call.
AFTER = 'observe_after_ms'
MAX_AFTER_MS = 5000
AFTER_SCHEMA = {'type': 'number', 'minimum': 0, 'maximum': MAX_AFTER_MS,
                'description': ('Optional. After the input ends, keep the game running this many ms (held input as it '
                                'is at the end, usually released), then return the current screenshot, preceded by '
                                f'one at the input end. 0 or omitted: none. Nonzero values are at least '
                                f'{MIN_SHOT_INTERVAL_MS} ms. screenshots_at_ms may also fall in this time.')}
# Model-chosen crop for the in-action screenshots; the current one stays full.
REGION = 'screenshot_region'
REGION_SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['x', 'y', 'width', 'height'],
                 'properties': {k: {'type': 'integer', 'minimum': 0 if k in 'xy' else 16}
                                for k in ('x', 'y', 'width', 'height')},
                 'description': ('Optional. Screenshot pixels. In-action screenshots of this action (screenshots_at_ms '
                                 'and observe_after_ms) are sent cropped to this region; full frames are kept for '
                                 'inspect. The current screenshot is always the full screen.')}
EXTRAS = (SHOTS, AFTER, REGION)


class VistaCodexRunner(Runner):
    """One upstream VISTA Codex session per episode; native actions on callback."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.eval_scheme != 'vista_gui' or not self.simple_actions:
            raise ValueError('The VISTA Codex backend runs --eval-scheme vista_gui with physical GUI actions')
        if self.observation_binding != 'request':
            raise ValueError('The VISTA Codex backend binds actions to the current observation')
        # Codex context and VISTA notes live in the worker; input replay cannot rebuild them.
        self.replayable = False
        self.vista_metadata = verify_source()
        self.vista_metadata.update(context='vista.core.support.TaskContext', transport='codex-app-server',
                                   context_mode='continuous', compaction='checkpoint', official_cli=True)
        self.worker_result = None

    def backend_metadata(self):
        return {'backend': 'vista-codex', 'vista': self.vista_metadata,
                'memory_contract': 'upstream-vista-codex-continuous-context-checkpoint-compaction',
                'agent_loop': 'vista.benchmarks.aigamestore.run.play_loop',
                'deviations_from_upstream': [
                    'bubblewrap namespace instead of the Docker player image (same in-namespace paths)',
                    'self-hosted Responses provider via a loopback proxy that flattens the game tool namespace',
                    'native physical GUI tools replace AI GameStore play/restart; variable-duration actions',
                    'in-action screenshots at model-chosen game times (screenshots_at_ms) plus the final frame, '
                    'instead of AI GameStore\'s fixed five frames per game second',
                    'each game reply reports context tokens, total game time and held keys',
                    'the player may start the checkpoint handoff itself; a saved checkpoint ends the turn',
                    'observe_after_ms continues the game after the input and screenshot_region crops the in-action '
                    'screenshots shown (full frames recorded), both chosen per action by the player',
                    'player tool plugins (harness/vista_codex_tools.py); write_guide/write_working take mode=append',
                ]}

    def game_tools(self):
        tools = action_binding.public_tools(self.adapter.tools())
        for item in tools:
            properties = item['function']['parameters']['properties']
            properties[SHOTS] = copy.deepcopy(SHOTS_SCHEMA)
            properties[AFTER] = copy.deepcopy(AFTER_SCHEMA)
            properties[REGION] = copy.deepcopy(REGION_SCHEMA)
        return tools

    def _shot_frames(self, name, arguments):
        """Validate the screenshot arguments against the compiled action.

        Returns (sample frame offsets, frames to continue after the input end).
        """
        shots = arguments.get(SHOTS, [])
        after = arguments.get(AFTER, 0)
        if not isinstance(shots, list) or len(shots) > MAX_SHOTS or any(
                isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 < v <= 10000 for v in shots):
            raise ValueError(f'{SHOTS} must be a list of at most {MAX_SHOTS} numbers in (0, 10000]')
        if isinstance(after, bool) or not isinstance(after, (int, float)) or not 0 <= after <= MAX_AFTER_MS:
            raise ValueError(f'{AFTER} must be a number in [0, {MAX_AFTER_MS}]')
        if after and len(shots) + 1 > MAX_SHOTS:
            raise ValueError(f'{AFTER} adds a screenshot at the input end; use at most {MAX_SHOTS - 1} {SHOTS} with it')
        if not shots and not after:
            return (), 0
        from .gui_actions import compile_action
        from .native.frame_math import simulation_frame_ceil
        hz = getattr(self.adapter, 'clock_hz', 60)
        action = {k: v for k, v in arguments.items() if k not in EXTRAS}
        plan = compile_action(self.adapter.game, name, {**action, 'observation_id': self.current.id}, hz)
        extra = simulation_frame_ceil(after, hz) if after else 0
        end = plan.frames * 1000 / hz
        last = (plan.frames + extra) * 1000 / hz
        # A screenshot at the final frame is the current screenshot, which is always returned.
        shots = [v for v in shots if simulation_frame_ceil(v, hz) < plan.frames + extra or v > last]
        late = [v for v in shots if v >= last]
        if late:
            raise ValueError(f'{SHOTS} must be before the end of this action ({last:g} ms after rounding'
                             + (f', including {AFTER}' if after else '; use observe_after_ms to look later')
                             + '). No action was executed.')
        points = sorted({0, *shots, last} | ({end} if after else set()))
        gap = min(b - a for a, b in zip(points, points[1:]))
        if gap < MIN_SHOT_INTERVAL_MS:
            raise ValueError(f'Screenshots must be at least {MIN_SHOT_INTERVAL_MS} ms apart, counting the action start '
                             f'(0), the input end ({end:g} ms after rounding) when observe_after_ms is used, and the '
                             f'final screenshot ({last:g} ms). Smallest gap here: {gap:g} ms. No action was executed.')
        frames = {simulation_frame_ceil(v, hz) for v in shots} | ({plan.frames} if after else set())
        return tuple(sorted(frames)), extra

    def _region(self, arguments):
        region = arguments.get(REGION)
        if region is None:
            return None
        image = self.current.frames[-1].image
        if not isinstance(region, dict) or set(region) != {'x', 'y', 'width', 'height'} or any(
                isinstance(v, bool) or not isinstance(v, int) for v in region.values()):
            raise ValueError(f'{REGION} must be {{x, y, width, height}} integers')
        if (region['x'] < 0 or region['y'] < 0 or region['width'] < 16 or region['height'] < 16
                or region['x'] + region['width'] > image.width or region['y'] + region['height'] > image.height):
            raise ValueError(f'{REGION} must lie within the {image.width}x{image.height} screenshot and be at least '
                             '16x16. No action was executed.')
        return region

    def handbook(self):
        """Shared tool protocol + the same game text pure_gui gets (common handbook and control line)."""
        from .gui_actions import GUIDES
        common = HANDBOOKS.parent / 'common' / (self.adapter.game + '.md')
        if not common.is_file():
            raise ValueError(f'No common handbook for {self.adapter.game}: {common}')
        return ((HANDBOOKS / '_protocol.md').read_text(encoding='utf-8') + '\n' + common.read_text(encoding='utf-8')
                + '\nGame controls: ' + GUIDES[self.adapter.game]), ()

    def objective(self):
        # Game rules and controls match pure_gui; only the tool protocol (_protocol.md) is VISTA-Codex's own.
        task = getattr(self.adapter, '_action_objective', None)
        if task is None:
            raise ValueError('The VISTA-Codex backend needs the physical-action task objective')
        return (render_binding(task, self.observation_binding) + '\n\n' + self.handbook()[0]
                + '\n' + self.binding_instruction() + 'Physics remains paused during inference. '
                + getattr(self.adapter, 'timing_instruction', '')
                + ' No structured game state is supplied; read the game from the screenshots.')

    def _encode_frame(self, frame, name):
        raw = encode(frame.image)
        (self.output / 'frames' / name).write_bytes(raw)
        self.images += 1
        self.image_bytes += len(raw)
        return {'id': frame.id, 'width': frame.image.width, 'height': frame.image.height,
                'data': base64.b64encode(raw).decode('ascii')}

    def _frame_wire(self, observation, samples=(), region=None):
        wire = {'frame': self._encode_frame(observation.frames[-1], f'{self.tool_receipt_count:05d}-0.png')}
        if samples and region:
            wire['region'] = region
        if samples:
            wire['samples'] = [{**self._encode_frame(frame, f'{self.tool_receipt_count:05d}-at{round(ms):05d}ms.png'),
                                'offset_ms': ms} for ms, frame in samples]
        return wire

    def _sample(self, frame):
        """Paused screenshot inside an action, `frame` simulation frames after its start."""
        capture = self.adapter.capture
        shot = capture.latest(1, after=time.monotonic())[0]
        if hasattr(capture, 'pause'):
            capture.pause()
        self._samples.append((frame * 1000 / getattr(self.adapter, 'clock_hz', 60), shot))

    def _observe(self, after):
        observation = self.adapter.observation(after=after)
        capture = self.adapter.capture
        if getattr(self.adapter, 'decision_paused', False) and hasattr(capture, 'pause'):
            capture.pause()
        return observation

    def _publish(self, method, *values, **fields):
        return None

    def dispatch(self, name, args, observation):
        args = {k: v for k, v in args.items() if k != 'observe_after_ms'}
        if name not in {t['function']['name'] for t in self.game_tools()}:
            raise ValueError('Unknown game tool: ' + str(name))
        if self.adapter.terminal():
            raise ValueError('The game has ended; no action was executed')
        return self.physical_action(name, args, observation)

    def _action(self, name, arguments):
        """Execute one worker game-tool call on the paused game."""
        self.calls = self.proxy.requests
        self.input_tokens, self.output_tokens = self.proxy.input_tokens, self.proxy.output_tokens
        self.usage_known = self.calls
        attempted = {'tool': name, 'arguments': copy.deepcopy(arguments)}
        self.adapter.last_action_trace = None
        observation = self.current
        self._samples = []
        region, requested, after = None, 0, 0
        try:
            if not isinstance(arguments, dict):
                raise ValueError('Tool arguments must be an object')
            action = {k: v for k, v in arguments.items() if k not in EXTRAS}
            if name in {t['function']['name'] for t in self.game_tools()}:
                region = self._region(arguments)
                self.adapter.sample_frames, self.settle_frames = self._shot_frames(name, arguments)
                self.adapter.sample_hook = self._sample if self.adapter.sample_frames else None
                requested = len(self.adapter.sample_frames)
                after = self.settle_frames * 1000 / getattr(self.adapter, 'clock_hz', 60)
            executable, binding = action_binding.bind(name, action, observation, self.adapter.tools())
            result = self.dispatch(name, executable, observation)
            receipt = {'call': self.tool_receipt_count + 1, 'model_requests': self.calls, **attempted,
                       'result': result, 'observation_timing': dict(self.observation_timing or {})}
            if binding is not None:
                receipt['observation_binding'] = binding
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            receipt = {'call': self.tool_receipt_count + 1, 'model_requests': self.calls, **attempted,
                       'error': str(exc)}
            result = None
        finally:
            self.adapter.sample_hook, self.adapter.sample_frames, self.settle_frames = None, (), 0
        if getattr(self.adapter, 'last_action_trace', None) is not None:
            receipt['physical_input'] = copy.deepcopy(self.adapter.last_action_trace)
        if self._samples:
            receipt['samples_ms'] = [round(ms, 3) for ms, _ in self._samples]
        self.completed_calls = self.tool_receipt_count + 1
        self.record_tool_receipt(receipt)
        if result is None:
            return {'kind': 'action_result', 'error': receipt['error']}
        finished = self.adapter.terminal()
        samples = self._samples
        event = f'{name} ran for {round(result["actual_duration_ms"])} ms of game time'
        event += (f' (input, then {round(after)} ms observed after it); the game is paused.' if after
                  else '; the game is paused.')
        # Public game clock: every reply, and so the handoff's last_action_result, carries it.
        clock = (result.get('game_clock') or {}).get('elapsed_game_seconds')
        if clock is not None:
            event += f' Total game time elapsed: {clock:.3f} s.'
        if samples and not finished:
            event += (f' Screenshots in game-time order at +{", +".join(str(round(ms)) for ms, _ in samples)} ms'
                      + (f' (cropped to {REGION})' if region else '')
                      + f' and the current one at +{round(result["actual_duration_ms"])} ms.')
        if region and not requested:
            event += (f' {REGION} had no effect: it crops only in-action screenshots (screenshots_at_ms or '
                      'observe_after_ms); the current screenshot is always full.')
        if len(samples) < requested:
            event += (f' {requested - len(samples)} requested screenshot(s) were not taken: the game ended or '
                      'reloaded before that time.')
        gui = getattr(self.adapter, 'gui_input', None)
        if gui is not None:
            event += f' Keys held: {", ".join(sorted(gui.keys)) or "none"}.'
        reply = {'finished': finished, 'observation': None, 'context_tokens': self.proxy.context_tokens,
                 'event': event + (' The game has ended.' if finished else '')}
        if not finished:
            self.current = self._observe(self.next_observation_at)
            reply['observation'] = self._frame_wire(self.current, samples, region)
        return {'kind': 'action_result', 'result': reply}

    def _worker_environment(self):
        provider = self.provider.metadata
        return {'PATH': os.defpath, 'LANG': 'C.UTF-8', 'PYTHONNOUSERSITE': '1', 'HOME': str(Path.home()),
                'PYTHONPATH': os.pathsep.join((str(UPSTREAM / 'src'), str(ROOT))),
                # Codex reads this placeholder; the proxy holds the real credential.
                'GAMEBENCH_CODEX_PROVIDER_KEY': PROXY_KEY}

    def _run_session(self):
        directory = self.output / 'vista-codex'
        directory.mkdir()
        gateway = self.provider
        while hasattr(gateway, 'delegate'):
            gateway = gateway.delegate
        keys = [os.environ.get(name) for name in gateway.key_envs]
        if not all(keys):
            raise RuntimeError('Missing provider API key environment variable')
        self.proxy = ResponsesNamespaceProxy(self.provider.metadata['base_url'], keys,
                                             log_path=directory / 'proxy-requests.jsonl', timeout=self.timeout)
        stderr = (directory / 'worker.stderr.txt').open('wb')
        process = subprocess.Popen(
            [str(python_path()), '-u', '-m', 'harness.vista_codex_worker'], cwd=ROOT,
            env=self._worker_environment(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
            text=True, encoding='utf-8', bufsize=1, start_new_session=True)
        self.worker = process

        def send(value):
            process.stdin.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + '\n')
            process.stdin.flush()

        try:
            self.current = self._observe(None)
            tool_select = self.handbook()[1]
            config = {'game': self.adapter.game, 'task_id': self.task_id, 'tool_select': tool_select,
                      'disabled_tools': [entry[1:] for entry in tool_select if entry[:1] == '-'],
                      'objective': self.objective(), 'game_tools': self.game_tools(),
                      'max_decisions': self.max_calls, 'directory': str(directory.resolve()),
                      'model': self.provider.metadata['model'],
                      'effort': self.provider.metadata.get('effort') or 'provider-default',
                      'reasoning_effort': self.provider.metadata.get('effort'),
                      'provider': {'model': self.provider.metadata['model'], 'base_url': self.proxy.base_url,
                                   'env_key': 'GAMEBENCH_CODEX_PROVIDER_KEY',
                                   'stream_idle_timeout_ms': int(min(self.timeout, STREAM_IDLE_TIMEOUT_S) * 1000)},
                      'context_window': int(os.environ.get(CONTEXT_WINDOW_OVERRIDE) or CONTEXT_WINDOW),
                      'image_limit': getattr(gateway, 'max_images_per_request', None),
                      'context_window_source': ('experiment-override' if os.environ.get(CONTEXT_WINDOW_OVERRIDE)
                                                else 'vllm-max-model-len'),
                      # The parent deadline ends the episode; the upstream segment timeout
                      # is only a backstop (it also covers provider waits that move the deadline).
                      'task_timeout': int(self.deadline - time.monotonic()) * 5 + 600}
            append(self.output / 'requests.jsonl', {'kind': 'vista_codex_start', 'config': {
                k: v for k, v in config.items() if k != 'provider'}, 'at': time.monotonic()})
            started = False
            self._publish('update', phase='Codex/VISTA 正在推理（游戏暂停）', provider_state='requesting')
            while True:
                if self.stop.is_set():
                    return 'stopped_by_user'
                if time.monotonic() >= self.deadline:
                    return 'wall_budget'
                ready = select.select([process.stdout], [], [], 1)[0]
                if not ready:
                    if process.poll() is not None:
                        raise RuntimeError(f'VISTA Codex worker exited with {process.returncode}')
                    continue
                line = process.stdout.readline()
                if not line:
                    raise RuntimeError('VISTA Codex worker closed its output')
                message = json.loads(line)
                kind = message.get('kind')
                if kind == 'ready' and not started:
                    self.vista_metadata['python'] = message['python']
                    send({'method': 'start', 'config': config, 'observation': self._frame_wire(self.current)})
                    started = True
                elif kind == 'action':
                    send(self._action(message['name'], message['arguments']))
                    self._publish('update', phase='Codex/VISTA 正在推理（游戏暂停）', calls=self.calls,
                                  evaluation_calls_used=self.tool_receipt_count)
                elif kind == 'result':
                    self.worker_result = message['result']
                    break
                elif kind == 'error':
                    raise RuntimeError('VISTA Codex: ' + message['error'])
                else:
                    raise RuntimeError('Unexpected VISTA Codex worker message')
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=10)
            stderr.close()
            self.calls = self.proxy.requests
            self.input_tokens, self.output_tokens = self.proxy.input_tokens, self.proxy.output_tokens
            self.usage_known = self.calls
            self.proxy.close()
        (directory / 'result.json').write_text(json.dumps(self.worker_result, indent=2), encoding='utf-8')
        result = self.worker_result
        if self.adapter.terminal():
            return 'game_terminal'
        # A spent decision budget is a normal end; the worker reports its meter as the failure.
        if result['decisions'] >= self.max_calls or result['status'] == 'budget_exhausted':
            return 'call_budget'
        if result['failure']:
            raise RuntimeError(f'VISTA runtime {result["status"]}: {result["failure"]}')
        raise RuntimeError(f'VISTA Codex session ended early ({result["status"]})')

    def _await_observation(self):
        # Runner.run's per-request loop is replaced by the worker's whole episode.
        return self._run_session()
