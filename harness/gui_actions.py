"""Game-specific physical actions, compiled without consulting game state."""
from dataclasses import dataclass
import math
import string

from .contracts import fields, tool
from .native.frame_math import simulation_frame_ceil

VERSION = 'physical-actions-v4'
COMMON = ('wait', 'release_all')
PROFILES = {
    'baba_is_you': ('press_key',),
    'overcooked2': ('press_key', 'hold_keys', 'key_sequence'),
    'art_of_rally': ('hold_keys',),
    'spire': ('click', 'drag', 'hover', 'scroll', 'press_key'),
    'into_the_breach': ('click', 'hover', 'press_key', 'hold_keys'),
    'kingdom_rush_frontiers': ('click', 'hover', 'press_key'),
    'terraria': ('press_key', 'hold_keys', 'click', 'drag', 'hover', 'scroll', 'hold_mouse', 'type_text'),
    'portal': ('press_key', 'hold_keys', 'move_mouse_relative', 'click_button', 'fps_input'),
    'osu': ('press_key', 'key_sequence'),
}
ALIASES = {'up':'Up', 'down':'Down', 'left':'Left', 'right':'Right', 'enter':'Return',
           'escape':'Escape', 'tab':'Tab', 'backspace':'BackSpace', 'delete':'Delete',
           'shift':'Shift_L', 'ctrl':'Control_L', 'alt':'Alt_L', 'home':'Home', 'end':'End'}
KEYS = {
    'baba_is_you': ['up','down','left','right','space','z','r'],
    'overcooked2': ['w','a','s','d','space','ctrl','alt','shift'],
    'art_of_rally': ['up','down','left','right','space'],
    'spire': ['escape','enter','space',*'1234567890','e'],
    'into_the_breach': [*'123qwer','space','enter','tab','z','x','ctrl','shift','up','down','left','right'],
    'kingdom_rush_frontiers': ['escape','space','1','2','3'],
    'terraria': [*string.ascii_lowercase,*string.digits,'space','escape','enter','backspace','delete','tab',
                 'shift','ctrl','alt','up','down','left','right','home','end','minus','equal','comma','period','slash','apostrophe'],
    'portal': ['w','a','s','d','space','ctrl','e','enter'],
    'osu': ['escape'],
}
LANES = ['s','d','f','space','j','k','l']
BUTTONS = {'left':1, 'right':3}
OBJECTIVES = {
    'baba_is_you': 'Solve the original puzzle using its visible word rules. Undo and same-puzzle restart follow the task rules.',
    'overcooked2': 'Prepare and deliver visible orders in one original round, switching between the two chefs. No restart.',
    'art_of_rally': 'Drive the original car through the registered stage. No restart or camera changes.',
    'spire': 'Play the registered original run, choosing cards, targets, paths and rewards yourself. No restart or save reload.',
    'into_the_breach': 'Complete the registered original battle through the visible interface. Native reset-turn is allowed; do not restart or abandon the mission.',
    'kingdom_rush_frontiers': 'Defend the original stage using the visible tower, hero, spell and wave controls.',
    'terraria': 'Complete the registered original Terraria task using the native world and menus.',
    'portal': 'Complete the registered original chamber using its native equipment. Verify movement and portal placement from screenshots.',
    'osu': 'Play the original 7-key chart at native speed using only visible notes. Judge chords and hold tails yourself.',
}
GUIDES = {
    'baba_is_you': 'press_key(actions) executes an ordered list of {key, repeat} actions; repeat defaults to 1 for each item. Example: {"actions":[{"key":"right","repeat":2},{"key":"up"},{"key":"z"}]}. At most 50 total taps after expanding repeats. Arrows move, z undoes, r requests restart, and space confirms the selected menu option or waits one puzzle turn. Each tap holds 2 frames then releases for 4 frames (100 ms at 60 Hz). Only the final screenshot is returned; there is no intermediate feedback or automatic branching. Repeated arrows are attempts, not guaranteed cells travelled: walls and word rules still apply. The restart menu initially selects NO; use down then space for YES, and wait for the original transition animation if needed. wait only advances animation time. Both tracks share this physical tool, with no pathfinding or retries.',
    'overcooked2': 'WASD moves; space picks up/drops; ctrl chops, washes or throws according to native context; alt dashes; shift switches chefs. Use hold_keys for sustained work or movement with dash. key_sequence chains several steps in one action, e.g. walk to a counter, tap space to pick up, walk back, tap space to drop: {"segments":[{"keys":["a"],"duration_ms":600},{"keys":["space"],"duration_ms":50},{"keys":[],"duration_ms":50},{"keys":["d"],"duration_ms":600},{"keys":["space"],"duration_ms":50}]}. Separate repeated taps of the same key with a [] segment. Inspect the next screenshot to check the result.',
    'art_of_rally': 'up accelerates, down brakes/reverses, left/right steer, space is handbrake. Combine throttle and steering in hold_keys. Keys release after the requested hold and one confirmation frame.',
    'spire': 'Drag a visible hand card to the target or play area. Click menus, rewards, map and End Turn. Hover for native tooltips; scroll lists. Coordinates are full screenshot pixels.',
    'into_the_breach': 'Click mechs, tiles, weapons and attack targets. Right click cancels targeting. Hover for native tooltips. space ends a turn (confirmation may appear); r repairs. Handle confirmation through visible controls.',
    'kingdom_rush_frontiers': 'Click a tower site and its native menus to build/upgrade/sell. Select hero or spell then click a destination. Click wave icons to send waves. escape opens the pause menu or cancels selection.',
    'terraria': 'a/d move; space jumps/flies; s drops; e grapples; digits select hotbar; h heals; b buffs; r mounts; escape opens inventory; m/tab control map. shift selects contextual tool; ctrl toggles smart cursor. Left mouse uses the item; right mouse interacts. hold_mouse can aim and use an item while moving. type_text types into the currently focused native field; it never focuses or submits for you.',
    'portal': 'WASD moves, space jumps, ctrl crouches, e picks up/drops. move_mouse_relative uses raw mouse counts: positive dx right, positive dy down, 0.066 degrees/count, each axis -4096..4096. click_button fires at the CURRENT crosshair (left blue/right orange). fps_input combines movement, a one-time relative turn and held firing. enter reloads only after death, preserving task time/deaths.',
    'osu': 'Seven lanes left to right: s d f space j k l. key_sequence lists full held-key sets and durations in order; [] releases. Use multiple keys for chords. keep_held=true preserves the last set across the screenshot; include those keys in the next first segment to continue a long note without retriggering. The current screenshot is already returned after every action; wait/release_all release held keys. Same-lane repeated notes need a release interval. escape uses the original pause menu or skips the visible outro prompt.',
}


def names(game):
    return (*COMMON, *PROFILES[game])


def num(lo, hi, integer=False):
    return {'type':'integer' if integer else 'number', 'minimum':lo, 'maximum':hi}


def array(items, minimum=0, maximum=128, unique=False):
    return {'type':'array','items':items,'minItems':minimum,'maxItems':maximum,**({'uniqueItems':True} if unique else {})}


def enum(values):
    return {'type':'string','enum':list(values)}


def object_schema(properties, required):
    return {'type':'object','properties':properties,'required':list(required),'additionalProperties':False}


def tools(game, hz=60):
    # Holds include a separately acknowledged release frame inside the 5s limit.
    maximum_hold = (5*hz-1)*1000/hz
    duration = {**num(0,maximum_hold),'exclusiveMinimum':0,
                'description':'Milliseconds held, rounded up to native frames; one extra release frame is counted. Total action at most 5000 ms.'}
    xy={'x':num(0,1279,True),'y':num(0,719,True)}
    keys=array(enum(KEYS[game]),1,32,True)
    mods={'modifiers':array(enum(['shift','ctrl']),0,2,True)} if game=='terraria' else {}
    mouse={'button':{**enum(BUTTONS),'default':'left'}}
    defs={
        'wait': ('Release inputs, wait for the specified game time, then screenshot.',{'duration_ms':{**num(0,5000),'exclusiveMinimum':0}},['duration_ms']),
        'release_all': ('Release all keys and mouse buttons while paused, without advancing simulation; return the current screenshot.',{},[]),
        'press_key': ('Press and release one physical key (50 ms hold plus one release frame), then screenshot.',{'key':enum(KEYS[game])},['key']),
        'hold_keys': ('Hold the specified keys together, then release and screenshot.',{'keys':keys,'duration_ms':duration},['keys','duration_ms']),
        'click': ('Click the explicit screenshot pixel (50 ms press, 50 ms released), then screenshot.',{**xy,**mouse,**mods},['x','y']),
        'drag': ('Drag along a fixed straight line between explicit pixels, then release and screenshot.',
                 {**{k:num(0,1279 if k.endswith('x') else 719,True) for k in ('from_x','from_y','to_x','to_y')},
                  'duration_ms':{**duration,'minimum':50,'default':300},**mouse,**mods},['from_x','from_y','to_x','to_y']),
        'hover': ('Move to an explicit pixel and wait for native tooltips, then screenshot.',{**xy,'duration_ms':{**num(1,5000),'default':100}},['x','y']),
        'scroll': ('Scroll at the explicit pixel (100 ms settling), then screenshot.',{**xy,'direction':enum(['up','down']),'notches':{**num(1,10,True),'default':1}},['x','y','direction']),
        'hold_mouse': ('Aim at the explicit pixel, hold a mouse button and optional simultaneous keys, then release and screenshot.',
                       {**xy,'button':enum(BUTTONS),'duration_ms':duration,'keys':array(enum(KEYS[game]),0,32,True)},['x','y','button','duration_ms']),
        'type_text': ('Type into the currently focused native field with physical key presses. ASCII only; no focus, paste or submit. Each character uses 2 press frames and 1 release frame.',
                      {'text':{'type':'string','minLength':1,'maxLength':min(128,5*hz//3)}},['text']),
        'move_mouse_relative': ('Apply raw relative mouse motion once, advance one frame, then screenshot. Positive dx right, dy down.',
                                {'dx':num(-4096,4096,True),'dy':num(-4096,4096,True)},['dx','dy']),
        'click_button': ('Click at the current crosshair (50 ms press, 50 ms released), then screenshot.',{'button':enum(BUTTONS)},['button']),
        'fps_input': ('Hold keys and optionally a fire button; apply mouse_delta once at the start. Release after duration_ms and screenshot.',
                      {'keys':array(enum(KEYS[game]),0,32,True),'duration_ms':duration,
                       'mouse_delta':object_schema({'dx':num(-4096,4096,True),'dy':num(-4096,4096,True)},['dx','dy']),
                       'button':{**enum(['none',*BUTTONS]),'default':'none'}},['keys','duration_ms']),
        'key_sequence': ('Execute sequential full held-key sets. Duration boundaries round up to native frames. No automatic note detection. Optional keep_held preserves the last set across the screenshot.',
                         {'segments':array(object_schema({'keys':array(enum(LANES),0,7,True),
                                          'duration_ms':{**num(0,5000),'exclusiveMinimum':0}},['keys','duration_ms']),1,128),
                          'keep_held':{'type':'boolean','default':False}},['segments']),
    }
    if game=='overcooked2':
        # Open-loop macro: one screenshot after the whole sequence; all keys release at the end.
        defs['key_sequence']=(
            'Execute sequential full held-key sets in order, then release all keys and return one final screenshot. '
            'Each segment holds exactly its keys ([] = all released) for duration_ms; boundaries round up to native frames. '
            'Total including one release frame at most 5000 ms. No intermediate screenshots or automatic retries.',
            {'segments':array(object_schema({'keys':array(enum(KEYS[game]),0,8,True),
                             'duration_ms':{**num(0,5000),'exclusiveMinimum':0}},['keys','duration_ms']),1,64)},['segments'])
    if game=='baba_is_you':
        defs['press_key']=(
            'Execute actions in order, repeating each key repeat times (default 1), then return one final screenshot. At most 50 total taps across all actions. Arrows move, z undoes, r requests restart, space confirms a menu or waits a puzzle turn. Each tap is 2 press frames and 4 released frames; no intermediate feedback or state-based retries.',
            {'actions':{**array(object_schema({'key':enum(KEYS[game]),
                'repeat':{**num(1,50,True),'default':1}},['key']),1,50),
                'description':'Ordered key actions, not simultaneous keys. Sum of repeat values (default 1 each) must not exceed 50.'}},['actions'])
    return [tool(name,defs[name][0],{'observation_id':{'type':'string'},**defs[name][1]},
                 ['observation_id',*defs[name][2]]) for name in names(game)]


def validate(value, schema, path='arguments'):
    """Validate the exposed schema before compiling any input, including nested fields."""
    typ=schema['type']
    matches={'object':isinstance(value,dict),'array':isinstance(value,list),'string':isinstance(value,str),
             'boolean':type(value) is bool,'integer':type(value) is int,
             'number':type(value) in (int,float)}
    if not matches[typ]:raise ValueError(f'{path} must be {typ}')
    if 'enum' in schema and value not in schema['enum']:raise ValueError(f'{path} must be one of {schema["enum"]}')
    if typ=='object':
        fields(value,schema['required'],set(schema['properties'])-set(schema['required']))
        for k,v in value.items():validate(v,schema['properties'][k],path+'.'+k)
    elif typ=='array':
        if not schema['minItems']<=len(value)<=schema['maxItems']:raise ValueError(f'{path} has invalid length')
        for i,v in enumerate(value):validate(v,schema['items'],f'{path}[{i}]')
        if schema.get('uniqueItems') and len(set(value))!=len(value):raise ValueError(f'{path} has duplicate values')
    elif typ in ('integer','number'):
        if not math.isfinite(value) or value<schema['minimum'] or value>schema['maximum']:raise ValueError(f'{path} outside [{schema["minimum"]}, {schema["maximum"]}]')
        if 'exclusiveMinimum' in schema and value<=schema['exclusiveMinimum']:raise ValueError(f'{path} must be positive')
    elif typ=='string' and 'minLength' in schema:
        if not schema['minLength']<=len(value)<=schema['maxLength']:raise ValueError(f'{path} has invalid length')


@dataclass
class Plan:
    frames: int
    events: list
    requested_ms: float
    keep_held: bool = False

    def public_trace(self, hz):
        return {'protocol':VERSION,'hz':hz,'frames':self.frames,'requested_ms':self.requested_ms,
                'keep_held':self.keep_held,'events':[{'frame':tick,**event} for tick,event in self.events]}


def physical_keys(keys):
    return [ALIASES.get(k,k) for k in keys]


def text_keys(char):
    if char in string.ascii_letters:return [*(['Shift_L'] if char.isupper() else []),char.lower()]
    if char in string.digits:return [char]
    base={' ':'space','-':'minus','=':'equal',',':'comma','.':'period','/':'slash',"'":'apostrophe'}
    shifted=dict(zip('!@#$%^&*()','1234567890'));shifted.update({'_':'minus','+':'equal','<':'comma','>':'period','?':'slash','"':'apostrophe'})
    if char in base:return [base[char]]
    if char in shifted:return ['Shift_L',shifted[char]]
    raise ValueError(f'Unsupported physical text character: {char!r}; use mapped ASCII letters, digits, spaces or punctuation')


def compile_action(game, name, args, hz=60):
    definitions={t['function']['name']:t['function']['parameters'] for t in tools(game,hz)}
    if name not in definitions:raise ValueError('Tool unavailable for this game')
    validate(args,definitions[name])
    frame=lambda ms:simulation_frame_ceil(ms,hz)
    state=lambda keys=(),buttons=(),**extra:{'keys':list(keys),'buttons':list(buttons),**extra}
    duration=args.get('duration_ms',0)
    events=[];total=0;keep=False
    if name in ('wait','release_all'):
        total=frame(duration) if name=='wait' else 0;events=[(0,state())]
    elif game=='baba_is_you' and name=='press_key':
        count=sum(action.get('repeat',1) for action in args['actions'])
        if count>50:raise ValueError('actions must contain at most 50 total key taps after expanding repeat')
        keys=[physical_keys([action['key']])[0] for action in args['actions']
              for _ in range(action.get('repeat',1))]
        interval=frame(100);pressed=frame(1000/30)
        events=[event for i,key in enumerate(keys) for event in
                ((i*interval,state([key])),(i*interval+pressed,state()))]
        total=count*interval;duration=count*100
    elif name=='key_sequence':
        elapsed=0;previous=-1
        for segment in args['segments']:
            tick=frame(elapsed)
            if tick<=previous:raise ValueError(f'Segments must occupy distinct 1/{hz}-second frames; use longer durations')
            events.append((tick,state(physical_keys(segment['keys']))));previous=tick;elapsed+=segment['duration_ms']
        total=frame(elapsed)
        if total<=previous:raise ValueError('Final segment must occupy at least one native frame')
        duration=elapsed;keep=args.get('keep_held',False)
        if not keep:events.append((total,state()));total+=1
    elif name=='type_text':
        characters=[text_keys(c) for c in args['text']]
        for keys in characters:
            events.extend([(total,state(keys)),(total+2,state())]);total+=3
        duration=total*1000/hz
    elif name=='move_mouse_relative':
        total=1;events=[(0,state(relative=(args['dx'],args['dy'])))];duration=1000/hz
    elif name in ('hover','scroll'):
        duration=args.get('duration_ms',100);total=frame(duration)
        extra={'xy':(args['x'],args['y'])}
        if name=='scroll':extra['wheel']=args.get('notches',1)*(1 if args['direction']=='down' else -1)
        events=[(0,state(**extra))]
    elif name=='drag':
        duration=args.get('duration_ms',300);held=frame(duration);total=held+1
        keys=physical_keys(args.get('modifiers',[]));buttons=[BUTTONS[args.get('button','left')]]
        # The release occurs at the endpoint. No input depends on a game object.
        for i in range(held+1):
            xy=tuple(round(args['from_'+axis]+(args['to_'+axis]-args['from_'+axis])*i/held) for axis in ('x','y'))
            events.append((i,state(keys if i<held else (),buttons if i<held else (),xy=xy)))
    else:
        keys=physical_keys(args.get('keys',[]));buttons=[];extra={}
        if name=='press_key':keys=physical_keys([args['key']]);duration=50
        if name in ('click','click_button'):
            duration=100;held=frame(50);total=held+frame(50)
            keys=physical_keys(args.get('modifiers',[]))
        else:held=frame(duration);total=held+1
        if name in ('click','click_button','hold_mouse'):buttons=[BUTTONS[args.get('button','left')]]
        if name in ('click','hold_mouse'):extra['xy']=(args['x'],args['y'])
        if name=='fps_input':
            if args.get('button','none')!='none':buttons=[BUTTONS[args['button']]]
            if 'mouse_delta' in args:extra['relative']=(args['mouse_delta']['dx'],args['mouse_delta']['dy'])
        events=[(0,state(keys,buttons,**extra)),(held,state())]
    if total>5*hz:raise ValueError('Action including release confirmation exceeds 5000 ms; shorten its duration')
    return Plan(total,events,duration,keep)


def instructions(game):
    return ('Use only the listed tools. Each physical action returns one current screenshot. '
            'Ordinary presses/holds/clicks release automatically. Duration is game time; inference advances none. '
            'Holds add one counted release-confirmation frame; the total limit is 5000 ms. '
            'No observe tool is needed: every action already returns the current screenshot. release_all releases without advancing; wait releases inputs before waiting. '
            'Choose all coordinates and keys yourself; there is no navigation or automatic target selection. '
            + GUIDES[game])
