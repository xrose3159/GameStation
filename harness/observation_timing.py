"""Model-selected observation cadence, independent of native input deadlines."""
import copy
from .contracts import number

CONTRACT = {
    'version': 'model-observation-timing-v1',
    'parameter': 'observe_after_ms',
    'observation_tool': 'observe',
    'maximum_ms': 5000,
    'reference': 'successful_tool_completion_monotonic',
    'input_plan_reference': {'osu':'observation_timestamp'},
    'simulation_paused': False,
}
INSTRUCTION = (
    'Choose observe_after_ms (0..5000) on every tool. '
    'It schedules the next screenshot/request AFTER the tool returns; 0 requests a fresh frame immediately. '
    'Queued input plans keep running while waiting. Observation delay neither extends nor shifts them. '
    'Use observe(observe_after_ms) to request a later observation without sending new input. '
    'Game termination, errors and episode budgets interrupt a wait. '
    'For Spire, end_turn ends the actual combat turn; observe_after_ms separately controls when to look again. '
)


def with_timing(definitions):
    result = copy.deepcopy(definitions)
    for definition in result:
        fn = definition['function']
        parameters = fn['parameters']
        parameters['properties']['observe_after_ms'] = {
            'type': 'number', 'minimum': 0, 'maximum': 5000,
            'description': 'Wait this many real milliseconds after this tool returns before taking the next observation. '
                           'Independent of input plan duration; 0 means as soon as a fresh frame is available.',
        }
        parameters['required'].append('observe_after_ms')
    return result


def split_timing(arguments):
    """Validate BEFORE any action, note write, cancellation or crop is executed."""
    if not isinstance(arguments, dict) or 'observe_after_ms' not in arguments:
        raise ValueError('Every tool requires observe_after_ms (0..5000)')
    delay = number(arguments['observe_after_ms'], 0, 5000, 'observe_after_ms')
    return {k:v for k,v in arguments.items() if k != 'observe_after_ms'}, delay
