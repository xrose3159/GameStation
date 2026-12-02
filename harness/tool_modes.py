"""Two benchmark tracks: physical GUI inputs, or GUI plus game interfaces.

The game adapter still owns the private judge. Filtering happens before either
runner builds model requests, including VISTA archives and memory inspection.
"""
import math
import time
from dataclasses import replace
from .contracts import fields, number, tool
from .native.window_input import WindowInput
from .native.frame_math import simulation_frame_ceil

MODES=('gui','hybrid')
KEYS={
 'into_the_breach':['1','2','3','q','w','e','r','space','Return','Tab','z','x','Control_L','Shift_L','Up','Down','Left','Right'],
 'overcooked2':['w','a','s','d','Up','Down','Left','Right','space','Control_L','Alt_L','Shift_L','Shift_R','e'],
 'kingdom_rush_frontiers':['Escape','space','1','2','3'],
 'baba_is_you':['Up','Down','Left','Right','space','z','r'],
 'art_of_rally':['Up','Down','Left','Right','w','a','s','d','space'],
 'spire':['Escape','Return','space','1','2','3','4','5','6','7','8','9','0','e'],
 'osu':['s','d','f','space','j','k','l','Escape'],
 'terraria':list('abcdefghijklmnopqrstuvwxyz0123456789')+['space','Escape','Return','BackSpace','Delete','Tab','Shift_L','Shift_R','Control_L','Control_R','Alt_L','Up','Down','Left','Right','Home','End','minus','equal','comma','period','slash','apostrophe'],
 'portal':['w','a','s','d','space','Control_L','e','Return'],
}
BINDINGS={
 'into_the_breach':'Use the original mouse interface to deploy and select mechs, move, choose weapons, aim and confirm attacks. Right click cancels a targeting selection. Space ends the turn and can request confirmation; use the visible native buttons. R repairs the selected mech. Hover units, attacks and terrain to inspect original tooltips. The native reset-turn button is allowed once; do not abandon/restart the mission or continue the campaign. There is no automatic tactical action or access to hidden board state.',
 'overcooked2':'WASD or arrows move the selected chef. Space picks up or drops the faced item; left Alt dashes; left Ctrl chops, washes or throws (context dependent). Left/right Shift switches the controlled chef. Hold the interaction button to work. Use the visible original recipes, counters, pots, ovens and serving hatch. No automatic walking or cooking. One round only; restart/menu controls are unavailable.',
 'kingdom_rush_frontiers':'Click visible holders and tower menus to build, upgrade or sell. Click the hero portrait then a valid road to move; click the reinforcement or meteor icon then a road to cast. Click wave icons to send waves. Escape opens the native pause menu or cancels selection. All actions use the original native controls.',
 'baba_is_you':'Arrow keys move one puzzle step; space waits; z undoes; r requests restart of the same puzzle. In the restart confirmation menu, arrows select NO or YES and space activates the selected option (NO is initially selected). Restart occurs only after YES; observe the screenshot for the transition.',
 'art_of_rally':'Arrow Up accelerates, Down brakes/automatic reverse, Left/Right steer, space handbrake. No camera key or restart is supplied.',
 'spire':'Drag visible cards toward enemies or the play area using left mouse; click End Turn, map nodes, rewards, and menu buttons.',
 'osu':'Seven lanes left-to-right: s d f space j k l. Chords use multiple keys in the same event. When the original skip-outro prompt appears after all notes, Escape skips the outro and opens results. During play, Escape opens the original pause/exit menu.',
 'terraria':'A/D move, space jumps/flies, S drops, E grapples, number keys select hotbar, H heals, B uses buffs, R mounts. Escape opens inventory/crafting/housing; M opens the map, Tab cycles map modes. Shift selects a contextual tool; Control toggles smart cursor. Left mouse uses the selected item or UI; right mouse interacts. Letters, digits, space, Return and BackSpace support native crafting search and sign text. Native menus also support arrows and mouse wheel.',
 'portal':'WASD move, space jumps, left Ctrl crouches, E picks up/drops. Relative mouse dx>0 looks right and dy>0 down; fixed native sensitivity is 0.066 degrees per count (dx=320 turns right 21.12 degrees; dy=100 looks down 6.6 degrees). Each relative axis allows -4096..4096; dx=1364 turns about 90 degrees and dx=2727 about 180 degrees. Native pitch clamps to -89..89 degrees. Confirm the new screenshot after turning or portal traversal. Left/right mouse fire blue/orange portals. After death, Return reloads the fixed entrance, preserving time/deaths and pausing at entry.',
}


def relative_limits(game):
    # Portal's calibrated raw relative motion is independent of cursor bounds.
    return (4096,4096) if game=='portal' else (640,360)


def validate_events(events,game,frames,hz):
    if not isinstance(events,list) or not 1<=len(events)<=128:raise ValueError('Use 1..128 GUI events')
    result=[];previous=-1;previous_tick=-1
    for e in events:
        fields(e,('at_ms','keys','buttons'),('x','y','dx','dy','wheel'))
        at=number(e['at_ms'],0,5000,'at_ms')
        if at<=previous or (previous<0 and at!=0):raise ValueError('GUI timeline starts at 0 and strictly increases')
        tick=simulation_frame_ceil(at,hz)
        if tick<=previous_tick:
            raise ValueError(f'GUI events must occupy distinct simulation frames: at_ms={previous} and {at} both map to frame {tick} at {hz} Hz. Combine simultaneous keys/buttons into one full-state event, or separate events by at least {math.ceil(1000/hz)} ms and leave that much time after the last event before advance_ms. No input was applied.')
        if tick>=frames:raise ValueError(f'GUI event at {at} ms must fall inside advance_ms after frame rounding; use at_ms <= {math.floor((frames-1)*1000/hz)} ms for this window. Held keys may continue into the next tool; release there if needed.')
        previous=at;previous_tick=tick
        for name,allowed in [('keys',KEYS[game]),('buttons',[1,2,3])]:
            values=e[name]
            if not isinstance(values,list) or any(type(v) is not (int if name=='buttons' else str) or v not in allowed for v in values) or len(values)!=len(set(values)):raise ValueError('Invalid full '+name+' state')
        absolute='x' in e or 'y' in e;relative='dx' in e or 'dy' in e
        if absolute and relative:raise ValueError('Use absolute or relative mouse movement, not both')
        event={'keys':e['keys'],'buttons':e['buttons']}
        if absolute:
            if not {'x','y'}<=e.keys():raise ValueError('Both x and y are required')
            event['xy']=(number(e['x'],0,1279,'x'),number(e['y'],0,719,'y'))
        if relative:
            dx_limit,dy_limit=relative_limits(game)
            event['relative']=(number(e.get('dx',0),-dx_limit,dx_limit,'dx'),number(e.get('dy',0),-dy_limit,dy_limit,'dy'))
        if 'wheel' in e:
            event['wheel']=number(e['wheel'],-10,10,'wheel')
            if type(event['wheel']) is not int:raise ValueError('wheel must be integer notches')
        if any(type(v) is not int for pair in ('xy','relative') for v in event.get(pair,())):raise ValueError('Mouse coordinates must be integer pixels')
        result.append((tick,event))
    return result


class ToolModeAdapter:
    def __init__(self,inner,mode):
        if mode not in MODES:raise ValueError('Unknown tool mode')
        self.inner=inner;self.tool_mode=mode;self.game=inner.game
        self.staged_input={};self.last_source='gui' if mode=='gui' else 'semantic'
        self.minimum_advance_ms={'gui_input':1,**(getattr(inner,'minimum_advance_ms',{}) if mode=='hybrid' else {})}
        self.gui_input=None;self.cursor=(640,360)
        # Set by the runner for pure_gui/gui_harness: one current screenshot + clock only.
        self.current_frame_only=False
        self.simple_actions=False
        self.last_action_trace=None
        # Optional in-action screenshots (VISTA-Codex): sample_hook(frame) at each
        # simulation frame offset in sample_frames, strictly inside the action.
        self.sample_hook=None;self.sample_frames=()
    def __getattr__(self,name):return getattr(self.inner,name)
    def terminal(self):
        if self.inner.terminal():return True
        complete=getattr(self.inner,'evaluation_complete',None)
        return bool(complete and complete())
    @property
    def staged_input(self):return self.inner.staged_input
    @staged_input.setter
    def staged_input(self,value):self.inner.staged_input=value
    @property
    def objective(self):
        if self.simple_actions:
            from .gui_actions import OBJECTIVES
            return getattr(self,'_action_objective',OBJECTIVES[self.game])+'\n'+self.mode_instructions()
        return self.inner.objective+'\n'+self.mode_instructions()
    def mode_instructions(self):
        if self.simple_actions:
            from .gui_actions import instructions
            return ('GUI controls: '+instructions(self.game)+
                    (' Only physical GUI tools are available.' if self.tool_mode=='gui' else
                     ' Physical tools match pure_gui. Any additional game-specific tools in the supplied schema use advance_ms.'))
        text=''
        if self.tool_mode=='gui':
            text+='\nGUI CONTROL SURFACE: only screenshots, static rules, tool receipts and the public simulation clock are available. Semantic game tools mentioned in the handbook are unavailable; perform their equivalent with gui_input. '
            text+=('Each request shows exactly one current full screenshot; earlier rounds are text only. ' if self.current_frame_only else
                   'For paired images, game_clock.frame_game_interval_ms gives the simulated interval from the historical image to the current image. captured_at is wall time and must not be used to estimate game motion. ')
            text+='Do not request private state or score evidence.'
        else:
            text+='\nHYBRID TRACK: GUI inputs and the listed game-specific interfaces are both available. They share the same simulation clock, task and scoring.'
            if self.current_frame_only:text+=' Each request shows exactly one current full screenshot; earlier rounds are text only.'
        return text+'\nGUI controls: '+BINDINGS[self.game]+'\ngui_input events are full held keys/buttons (1 left, 2 middle, 3 right), starting at at_ms=0. Mouse x/y are absolute screenshot pixels; dx/dy are relative motion; wheel is signed integer notches, positive scrolls down. A click needs press then release in later events. Held inputs persist across paused boundaries; observe preserves them, cancel releases them. Never use both an interface action and GUI input in the same response.'
    @objective.setter
    def objective(self,value):
        if self.simple_actions:
            self._action_objective=value.replace('\n'+self.mode_instructions(),'');return
        self.inner.objective=value.replace('\n'+self.mode_instructions(),'')
    @property
    def last_game_clock(self):return getattr(self.inner,'last_game_clock',{})
    @last_game_clock.setter
    def last_game_clock(self,value):self.inner.last_game_clock=value
    def start(self,output,**kwargs):
        self.inner.start(output,**kwargs)
        if hasattr(self.inner,'page'):self.gui_input=None
        else:
            existing=getattr(self.inner,'input',None)
            self.gui_input=existing if isinstance(existing,WindowInput) else WindowInput(self.inner.session.connection)
        self.metadata={**self.inner.metadata,'tool_mode':self.tool_mode,'gui_input_transport':'physical keyboard/mouse','state_policy':'pixels-and-clock-only' if self.tool_mode=='gui' or (self.current_frame_only and not hasattr(self.inner,'harness_state')) else 'pixels-clock-and-game-public-state' if self.current_frame_only else 'game-specific-public-state'}
        # Initial observations and private checkpoints need the acknowledged
        # native clock even if the first several model actions are rejected.
        self.last_game_clock=self._clock()
        return self
    def tools(self):
        if self.simple_actions:
            from .gui_actions import tools
            definitions=tools(self.game,getattr(self.inner,'clock_hz',60))
            if self.tool_mode=='hybrid' and self.game!='baba_is_you':
                occupied={t['function']['name'] for t in definitions}|{'timed_keys'}
                definitions += [t for t in self.inner.tools() if not t['function']['name'].startswith('mouse_')
                                and t['function']['name'] not in occupied]
            return definitions
        dx_limit,dy_limit=relative_limits(self.game)
        hz=getattr(self.inner,'clock_hz',60)
        timing=(f'First event must be 0. This game uses {hz} Hz; offsets round UP to simulation frames. '
                'Later events must occupy distinct frames, not merely have different millisecond values. '
                f'A safe integer spacing is at least {math.ceil(1000/hz)} ms between events AND from the last event to advance_ms. '
                'For example, at_ms=[0,50,100] with advance_ms=150 is valid. '
                'Put simultaneous keys/buttons together in one full-state event. '
                'A release at at_ms=advance_ms is invalid; release earlier or in the next tool. '
                'The whole input is rejected before execution if any event violates these timing rules.')
        event={'type':'object','properties':{'at_ms':{'type':'number','minimum':0,'exclusiveMaximum':5000,'description':timing},'keys':{'type':'array','uniqueItems':True,'items':{'type':'string','enum':KEYS[self.game]}},'buttons':{'type':'array','uniqueItems':True,'items':{'type':'integer','enum':[1,2,3]}},**{k:{'type':'integer','minimum':lo,'maximum':hi} for k,lo,hi in [('x',0,1279),('y',0,719),('dx',-dx_limit,dx_limit),('dy',-dy_limit,dy_limit),('wheel',-10,10)]}},'required':['at_ms','keys','buttons'],'additionalProperties':False}
        raw=tool('gui_input','Send physical keyboard/mouse events at game-time offsets, then pause. Relative dx/dy may specify one axis; an omitted relative axis is zero. Absolute x/y must both be supplied. No object selection, hidden-state lookup, or automatic play.',{'observation_id':{'type':'string'},'events':{'type':'array','minItems':1,'maxItems':128,'items':event}})
        return [raw]+(self.inner.tools() if self.tool_mode=='hybrid' else [])
    def observation(self,*,after=None):
        obs=self.inner.observation(after=after)
        state=obs.state if self.tool_mode=='hybrid' else {'game_clock':dict(self.last_game_clock or {'paused':True,'elapsed_game_seconds':0})}
        if self.tool_mode=='gui' and len(obs.frames)>1 and 'frame_game_interval_ms' in obs.state:
            # Clock metadata was already supplied by the adapter; preserve it
            # without disclosing semantic state or mutating the adapter clock.
            state['game_clock']['frame_game_interval_ms']=obs.state['frame_game_interval_ms']
        state={**state,'tool_mode':self.tool_mode,'gui_held':{'keys':sorted(self.gui_input.keys),'buttons':sorted(self.gui_input.buttons)} if self.gui_input else {'keys':sorted(getattr(self,'web_keys',set())),'buttons':sorted(getattr(self,'web_buttons',set()))}}
        return replace(obs,state=state,scene=obs.scene if self.tool_mode=='hybrid' else self.game,terminal=self.terminal())
    def execute(self,name,args,observation):
        if self.simple_actions and name=='gui_input':raise ValueError('Raw GUI timelines are unavailable in this action protocol')
        if name=='gui_input':
            fields(args,('observation_id','events'))
            self.staged_input={'_gui_events':args['events']};return {'gui_events_staged':len(args['events'])}
        if self.tool_mode!='hybrid':raise ValueError('Semantic action is unavailable in pure GUI mode')
        result=self.inner.execute(name,args,observation)
        if name in ('inspect_object','inspect_board','inspect_kitchen','inspect_defense'):return result
        self.cancel_input();self.last_source='semantic';return result
    def replay_trace(self,trace):
        # Same wrapper side effects as a live semantic action (execute), then the recorded window.
        replay=getattr(self.inner,'replay_trace',None)
        if not callable(replay):raise ValueError('Game has no semantic replay: '+str(trace.get('protocol')))
        self.cancel_input();self.last_source='semantic'
        return replay(trace)
    def run_gui_action(self,plan):
        """Execute a validated physical plan without consulting game objects."""
        hz=getattr(self.inner,'clock_hz',60)
        self.last_action_trace=plan.public_trace(hz)
        self.last_action_trace['executed_events']=[]
        position=0
        try:
            if not plan.frames:
                # A paused release must still be delivered, even at terminal.
                # No game frame is needed for an X11 key-up acknowledgement.
                if plan.events:
                    self.cancel_input()
                    if self.last_source!='gui' and self.game in ('portal','terraria'):
                        self.inner.session.advance(0,gui=True)
                    self.last_source='gui'
                    self.last_action_trace['executed_events']=[{'frame':tick,**event} for tick,event in plan.events]
                return self._clock()
            if self.last_source!='gui' and self.game=='portal':self.inner.session.advance(0,gui=True)
            self.last_source='gui'
            for tick,event in plan.events:
                if tick>position:self._sampled_step(position,tick-position,hz,plan.frames);position=tick
                if self.inner.terminal():break
                if self.gui_input:self.gui_input.apply(event)
                else:self._web_apply(event)
                self.last_action_trace['executed_events'].append({'frame':tick,**event})
                if self.game=='portal' and 'Return' in event['keys'] and self.inner.session.state()['dead']:
                    self.inner.session.advance(0,gui=True)
                    self.cancel_input()
                    return self._clock()
            if plan.frames>position and not self.inner.terminal():self._sampled_step(position,plan.frames-position,hz,plan.frames)
            if plan.keep_held and self.inner.terminal():self.cancel_input()
            return self._clock()
        except BaseException:
            self.cancel_input();raise
        finally:
            if plan.frames and not plan.keep_held:self.cancel_input()
            self.staged_input={}

    def _web_apply(self,event):
        page=self.inner.page
        keys=set(event['keys']);buttons=set(event['buttons']);names={1:'left',2:'middle',3:'right'}
        keyname=lambda k:{'space':'Space','Return':'Enter','Control_L':'Control','Up':'ArrowUp','Down':'ArrowDown','Left':'ArrowLeft','Right':'ArrowRight'}.get(k,k)
        for key in getattr(self,'web_keys',set())-keys:page.keyboard.up(keyname(key))
        for key in keys-getattr(self,'web_keys',set()):page.keyboard.down(keyname(key))
        if 'xy' in event:self.cursor=event['xy'];page.mouse.move(*self.cursor)
        if 'relative' in event:self.cursor=tuple(a+b for a,b in zip(self.cursor,event['relative']));page.mouse.move(*self.cursor)
        if event.get('wheel'):page.mouse.wheel(0,event['wheel']*120)
        for button in getattr(self,'web_buttons',set())-buttons:page.mouse.up(button=names[button])
        for button in buttons-getattr(self,'web_buttons',set()):page.mouse.down(button=names[button])
        self.web_keys=keys;self.web_buttons=buttons
    def cancel_input(self):
        if self.gui_input:self.gui_input.release()
        elif hasattr(self.inner,'page'):self._web_apply({'keys':[],'buttons':[]})
        return {'cancelled':True}
    def _sampled_step(self,start,frames,hz,total):
        """Step frames; with sample_hook set, also pause at each requested frame
        offset strictly inside the action and call sample_hook(frame) for a
        screenshot. Held input is unchanged across these pauses."""
        if self.sample_hook is None:return self._step(frames,hz)
        position=start;end=start+frames
        # The action end is the final screenshot, taken by the caller.
        for stop in sorted({f for f in self.sample_frames if start<f<=end and f<total}|{end}):
            if stop>position:self._step(stop-position,hz);position=stop
            if self.inner.terminal():return
            if position<total and position in self.sample_frames:self.sample_hook(position)

    def _step(self,frames,hz):
        if not frames:return
        if hasattr(self.inner,'bridge'):
            self.inner.bridge.advance_ticks(min(frames,max(0,36000-self.inner.bridge.game_tick())));return
        clock=getattr(self.inner,'clock',None) or getattr(self.inner.session,'clock',None)
        if self.game=='overcooked2':clock.step(frames,keys=sorted(self.gui_input.keys),buttons=sorted(self.gui_input.buttons))
        elif clock:clock.step(frames)
        elif self.game=='art_of_rally':
            elapsed=self.inner.session.state().get('advanced_frames',0)
            frames=min(frames,max(0,self.inner.game_seconds*hz-elapsed))
            if frames:self.inner.session.advance(frames*1000/hz,gui=True,frame_count=frames,gui_keys=sorted(self.gui_input.keys),gui_buttons=sorted(self.gui_input.buttons))
        else:
            # Sessions round up to integer frames; avoid float round-off adding a frame.
            self.inner.session.advance(math.nextafter(frames*1000/hz,0),gui=True)
    def _clock(self):
        if hasattr(self.inner,'bridge'):
            ticks=self.inner.bridge.game_tick();return {'paused':True,'ticks_elapsed':ticks,'game_advance_ms':ticks*1000/60,'elapsed_game_seconds':ticks/60}
        clock=getattr(self.inner,'clock',None) or getattr(self.inner.session,'clock',None)
        if clock:
            state=dict(clock.state())
            # Chart position and outcome are native evidence, not agent surfaces: the
            # model reads timing from the screen (osu), and budget from elapsed frames.
            for key in ('chart_start_ms','chart_time_ms','terminal'):state.pop(key,None)
            return state
        state=self.inner.session.state()
        return {k:state[k] for k in ('paused','command_id','ticks_elapsed','advanced_frames','remaining_frames','game_advance_ms','elapsed_game_seconds') if k in state}
    def advance_window(self,advance):
        if '_gui_events' not in self.staged_input and self.last_source=='semantic':
            if not self.simple_actions:return self.inner.advance_window(advance)
            # Adapters that expose the executed input of semantic tools make them replayable.
            self.inner.semantic_trace=None
            try:return self.inner.advance_window(advance)
            finally:
                if getattr(self.inner,'semantic_trace',None) is not None:self.last_action_trace=self.inner.semantic_trace
        hz=getattr(self.inner,'clock_hz',60);frames=simulation_frame_ceil(advance,hz)
        events=validate_events(self.staged_input['_gui_events'],self.game,frames,hz) if '_gui_events' in self.staged_input else []
        switching=self.last_source!='gui';self.last_source='gui';position=0
        try:
            if switching and self.game=='portal':self.inner.session.advance(0,gui=True)
            for tick,event in events:
                if tick>position:self._step(tick-position,hz);position=tick
                if self.inner.terminal():break
                if self.gui_input:self.gui_input.apply(event)
                else:self._web_apply(event)
                if self.game=='portal' and 'Return' in event['keys'] and self.inner.session.state()['dead']:
                    # A restart at any timeline offset ends this action at the
                    # fixed entry. Later events must not move the new attempt.
                    try:self.inner.session.advance(0,gui=True)
                    finally:self.gui_input.release()
                    return self._clock()
            if frames>position and not self.inner.terminal():self._step(frames-position,hz)
            return self._clock()
        except BaseException:
            self.cancel_input();raise
        finally:self.staged_input={}
    def close(self):
        try:self.cancel_input()
        finally:self.inner.close()
