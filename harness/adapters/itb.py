"""Pixels and physical inputs for the original Into the Breach engine."""
import time
from .base import Adapter
from ..capture import Capture
from integrations.native_itb.session import BreachSession
from integrations.native_itb.tasks import select

class IntoTheBreach(Adapter):
    game='into_the_breach'
    native_decision_clock=True
    clock_hz=60
    objective='Play the selected original Into the Breach battle from deployment. Protect the power grid and complete the visible mission objectives. One attempt; native movement undo and one reset turn are permitted.'

    def start(self,output,**kwargs):
        task=select(kwargs.get('itb_task_id','itb-train-v1'))
        self.session=BreachSession(output,task).start()
        self.metadata=self.session.metadata;self.capture=Capture(self.session.capture,10);self.staged_input={}
        return self

    def state(self):return {'game_clock':self.session.state()},time.monotonic(),self.game,self.terminal()
    def judge(self):return self.session.score_evidence()
    def resume_fingerprint(self):
        """Private replay check for resumed episodes; never shown to the model."""
        import hashlib,json
        s=self.session.private_state()
        if 'units' not in s or 'tiles' not in s:return None
        result={k:s.get(k) for k in ('turn','completed_turns','power','ended','player_turn','team','kills','blocks','mechs','objectives')}
        # Clock/presentation acknowledgements (frames, command, paused, busy, setup) are not tactical state.
        board=[sorted(json.dumps(x,sort_keys=True) for x in s[k]) for k in ('units','tiles')]
        result['board_sha256']=hashlib.sha256(json.dumps(board).encode()).hexdigest()
        return result
    def terminal(self):
        s=self.session.private_state()
        return s['ended'] or s['power']<=0 or s['frames']>=self.session.task['game_seconds']*60
    def tools(self):return []
    def advance_window(self,advance):
        from ..native.frame_math import simulation_frame_ceil
        return self.session.step(simulation_frame_ceil(advance,60))
