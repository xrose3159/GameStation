"""Private native receipts, with a separate strictly public clock projection."""
import json
import time
from pathlib import Path


class KingdomClock:
    hz = 60

    def __init__(self, directory, process, initial, timeout=120):
        self.directory = Path(directory)
        self.process = process
        self.initial_frame = initial['frame']
        self.maximum_frames = None
        self.command = 0
        self.pending = None
        self.timeout = timeout

    def private_state(self):
        if (self.directory / 'clock-error.json').exists():
            raise RuntimeError('Native Kingdom Rush rejected the clock command; see private/clock-error.json')
        failure = self.directory / 'native-error.json'
        if failure.exists():
            raise RuntimeError('Native Kingdom Rush failed; see private/native-error.json')
        if self.process.poll() is not None:
            raise RuntimeError('Native Kingdom Rush exited; see private/game.log')
        return json.loads((self.directory / 'clock-ack.json').read_text())

    def state(self):
        state = self.private_state()
        frames = state['frame'] - self.initial_frame
        if frames < 0 or state['remaining'] != 0 or state['boot']:
            raise RuntimeError('Invalid acknowledged Kingdom Rush boundary')
        return {'paused': True, 'command_id': self.command if self.pending is None else self.command - 1,
                'ticks_elapsed': frames, 'advanced_frames': frames, 'remaining_frames': 0,
                'game_advance_ms': frames * 1000 / self.hz,
                'elapsed_game_seconds': frames / self.hz}

    def wait_pending(self, timeout=None):
        if self.pending is None:
            return self.state()
        expected, start, frames = self.pending
        deadline = time.monotonic() + (self.timeout if timeout is None else timeout)
        while time.monotonic() < deadline:
            state = self.private_state()
            if state.get('id') == expected:
                actual = state['frame'] - start
                if state['remaining'] != 0 or actual < 0 or actual > frames:
                    raise RuntimeError('Invalid native frame acknowledgement')
                if actual != frames and not state.get('terminal'):
                    raise RuntimeError('Native action ended early without an outcome')
                self.pending = None
                return self.state()
            time.sleep(.01)
        # Keep the original command and process available for inspection/resumption.
        raise TimeoutError('Kingdom Rush acknowledgement pending; original command preserved')

    def step(self, frames):
        if type(frames) is not int or not 0 <= frames <= 300:
            raise ValueError('Frame count must be an integer from 0 to 300')
        if self.pending is not None:
            raise RuntimeError('Previous command pending; call wait_pending before another step')
        before = self.private_state()
        if self.maximum_frames is not None:
            frames = min(frames, max(0, self.maximum_frames - (before['frame']-self.initial_frame)))
        if frames == 0 or before.get('terminal'):
            return self.state()
        self.command += 1
        command = f'command-{self.command}'
        self.pending = (command, before['frame'], frames)
        tmp = self.directory / 'clock-command.tmp'
        tmp.write_text(json.dumps({'id': command, 'frames': frames}))
        tmp.replace(self.directory / 'clock-command.json')
        return self.wait_pending()
