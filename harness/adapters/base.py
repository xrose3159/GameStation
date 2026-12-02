import time
import uuid
from ..contracts import Observation, scene_id, tool

EVENTS = {'type':'array','minItems':1,'maxItems':128,'items':{'type':'object',
    'properties':{'at_ms':{'type':'number','minimum':0,'maximum':2000},
                  'keys':{'type':'array','items':{'type':'string'}}},
    'required':['at_ms','keys'],'additionalProperties':False}}
PLAN = {'observation_id':{'type':'string'},'events':EVENTS,
        'valid_for_ms':{'type':'number','minimum':1,'maximum':2000}}


class Adapter:
    game = ''
    capture = scheduler = sink = session = None
    def observation(self, *, after=None):
        controlled=bool(getattr(self,'native_decision_clock',False))
        frames = self.capture.latest(1 if controlled or self.game=='spire' else 2, after=after)
        state, stamp, scene, terminal = self.state()
        if controlled:
            clock=state.setdefault('game_clock',getattr(self,'last_game_clock',{'paused':True,'elapsed_game_seconds':0}))
            seconds=clock.get('elapsed_game_seconds',clock.get('game_advance_ms',0)/1000)
            previous=getattr(self,'_decision_frame',None)
            if previous and seconds>previous[0] and self.game!='spire':
                frames=(previous[1],frames[-1]);state['frame_game_interval_ms']=(seconds-previous[0])*1000
            self._decision_frame=(seconds,frames[-1])
        state['input'] = self.scheduler.snapshot() if self.scheduler else {}
        # Preserve evidence time; the game's explicit clock mode determines action time zero.
        return Observation(uuid.uuid4().hex, self.game, scene, frames[-1].captured_at,
                           stamp, state, frames, terminal)

    def close(self):
        try:
            if self.scheduler: self.scheduler.close()
        finally:
            try:
                if self.capture: self.capture.close()
            finally:
                try:
                    if self.sink: self.sink.close()
                finally:
                    if self.session: self.session.close()

    def execute(self, name, args, observation):
        raise ValueError('Unknown game tool: '+name)
