"""Offline smoke translation for paused-clock tool arguments."""
import json

CONTRACT = {'version':'decision-pause-v1', 'parameter':'advance_ms', 'maximum_ms':5000,
            'simulation_paused_during_inference':True, 'input_events_reference':'window_start',
            'screenshot':'after_window_paused', 'inference_time_advances_game':False}
INSTRUCTION = (
    'The game is PAUSED while you observe and think. Every tool requires advance_ms (0..5000): '
    'run the game for exactly this requested interval, then PAUSE before the next observation. '
    '0 keeps physics paused. This is game advance time, not a delay before requesting a screenshot. '
    'drive_sequence events are full held-key states relative to the start of that interval; '
    'use advance_ms>0, and keys release when the interval ends. reset requires advance_ms>=100. '
    'No observe_after_ms or duration_ms argument is used in this mode. '
    'Wall-clock episode budgets still include model time. '
)


class PausedSmokeProvider:
    """Translate only fixed offline smoke inputs to the explicit paused-clock schema."""
    def __init__(self, delegate):
        self.delegate=delegate;self.metadata=delegate.metadata
    def complete(self,*args):
        reply=self.delegate.complete(*args)
        for call in reply['choices'][0]['message'].get('tool_calls',[]):
            fn=call['function'];arguments=json.loads(fn['arguments'])
            delay=arguments.pop('observe_after_ms',0)
            arguments['advance_ms']=arguments.pop('duration_ms',delay)
            if fn['name']=='reset':arguments['advance_ms']=max(100,arguments['advance_ms'])
            fn['arguments']=json.dumps(arguments)
        return reply
    def close(self):self.delegate.close()
