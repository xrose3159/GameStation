import json
import time
from harness.native.frame_math import simulation_frame_ceil
from PIL import ImageGrab
from .base import Adapter
from ..contracts import fields, tool
from ..capture import Capture
from ..perception import perceive, KEYS

# Wall-clock stamps and observer sequence numbers are not gameplay state.
RESUME_VOLATILE=('utc_ticks','seq')


class Osu(Adapter):
    game='osu';native_decision_clock=True;clock_hz=240
    minimum_advance_ms={'timed_keys':1}
    objective=('Play Renatus / ExPew / Normal / 7K at native 1x without mods. '
        'Keys left to right: s d f space j k l. Judge notes using only supplied pixels. '
        'The game pauses during inference. timed_keys events are FULL held-key states relative to this window start. '
        'Begin with at_ms=0, combine chords, explicitly release holds. Events round up to 1/240 second. '
        'Held keys persist across paused boundaries; observe preserves them, cancel releases them. '
        'No automatic note hits or future chart access.')
    def start(self,output,osu_chart_id='renatus-normal-7k',**kwargs):
        from integrations.native_osu.session import OsuSession
        self.gradient=kwargs.get('osu_gradient',False)
        self.session=OsuSession(output,score_observer=True,chart_id=osu_chart_id,gradient=self.gradient)
        self.objective=self.objective.replace('Play Renatus / ExPew / Normal / 7K','Play '+self.session.config['selection_title']+' / 7K')
        if self.gradient:
            from integrations.native_osu.gradient import select,fingerprint
            self.runtime_fingerprint=fingerprint()
            self.objective=select(osu_chart_id)['task']['objective']+' Keys left to right: s d f space j k l. Timed key events are full held-key states; the game pauses during decisions.'
        self.session._launch()
        from ..native.window_input import WindowInput
        self.input=WindowInput(self.session.connection);self.staged_input={}
        self.offset=0;self.last={};self.native_contract=None;self.judgement_details=[];self.failed=False;self.finished=False;self.judgements=0
        self.session.begin()
        self.game_seconds=None
        if self.gradient:
            self.game_seconds=select(osu_chart_id)['task']['game_seconds']
            self.session.clock.maximum_frames=self.game_seconds*self.clock_hz
        self.judge()
        self.capture=Capture(lambda:ImageGrab.grab(xdisplay=self.session.display),60)
        self.metadata={'graphics':self.session.graphics,'keys':list(KEYS),'speed':1,'score_observer':'original-result-hooks-v2-weighted-accuracy','clock':'decision_pause_240hz'}
        return self

    def state(self):
        frames=self.capture.latest(2)
        return perceive(frames),frames[-1].captured_at,'7k-gameplay',False

    def observation(self, *, after=None):
        import uuid
        from ..contracts import Observation
        frames=self.capture.latest(1,after=after);clock=self.session.clock.state();seconds=clock['elapsed_game_seconds']
        previous=getattr(self,'_decision_frame',None);dt=None
        if previous and seconds>previous[0]:dt=seconds-previous[0];frames=(previous[1],frames[-1])
        self._decision_frame=(seconds,frames[-1])
        state=perceive(frames,elapsed_seconds=dt);state['input']={'held':sorted(self.input.keys)};state['game_clock']=clock
        state['frame_game_interval_ms']=None if dt is None else dt*1000
        return Observation(uuid.uuid4().hex,self.game,'7k-gameplay',frames[-1].captured_at,
                           frames[-1].captured_at,state,frames)

    def judge(self):
        path=self.session.output/'private/judgements.jsonl'
        if not path.exists():raise RuntimeError('Original osu! score observer missing')
        with path.open() as stream:
            stream.seek(self.offset)
            while True:
                pos=stream.tell();line=stream.readline()
                if not line.endswith('\n'):self.offset=pos;break
                item=json.loads(line)
                if item['event']=='observer_error':raise RuntimeError('osu! score observer failed: '+item['type'])
                if item['event']=='chart_contract':
                    if self.native_contract is not None:raise RuntimeError('Repeated native chart contract')
                    self.native_contract=item
                if item['event']=='judgement_detail':self.judgement_details.append(item)
                if item['event']=='judgement':self.judgements+=1
                if item['event']=='failed':self.failed=True
                if item['event']=='results':self.finished=True
                if item.get('score') is not None:
                    from integrations.native_osu.charts import verify_identity
                    verify_identity(self.session.config,item)
                    self.last=item
        stamp={}
        if self.gradient:
            from integrations.native_osu.gradient import PROTOCOL,fingerprint
            stamp={'native_score_protocol':PROTOCOL,'native_score_fingerprint':self.runtime_fingerprint,
                'native_chart_contract':self.native_contract,'native_judgement_details':list(self.judgement_details)}
        clock=self.session.clock.state()
        return {**self.last,**stamp,'failed':self.failed,'finished':self.finished,'judgement_events':self.judgements,
                'native_clock':clock}

    def resume_fingerprint(self):
        """Private replay check for resumed episodes; never shown to the model."""
        self.judge()
        clock=self.session.clock.state()
        return {'ticks_elapsed':clock['ticks_elapsed'],'held':sorted(self.input.keys),
                'failed':self.failed,'finished':self.finished,'judgement_events':self.judgements,
                'last':{k:v for k,v in self.last.items() if k not in RESUME_VOLATILE},
                'judgement_details':[{k:v for k,v in d.items() if k not in RESUME_VOLATILE} for d in self.judgement_details]}

    def terminal(self):
        self.judge()
        if self.session.game.poll() is not None:raise RuntimeError('osu! exited')
        return self.failed or self.finished or (self.game_seconds is not None and
            self.session.clock.state()['ticks_elapsed']>=self.game_seconds*self.clock_hz)

    def tools(self):
        return [tool('timed_keys','Full key states at window-relative times; include at_ms=0. Holds persist while paused.',{
            'observation_id':{'type':'string'},'events':{'type':'array','minItems':1,'maxItems':128,'items':{
                'type':'object','properties':{'at_ms':{'type':'number','minimum':0,'maximum':5000},
                'keys':{'type':'array','uniqueItems':True,'items':{'type':'string','enum':list(KEYS)}}},
                'required':['at_ms','keys'],'additionalProperties':False}}})]

    def execute(self,name,args,observation):
        if name!='timed_keys':return super().execute(name,args,observation)
        from ..contracts import number
        import math
        fields(args,('observation_id','events'))
        events=args['events']
        if not isinstance(events,list) or not 1<=len(events)<=128:raise ValueError('Provide 1..128 events')
        staged=[];last=-1
        for event in events:
            fields(event,('at_ms','keys'));at=number(event['at_ms'],0,5000,'at_ms');keys=event['keys']
            if not isinstance(keys,list) or any(not isinstance(k,str) or k not in KEYS for k in keys) or len(set(keys))!=len(keys):raise ValueError('Invalid or duplicate key')
            tick=simulation_frame_ceil(at,240)
            if tick<=last:raise ValueError('Event times must increase and occupy distinct 1/240-second ticks; combine chords')
            staged.append((tick,{'keys':keys}));last=tick
        if staged[0][0]!=0:raise ValueError('First event must be at_ms=0')
        self.staged_input={'events':staged}
        return {'staged_events':len(staged)}
    def cancel_input(self):
        self.input.release();return {'cancelled':True}
    def advance_window(self,advance):
        import math
        events=self.staged_input.get('events',[]);frames=simulation_frame_ceil(advance,240)
        if events and (frames==0 or events[-1][0]>=frames):raise ValueError('All events must precede the rounded window endpoint')
        try:return self.session.clock.advance(advance,events,self.input.apply,terminal=self.terminal)
        finally:self.staged_input={}
