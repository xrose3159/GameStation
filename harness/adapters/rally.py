import time
from dataclasses import replace
from ..contracts import Frame
from .base import Adapter
from ..capture import Capture
from ..native.frame_math import simulation_frame_ceil
from ..contracts import fields,number,numeric_string,tool
from integrations.native_rally.session import RallySession

TRACE='rally-drive-v1'


class Rally(Adapter):
    game='art_of_rally';native_decision_clock=True
    minimum_advance_ms={'drive':1}
    semantic_replay_tools=('drive',)
    # Some gateways emit tool arguments as quoted numbers; exact numeric text is accepted (approved 2026-10-26).
    accept_numeric_strings=True
    objective=('Finish original art of rally Noormarkku, Finland, forward, Rain, Group B Car_S1E2. '
        'Use normalized joystick throttle, brake, steering and handbrake axes; native deadzones, damage effects and stage controls apply. '
        'Steering -1 is full left, +1 full right. Default automatic gearbox. '
        'Each tool advances only advance_ms (0..5000), rounded up to the next 1/60 second, then pauses. '
        'Start countdown is included in the first simulation windows. '
        'Never infer movement from model wall time. Restart is not available; native recovery penalties count. '
        'The finish and final time come from the native game. You have 600 simulation seconds.')
    def start(self,output,**kwargs):
        profile=kwargs.get('rally_profile','benchmark')
        self.game_seconds=600
        if profile in ('easy','bright','bright-finland-lassila','bright-norway-grunnfor') or profile.startswith('gradient-'):
            from integrations.rally_scenarios import select
            stage=select('bright' if profile=='easy' else profile)
            description=f"{stage['stage'].title()}, {stage['country']}, forward, clear {stage['weather']}, 1960s {stage['car']} (the meanie, 90 hp)"
            self.objective=self.objective.replace('Noormarkku, Finland, forward, Rain, Group B Car_S1E2',description)
            if profile.startswith('gradient-'):
                self.game_seconds=stage['task']['game_seconds']
                self.objective=self.objective.replace('600 simulation seconds',f'{self.game_seconds} simulation seconds')
            if profile=='easy':self.objective=self.objective.replace('Finish original', 'Practice task, separate from the active benchmark. Finish original')
        self.session=RallySession(output,profile=profile);self.session.start();self.metadata=self.session.metadata
        self.capture=Capture(self.session.capture,30);self.staged_input={};return self
    def observation(self, *, after=None):
        observation=super().observation(after=after)
        current=observation.frames[-1]
        # Fixed screen region only: no world position, road geometry or tracking oracle.
        w,h=current.image.size;x,y=int(w*.34),int(h*.34)
        crop=current.image.crop((x,y,int(w*.66),int(h*.76)))
        detail=Frame(current.id+'-car-detail',current.captured_at,crop,'car_detail',(current.id,),(x,y))
        return replace(observation,frames=(*observation.frames[:-1],detail,current))
    def state(self):
        state=self.session.state()
        public={k:state[k] for k in ('stage','car','weather','status','native_time_ms','game_advance_ms','speed_kmh','paused')}
        public.update(speed_kmh=state['speed_kmh'] if state.get('hud_speed_valid') else None,
            hud_speed={'value':state.get('hud_speed') if state.get('hud_speed_valid') else None,'unit':state.get('hud_speed_unit'),'source':'native HUD text'},
            screen_transition=state.get('screen_fade_alpha',0)>.9)
        return public,time.monotonic(),state['scene'],state['finished'] or state['terminal_damage']
    def judge(self):return self.session.state()
    def terminal(self):
        s=self.session.state();return s.get('finished',False) or s.get('terminal_damage',False) or s.get('game_advance_ms',0)>=self.game_seconds*1000
    def tools(self):
        descriptions={'throttle':'0 release, 1 full forward accelerator; not a target speed.', 'brake':'0 release, 1 full brake; at near standstill with throttle=0, native automatic reverse can engage.', 'steering':'Car-relative joystick input: -1 full left, 0 centered, +1 full right, before native deadzone and damage effects. Not screen direction or target heading. Held for the whole interval.', 'handbrake':'0 release, 1 full handbrake; can induce skids. Use 0 for ordinary driving.'}
        props={'observation_id':{'type':'string'},**{k:{'type':'number','minimum':-1 if k=='steering' else 0,'maximum':1,'description':descriptions[k]} for k in descriptions}}
        return [tool('drive','Hold normalized joystick axes for advance_ms, preserving native countdown, damage and finish controls; then pause and release.',props)]
    def execute(self,name,args,observation):
        if name!='drive':return super().execute(name,args,observation)
        fields(args,('observation_id','throttle','brake','steering','handbrake'))
        axes={k:number(numeric_string(args[k]),-1 if k=='steering' else 0,1,k) for k in ('throttle','brake','steering','handbrake')}
        self.staged_input=axes;return {'controller_axes':axes}
    def advance_window(self,advance):
        # Budget in integer frames: the native float32 game_advance_ms can round a final window up one frame.
        frames=min(simulation_frame_ceil(advance,60),max(0,round(self.game_seconds*60)-self.session.state()['advanced_frames']))
        axes=dict(self.staged_input or {})
        state=self.session.advance(frames*1000/60,frame_count=frames,**axes)
        # Exact executed window (audit record; replay is approximate, see below).
        self.semantic_trace={'protocol':TRACE,'hz':60,'frames':frames,'requested_ms':advance,'axes':axes,'source':'semantic_tool'}
        self.staged_input={};return {k:state[k] for k in ('paused','command_id','game_advance_ms','remaining_frames')}
    def replay_trace(self,trace):
        if trace.get('protocol')!=TRACE:raise ValueError('Unsupported rally replay protocol: '+str(trace.get('protocol')))
        state=self.session.advance(trace['frames']*1000/60,frame_count=trace['frames'],**trace['axes'])
        return {k:state[k] for k in ('paused','command_id','game_advance_ms','remaining_frames')}
    # No resume_fingerprint: replaying identical axes/frames on a fresh game drifts (measured 2026-10-26:
    # identical for ~5 windows, then 1-3 m / 10-25 deg apart after ~1000 frames), so checkpoints stay non-resumable.
