"""Raw screen ring; compression is performed only when evidence is delivered."""
from collections import deque
import threading
import time
import uuid
from .contracts import Frame


class Capture:
    paused, resumed_at = False, 0.0

    def __init__(self, grab, hz, *, keep=8, idle_while_paused=False):
        self.grab, self.interval = grab, 1 / hz
        self.ring = deque(maxlen=keep)
        self.condition = threading.Condition()
        self.stopped = threading.Event()
        self.error = None
        self.started_at = time.monotonic()
        # With a frozen native clock the screen is still while the model thinks;
        # grabbing it 15 times a second only burns CPU. When enabled, pause()
        # stops grabbing until a caller asks for a frame newer than the ring.
        self.idle_while_paused = idle_while_paused
        self.paused = False
        self.resumed_at = self.started_at
        self.thread = threading.Thread(target=self._loop, name='harness-capture', daemon=True)
        self.thread.start()

    def pause(self):
        """Called once the game clock is paused: the newest frame stays current."""
        if not self.idle_while_paused: return
        with self.condition: self.paused = True

    def _loop(self):
        try:
            while not self.stopped.is_set():
                with self.condition:
                    if self.paused:
                        self.condition.wait()
                        continue
                start = time.monotonic()
                image = self.grab()
                stamp = time.monotonic()
                # Conservative boundary: a capture begun before pause acknowledgement
                # must never qualify as an after-window screenshot.
                frame = Frame(uuid.uuid4().hex, start, image.copy())
                with self.condition:
                    self.ring.append(frame)
                    self.condition.notify_all()
                self.stopped.wait(max(0, self.interval - (stamp - start)))
        except Exception as exc:
            with self.condition:
                self.error = exc
                self.condition.notify_all()

    def latest(self, count=1, timeout=5, *, after=None):
        deadline = time.monotonic() + timeout
        with self.condition:
            if self.paused and (not self.ring or (after is not None and self.ring[-1].captured_at < after)):
                # A newer frame is needed: grab again, judging staleness from now.
                self.paused = False
                self.resumed_at = time.monotonic()
                self.condition.notify_all()
            while (not self.ring or (after is not None and self.ring[-1].captured_at < after)) and not self.error:
                if self.stopped.is_set(): raise RuntimeError('Capture stopped')
                if self.ring and time.monotonic()-max(self.ring[-1].captured_at, self.resumed_at) > 2:
                    raise RuntimeError('Capture is stale')
                if not self.ring and time.monotonic()-self.started_at > 5:
                    raise RuntimeError('Capture did not produce an initial frame')
                remaining = deadline - time.monotonic()
                if remaining <= 0: raise TimeoutError('No screen frame available')
                self.condition.wait(remaining)
            if self.error: raise RuntimeError('Capture failed') from self.error
            frames = list(self.ring)
            if not self.paused and time.monotonic() - frames[-1].captured_at > 2: raise RuntimeError('Capture is stale')
            if count == 1: return (frames[-1],)
            # Include an older delivered frame for observable motion estimates.
            older = next((f for f in reversed(frames[:-1]) if frames[-1].captured_at-f.captured_at >= .04), frames[0])
            return (older, frames[-1]) if older.id != frames[-1].id else (frames[-1],)

    def close(self):
        self.stopped.set()
        with self.condition: self.condition.notify_all()
        self.thread.join(timeout=5)
