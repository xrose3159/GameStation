"""VISTA's actual task runtime in a private Python 3.12 process.

The parent owns the native game and API credentials. This process receives only
public observations and calls an allowlisted parent action port. Stdout is RPC.
"""
from __future__ import annotations

import base64
from dataclasses import replace
import json
from pathlib import Path
import sys
from itertools import islice

from jsonschema import Draft202012Validator

from vista.core.contracts import (
    Capability, Effect, EvidenceKind, Observation, ObservationBundle, PublicTask,
    SubmissionSpec, ToolBinding, ToolReply, ToolSpec, Visual,
)
from vista.core.json import thaw
from vista.core.profiles import AgentProfile, ContextMode, Experiment, Phase, PromptBundle, SessionPolicy
from vista.core.runtime import TaskRuntime
from vista.core.support import TaskContext

from . import VERSION
from .observation_timing import INSTRUCTION, split_timing, with_timing
from .public_plan import INSTRUCTION as PUBLIC_PLAN_INSTRUCTION
from . import eval_schemes


MEMORY_TOOLS = ('inspect', 'read_pixels', 'history', 'read_guide', 'write_guide',
                'read_working', 'write_working')


def send(value):
    sys.stdout.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + '\n')
    sys.stdout.flush()


def receive():
    line = sys.stdin.readline()
    if not line:
        raise EOFError('Parent disconnected')
    return json.loads(line)


def bundle(value):
    frames = value['frames']
    current_id = frames[-1]['id']

    def visual(frame):
        return Visual(frame.get('source', 'screen'), frame['id'],
                      base64.b64decode(frame['data'], validate=True), frame['width'], frame['height'],
                      transform={'captured_at': frame['captured_at'], 'origin': frame['origin'],
                                 'coordinates': 'source_pixels', 'derived_from': frame.get('derived_from', [])})

    # A crop and its source are views of one current moment, not two moments.
    historical = [frame for frame in frames[:-1] if current_id not in frame.get('derived_from', [])]
    current = [frame for frame in frames if frame['id'] == current_id or current_id in frame.get('derived_from', [])]
    # VISTA observation IDs bind an immutable view set. The later historical
    # full-screen-only bundle is a different presentation of the same pixels.
    current_identity = current_id + '+detail' if len(current)>1 else current_id
    return ObservationBundle(tuple(
        Observation(frame['id'], (visual(frame),), EvidenceKind.HISTORICAL) for frame in historical
    ) + (Observation(current_identity, tuple(visual(frame) for frame in current), EvidenceKind.CURRENT),))


class TimedTaskContext(TaskContext):
    """Add the observation delay to upstream tools; execute upstream handlers."""

    def _tools(self):
        result = []
        for binding in super()._tools():
            definition = {'type': 'function', 'function': {
                'name': binding.spec.name, 'description': binding.spec.description,
                'parameters': thaw(binding.spec.input_schema)}}
            definition['function']['parameters'].setdefault('required', [])
            schema = with_timing([definition])[0]['function']['parameters']

            def execute(arguments, original=binding.handler):
                clean, _ = split_timing(arguments)
                return original(clean)

            result.append(ToolBinding(replace(binding.spec, input_schema=schema), execute))
        return tuple(result)


class NativeTaskSession:
    """TaskSession for all three native games; real input remains on the host."""

    def __init__(self, config, observation):
        self.task = PublicTask(f'gamebench/{config["game"]}/{VERSION}', config['objective'],
                               observation['public'], bundle(observation))
        self.submission = SubmissionSpec(Effect.SUBMISSION)
        self.closed = False
        self.tools = tuple(self._binding(item) for item in config['game_tools'])

    def _binding(self, definition):
        fn = definition['function']
        name = fn['name']
        read = name in {'observe', 'inspect_object'}
        spec = ToolSpec(name, fn['description'], fn['parameters'],
                        Capability.INSPECTION if read else Capability.ACTION,
                        Effect.NONE if read else Effect.ENVIRONMENT,
                        costs={'game_decisions': 0 if read else 1})

        def execute(arguments):
            clean, _ = split_timing(arguments)
            send({'kind': 'action', 'name': name, 'arguments': clean})
            response = receive()
            if response.get('kind') != 'action_result':
                raise RuntimeError('Invalid parent action reply')
            if response.get('fatal'):
                raise RuntimeError(response['error'])
            if 'error' in response:
                return ToolReply(response['error'], success=False)
            # Scheduling and GUI receipts do not claim a new screenshot. The
            # host delivers a fresh observation at the model's selected time.
            return ToolReply(json.dumps(response['result'], ensure_ascii=False))

        return ToolBinding(spec, execute)

    def submit(self, answer):
        return ToolReply('Use exactly one of the declared tools.', success=False)

    def close(self):
        self.closed = True


class APIHarness:
    def __init__(self, config, observation):
        self.session = NativeTaskSession(config, observation)
        names = tuple(binding.spec.name for binding in self.session.tools)
        scheme=config.get('eval_scheme','legacy')
        eval_schemes.resolve_tool_mode(scheme)
        if config['memory']:
            names += tuple(name for name in MEMORY_TOOLS
                           if scheme in ('legacy', 'vista_gui') or name not in ('inspect','read_pixels'))
        system = config['objective'] + '\n' + (
            'Issue exactly ONE tool call per response. ' + config.get('binding_instruction',
                'Bind action observation_id to the current observation. ')
            + ('Physics remains paused during inference. ' if config.get('decision_paused') else
               'Simulation runs in real time during inference. ') +
            'Verify inputs using the next observation. '
            'Tools are the entire capability surface; no filesystem, hidden judge, or chart access. '
        ) + (config.get('timing_instruction') or INSTRUCTION)
        if scheme not in ('legacy', 'vista_gui'):
            system += eval_schemes.instruction(scheme)
        elif scheme == 'vista_gui':
            system += (
            'Each API request uses a fresh context: the current screenshot, your GUIDE and WORKING notes, '
            'and the last 8 tool receipts. Earlier private reasoning is not carried forward. '
            'VISTA archives every delivered screenshot. Use event/moment/view references shown with images '
            'for inspect and read_pixels; regions use original-image pixels. '
            'history lists earlier evidence and action events. read_pixels rounds RGB to 4 bits per channel. '
            'write_guide and write_working replace the complete respective note; keep durable facts '
            '(e.g. lane positions, scroll speed, timing offsets) in GUIDE and the current plan in WORKING. '
            'Memory and inspection tools advance no game time but use one request each. '
            'No structured game state is supplied. ')
        else:
            system += ((
            'VISTA archives supplied visual evidence. Use event/moment/view references shown with images '
            'for inspect and read_pixels; regions use original-image pixels. '
            'history contains evidence and action events, not just game turns. '
            'read_pixels rounds RGB to 4 bits per channel. '
            'write_guide and write_working replace the complete respective note. '
            'Each API request uses a fresh context; retain useful knowledge in these notes and retrieve '
            'older visual evidence as needed. Tool inspection results describe the selected historical '
            'image. '
        ) + PUBLIC_PLAN_INSTRUCTION if config['memory'] else 'Memory tools are disabled in this experimental variant. ')
        profile = AgentProfile(
            'gamebench-vista-api-v1', names,
            PromptBundle(system=system, initial='Play the task using the supplied observation.',
                         step='Continue from the fresh observation and previous tool result.'),
            SessionPolicy(context=ContextMode.FRESH),
        )
        experiment = Experiment(
            benchmark='gamebench-native', benchmark_revision=VERSION,
            protocol='native-decision-pause-v1' if config.get('decision_paused') else 'native-realtime-model-observation-timing-v1', profile=profile,
            backend='api', model=config['model'], effort=config['effort'],
            presentation={'coordinates': 'source_pixels', 'speed': 1,
                          'structured_state': config['structured'], 'evaluation_scheme':scheme,
                          'async_input': config['async_input'], 'observation_delay_ms_max': 5000},
            # The parent runner caps model calls; a failed provider request still opens a segment
            # here, so segments get headroom instead of ending the episode one call early.
            budgets={'tool_calls': config['max_calls'], 'backend_segments': 2 * config['max_calls'],
                     'final_answers': 0}, evaluator='host-private-native-judge',
        )
        self.runtime = TaskRuntime(self.session, experiment, artifact_dir=Path(config['artifact_dir']),
                                   context_factory=TimedTaskContext)
        self.pending_images = ()
        self.index = 0
        self.config = config

    def prepare(self, observation):
        runtime = self.runtime
        runtime.acknowledge()
        runtime.fresh_context(f'api-{self.index}')
        phase = Phase.INITIAL if self.index == 0 else Phase.STEP
        public = observation['public']
        task_input = runtime.prepare_input(phase, public_text=json.dumps(public, ensure_ascii=False),
                                           observation=bundle(observation), context_key=f'api-{self.index}')
        runtime.begin_turn(task_input)
        task_input = runtime.present_input(task_input)
        self.index += 1
        notes = {}
        if self.config['memory']:
            for name in ('guide', 'working'):
                path = getattr(runtime.context, name + '_path')
                notes[name] = path.read_text(encoding='utf-8') if path.exists() else ''
        images, self.pending_images = self.pending_images, ()
        return {
            'system': runtime.experiment.profile.prompts.system,
            'phase_prompt': runtime.experiment.profile.prompts.for_phase(phase),
            'notes': notes, 'labels': list(task_input.image_labels), 'inspection_images': images,
            'tools': [{'type': 'function', 'function': {
                'name': item['name'], 'description': item['description'],
                'parameters': item['inputSchema']}} for item in runtime.tools()],
            'usage': runtime.usage,
        }

    def execute(self, request):
        execution = self.runtime.execute(request['name'], request['arguments'], request['call_id'])
        self.pending_images = execution.images
        text = execution.text
        if not execution.success and text == 'Invalid tool arguments.':
            # Keep upstream rejection/accounting, but expose the actual public
            # schema violation so the next fresh context can repair the call.
            schema = next((item['inputSchema'] for item in self.runtime.tools()
                           if item['name'] == request['name']), None)
            if schema is not None:
                errors = Draft202012Validator(schema).iter_errors(request['arguments'])
                details = []
                for error in islice(errors, 3):
                    field = '/'.join(map(str, error.absolute_path)) or 'arguments'
                    details.append(field + ': ' + error.message[:400])
                if details:
                    text += ' ' + '; '.join(details) + '. No action was executed.'
        return {'text': text, 'success': execution.success,
                'status': self.runtime.status.value, 'failure': self.runtime.failure,
                'usage': self.runtime.usage, 'inspection_image_count': len(execution.images)}

    def close(self):
        self.runtime.close()
        return {'status': self.runtime.status.value, 'usage': self.runtime.usage}


def main():
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError('The pinned VISTA runtime requires Python 3.12')
    from importlib.metadata import version
    send({'kind': 'ready', 'python': sys.version.split()[0], 'runtime': TaskRuntime.__module__,
          'dependencies': {name: version(name) for name in ('Pillow', 'jsonschema', 'referencing')}})
    harness = None
    try:
        while True:
            request = receive()
            try:
                if request['method'] == 'prepare':
                    if harness is None:
                        harness = APIHarness(request['config'], request['observation'])
                    result = harness.prepare(request['observation'])
                elif request['method'] == 'execute':
                    result = harness.execute(request)
                elif request['method'] == 'close':
                    result = harness.close() if harness else {}
                    send({'kind': 'result', 'result': result})
                    return
                else:
                    raise ValueError('Unknown RPC method')
                send({'kind': 'result', 'result': result})
            except Exception as exc:
                import traceback
                traceback.print_exc(file=sys.stderr)
                send({'kind': 'error', 'error': f'{type(exc).__name__}: {exc}'})
                return
    except EOFError:
        pass
    finally:
        if harness:
            harness.close()


if __name__ == '__main__':
    main()
