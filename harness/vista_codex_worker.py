"""Upstream VISTA Codex harness for native physical-GUI games, in Python 3.12.

Runs the unchanged upstream path used by VISTA's AI GameStore benchmark:
TaskRuntime + TaskContext, BackendSession(kind='codex') with the Codex
app-server agent loop (continuous context, PreCompact checkpoint handoff),
and the AI GameStore play_loop. Only the transport differs: Codex runs in a
bubblewrap namespace instead of Docker and talks to a self-hosted model.

The parent owns the native game, the judge and the model credentials. Each
game action is sent to the parent, which executes the physical input and
returns the resulting paused screenshot. Stdout is RPC.
"""
from __future__ import annotations

import base64
from dataclasses import replace
import io
import json
from pathlib import Path
import sys

from vista.backends.binding import prepare_player, recovery_prompts, tool_interface
from vista.backends.codex.lifecycle import write_compact_restore_hook
from vista.backends.codex.runner import (
    DEFAULT_PINNED_CODEX_BIN, compact_thresholds_for_context, prepare_codex_home,
)
from vista.backends.session import BackendSession, preflight, prepare_directory
from vista.benchmarks.aigamestore.profiles import VISTA_TOOLS
from vista.benchmarks.aigamestore.run import play_loop
from vista.benchmarks.aigamestore.session import SCREEN_PROMPT
from vista.core.contracts import (
    Capability, Effect, EvidenceKind, Observation, ObservationBundle, PublicTask,
    SubmissionSpec, ToolBinding, ToolReply, ToolSpec, Visual,
)
from vista.core.profiles import (
    AgentProfile, CompactionMode, ContextMode, Experiment, InteractionMode,
    PromptBundle, SessionPolicy,
)
from vista.core.json import thaw
from vista.core.prompts import vista_method
from vista.core.runtime import TaskRuntime
from vista.core.support import TaskContext
from vista.core.tools import MAX_GUIDE_CHARS, MAX_WORKING_CHARS

from . import VERSION, vista_codex_tools
from .vista_codex_native import NativeCodexRunner

VIEW = 'screen'
# Up to 9 model-chosen screenshots inside an action, plus the final frame
# (MAX_SHOTS in vista_codex_backend; observe_after_ms takes one of the nine).
MAX_IMAGES = 10
CHECKPOINT_TURN_NO_COMPACT = 2 ** 40
SHOTS = 'screenshots_at_ms'
AFTER = 'observe_after_ms'
# Upstream AI GameStore handoff text, unchanged.
RECOVERY = ('Continue this same game from GUIDE, WORKING, and the supplied current visual. '
            'The game has not been restarted or advanced by this context handoff. '
            'Reconcile the notes with the current screen.')


def send(value):
    sys.stdout.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + '\n')
    sys.stdout.flush()


def receive():
    line = sys.stdin.readline()
    if not line:
        raise EOFError('Parent disconnected')
    return json.loads(line)


class PlayerContext(TaskContext):
    """Upstream TaskContext whose checkpoint the player may also start itself.

    save_compact_checkpoint outside a pending checkpoint requests one first, so
    the player can choose when to hand off. A saved checkpoint ends the turn
    (the boundary Claude's WORKING.md handoff already uses), instead of leaving
    the player retrying tools that are refused until the handoff.
    """

    handoff_step = None

    def __init__(self, task, backend, *, plugins=()):
        self.plugins = tuple(plugins)
        super().__init__(task, backend)

    def configure(self, visible, checkpoint_dir):
        # Upstream copies GUIDE/WORKING into the player's directory and switches to
        # the copies; drop the originals so the run keeps a single live copy.
        originals = (self.guide_path, self.working_path)
        super().configure(visible, checkpoint_dir)
        for path in originals:
            if path not in (self.guide_path, self.working_path):
                path.unlink(missing_ok=True)

    def _tools(self):
        wrap = {'save_compact_checkpoint': self._handoff, 'write_guide': self._appendable,
                'write_working': self._appendable}
        upstream = tuple(wrap.get(binding.spec.name, lambda b: b)(binding) for binding in super()._tools())
        return upstream + vista_codex_tools.bindings(self, self.plugins)

    def _appendable(self, binding):
        # mode=append adds to the note instead of replacing it; the upstream writer still does the write.
        attribute, limit = (('guide_path', MAX_GUIDE_CHARS) if binding.spec.name == 'write_guide'
                            else ('working_path', MAX_WORKING_CHARS))
        schema = thaw(binding.spec.input_schema)
        schema['properties']['mode'] = {
            'type': 'string', 'enum': ['replace', 'append'], 'default': 'replace',
            'description': 'replace (default) overwrites the whole file; append adds content after the existing text.'}
        description = binding.spec.description + ' Set mode to append to add to the file instead of replacing it.'

        def execute(arguments):
            arguments = dict(arguments)
            path = getattr(self, attribute)  # configure() moves the notes after the tools are built
            if arguments.pop('mode', 'replace') == 'append' and path.is_file():
                old = path.read_text(encoding='utf-8').rstrip()
                content = (old + '\n\n' if old else '') + str(arguments.get('content') or '').strip()
                if len(content) > limit:
                    return ToolReply(f'{path.name} would be {len(content)} characters (limit {limit}). '
                                     'Nothing was changed.', success=False)
                arguments['content'] = content
            return binding.handler(arguments)

        return replace(binding, spec=replace(binding.spec, description=description, input_schema=schema),
                       handler=execute)

    def _handoff(self, binding):
        description = (binding.spec.description + ' You may also call this at any time after a game action '
                       'to continue in a fresh context at a moment you choose; the game stays paused.')

        def execute(arguments):
            if not self.compact_checkpoint_marker.exists():
                # The lifecycle stops a run after repeated handoffs at one game state.
                if self.step_index == self.handoff_step:
                    return ToolReply('No game action since the last handoff. Nothing was saved.', success=False)
                if not (isinstance(arguments, dict) and str(arguments.get('working_memory') or '').strip()):
                    return ToolReply('working_memory must not be empty. Nothing was saved.', success=False)
                self.request_compact_checkpoint(reason='player_request')
            reply = binding.handler(arguments)
            if not reply.success:
                return reply
            self.handoff_step = self.step_index
            return replace(reply, boundary='compact_checkpoint_saved')

        return replace(binding, spec=replace(binding.spec, description=description), handler=execute)


class NativeGameSession:
    """TaskSession: one physical action per tool call, one paused screenshot back."""

    def __init__(self, config, observation):
        self.max_decisions = config['max_decisions']
        self.context_limit = compact_thresholds_for_context(
            config['context_window'], source=config['context_window_source']).normal_auto_compact_limit
        self.decisions = 0
        self.finished = False
        self.closed = False
        self.private = []
        self.current = self._bundle(observation, 0)
        self.task = PublicTask(f'gamebench/{config["game"]}/{config["task_id"]}', config['objective'],
                               {'game': config['game'], 'task_id': config['task_id'],
                                'max_decisions': self.max_decisions}, self.current)
        # A final response is a redirection, not a game action (as in AI GameStore).
        self.submission = SubmissionSpec(Effect.SUBMISSION)
        self.tools = tuple(self._binding(item) for item in config['game_tools'])
        self.redirect = ('No game action was executed. Continue with one of the game tools: '
                         + ', '.join(binding.spec.name for binding in self.tools) + '.')

    def _bundle(self, wire, decision):
        # As in AI GameStore: in-action frames are historical, the final frame is current.
        def observation(frame, moment, kind):
            visual = Visual(VIEW, moment, base64.b64decode(frame['data'], validate=True),
                            frame['width'], frame['height'])
            return Observation(moment, (visual,), kind)
        samples = tuple(observation(frame, f'decision-{decision:05d}-at{round(frame["offset_ms"]):05d}ms',
                                    EvidenceKind.HISTORICAL) for frame in wire.get('samples', ()))
        current = observation(wire['frame'], f'decision-{decision:05d}', EvidenceKind.CURRENT)
        region = wire.get('region')
        if not (region and samples):
            return ObservationBundle(samples + (current,))
        # Model-chosen screenshot_region: the full in-action frames are recorded
        # (inspect can address them) but only their crops are shown, then the full current frame.
        crops = tuple(self._crop(item, region) for item in samples)
        return ObservationBundle(samples + crops + (current,),
                                 display=(*range(len(samples), 2 * len(samples)), 2 * len(samples)))

    @staticmethod
    def _crop(observation, region):
        from PIL import Image
        source = observation.views[0]
        box = (region['x'], region['y'], region['x'] + region['width'], region['y'] + region['height'])
        with Image.open(io.BytesIO(source.data)) as image:
            buffer = io.BytesIO()
            image.crop(box).save(buffer, 'PNG')
        moment = observation.moment + '-region'
        visual = Visual('crop', moment, buffer.getvalue(), region['width'], region['height'],
                        derived_from=(source.source_id,),
                        transform={'label': 'screenshot_region', 'region': dict(region), 'resampling': 'none'})
        return Observation(moment, (visual,), EvidenceKind.DERIVED)

    def _binding(self, definition):
        fn = definition['function']
        name = fn['name']
        spec = ToolSpec(name, fn['description'], fn['parameters'], Capability.ACTION, Effect.ENVIRONMENT,
                        max_images=MAX_IMAGES, costs={'game_decisions': 1})

        def execute(arguments):
            if self.finished:
                return ToolReply('The run has ended.', success=False)
            send({'kind': 'action', 'name': name, 'arguments': arguments})
            response = receive()
            if response.get('kind') != 'action_result':
                raise RuntimeError('Invalid parent action reply')
            if response.get('fatal'):
                raise RuntimeError(response['error'])
            if 'error' in response:
                return ToolReply(response['error'] + ' No game time advanced.', success=False)
            result = response['result']
            self.decisions += 1
            bundle = (self._bundle(result['observation'], self.decisions)
                      if result.get('observation') else ObservationBundle())
            if bundle.observations:
                # Redirections re-deliver only the current frame (AI GameStore _current_of).
                self.current = ObservationBundle(tuple(item for item in bundle.observations
                                                       if item.kind == EvidenceKind.CURRENT))
            self.finished = bool(result['finished']) or self.decisions >= self.max_decisions
            self.private.append({'decision': self.decisions, 'action': {'name': name, 'arguments': arguments},
                                 'finished': self.finished})
            event = result['event']
            if self.decisions >= self.max_decisions:
                event += " The run's game actions are spent."
            # The model reads its context use here; the event record stays game-only.
            tokens = result.get('context_tokens')
            text = event + (f' Context: {tokens}/{self.context_limit} tokens.' if tokens else '')
            return ToolReply(text, observation=bundle, finished=self.finished, event_text=event)

        return ToolBinding(spec, execute)

    def submit(self, answer):
        return ToolReply(self.redirect, success=False)

    def close(self):
        self.closed = True


def make_profile(config, actions, plugins=()):
    system = config['objective'] + '\n\n' + vista_method('codex')
    disabled = set(config.get('disabled_tools', ()))
    return AgentProfile(
        f'gamebench-{config["game"]}-physical-gui/vista',
        (*actions, *(name for name in VISTA_TOOLS if name not in disabled), *plugins),
        PromptBundle(system, SCREEN_PROMPT, step=SCREEN_PROMPT,
                     checkpoint='Save the compact checkpoint before continuing.', recovery=RECOVERY),
        SessionPolicy(context=ContextMode.CONTINUOUS, interaction=InteractionMode.TOOLS,
                      compaction=CompactionMode.CHECKPOINT),
    )


def run(config, observation):
    root = Path(config['directory']).resolve()
    session = NativeGameSession(config, observation)
    actions = tuple(binding.spec.name for binding in session.tools)
    plugins = vista_codex_tools.enabled(config['game'], config.get('tool_select', ()))
    profile = make_profile(config, actions, plugins)
    budget = config['max_decisions']
    experiment = Experiment(
        'gamebench-native', VERSION, 'native-decision-pause-physical-gui-v1', profile, 'codex',
        config['model'], config['effort'],
        {'pixels': 'unaltered native capture', 'coordinate_scale': 1.0,
         'frames_delivered': 'model-chosen-screenshots-at-ms-observe-after-and-region-plus-final', 'frames_archived': MAX_IMAGES,
         'game': config['game'], 'task_id': config['task_id'], 'score_visibility': 'hidden'},
        # A final response without a game action is redirected; bound those by the same budget.
        {'game_decisions': budget, 'final_answers': budget},
        'host-private-native-judge',
    )
    runtime = TaskRuntime(session, experiment, artifact_dir=root / 'artifacts',
                          context_factory=lambda task, backend: PlayerContext(task, backend, plugins=plugins))
    backend = None
    try:
        # vista.backends.codex.factory.create_backend, with the bubblewrap runner.
        preflight(runtime, 'codex')
        visible, state, io = prepare_directory(root / 'transport')
        home = prepare_codex_home(state)
        prepare_player(runtime, visible, home)
        write_compact_restore_hook(visible, home)
        # The model provider authenticates through the parent's loopback proxy.
        auth = root / 'codex-auth-placeholder.json'
        auth.write_text('{}', encoding='utf-8')
        auth.chmod(0o600)
        interface = tool_interface(runtime, 'codex')

        def predict_images(name, arguments):
            # A game action returns its requested screenshots plus the final frame.
            if name in actions:
                if not isinstance(arguments, dict):
                    return 1
                shots = arguments.get(SHOTS)
                after = arguments.get(AFTER)
                return min(1 + (len(shots) if isinstance(shots, list) else 0)
                           + (1 if isinstance(after, (int, float)) and after > 0 else 0), MAX_IMAGES)
            return interface.predict_images(name, arguments)

        runner = NativeCodexRunner(
            provider=config['provider'],
            image_limit=config.get('image_limit'), predict_images=predict_images,
            controller=runtime.context,
            tool_interface=interface,
            recovery_prompts=recovery_prompts(runtime),
            native_compaction=False,
            visible_dir=visible, codex_home=home, auth_file=auth, io_dir=io,
            codex_bin=Path(DEFAULT_PINNED_CODEX_BIN),
            model=config['model'], reasoning_effort=config.get('reasoning_effort'),
            # Codex's estimate adds encrypted reasoning to real usage and can pass any finite checkpoint
            # limit, so the preCompact hook would stop the checkpoint turn before its first model call.
            compact_thresholds=replace(
                compact_thresholds_for_context(config['context_window'], source=config['context_window_source']),
                checkpoint_auto_compact_limit=CHECKPOINT_TURN_NO_COMPACT),
            task_timeout=config['task_timeout'],
        )
        backend = BackendSession(runtime, runner, kind='codex')
        play_loop(session, runtime, backend)
    finally:
        runtime.close()
    return {'status': runtime.status.value, 'failure': runtime.failure, 'usage': runtime.usage,
            'decisions': session.decisions, 'finished': session.finished, 'tools': list(profile.tools),
            'checkpoints': runtime.context.checkpoints,
            'backend_usage': backend.usage_reports if backend is not None else [],
            'peak_thread_images': runner.peak_thread_images if backend is not None else None}


def main():
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError('The pinned VISTA runtime requires Python 3.12')
    send({'kind': 'ready', 'python': sys.version.split()[0], 'runtime': TaskRuntime.__module__})
    try:
        request = receive()
        if request.get('method') != 'start':
            raise ValueError('Expected start')
        result = run(request['config'], request['observation'])
    except EOFError:
        return
    except Exception as exc:
        import traceback
        traceback.print_exc(file=sys.stderr)
        send({'kind': 'error', 'error': f'{type(exc).__name__}: {exc}'})
        return
    send({'kind': 'result', 'result': result})


if __name__ == '__main__':
    main()
