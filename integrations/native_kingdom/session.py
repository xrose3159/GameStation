"""Original KRF archive, isolated legal profile, native GUI and paused frame clock."""
import hashlib
import json
import os
import time
import zipfile
from pathlib import Path
from integrations.desktop import Desktop
from .clock import KingdomClock

HERE = Path(__file__).resolve().parent
DEFAULT_GAME = Path(__file__).resolve().parents[2]/'assets/native/kingdom-rush-frontiers-4.2.33/game'


MOUNT_SCRIPT = """local ffi=require('ffi')
ffi.cdef[[int PHYSFS_mount(const char*,const char*,int);]]
local fs=ffi.load(assert(os.getenv('GAMEBENCH_KRF_PHYSFS')))
assert(fs.PHYSFS_mount(assert(os.getenv('GAMEBENCH_KRF_ARCHIVE')),nil,1)==1,'Original archive mount failed')
assert(love.filesystem.load('gamebench_original_main.lua'))()
"""

def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(data)
    return digest.hexdigest()


def verify_bundled_libraries(game, manifest):
    receipt = {}
    for name, expected in manifest['bundled_libraries'].items():
        path = Path(game) / name
        if not path.is_file() or path.stat().st_size != expected['bytes'] or sha256(path) != expected['sha256']:
            raise ValueError(f'Original Kingdom Rush bundled library fingerprint mismatch: {name}')
        receipt[name] = dict(expected)
    return receipt


def verify_loaded_libraries(game, manifest, maps):
    """Reject system/override libraries shadowing a locked bundled dependency."""
    loaded = {}
    for line in maps.splitlines():
        fields = line.split(None, 5)
        if len(fields) != 6 or not fields[5].startswith('/'):
            continue
        raw = fields[5]
        path = Path(raw.removesuffix(' (deleted)'))
        if path.name not in manifest['bundled_libraries']:
            continue
        expected = (Path(game) / path.name).resolve()
        if raw.endswith(' (deleted)') or path.resolve() != expected:
            raise RuntimeError(f'Kingdom Rush loaded an unlocked library: {path.name}')
        loaded[path.name] = str(path)
    for required in ('liblove.so.0', 'libluajit-5.1.so.2', 'libphysfs.so.1', 'libSDL2-2.0.so.0'):
        if required not in loaded:
            raise RuntimeError(f'Kingdom Rush library mapping not verified: {required}')
    return loaded


class KingdomSession(Desktop):
    def __init__(self, output, level=12, game_seconds=1800, gradient=False, difficulty=3):
        super().__init__(output)
        self.manifest = json.loads((HERE / 'manifest.json').read_text())
        if type(level) is not int or str(level) not in self.manifest['levels']:
            raise ValueError('Unsupported original Kingdom Rush level')
        if type(game_seconds) is not int or game_seconds not in ((1800,2400) if gradient else (1800,)):
            raise ValueError("Unsupported Kingdom Rush simulation budget")
        if type(difficulty) is not int or difficulty not in (2,3) or (not gradient and difficulty != 3):
            raise ValueError('Unsupported original Kingdom Rush difficulty')
        self.difficulty = difficulty
        self.gradient=gradient
        self.game_seconds = game_seconds
        self.level = level
        self.clock = None

    def start(self):
        game = Path(os.environ.get('KINGDOM_FRONTIERS_GAME_DIR', DEFAULT_GAME))
        self.game_directory = game.resolve()
        library_receipt = verify_bundled_libraries(game, self.manifest)
        archive = game / 'Kingdom Rush Frontiers'
        actual = sha256(archive)
        if actual != self.manifest['executable']['sha256']:
            raise ValueError('Original Kingdom Rush executable fingerprint mismatch')
        profile_name='gradient-profile' if self.gradient else 'fixed-profile'
        profile_receipt = json.loads((HERE / (profile_name+'-receipt.json')).read_text())
        if sha256(HERE / (profile_name+'-slot.lua')) != profile_receipt['profile_sha256']:
            raise ValueError('Locked Kingdom Rush progression profile fingerprint mismatch')
        self.private.mkdir(parents=True, exist_ok=True)
        self.private.chmod(0o700)
        source = self.private / 'source'
        source.mkdir(exist_ok=False)
        engine = self.private / 'love-original-engine'
        with archive.open('rb') as stream:
            engine.write_bytes(stream.read(self.manifest['engine_prefix_bytes']))
        if sha256(engine) != self.manifest['engine_prefix_sha256']:
            raise ValueError('Original native engine prefix mismatch')
        engine.chmod(0o755)
        with zipfile.ZipFile(archive) as original:
            (source / 'conf.lua').write_bytes(original.read('conf.lua'))
            (source / 'gamebench_original_main.lua').write_bytes(original.read('main.lua'))
        # Pass paths as environment data; no executable/path interpolation into Lua.
        (source / 'main.lua').write_text(MOUNT_SCRIPT + (HERE / 'observer.lua').read_text())
        profile = self.private / 'home/.local/share/love/kingdom_rush_frontiers'
        profile.mkdir(parents=True)
        for src, dest in [('settings.lua', 'settings.lua'), ('global.lua', 'global.lua'), (profile_name+'-slot.lua', 'slot_1.lua')]:
            (profile / dest).write_bytes((HERE / src).read_bytes())
        self.source_receipt = {name: sha256(source / name) for name in ['main.lua', 'conf.lua', 'gamebench_original_main.lua']}
        self.source_receipt.update(archive=actual, profile=sha256(profile / 'slot_1.lua'))
        self.source_receipt['bundled_libraries'] = library_receipt
        (self.private / 'source-receipt.json').write_text(json.dumps(self.source_receipt, indent=2))
        super().start()
        self.launch([str(engine), str(source), '-level', str(self.level), '-diff', str(self.difficulty), '-mode', '1',
                     '-localuser', '1', '-width', '1280', '-height', '720', '-fps', '60', '-windowed'], game,
                    {'LD_LIBRARY_PATH': str(game), 'VGL_FPS': '60', 'GAMEBENCH_KRF_DIR': str(self.private),
                     'GAMEBENCH_KRF_GRADIENT':'1' if self.gradient else '0',
                     'GAMEBENCH_KRF_ARCHIVE': str(archive), 'GAMEBENCH_KRF_PHYSFS': str(game / 'libphysfs.so.1'),
                     # A private Xvfb has no desktop session bus. Avoid SDL retrying
                     # dbus-launch via fork on every event pump. No game rule changes.
                     'DBUS_SESSION_BUS_ADDRESS': 'unix:path=' + str(self.private / 'unavailable-dbus')})
        self.wait_ready()
        return self

    def wait_ready(self, timeout=180):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if (self.private / 'native-error.json').exists() or self.game.poll() is not None:
                raise RuntimeError('Native Kingdom Rush setup failed; inspect private logs')
            ack = self.private / 'clock-ack.json'
            if ack.exists():
                state = json.loads(ack.read_text())
                if state.get('id') == 'bootstrap':
                    self.validate_initial(state)
                    from integrations.native_graphics import verify_native_renderer
                    renderer = state.get('renderer', {})
                    self.graphics = verify_native_renderer(self.graphics, renderer.get('device', ''), renderer.get('vendor', ''))
                    self.graphics.update(api=renderer.get('api'), version=renderer.get('version'))
                    maps = Path(f'/proc/{self.game.pid}/maps').read_text()
                    loaded = verify_loaded_libraries(self.game_directory, self.manifest, maps)
                    (self.private / 'loaded-libraries.json').write_text(json.dumps(loaded, indent=2))
                    self.clock = KingdomClock(self.private, self.game, state)
                    self.clock.maximum_frames = self.game_seconds * 60
                    self.metadata = {'native_game': 'Kingdom Rush Frontiers', 'version': self.manifest['version'],
                                     'level': self.level, 'mode': 1, 'difficulty': self.difficulty, 'seed': self.manifest['seed'],
                                     'viewport': [1280, 720], 'source_receipt': self.source_receipt,
                                     'graphics': self.graphics, 'loaded_bundled_libraries': loaded,
                                     'clock': 'original-update-60hz-with-present-ack',
                                     'qualification': 'entry verified; task-specific GUI/scoring qualification and model calibration require separate evidence'}
                    self.focus()
                    return state
            time.sleep(.05)
        raise TimeoutError('Kingdom Rush setup still pending; original process preserved')

    def validate_initial(self, state):
        s = state['state']
        expected = self.manifest['levels'][str(self.level)]
        identity = (s['level_idx'], s['level_mode'], s['level_difficulty'], s['tick'], s['wave_group_number'], s['lives'], s['player_gold'])
        if identity != (self.level, 1, self.difficulty, 120, 0, 20, expected['initial_gold']):
            raise RuntimeError('Original level handoff does not match locked task conditions')
        # Original level14 also supplies a level-local dwarf hero without upgrade skills.
        # Validate the selected profile hero by native identity, regardless of table order.
        heroes = [e for e in state['entities'].values() if e.get('hero') and e.get('template_name') == 'hero_alric']
        if len(heroes) != 1 or s.get('selected_hero') != 'hero_alric':
            raise RuntimeError('Native selected hero fixture mismatch')
        hero = heroes[0]['hero']
        points = sum(sum(skill['hr_cost'][str(i)] for i in range(1, skill['level'] + 1)) for skill in hero['skills'].values())
        if hero['level'] != 10 or points != 30 or state['progression']['native_progress'] != 66:
            raise RuntimeError('Native hero/progression fixture mismatch')
        if set(state['progression']['upgrades'].values()) != {5}:
            raise RuntimeError('Native upgrade fixture mismatch')
        if state.get('terminal') or state['remaining'] != 0 or state['boot']:
            raise RuntimeError('Native handoff is not paused at an untouched wave')
        if self.gradient:
            gui = state.get('gui')
            if not isinstance(gui, dict) or gui.get('notification_visible') is not False or gui.get('pause_visible') is not False:
                raise RuntimeError('Native handoff is blocked by an original GUI modal')

    def state(self):
        if self.clock is None:
            raise RuntimeError('Kingdom Rush has no acknowledged ready boundary')
        return self.clock.private_state()

    def score_evidence(self):
        from .tasks import PROTOCOL, fingerprint
        if self.gradient:
            from .gradient import PROTOCOL,fingerprint
        final = self.state()
        event_path = self.private / 'native-events.jsonl'
        event_bytes = event_path.read_bytes()
        events = [json.loads(line) for line in event_bytes.splitlines()]
        if len(events) != final['event_seq']:
            raise RuntimeError('Native event log is not complete at the acknowledged boundary')
        return {'native_score_protocol': PROTOCOL, 'native_score_fingerprint': fingerprint(),
                'source_receipt': self.source_receipt,
                'task_budget': {'game_seconds':self.game_seconds, 'initial_frame':self.clock.initial_frame, 'advanced_frames':final['frame']-self.clock.initial_frame},
                'contract': json.loads((self.private / 'native-task-contract.json').read_text()),
                'initial': json.loads((self.private / 'checkpoint-bootstrap.json').read_text()),
                'final': final, 'native_event_stream': {'path': str(event_path), 'bytes':len(event_bytes), 'sha256': hashlib.sha256(event_bytes).hexdigest()},
                'attempts': self.score_attempts(final)}

    def score_attempts(self, final):
        # At every acknowledged decision, retain only each attempt's latest
        # native state; the raw command checkpoints remain on disk for audit.
        if not hasattr(self, '_attempt_starts'):
            initial = json.loads((self.private / 'checkpoint-bootstrap.json').read_text())
            self._attempt_starts = {initial['episode']: initial}
            self._attempt_endings = {}
        episode = final['episode']
        if episode not in self._attempt_starts:
            path = self.private / f'episode-bootstrap-{episode}.json'
            if path.exists():
                self._attempt_starts[episode] = json.loads(path.read_text())
        self._attempt_endings[episode] = final
        return [{'initial':self._attempt_starts[key], 'final':state}
                for key,state in sorted(self._attempt_endings.items()) if key in self._attempt_starts]

    def budget_exhausted(self):
        return self.state()['frame'] - self.clock.initial_frame >= self.game_seconds * 60
