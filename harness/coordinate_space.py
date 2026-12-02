"""Optional per-model coordinate scale for models trained on normalized screen positions.

A model profile opts in with "coordinate_space": "normalized_1000". Without that field
apply() returns the runner class unchanged, so every other model keeps the pixel tools.
Only the model-facing scale changes: the same physical pixels reach the game, tools.jsonl
keeps the model's arguments and physical_input keeps the executed pixels for replay.
"""
import copy
import json
import re

from .contracts import number
from .handbooks import agent_instructions

NORMALIZED = 'normalized_1000'
SCALE = 1000
PIXEL_LIMITS = (1279, 719)
INSTRUCTION = ('COORDINATES: every x/y tool argument uses a normalized 0-1000 scale over the full screenshot, '
               'whatever its pixel size: (0,0) is the top-left corner and (1000,1000) the bottom-right corner. ')
PROMPT_WORDING = ((re.compile(r'Coordinates are full screenshot pixels\.'), 'Coordinates are normalized 0-1000.'),
                  (re.compile(r'Aim in 1280x720 screenshot pixels\.'), 'Aim in normalized 0-1000 coordinates.'))
TOOL_WORDING = re.compile(r'explicit (?:screenshot )?pixels?')


def pixel_limits(definition):
    """Pixel-coordinate arguments of one tool definition, with their pixel maximum."""
    properties = definition['function']['parameters']['properties']
    return {key: schema['maximum'] for key, schema in properties.items()
            if schema.get('type') == 'integer' and schema.get('maximum') in PIXEL_LIMITS}


def to_pixels(arguments, limits):
    """Model arguments with each normalized coordinate replaced by its screenshot pixel."""
    converted = dict(arguments)
    for key, maximum in limits.items():
        if key not in converted:
            continue
        value = number(converted[key], 0, SCALE, key)
        if type(value) is not int:
            raise ValueError(f'{key} must be an integer in [0, {SCALE}]')
        converted[key] = round(value*maximum/SCALE)
    return converted


class NormalizedCoordinates:
    def public_coordinate_tools(self, definitions):
        definitions = copy.deepcopy(definitions)
        for item in definitions:
            limits = pixel_limits(item)
            if not limits:
                continue
            function = item['function']
            function['description'] = TOOL_WORDING.sub('explicit normalized screen position', function['description'])
            properties = function['parameters']['properties']
            # Tools share one x/y schema object, so each tool gets its own copy.
            for key in limits:
                properties[key] = {**properties[key], 'maximum': SCALE,
                                   'description': 'Normalized 0-1000 over the full screenshot.'}
        return definitions

    def tools(self):
        return self.public_coordinate_tools(super().tools())

    def dispatch(self, name, args, observation):
        limits = next((pixel_limits(t) for t in super().tools() if t['function']['name'] == name), {})
        return super().dispatch(name, to_pixels(args, limits) if isinstance(args, dict) else args, observation)

    def public_note_instruction(self):
        uses_coordinates = any(pixel_limits(t) for t in super().tools())
        return super().public_note_instruction()+(INSTRUCTION if uses_coordinates else '')

    def after_episode_start(self):
        super().after_episode_start()
        # Freeze the task prompt now so it cannot state the pixel scale beside the normalized one.
        agent_instructions(self.adapter, observation_binding=self.observation_binding)
        frozen = getattr(self.adapter, '_frozen_agent_instructions', None)
        if frozen is not None and any(pixel_limits(t) for t in super().tools()):
            for pattern, wording in PROMPT_WORDING:
                frozen = pattern.sub(wording, frozen)
            self.adapter._frozen_agent_instructions = frozen

    def backend_metadata(self):
        return {**super().backend_metadata(),
                'coordinate_space': {'model': NORMALIZED, 'executed': 'screenshot pixels', 'scale': SCALE}}


def apply(runner_class, profile_path, scheme):
    """Add the profile's coordinate scale to runner_class; unchanged when it declares none."""
    space = json.loads(profile_path.read_text()).get('coordinate_space') if profile_path else None
    if space is None:
        return runner_class
    if space != NORMALIZED:
        raise ValueError('Unsupported coordinate_space: '+str(space))
    if scheme != 'pure_gui':
        raise ValueError('coordinate_space requires pure_gui')
    return type('Normalized'+runner_class.__name__, (NormalizedCoordinates, runner_class), {})
