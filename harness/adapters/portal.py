import time
from harness.native.frame_math import simulation_frame_ceil
import math
import copy
from dataclasses import replace
from .base import Adapter
from ..capture import Capture
from ..contracts import fields,number,tool
from integrations.native_portal.session import PortalSession

# Client camera matrices follow render interpolation, not simulation (measured 2026-10-27:
# three fresh replays of 41-62 recorded windows, incl. death/restart, matched every other
# native field exactly; only camera_projection differed). command_id is an acknowledgement counter.
RESUME_VOLATILE=('camera_projection','command_id')


def fingerprint(state):
    """Native judge state compared after replaying recorded physical inputs on a fresh game."""
    if not isinstance(state,dict) or not state.get('ready'):return None
    return {k:v for k,v in state.items() if k not in RESUME_VOLATILE}


class Portal(Adapter):
    game='portal';native_decision_clock=True
    minimum_advance_ms={'control':1,'control_sequence':1,'aim':1}
    objective=('Complete the selected original Portal chamber within 600 game seconds. '
        'Start at the fixed entrance with the blue/orange portal gun. Native physics, momentum and hazards apply. '
        'Use control to hold movement, jump, crouch, use/pick up/drop and fire a blue or orange portal. '
        'aim selects a pixel in the current full screenshot, rotates the crosshair toward it once and optionally fires, then pauses after advance_ms; no target detection or surface validation. '
        'control_sequence can schedule your explicit full control states and relative turns at at_ms offsets within one window; no intermediate observation or automatic correction. '
        'yaw and pitch are relative view rotations in degrees: positive yaw turns left; positive pitch looks down. '
        'No position, velocity or portal-state readings are supplied; verify placement and movement from the screenshot. An unchanged view after shooting may mean a failed or pending shot. '
        'A new control releases buttons omitted from the previous action; fire=0 releases both triggers. '
        'control requires advance_ms=1..5000, rounded up to 1/60 second, and returns a screenshot with simulation paused. '
        'Even looking or firing needs at least one game frame; use observe(advance_ms=0) for a static view. '
        'After death, restart with advance_ms=0 restores the fixed entrance while preserving elapsed time and death count. '
        'Inference consumes no game time. The native exit event determines success; no proximity or self-reported success credit.')
    def start(self,output,**kwargs):
        self.session=PortalSession(output,task_id=kwargs.get('portal_task_id','portal-advanced18-v1'));self.session.start();self.metadata=self.session.metadata
        if self.session.config.get('collector')=='portal-native-output-ledger-v2':
            from integrations.native_portal.gradient import select
            self.objective=select(self.session.config['task_id'])['task']['objective']+' '+self.objective.replace('within 600 game seconds.',f"within {self.session.config['game_seconds']} game seconds.").replace('with the blue/orange portal gun.','with the original native equipment.')
        self.capture=Capture(self.session.capture,30);self.staged_input={};self._previous_feedback=None;return self
    def observation(self,*,after=None):
        obs=super().observation(after=after)
        state={**obs.state,'previous_feedback':copy.deepcopy(getattr(self,'_previous_feedback',None))}
        self._previous_feedback=copy.deepcopy({'observation_id':obs.id,
            **{k:obs.state[k] for k in ('elapsed_game_seconds','player_pose','player_motion','placed_portals')}})
        return replace(obs,state=state)
    def state(self):
        s=self.session.state()
        public={k:s[k] for k in ('hp','dead','deaths','elapsed_game_seconds','paused')}
        public['player_pose']={'position':{k:s[k] for k in ('x','y','z')},
                               'view_degrees':{'yaw':s['view_yaw'],'pitch':s['view_pitch']}}
        public['placed_portals']=s.get('placed_portals',{'available':False,'items':[]})
        public['player_motion']=self.public_motion(s.get('player_motion'))
        return public,time.monotonic(),getattr(self.session,'config',{}).get('stage','advanced_chamber_18'),s['terminal']
    @staticmethod
    def public_motion(value):
        unknown={'available':False}
        if not isinstance(value,dict) or value.get('available') is not True or type(value.get('grounded')) is not bool:
            return unknown
        velocity=value.get('velocity')
        if not isinstance(velocity,dict) or any(type(velocity.get(k)) not in (int,float) or not math.isfinite(velocity[k]) for k in ('x','y','z')):
            return unknown
        return {'available':True,'velocity':{k:velocity[k] for k in ('x','y','z')},'grounded':value['grounded']}
    def judge(self):return self.session.state()
    def resume_fingerprint(self):
        """Private replay check for resumed episodes; never shown to the model."""
        return fingerprint(self.session.state())
    def terminal(self):return self.session.state().get('terminal',False)
    def tools(self):
        controls={
            'forward':{'type':'integer','enum':[-1,0,1],'description':'-1 backward, 0 neutral, 1 forward'},
            'strafe':{'type':'integer','enum':[-1,0,1],'description':'-1 left, 0 neutral, 1 right'},
            **{k:{'type':'boolean'} for k in ('jump','crouch','use')},
            'fire':{'type':'integer','enum':[0,1,2],'description':'0 release, 1 blue portal, 2 orange portal'},
            'yaw':{'type':'number','minimum':-180,'maximum':180,'description':'Relative degrees; positive turns left'},
            'pitch':{'type':'number','minimum':-178,'maximum':178,'description':'Relative degrees; positive looks down, final pitch clamps to -89..89'}}
        event={'type':'object','properties':{'at_ms':{'type':'number','minimum':0,'exclusiveMaximum':5000,
               'description':'First event is 0; subsequent events increase and occupy distinct simulation frames strictly before advance_ms.'},**controls},
               'required':['at_ms',*controls],'additionalProperties':False}
        return [tool('aim','Point the crosshair toward an explicit pixel in the CURRENT full screenshot and optionally fire. Camera projection only: no automatic target selection, surface checking, navigation or movement. All movement buttons are released. Allow game time for the shot, then verify the next image.',{'observation_id':{'type':'string'},'x':{'type':'number','minimum':0,'maximum':1279},'y':{'type':'number','minimum':0,'maximum':719},'fire':controls['fire']}),
            tool('control','Hold explicit controls for advance_ms then pause. The view rotation is applied once at the start; buttons remain held for the requested interval. No automatic aiming, navigation or puzzle solving.',{'observation_id':{'type':'string'},**controls}),
            tool('control_sequence','Schedule explicit controls within advance_ms, then pause. Each event supplies the full button state and a relative turn applied once at that event. No automatic aiming, branching, retries or intermediate observations. Use control when feedback is needed after one action.',
                 {'observation_id':{'type':'string'},'events':{'type':'array','minItems':1,'maxItems':32,'items':event}}),
            tool('restart','Available only after death. Use advance_ms=0. Reload the fixed entrance, preserving task time and deaths.',{'observation_id':{'type':'string'}})]
    def execute(self,name,args,observation):
        if name=='aim':
            fields(args,('observation_id','x','y','fire'))
            if type(args['fire']) is not int or args['fire'] not in (0,1,2):raise ValueError('fire must be 0, 1 or 2')
            from integrations.native_portal.aim import screen_turn
            turn=screen_turn(self.session.state(),args['x'],args['y'])
            self.staged_input=dict(forward=0,strafe=0,jump=False,crouch=False,use=False,fire=args['fire'],**turn)
            return {'selected_screen_pixel':[args['x'],args['y']],'relative_turn_degrees':turn,'fire':args['fire']}
        if name=='restart':
            fields(args,('observation_id',))
            if not self.session.state()['dead']:raise ValueError('Restart is available only after death')
            self.staged_input={'restart':True};return {'restart':'fixed entrance; time and deaths preserved'}
        if name=='control_sequence':
            fields(args,('observation_id','events'))
            events=args['events']
            if not isinstance(events,list) or not 1<=len(events)<=32:raise ValueError('Use 1..32 explicit control events')
            prepared=[];previous=-1;previous_tick=-1
            for index,event in enumerate(events):
                fields(event,('at_ms','forward','strafe','jump','crouch','use','fire','yaw','pitch'))
                at=number(event['at_ms'],0,5000,'at_ms');tick=simulation_frame_ceil(at,60)
                if (index==0 and at!=0) or at<=previous or tick<=previous_tick:
                    raise ValueError('Control timeline starts at 0, strictly increases, and uses distinct simulation frames')
                controls={k:v for k,v in event.items() if k!='at_ms'}
                self.validate_controls(controls)
                prepared.append((tick,controls));previous=at;previous_tick=tick
            self.staged_input={'events':prepared}
            return {'staged_control_events':len(prepared)}
        if name!='control':return super().execute(name,args,observation)
        keys=('observation_id','forward','strafe','jump','crouch','use','fire','yaw','pitch');fields(args,keys)
        self.validate_controls(args)
        self.staged_input={k:v for k,v in args.items() if k!='observation_id'}
        return {'controls':self.staged_input.copy()}
    @staticmethod
    def validate_controls(args):
        for key in ('jump','crouch','use'):
            if type(args[key]) is not bool:raise ValueError(key+' must be boolean')
        for key,lo,hi in (('forward',-1,1),('strafe',-1,1),('fire',0,2),('yaw',-180,180),('pitch',-178,178)):
            number(args[key],lo,hi,key)
            if key in ('forward','strafe','fire') and type(args[key]) is not int:raise ValueError(key+' must be integer')
    def advance_window(self,advance):
        if self.staged_input.get('restart') and advance!=0:raise ValueError('restart requires advance_ms=0')
        if self.staged_input and not self.staged_input.get('restart') and advance<1:
            raise ValueError('control requires advance_ms >= 1: looking, firing and movement need a game frame. Use observe with advance_ms=0 for a static view.')
        if 'events' in self.staged_input:
            number(advance,1,5000,'advance_ms');frames=simulation_frame_ceil(advance,60)
            events=self.staged_input['events']
            if events[-1][0]>=frames:raise ValueError('Every control event must fall strictly inside advance_ms after frame rounding')
            try:
                s=self.session.state()
                for index,(tick,controls) in enumerate(events):
                    if s.get('dead') or s.get('terminal'):break
                    end=events[index+1][0] if index+1<len(events) else frames
                    s=self.session.advance(math.nextafter((end-tick)*1000/60,0),**controls)
                    if s.get('paused') is not True:raise RuntimeError('Portal control segment did not acknowledge pause')
            finally:self.staged_input={}
        else:
            s=self.session.advance(advance,**(self.staged_input or {}));self.staged_input={}
        return {k:s[k] for k in ('paused','command_id','ticks_elapsed','remaining_frames','elapsed_game_seconds')}
