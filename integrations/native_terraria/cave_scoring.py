"""Current-state arrival and original-sign confirmation; weights come from the registered task."""
import math


def _point(value):
    if (not isinstance(value, list) or len(value) != 2
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in value)):
        raise ValueError('Invalid cave position')
    return value


def _flag(value):
    if type(value) is not bool:
        raise ValueError('Invalid cave boolean evidence')
    return value


def _id(value):
    if type(value) is not int or value < 0:
        raise ValueError('Invalid cave sign identity')
    return value


def grade(raw, contract):
    facts = raw['native_facts']
    goal = facts['cave_goal']
    anchor = contract['sign_tiles']
    target = contract['position_tiles']
    radius = contract['radius_tiles']
    if (goal['schema'] != contract['schema']
            or [goal['sign_x'], goal['sign_y']] != anchor
            or goal['text'] != contract['text'] or facts['target'] != target):
        raise ValueError('Changed registered cave goal')
    target_id = _id(goal['sign_id'])
    valid_now = _flag(goal['valid_now'])
    current = _point(facts['position_tiles'])
    connected = _arrival(goal['arrival'], current, contract)
    confirmed = False
    alive = True
    for event in raw['native_events']:
        if event['kind'] == 'death':
            confirmed = False
            alive = False
        elif event['kind'] == 'respawn':
            alive = True
        elif event['kind'] == 'cave_sign_opened':
            data = event['data']
            sign_id = _id(data['sign_id'])
            is_target = _flag(data['target_identity'])
            event_alive = _flag(data['alive'])
            position = _point(data['position_tiles'])
            if event_alive != alive:
                raise ValueError('Cave interaction disagrees with death history')
            exact = ([data['x'], data['y']] == anchor
                     and data['text'] == contract['text'] and sign_id == target_id)
            if is_target and not exact:
                raise ValueError('Contradictory native cave sign identity')
            if is_target and event_alive and math.dist(position, target) <= radius:
                confirmed = True
    arrived = connected and not raw['dead'] and raw['hp'] > 0 and math.dist(current, target) <= radius
    return arrived, (arrived and confirmed and valid_now)


def _arrival(evidence, current, contract):
    expected = contract['arrival']
    if evidence['schema'] != expected['schema']:
        raise ValueError('Changed cave arrival schema')
    if evidence['body_pixels'] != expected['body_pixels']:
        raise ValueError('Changed cave player body')
    pixels = _point(evidence['position_pixels'])
    if any(not math.isclose(p / 16, c, abs_tol=0.001) for p, c in zip(pixels, current)):
        raise ValueError('Stale cave arrival position')
    connected = _flag(evidence['connected_now'])
    path = evidence['path_pixels']
    visited = evidence['visited']
    if type(visited) is not int or not 0 <= visited <= 2500 or not isinstance(path, list):
        raise ValueError('Invalid cave connectivity search')
    if not connected:
        if path:
            raise ValueError('Disconnected cave evidence has a witness')
        return False
    if not path or len(path) > visited or _point(path[0]) != pixels:
        raise ValueError('Invalid cave arrival witness start')
    target = [v * 16 for v in contract['position_tiles']]
    previous = pixels
    for index, value in enumerate(path):
        point = _point(value)
        if math.dist(point, target) > contract['radius_tiles'] * 16 + 0.001:
            raise ValueError('Cave arrival witness leaves local region')
        if index:
            delta = [abs(v - p) for v, p in zip(point, previous)]
            if sorted(delta) != [0, expected['step_pixels']]:
                raise ValueError('Invalid cave arrival witness edge')
        previous = point
    width, height = evidence['body_pixels']
    x, y = path[-1][0] - width / 2, path[-1][1] - height / 2
    tx, ty = target
    if not (x < tx + 32 and x + width > tx and y < ty + 16 and y + height > ty - 16):
        raise ValueError('Cave arrival witness does not reach sign footprint')
    return True
