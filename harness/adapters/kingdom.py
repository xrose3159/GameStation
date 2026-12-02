"""Original native Kingdom Rush Frontiers GUI adapter."""
import time
from .base import Adapter
from ..capture import Capture
from integrations.native_kingdom.session import KingdomSession

# Command acknowledgements and renderer identity are not simulation state. Boot ends on a
# wall-clock-dependent absolute frame, so frames are compared relative to the episode entry.
RESUME_VOLATILE = ('id', 'renderer', 'queued_inputs', 'frame', 'virtual_time')


def fingerprint(state, initial_frame=0):
    """Native clock-ack snapshot compared after replaying recorded physical inputs on a fresh game."""
    import hashlib, json
    if not isinstance(state, dict) or 'frame' not in state or 'entities' not in state:
        return None
    result = {k: v for k, v in state.items() if k not in RESUME_VOLATILE and k != 'entities'}
    result['episode_frames'] = state['frame'] - initial_frame
    entities = sorted(json.dumps(e, sort_keys=True) for e in state['entities'].values())
    result['entities_sha256'] = hashlib.sha256('\n'.join(entities).encode()).hexdigest()
    return result


class Kingdom(Adapter):
    game = 'kingdom_rush_frontiers'
    native_decision_clock = True
    clock_hz = 60
    objective = ('Defend the original Kingdom Rush Frontiers level using the visible tower, hero, '
                 'reinforcement and meteor controls. Veteran difficulty, campaign mode, level-10 Alric, '
                 'fixed fully allocated legal upgrades. All gameplay follows the original game. '
                 'The game advances only during requested simulation windows.')

    def start(self, output, **kwargs):
        settings={'level':kwargs.get('kingdom_level',12)}
        if kwargs.get('kingdom_task_id'):
            from integrations.native_kingdom.gradient import select
            task=select(kwargs['kingdom_task_id']);settings.update(level=task['entry']['level'],game_seconds=task['game_seconds'],gradient=True,difficulty=task['entry']['difficulty'])
            self.objective=task['objective']
        self.session = KingdomSession(output, **settings).start()
        self.metadata = self.session.metadata
        self.capture = Capture(self.session.capture, 10)
        self.staged_input = {}
        return self

    def state(self):
        return {'game_clock': self.session.clock.state()}, time.monotonic(), self.game, self.terminal()

    def judge(self):
        return self.session.score_evidence()

    def resume_fingerprint(self):
        """Private replay check for resumed episodes; never shown to the model."""
        return fingerprint(self.session.state(), self.session.clock.initial_frame)

    def terminal(self):
        return bool(self.session.state().get('terminal')) or self.session.budget_exhausted()

    def tools(self):
        return []

    def advance_window(self, advance):
        from ..native.frame_math import simulation_frame_ceil
        return self.session.clock.step(simulation_frame_ceil(advance, self.clock_hz))
