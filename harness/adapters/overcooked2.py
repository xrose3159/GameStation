"""Original Overcooked! 2; public observations contain pixels and clock only."""
import time
from .base import Adapter
from ..capture import Capture
from integrations.native_overcooked2.session import OvercookedSession

# Acknowledgements, renderer identity, paths and input diagnostics are not simulation state.
# No resume_fingerprint: identical recorded inputs on fresh games are not reproducible (measured
# 2026-10-27: press space, press d, hold shift 595 ms left chef 0 at x=4.3263 or x=4.4463 across
# three independent runs), so checkpoints stay non-resumable.


class Overcooked2(Adapter):
    game = 'overcooked2'
    native_decision_clock = True
    clock_hz = 60
    objective = 'Prepare and deliver the visible orders in the original Overcooked! 2 kitchen. One player switches between two chefs. Maximize the original net score in one round; no restart. The game advances only during requested simulation windows.'

    def start(self, output, **kwargs):
        self.session = OvercookedSession(output,kwargs.get('overcooked_task_id','overcooked2-1-3-v1')).start()
        self.metadata = self.session.metadata
        self.capture = Capture(self.session.capture,10)
        self.staged_input = {}
        return self

    def state(self):
        return {'game_clock':self.session.clock.state()}, time.monotonic(), self.game, self.terminal()

    def judge(self):
        return self.session.score_evidence()

    def terminal(self):
        return self.session.state()['terminal'] or self.session.budget_exhausted()

    def tools(self):
        return []

    def advance_window(self, advance):
        from ..native.frame_math import simulation_frame_ceil
        return self.session.clock.step(simulation_frame_ceil(advance,self.clock_hz))
