from __future__ import annotations

from dataclasses import dataclass, field
import copy
import hashlib
import io
import time

from PIL import Image


def encode(image, format='PNG'):
    buffer = io.BytesIO()
    image.save(buffer, format=format, **({'compress_level':1} if format=='PNG' else {}))
    return buffer.getvalue()


@dataclass(frozen=True)
class Frame:
    id: str
    captured_at: float
    image: Image.Image = field(repr=False, compare=False)
    source: str = 'screen'
    derived_from: tuple[str, ...] = ()
    origin: tuple[int, int] = (0, 0)

    def metadata(self):
        return {'id': self.id, 'captured_at': self.captured_at,
                'width': self.image.width, 'height': self.image.height,
                'source': self.source, 'derived_from': list(self.derived_from),
                'origin': list(self.origin)}


@dataclass(frozen=True)
class Observation:
    id: str
    game: str
    scene: str
    observed_at: float
    state_at: float
    state: dict
    frames: tuple[Frame, ...]
    terminal: bool = False

    def public(self):
        return {'observation_id': self.id, 'game': self.game, 'scene': self.scene,
                'observed_at': self.observed_at, 'state_sampled_at': self.state_at,
                'frame_state_skew_ms': [(f.captured_at - self.state_at) * 1000 for f in self.frames],
                'state': copy.deepcopy(self.state), 'frames': [f.metadata() for f in self.frames],
                'terminal': self.terminal}


def scene_id(value):
    import json
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]


def tool(name, description, properties=None, required=None):
    properties = properties or {}
    return {'type': 'function', 'function': {'name': name, 'description': description,
            'parameters': {'type': 'object', 'properties': properties,
                           'required': list(properties) if required is None else required,
                           'additionalProperties': False}}}


def fields(args, required, optional=()):
    if not isinstance(args, dict):
        raise ValueError('Tool arguments must be an object')
    missing = set(required) - set(args)
    unexpected = set(args) - set(required) - set(optional)
    if missing or unexpected:
        details = []
        if missing:
            details.append('missing required fields: ' + ', '.join(sorted(missing)))
        if unexpected:
            details.append('unexpected fields: ' + ', '.join(sorted(unexpected)))
        raise ValueError('Invalid tool arguments; ' + '; '.join(details))


_DECIMAL = None


def numeric_string(value):
    """Exact JSON-number text such as "0.6" -> number; anything else unchanged."""
    global _DECIMAL
    import re
    _DECIMAL = _DECIMAL or re.compile(r'-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?')
    if type(value) is str and _DECIMAL.fullmatch(value):
        number_value = float(value)
        return int(number_value) if number_value.is_integer() and '.' not in value and 'e' not in value.lower() else number_value
    return value


def number(value, lower, upper, name):
    import json, math
    if type(value) not in (int, float):
        # Name the type error: a quoted number otherwise reads as out of range.
        raise ValueError(f'{name} must be a JSON number in [{lower}, {upper}], not {type(value).__name__} {json.dumps(value)[:40]}')
    if not math.isfinite(value) or not lower <= value <= upper:
        raise ValueError(f'{name} must be in [{lower}, {upper}]')
    return value
