"""Acknowledged native frame windows. Host sleeps never count as game time."""
import json
import math
import time
from harness.native.frame_math import simulation_frame_ceil
from pathlib import Path


class FrameClock:
    def __init__(self, directory, process, *, state_name='clock.json',hz=60,boundary_timeout=15):
        self.directory=Path(directory);self.process=process;self.state_name=state_name;self.command=0;self.hz=hz
        self.boundary_timeout=boundary_timeout
        self.maximum_frames=None
    def state(self):
        return json.loads((self.directory/self.state_name).read_text())
    def wait(self, command=0, timeout=None):
        if timeout is None:timeout=self.boundary_timeout
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if self.process.poll() is not None:raise RuntimeError('Native clock process exited')
            try:
                state=self.state()
                if state['paused'] and state['command_id']==command:return state
            except FileNotFoundError:pass
            time.sleep(.002)
        # A failed clock must not leave the game running without a controller.
        self.process.kill()
        raise TimeoutError('Native frame boundary not acknowledged; game stopped')
    def enable(self):
        (self.directory/'enable').touch();return self.wait()
    def step(self,frames):
        if type(frames) is not int or not 0<=frames<=self.hz*5:raise ValueError('Invalid frame count')
        if self.maximum_frames is not None:
            frames=min(frames,max(0,self.maximum_frames-self.state()['ticks_elapsed']))
            if not frames:return self.state()
        self.command+=1
        tmp=self.directory/'command.tmp';tmp.write_text(f'{self.command},{frames}')
        tmp.replace(self.directory/'command.txt')
        return self.wait(self.command)
    def advance(self,ms,events=(),apply=None,terminal=None):
        return self.advance_frames(simulation_frame_ceil(ms,self.hz),events,apply,terminal)
    def advance_frames(self,frames,events=(),apply=None,terminal=None):
        if type(frames) is not int or not 0<=frames<=self.hz*5:raise ValueError('Invalid frame count')
        # Validate the entire timeline before dispatching any physical input.
        previous=-1
        for tick,event in events:
            if type(tick) is not int or not 0<=tick<frames or tick<previous:raise ValueError('Input event outside game window')
            previous=tick
        position=0;state=self.state()
        for tick,event in events:
            if tick>position:state=self.step(tick-position);position=tick
            if terminal and terminal():return state
            apply(event)
        if frames>position and not (terminal and terminal()):state=self.step(frames-position)
        return state
