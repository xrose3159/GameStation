"""Bounded frame commands with physical input acknowledgement and no score leakage."""
import json
import time

KEYS = ['w','a','s','d','Up','Down','Left','Right','space','Control_L','Alt_L','Shift_L','Shift_R','e']


class OvercookedClock:
    hz = 60

    def __init__(self, session, maximum_frames):
        self.session = session
        self.maximum_frames = maximum_frames
        self.command = 0
        self.pending = None
        self.keys = []

    def state(self):
        value = self.session.state()
        if not value.get('ready') or not value.get('paused') or value['remaining_frames']:
            raise RuntimeError('Overcooked has no acknowledged paused boundary')
        frames = value['advanced_frames']
        return {'paused':True, 'command_id':value['command_id'], 'advanced_frames':frames,
                'ticks_elapsed':frames, 'remaining_frames':0,
                'game_advance_ms':frames*1000/60, 'elapsed_game_seconds':frames/60}

    def step(self, frames, *, keys=None, buttons=None):
        if type(frames) is not int or not 0 <= frames <= 300:
            raise ValueError('Use 0..300 integer frames')
        if self.pending is not None:
            raise RuntimeError('Previous native command pending; wait_pending first')
        if keys is not None:
            if len(set(keys)) != len(keys) or any(k not in KEYS for k in keys):
                raise ValueError('Invalid Overcooked held keys')
            self.keys = list(keys)
        before = self.state()
        frames = min(frames, max(0, self.maximum_frames-before['advanced_frames']))
        if not frames or self.session.state()['terminal']:
            return before
        self.command += 1
        self.pending = (self.command, before['advanced_frames'], frames)
        command = {'id':self.command, 'frames':frames,
                   'key_mask':sum(1<<KEYS.index(k) for k in self.keys)}
        path = self.session.private / 'command.json'
        path.with_suffix('.tmp').write_text(json.dumps(command))
        path.with_suffix('.tmp').replace(path)
        return self.wait_pending()

    def wait_pending(self, timeout=60):
        if self.pending is None:
            return self.state()
        command, start, frames = self.pending
        deadline = time.monotonic()+timeout
        while time.monotonic() < deadline:
            value = self.session.state()
            if value.get('command_id') == command and value.get('paused') and value['remaining_frames'] == 0:
                elapsed = value['advanced_frames']-start
                if not 0 <= elapsed <= frames or elapsed != frames and not value['terminal']:
                    raise RuntimeError('Invalid Overcooked frame receipt')
                self.pending = None
                return self.state()
            time.sleep(.015)
        raise TimeoutError('Overcooked native command pending; no new command issued')
