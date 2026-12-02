"""Private native checkpoints for call-budget curves; never supplied to an agent."""
import hashlib
import json
import os
from pathlib import Path
import time

from .storage import write_text_atomic


VERSION = 'private-native-progress-v1'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


class PrivateProgress:
    def __init__(self, output, score):
        self.output = Path(output)
        self.directory = self.output / 'private' / 'progress-evidence'
        self.directory.mkdir(mode=0o700)
        self.path = self.output / 'private' / 'progress.jsonl'
        self.score = score
        self.previous = None
        self.rows = 0
        self.recording_seconds = 0.0

    def continue_from(self, previous):
        """Carry the previous segment's receipt chain into a resumed episode."""
        previous = Path(previous)
        rows = [line for line in (previous/'private'/'progress.jsonl').read_text().splitlines() if line.strip()]
        for row in map(json.loads, rows):
            if row.get('phase') == 'final':
                # The previous close receipt is superseded by this segment.
                continue
            source = previous / row['evidence']['path']
            target = self.output / row['evidence']['path']
            if not target.exists():
                write_text_atomic(target, source.read_text())
            if hashlib.sha256(target.read_bytes()).hexdigest() != row['evidence']['sha256']:
                raise ValueError('Previous private progress evidence does not match its receipt')
            row['index'] = self.rows
            row['previous_sha256'] = self.previous
            row.pop('sha256', None)
            row['sha256'] = digest(row)
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, 'w') as stream:
                stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')
            self.previous = row['sha256']
            self.rows += 1

    def record(self, evidence, *, call, completed_calls, prompt_tokens, completion_tokens,
               phase, game_clock=None, status=None, error=None):
        started = time.monotonic()
        # Exact byte hashes make each checkpoint independently rescorable.
        data = json.dumps(evidence, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
        sha = hashlib.sha256(data.encode()).hexdigest()
        path = self.directory / (sha + '.json')
        if not path.exists():
            write_text_atomic(path, data)
        try:
            score = self.score(evidence)
            reason = None
        except (ValueError, KeyError, TypeError) as exc:
            # An intermediate native transition can be unscorable. Preserve
            # the raw receipt and its error, never invent a zero or carry a win.
            score = None
            reason = f'{type(exc).__name__}: {exc}'
        row = {'schema': VERSION, 'index': self.rows, 'previous_sha256': self.previous,
               'call': call, 'completed_calls': completed_calls, 'phase': phase,
               'prompt_tokens': prompt_tokens, 'completion_tokens': completion_tokens,
               'game_clock': game_clock, 'episode_status': status, 'episode_error': error,
               'evidence': {'path': str(path.relative_to(self.output)), 'sha256': sha},
               'score': score, 'score_unavailable_reason': reason}
        row['sha256'] = digest(row)
        # The parent directory and files are private, and the reference is
        # appended only after the atomic evidence write has completed.
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, 'w') as stream:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        self.previous = row['sha256']
        self.rows += 1
        self.recording_seconds += time.monotonic() - started
