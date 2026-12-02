"""Explicit bounded simulation windows for adapters with a native clock implementation."""
import copy
import dataclasses
import time
from .contracts import number,numeric_string
from .runner import Runner,WallBudgetExpired
from .vista_backend import VistaRunner
from .decision_pause import CONTRACT


class TaskClockMixin:
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.controlled=bool(getattr(self.adapter,'native_decision_clock',False))
        if self.controlled:
            self.adapter.decision_paused=True
            self.adapter.timing_instruction=('Every tool requires advance_ms (0..5000). Only this requested game interval advances. '
                f"It is rounded up to whole 1/{getattr(self.adapter, 'clock_hz', 60)}-second simulation frames, then paused before observation. "
                'No observe_after_ms. Inference and network waiting advance zero game time.')
            if self.simple_actions:
                self.adapter.timing_instruction=('Physical actions use duration_ms or their fixed press/click duration. '
                    'Input confirmation frames count toward game time. Observation and memory tools advance no time. '
                    'Inference advances no game time.')
                if self.eval_scheme=='gui_harness':
                    self.adapter.timing_instruction+=' Only additional game-specific semantic tools require advance_ms.'
    def backend_metadata(self):
        base=super().backend_metadata()
        if not self.controlled:return base
        return {**base,'clock_mode':'decision_pause','tool_mode':getattr(self.adapter,'tool_mode','legacy'),'observation_timing':{**CONTRACT,'simulation_hz':getattr(self.adapter,'clock_hz',60)}}

    def tools(self):
        definitions=copy.deepcopy(super().tools())
        if self.controlled:
            for item in definitions:
                schema=item['function']['parameters'];schema['properties'].pop('observe_after_ms',None)
                schema['required']=[k for k in schema['required'] if k!='observe_after_ms']
                if self.simple_actions:
                    from .gui_actions import names
                    # vista_gui: VISTA memory/inspection tools advance no game time.
                    if self.eval_scheme=='vista_gui':continue
                    if item['function']['name'] in (*names(self.adapter.game),'history','write_note'):continue
                schema['properties']['advance_ms']={'type':'number','minimum':getattr(self.adapter,'minimum_advance_ms',{}).get(item['function']['name'],0),'maximum':5000,'description':'Run this much simulation time then pause and observe; inference does not advance the game.'}
                schema['required'].append('advance_ms')
        return definitions
    def dispatch(self,name,args,observation):
        if not self.controlled:return super().dispatch(name,args,observation)
        if self.simple_actions:
            self.adapter.last_action_trace=None
            from .gui_actions import names
            if self.eval_scheme=='vista_gui':
                # VISTA validates and records every tool; physical actions call back into _native_action.
                self._physical_timing=None
                result=super().dispatch(name,{**args,'observe_after_ms':0},observation)
                self.next_observation_at=time.monotonic()
                self.observation_timing=self._physical_timing or {'advance_ms':0,'scheduled_observation_at':self.next_observation_at}
                return result
            if name in names(self.adapter.game):return self.physical_action(name,args,observation)
            if name in ('history','write_note'):
                if name not in {t['function']['name'] for t in self.tools()}:raise ValueError('Tool not available in this variant')
                result=self._dispatch(name,args,observation)
                self.next_observation_at=time.monotonic()
                self.observation_timing={'advance_ms':0,'scheduled_observation_at':self.next_observation_at}
                return result
        if name not in {t['function']['name'] for t in self.tools()}:raise ValueError('Unknown tool: '+str(name))
        if not isinstance(args,dict) or 'advance_ms' not in args or 'observe_after_ms' in args:raise ValueError('Use advance_ms, not observe_after_ms')
        raw_advance=numeric_string(args['advance_ms']) if getattr(self.adapter,'accept_numeric_strings',False) else args['advance_ms']
        advance=number(raw_advance,getattr(self.adapter,'minimum_advance_ms',{}).get(name,0),5000,'advance_ms')
        if name in ('drive','move') and advance==0:raise ValueError('Movement requires advance_ms > 0')
        self.adapter.staged_input={}
        try:
            internal={k:v for k,v in args.items() if k!='advance_ms'};internal['observe_after_ms']=0
            result=super().dispatch(name,internal,observation)
            if time.monotonic()>=self.deadline:raise WallBudgetExpired('Wall budget expired before simulation window')
            clock=self.adapter.advance_window(advance)
            if clock.get('paused') is not True:raise RuntimeError('Native game did not acknowledge pause')
            self.adapter.last_game_clock=clock
        finally:self.adapter.staged_input={}
        self.next_observation_at=time.monotonic()
        self.observation_timing={'advance_ms':advance,'clock':clock,'scheduled_observation_at':self.next_observation_at}
        return {**result,'game_clock':clock}


    def physical_action(self,name,args,observation):
        from .gui_actions import compile_action
        if not isinstance(args,dict) or args.get('observation_id')!=observation.id:
            raise ValueError('Unknown or stale observation_id')
        plan=compile_action(self.adapter.game,name,args,getattr(self.adapter,'clock_hz',60))
        # VISTA-Codex observe_after_ms: run on past the input with the final held state.
        extra=getattr(self,'settle_frames',0)
        if extra:plan=dataclasses.replace(plan,frames=plan.frames+extra)
        if time.monotonic()>=self.deadline:raise WallBudgetExpired('Wall budget expired before physical action')
        before=self.adapter.last_game_clock or {}
        clock=self.adapter.run_gui_action(plan)
        if clock.get('paused') is not True:raise RuntimeError('Native game did not acknowledge pause')
        self.adapter.last_game_clock=clock
        self.next_observation_at=time.monotonic()
        # Rally publishes game_advance_ms rather than elapsed_game_seconds.
        # Use the acknowledged native clock, including early termination.
        def elapsed_ms(value):
            if 'elapsed_game_seconds' in value:return value['elapsed_game_seconds']*1000
            if 'game_advance_ms' in value:return value['game_advance_ms']
            return value.get('ticks_elapsed',value.get('advanced_frames',0))*1000/getattr(self.adapter,'clock_hz',60)
        actual=elapsed_ms(clock)-elapsed_ms(before)
        self.observation_timing={'requested_ms':plan.requested_ms,'planned_frames':plan.frames,
            'actual_advance_ms':actual,'clock':clock,'scheduled_observation_at':self.next_observation_at}
        self._physical_timing=self.observation_timing
        return {'action':name,'actual_duration_ms':actual,'game_clock':clock}
    def _native_action(self,name,arguments,observation):
        """VISTA callback: vista_gui physical actions use the same compiled native inputs as pure_gui."""
        if self.eval_scheme!='vista_gui':return super()._native_action(name,arguments,observation)
        from .gui_actions import names
        if name not in names(self.adapter.game):raise ValueError('Tool is not in the native action interface')
        if self.adapter.terminal():raise ValueError('Episode ended before the action could execute')
        return self.physical_action(name,arguments,observation)


class TaskRunner(TaskClockMixin,Runner):pass
class TaskVistaRunner(TaskClockMixin,VistaRunner):pass


def __getattr__(name):
    # Imported lazily: only the Codex backend needs its proxy and worker.
    if name=='TaskVistaCodexRunner':
        from .vista_codex_backend import VistaCodexRunner
        return type('TaskVistaCodexRunner',(TaskClockMixin,VistaCodexRunner),{})
    raise AttributeError(name)
