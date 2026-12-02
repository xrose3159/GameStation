"""Absolute-deadline key scheduler. No perception, strategy, or implicit retry."""
from __future__ import annotations

import threading
import time
import uuid
from .contracts import fields, number


class Scheduler:
    def __init__(self, sink, keys, *, clock=time.monotonic, threaded=True, receipt=None, max_duration_ms=2000):
        self.sink, self.keys, self.clock = sink, frozenset(keys), clock
        self.receipt = receipt or (lambda item: None)
        self.max_duration_ms = max_duration_ms
        self.condition = threading.Condition(threading.RLock())
        self.held = set()
        self.events = []
        self.plan_id = None
        self.closed = False
        self.error = None
        self.records = []
        self.thread = None
        if threaded:
            self.thread = threading.Thread(target=self._loop, name='harness-input', daemon=True)
            self.thread.start()

    def _record(self, **record):
        item = {'plan_id': self.plan_id, **record}
        self.records.append(item)
        self.receipt(item)

    def _transition(self, desired, scheduled, reason):
        desired = set(desired)
        for key, down in [(k, False) for k in sorted(self.held - desired)] + [(k, True) for k in sorted(desired - self.held)]:
            started = self.clock()
            # Track attempted downs too: transport failure may happen after delivery.
            if down: self.held.add(key)
            self.sink(key, down)
            actual = self.clock()
            if down: self.held.add(key)
            else: self.held.discard(key)
            self._record(key=key, down=down, scheduled_at=scheduled, started_at=started,
                         sent_at=actual, lateness_ms=max(0, started - scheduled) * 1000, reason=reason)

    def submit(self, events, base, valid_for_ms, *, resume_elapsed=False):
        return self._submit(events, base, valid_for_ms, resume_elapsed=resume_elapsed)

    def submit_relative(self, events, duration_ms):
        """Start after validation inside the input executor, independent of screenshot age."""
        return self._submit(events, None, duration_ms)

    def _submit(self, events, base, valid_for_ms, *, resume_elapsed=False):
        number(valid_for_ms, 1, self.max_duration_ms, 'duration_ms' if base is None else 'valid_for_ms')
        if not isinstance(events, list) or not 1 <= len(events) <= 128:
            raise ValueError('A plan needs 1–128 key-state events')
        parsed = []
        previous = -1
        for event in events:
            fields(event, ('at_ms', 'keys'))
            at = number(event['at_ms'], 0, valid_for_ms, 'at_ms')
            if at <= previous: raise ValueError('Event times must be strictly increasing; combine chords')
            previous = at
            keys = event['keys']
            if not isinstance(keys, list) or any(not isinstance(k, str) or k not in self.keys for k in keys) or len(set(keys)) != len(keys):
                raise ValueError('Invalid or duplicate key')
            if {'w', 's'} <= set(keys) or {'a', 'd'} <= set(keys):
                raise ValueError('Opposing drive keys')
            parsed.append((at / 1000, set(keys)))
        expires = valid_for_ms / 1000
        if parsed[-1][0] == expires and parsed[-1][1]:
            raise ValueError('No keys may be pressed at plan expiry')
        if parsed[-1][0] < expires: parsed.append((expires, set()))
        with self.condition:
            if self.closed or self.error: raise RuntimeError('Input scheduler unavailable')
            now = self.clock()
            relative = base is None
            if relative: base = now
            parsed = [(base + offset, keys) for offset, keys in parsed]
            expires += base
            # Never let an entirely expired reply replace a newer live plan.
            if expires <= now:
                return {'accepted': False, 'reason': 'expired', 'plan_id': None, 'received_at': now}
            old_id = self.plan_id
            self.plan_id = uuid.uuid4().hex
            self.events = []
            previous_desired = set()
            actual_desired = set(self.held)
            elapsed = False
            elapsed_state = set()
            for at, desired in parsed:
                downs, ups = desired - previous_desired, previous_desired - desired
                if at < now:
                    elapsed = True
                    actual_desired -= ups
                    if resume_elapsed: actual_desired = set(desired)
                    else:
                        actual_desired &= desired
                        for key in sorted(downs - self.held):
                            self._record(key=key, down=True, scheduled_at=at, received_at=now, reason='missed_deadline', skipped=True)
                    elapsed_state = set(actual_desired)
                else:
                    actual_desired = (actual_desired - ups) | downs
                    self.events.append((at, set(actual_desired)))
                previous_desired = desired
            # Preserve only explicitly continuing held keys. Future downs never happen early.
            if not elapsed and parsed[0][0] == now:
                elapsed_state = parsed[0][1] & self.held
            self._transition(elapsed_state, now, 'replace')
            self.condition.notify_all()
            return {'accepted': True, 'plan_id': self.plan_id, 'replaced_plan_id': old_id,
                    'received_at': now, 'starts_at': base, 'expires_at': expires,
                    'time_reference': 'scheduler_acceptance_monotonic' if relative else 'explicit_timestamp',
                    'duration_ms': valid_for_ms, 'events_pending': len(self.events)}

    def tick(self):
        with self.condition:
            now = self.clock()
            # A stalled executor must not burst obsolete presses when it wakes.
            due = []
            while self.events and self.events[0][0] <= now:
                due.append(self.events.pop(0))
            if due:
                at, state = due[-1]
                for stale_at, stale in due[:-1]:
                    self._record(scheduled_at=stale_at, reason='superseded_before_delivery', skipped=True)
                self._transition(state, at, 'scheduled')

    def cancel(self, plan_id=None):
        with self.condition:
            if plan_id is not None and plan_id != self.plan_id:
                return {'cancelled': False, 'reason': 'not_current_plan'}
            self.events.clear()
            try:
                self._transition(set(), self.clock(), 'cancel')
            except Exception:
                # One failed transport release must not prevent the others.
                for key in list(self.held):
                    try: self.sink(key, False)
                    except Exception: pass
                self.held.clear()
                raise
            self.condition.notify_all()
            return {'cancelled': True, 'plan_id': self.plan_id}

    def snapshot(self):
        with self.condition:
            return {'plan_id': self.plan_id, 'held_keys': sorted(self.held), 'error': self.error,
                    'pending': [{'at': at, 'keys': sorted(keys)} for at, keys in self.events]}

    def _loop(self):
        try:
            with self.condition:
                while not self.closed:
                    self.tick()
                    delay = max(0, self.events[0][0] - self.clock()) if self.events else None
                    self.condition.wait(timeout=delay)
        except Exception as exc:
            with self.condition:
                self.error = f'{type(exc).__name__}: {exc}'
                self.events.clear()
                for key in list(self.held):
                    try: self.sink(key, False)
                    except Exception: pass
                self.held.clear()

    def close(self):
        with self.condition:
            if self.closed: return
            try: self.cancel()
            finally:
                self.closed = True
                self.condition.notify_all()
        if self.thread: self.thread.join(timeout=3)
