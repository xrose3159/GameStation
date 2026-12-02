"""Native task definition. Private judge state never belongs in observations."""
from __future__ import annotations

import json
from pathlib import Path
import re
import time

from . import PROTOCOL
from .session import write_json
from .tasks import FULL_RUN_PROTOCOL, GRADIENT_PROTOCOL, task_spec

OBJECTIVE = '''Play the original Slay the Spire as the Ironclad at Ascension 0.
Your goal is to defeat the Act 1 boss while staying alive. The game starts at the
Act 1 map in a fresh profile; tutorials and the initial unlock pool are enabled.
Use only the supplied screenshots and physical mouse/keyboard tools. Read the
actual cards, enemy intents, tooltips and menus on screen. Hover to inspect.
You can drag a card to a target, or click a card then its target. Click End Turn
when done. Choose map nodes, rewards, events, shops and rest options yourself.
Scroll on the map to see other floors. Dismiss tutorial pages when needed.
Coordinates are absolute pixels in a 1280 x 720 screenshot, origin top left.
Issue exactly ONE tool call per response. Inputs report delivery, not whether a
card was playable or a click achieved your intention; verify in the next image.
The game is turn based but animations continue in wall time. Wait if necessary.
There is no shell, filesystem access, game-state API or automatic combat tool.
'''


def objective(protocol=PROTOCOL, character='IRONCLAD', ascension=20):
    task = task_spec(protocol, character, ascension)
    if protocol == GRADIENT_PROTOCOL:
        name={'IRONCLAD':'Ironclad','THE_SILENT':'Silent','DEFECT':'Defect','WATCHER':'Watcher'}[character]
        bosses='both consecutive Act 3 bosses' if ascension==20 else 'the Act 3 boss'
        return (f'Play the original Slay the Spire as the {name} at Ascension {ascension}. '
                f'Start at Neow before any choice and climb as far as you can in ONE run. Full victory means defeating the Act 4 Corrupt Heart after {bosses}. '
                'All card/relic unlocks and the ending are unlocked. Collect the Ruby, Emerald and Sapphire keys through normal play to enter Act 4. Three-act completion earns 70/100; defeating the Heart earns 100/100. '
                'Choose bonuses, combat actions, routes, cards and rewards yourself. Do not abandon, restart, reload or change difficulty. '
                'Use only the supplied observations and physical GUI tools; death ends this attempt.')
    if protocol != FULL_RUN_PROTOCOL:
        return OBJECTIVE
    return OBJECTIVE.replace(
        'as the Ironclad at Ascension 0.', 'as the Ironclad at Ascension 20 (maximum difficulty).'
    ).replace(
        'Your goal is to defeat the Act 1 boss while staying alive. The game starts at the\n'
        'Act 1 map in a fresh profile; tutorials and the initial unlock pool are enabled.',
        'Start at the Act 1 Neow opening and climb as far as you can in ONE run.\n'
        'Victory means defeating BOTH consecutive Act 3 bosses while staying alive.\n'
        'Do not stop after Act 1, Act 2, or the first Act 3 boss. The Heart is not required.\n'
        'Choose your starting bonus yourself. All card/relic unlocks are available; tutorials are disabled.\n'
        'Do not abandon, restart, reload a save, or change difficulty. Death ends this attempt.'
    )


def tool_definitions():
    coord = lambda limit: {'type': 'integer', 'minimum': 0, 'maximum': limit - 1}
    xy = {'x': coord(1280), 'y': coord(720)}
    definitions = [
        ('mouse_click', 'Left click a pixel.', xy),
        ('mouse_move', 'Move/hover to inspect visible tooltips.', xy),
        ('mouse_drag', 'Hold left mouse and drag between two pixels.',
         {'x1': coord(1280), 'y1': coord(720), 'x2': coord(1280), 'y2': coord(720)}),
        ('mouse_scroll', 'Scroll at a pixel; positive delta scrolls down, negative up. Nonzero ticks.',
         {**xy, 'delta': {'type': 'integer', 'minimum': -10, 'maximum': 10, 'not': {'const': 0}}}),
        ('key_press', 'Press and release one key.', {'key': {'type': 'string', 'enum':
         ['Escape', 'Return', 'space', 'Tab', 'BackSpace', 'Left', 'Right', 'Up', 'Down'] +
         list('abcdefghijklmnopqrstuvwxyz0123456789')}}),
        ('wait', 'Wait for animations, up to 5 seconds.',
         {'seconds': {'type': 'number', 'exclusiveMinimum': 0, 'maximum': 5}}),
        ('screenshot', 'Observe again without sending input.', {}),
    ]
    return [{'type': 'function', 'function': {'name': name, 'description': description,
             'parameters': {'type': 'object', 'properties': fields,
                            'required': list(fields), 'additionalProperties': False}}}
            for name, description, fields in definitions]


def validate_seed(seed):
    seed = str(seed)
    # Canonical numeric *display* seed, not Java's underlying integer seed.
    if not re.fullmatch(r'[1-9][0-9]{0,11}', seed):
        raise ValueError('Seed must be 1–12 digits without a leading zero')
    return seed


def verify_start(state, seed, protocol=PROTOCOL, character='IRONCLAD', ascension=20):
    task = task_spec(protocol, character, ascension)
    expected = {'in_run': True, 'seed_set': True, 'seed': validate_seed(seed),
                'character': task['character'], 'ascension': task['ascension'], 'act': 1, 'floor': 0,
                'hp': 80, 'max_hp': 80, 'screen': 'MAP', 'dead': False}
    if protocol == FULL_RUN_PROTOCOL:
        expected.update(hp=68, max_hp=75, screen='NONE', room='NeowRoom',
                        ascension_mode=True, ascenders_bane=True, deck_size=11,
                        locked_cards=0, locked_relics=0)
    elif protocol == GRADIENT_PROTOCOL:
        maximum, loss, deck = {'IRONCLAD':(80,5,10),'THE_SILENT':(70,4,12),
                               'DEFECT':(75,4,10),'WATCHER':(72,4,10)}[character]
        if ascension >= 14:
            maximum -= loss
        # Original A6 uses Math.round(maxHP * .9); A10 adds Ascender's Bane.
        hp = int(maximum * .9 + .5) if ascension >= 6 else maximum
        deck += int(ascension >= 10)
        expected.update(hp=hp, max_hp=maximum, deck_size=deck, screen='NONE', room='NeowRoom',
                        ascension_mode=ascension>0, ascenders_bane=ascension>=10, locked_cards=0, locked_relics=0,
                        final_act_available=True, native_run_count=1, progress_collector='spire-room-net-hp-v4')
    for key, value in expected.items():
        if state.get(key) != value:
            raise RuntimeError(f'Opening validation failed: {key} expected {value!r}, got {state.get(key)!r}')


def outcome(state, protocol=PROTOCOL, character='IRONCLAD', ascension=20):
    task = task_spec(protocol, character, ascension)
    if not state.get('in_run'):
        return None
    if state.get('dead') or state.get('hp', 1) <= 0:
        return 'dead'
    if protocol in (FULL_RUN_PROTOCOL, GRADIENT_PROTOCOL) and state.get('act3_complete'):
        if state.get('act3_bosses_defeated', 0) != (2 if task['ascension']==20 else 1):
            raise RuntimeError('Victory evidence must include every native Act 3 boss')
    if protocol == GRADIENT_PROTOCOL and state.get('act3_complete') and not state.get('heart_defeated'):
        keys = [state.get(k) for k in ('has_ruby_key', 'has_emerald_key', 'has_sapphire_key')]
        if any(type(k) is not bool for k in keys):
            raise RuntimeError('Missing native key evidence for Act IV continuation')
        if not all(keys):
            return 'act3_only'
    if state.get(task['goal']):
        return task['goal']
    return None


def bootstrap(session, seed):
    """Verified menu-only setup. No gameplay decisions or engine mutations."""
    seed = validate_seed(seed)
    protocol = getattr(session, 'protocol', PROTOCOL)
    task = getattr(session, 'task', task_spec(protocol))
    setup = session.output / 'setup'
    setup.mkdir()
    records = []

    def perform(name, arguments):
        session.execute(name, arguments)
        frame = setup / f'{len(records):03d}.png'
        session.capture(frame)
        record = {'tool': name, 'arguments': arguments, 'screenshot': str(frame.relative_to(session.output))}
        records.append(record)
        with (setup / 'actions.jsonl').open('a') as stream:
            stream.write(json.dumps(record) + '\n')

    def wait_for(predicate, seconds=30, required=True):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            state = session.judge()
            if predicate(state):
                return state
            time.sleep(.2)
        if required:
            session.capture(setup / 'failure.png')
            raise RuntimeError('Game did not reach the expected setup screen; see setup/failure.png')
        return None

    wait_for(lambda s: s.get('menu') == 'MAIN_MENU', seconds=120)
    perform('wait', {'seconds': 2})
    def enter_menu(source, target, x, y):
        # A frame hitch can miss a physical click. Retry only while the private
        # observer confirms the same menu; never retry a gameplay choice.
        for _ in range(4):
            state = session.judge()
            if state.get('menu') == target:
                return
            if state.get('menu') != source:
                break
            perform('mouse_click', {'x': x, 'y': y})
            if wait_for(lambda s: s.get('menu') == target, seconds=3, required=False):
                return
        wait_for(lambda s: s.get('menu') == target)

    enter_menu('MAIN_MENU', 'PANEL_MENU', 104, 539)
    enter_menu('PANEL_MENU', 'CHAR_SELECT', 332, 289)
    perform('mouse_click', {'x': {'IRONCLAD':416,'THE_SILENT':565,'DEFECT':715,'WATCHER':864}[task['character']], 'y': 582})
    perform('mouse_click', {'x': 75, 'y': 667})
    for key in seed:
        perform('key_press', {'key': key})
    seed_ready = lambda s: s.get('seed_set') and s.get('seed') == seed
    # Idempotent setup confirmation can be missed while the UI is busy. Retry
    # only this menu operation, with every actual click in the setup record.
    for _ in range(3):
        perform('mouse_click', {'x': 574, 'y': 460})
        if wait_for(seed_ready, seconds=3, required=False):
            break
    wait_for(seed_ready, seconds=3)
    perform('mouse_click', {'x': 1195, 'y': 598})
    if task['opening'] == 'neow':
        state = wait_for(lambda s: s.get('in_run') and s.get('room') == 'NeowRoom')
    else:
        state = wait_for(lambda s: s.get('in_run') and s.get('screen') == 'MAP')
    # MAP becomes true before the opening camera pans down to the starting nodes.
    # Setup includes the animation, so the first charged observation is actionable.
    perform('wait', {'seconds': 5})
    perform('wait', {'seconds': 3})
    state = session.judge()
    verify_start(state, seed, protocol, task['character'], task['ascension'])
    write_json(session.output / 'private' / 'initial_judge.json', state)
    return state
