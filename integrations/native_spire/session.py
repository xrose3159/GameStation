"""Isolated native processes, screenshot/input boundary, and private judge."""
from __future__ import annotations

import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time
import zipfile

from . import PROTOCOL
from .tasks import FULL_RUN_PROTOCOL, GRADIENT_PROTOCOL, a20_preferences, gradient_preferences, task_spec

WIDTH, HEIGHT = 1280, 720
from integrations.assets import asset_path
DEFAULT_GAME = str(asset_path('slay-the-spire-linux/game/Slay the Spire'))


def write_json(path, data):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def sha256(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.hexdigest()


def validate_action(name, arguments):
    """Reject ambiguous, extra, and out-of-range inputs before touching X11."""
    if not isinstance(arguments, dict):
        raise ValueError('Tool arguments must be an object')
    args = dict(arguments)
    args.pop('reasoning', None)
    fields = {'mouse_click': {'x', 'y'}, 'mouse_move': {'x', 'y'},
              'mouse_drag': {'x1', 'y1', 'x2', 'y2'}, 'key_press': {'key'},
              'mouse_scroll': {'x', 'y', 'delta'},
              'wait': {'seconds'}, 'screenshot': set()}
    if name not in fields or set(args) != fields[name]:
        raise ValueError('Unknown tool or unexpected/missing arguments')
    for field, value in args.items():
        if field.startswith(('x', 'y')):
            limit = WIDTH if field.startswith('x') else HEIGHT
            if type(value) is not int or not 0 <= value < limit:
                raise ValueError(f'{field} must be a pixel coordinate inside the viewport')
    if name == 'key_press':
        key = args['key']
        allowed = {'Escape', 'Return', 'space', 'Tab', 'BackSpace',
                   'Left', 'Right', 'Up', 'Down'} | set('abcdefghijklmnopqrstuvwxyz0123456789')
        if not isinstance(key, str) or key not in allowed:
            raise ValueError('Unsupported key')
    if name == 'wait':
        value = args['seconds']
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 5:
            raise ValueError('wait seconds must be in (0, 5]')
    if name == 'mouse_scroll':
        if type(args['delta']) is not int or not 1 <= abs(args['delta']) <= 10:
            raise ValueError('Scroll delta must be an integer in [-10, -1] or [1, 10]')
    return args


class NativeSession:
    def __init__(self, output, game_dir=None, settle_seconds=.8, protocol=PROTOCOL, public_observer=False, character='IRONCLAD', ascension=20):
        self.public_observer = public_observer
        self.clock = None
        self.output = Path(output).resolve()
        self.source = Path(game_dir or os.getenv('SPIRE_GAME_DIR', DEFAULT_GAME)).resolve()
        self.settle_seconds = settle_seconds
        self.protocol = protocol
        self.task = task_spec(protocol, character, ascension)
        if not math.isfinite(settle_seconds) or not 0 <= settle_seconds <= 5:
            raise ValueError('settle_seconds must be in [0, 5]')
        self.processes = []
        self.connection = None
        self.lease = None
        self.work = self.output / 'private' / 'game'
        self.judge_path = self.output / 'private' / 'judge.json'

    def _spawn(self, name, command, **kwargs):
        with (self.output / 'private' / f'{name}.log').open('ab') as log:
            proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log,
                                    stderr=subprocess.STDOUT, start_new_session=True, **kwargs)
        self.processes.append(proc)
        return proc

    def start(self):
        from Xlib import X, display
        if not (self.source / 'desktop-1.0.jar').is_file():
            raise FileNotFoundError('Set SPIRE_GAME_DIR to the installed original game directory')
        self.work.mkdir(parents=True, exist_ok=False)
        self.work.parent.chmod(0o700)
        # Link only immutable runtime assets. Preferences, saves, runs and logs
        # always belong to this episode, never to the user's original install.
        for name in ('desktop-1.0.jar', 'jre'):
            (self.work / name).symlink_to(self.source / name, target_is_directory=name == 'jre')
        (self.work / 'preferences').mkdir()
        (self.work / 'info.displayconfig').write_text('1280\n720\n60\nfalse\nfalse\ntrue\n')
        write_json(self.work / 'preferences' / 'STSPlayer', {'name': 'gamebench', 'alias': 'gamebench'})
        write_json(self.work / 'preferences' / 'STSSaveSlots',
                   {'DEFAULT_SLOT': '0', 'PROFILE_NAME': 'gamebench', 'COMPLETION': '0', 'PLAYTIME': '0'})
        write_json(self.work / 'preferences' / 'STSGameplaySettings',
                   {'LANGUAGE': 'ENG', 'Upload Data': 'false', 'Fast Mode': 'true',
                    'Screen Shake': 'false', 'Controller Enabled': 'false',
                    'Ascension Mode Default': 'true' if self.task['ascension'] else 'false'})
        if self.protocol == FULL_RUN_PROTOCOL:
            for name, values in a20_preferences().items():
                write_json(self.work / 'preferences' / name, values)
        elif self.protocol == GRADIENT_PROTOCOL:
            for name, values in gradient_preferences(self.task['ascension']).items():
                write_json(self.work / 'preferences' / name, values)
        self.profile_hashes = {p.name: sha256(p) for p in sorted((self.work / 'preferences').iterdir())}
        javac = os.getenv('JAVAC') or shutil.which('javac')
        if not javac:
            raise RuntimeError('A JDK with javac is required to build the read-only judge')
        classes = self.work.parent / 'classes'
        classes.mkdir()
        source = Path(__file__).parent / 'judge' / 'Observer.java'
        sources = [str(source), str(source.with_name('Progress.java')), str(Path(__file__).resolve().parents[2] / 'harness/native/SpireClock.java')]
        if self.public_observer:
            sources.append(str(Path(__file__).resolve().parents[2] / 'harness/native/PublicSpire.java'))
        subprocess.run([javac, '-XDignore.symbol.file', '-source', '8', '-target', '8', '-cp', str(self.source / 'desktop-1.0.jar'),
                        '-d', str(classes), *sources], check=True, capture_output=True)
        agent = self.work.parent / 'observer.jar'
        with zipfile.ZipFile(agent, 'w') as archive:
            archive.writestr('META-INF/MANIFEST.MF',
                             'Manifest-Version: 1.0\nPremain-Class: gamebench.Observer\n\n')
            for path in sorted(classes.rglob('*.class')):
                archive.write(path, str(path.relative_to(classes)))
        for number in range(100, 200):
            lease = open(f'/tmp/gamebench-native-spire-{number}.lock', 'a')
            try:
                fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                lease.close()
                continue
            if Path(f'/tmp/.X11-unix/X{number}').exists() or Path(f'/tmp/.X{number}-lock').exists():
                lease.close()
                continue
            self.lease, self.display_name = lease, f':{number}'
            break
        else:
            raise RuntimeError('No unused X11 display available')
        xvfb = self._spawn('xvfb', ['Xvfb', self.display_name, '-screen', '0', '1280x720x24',
                                  '-nolisten', 'tcp', '+extension', 'GLX', '+extension', 'XTEST'])
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if xvfb.poll() is not None:
                raise RuntimeError('Xvfb exited; see private/xvfb.log')
            try:
                self.connection = display.Display(self.display_name)
                break
            except Exception:
                time.sleep(.1)
        if self.connection is None:
            raise RuntimeError('Xvfb startup timed out')
        # Dedicated display: disable server-side repeats so a delayed frame cannot
        # turn a seed digit into two keystrokes under CPU contention.
        self.connection.change_keyboard_control(auto_repeat_mode=X.AutoRepeatModeOff)
        self.connection.sync()
        env = dict(os.environ, DISPLAY=self.display_name, ALSOFT_DRIVERS='null')
        # LibGDX/Steam JNI loaders extract native libraries under java.io.tmpdir.
        # Concurrent episodes must never truncate a library mapped by another JVM.
        native_tmp=self.work.parent/'native-tmp';native_tmp.mkdir()
        # The game process does not need model or connector credentials.
        for key in list(env):
            if any(word in key.upper() for word in ('API_KEY', 'TOKEN', 'SECRET', 'PASSWORD')):
                env.pop(key)
        if self.public_observer:
            env['GAMEBENCH_SPIRE_CLOCK']=str(self.work.parent)
        from integrations.native_graphics import native_launch
        command, env, graphics = native_launch(
            [str(self.source / 'jre/bin/java'), '-Xmx1G', '-Dsun.java2d.dpiaware=true',f'-Djava.io.tmpdir={native_tmp}',
             '-Dgamebench.spire.netHp='+str(self.protocol == GRADIENT_PROTOCOL).lower(),
             f'-javaagent:{agent}={self.judge_path}', '-jar', 'desktop-1.0.jar'], env)
        game = self._spawn('game', command, cwd=self.work, env=env)
        self.game_process = game
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            if game.poll() is not None:
                raise RuntimeError('Game exited; see private/game.log')
            if self.focus() and self.judge_path.exists():
                break
            time.sleep(.25)
        else:
            raise RuntimeError('Native game window/judge did not become ready')
        from integrations.native_graphics import verify_native_renderer
        state = self.judge()
        graphics = verify_native_renderer(graphics, state.get('gl_renderer'), state.get('gl_vendor', ''))
        self.metadata = {'display': self.display_name, 'viewport': [WIDTH, HEIGHT],
                         'graphics': graphics,
                         'game_jar_sha256': sha256(self.source / 'desktop-1.0.jar'),
                         'judge_source_sha256': sha256(source), 'clock': 'native_turn_based_wall',
                         'language': 'ENG', 'profile': self.task['profile'], 'task': self.task,
                         'initial_profile_hashes': self.profile_hashes, 'fast_mode': True,
                         'settle_seconds': self.settle_seconds}
        return self

    def focus(self):
        from Xlib import X
        for window in self.connection.screen().root.query_tree().children:
            if window.get_attributes().map_state == X.IsViewable and 'Slay' in (window.get_wm_name() or ''):
                window.set_input_focus(X.RevertToParent, X.CurrentTime)
                self.connection.sync()
                return True
        return False

    def capture(self, path):
        from PIL import ImageGrab
        if self.game_process.poll() is not None:
            raise RuntimeError('Game process exited')
        image = ImageGrab.grab(xdisplay=self.display_name)
        if image.size != (WIDTH, HEIGHT):
            raise RuntimeError('Unexpected screenshot dimensions')
        image.save(path)
        return Path(path)

    def judge(self):
        if self.game_process.poll() is not None:raise RuntimeError('Spire exited')
        state = json.loads(self.judge_path.read_text())
        if self.clock is None and time.time() * 1000 - state['observed_at_ms'] > 5000:
            raise RuntimeError('Judge heartbeat is stale')
        return state

    def execute(self, name, arguments):
        from Xlib import X, XK
        from Xlib.ext import xtest
        args = validate_action(name, arguments)
        if self.game_process.poll() is not None or not self.focus():
            raise RuntimeError('Game process/window is unavailable')
        connection = self.connection

        def move(x, y):
            xtest.fake_input(connection, X.MotionNotify, x=x, y=y)
            connection.sync()

        if name in ('mouse_click', 'mouse_move'):
            move(args['x'], args['y'])
            if name == 'mouse_click':
                time.sleep(.05)
                xtest.fake_input(connection, X.ButtonPress, 1)
                connection.sync()
                try:
                    time.sleep(.08)
                finally:
                    xtest.fake_input(connection, X.ButtonRelease, 1)
        elif name == 'mouse_scroll':
            move(args['x'], args['y'])
            button = 5 if args['delta'] > 0 else 4
            for _ in range(abs(args['delta'])):
                xtest.fake_input(connection, X.ButtonPress, button)
                xtest.fake_input(connection, X.ButtonRelease, button)
                connection.sync()
                time.sleep(.05)
        elif name == 'mouse_drag':
            move(args['x1'], args['y1'])
            xtest.fake_input(connection, X.ButtonPress, 1)
            connection.sync()
            try:
                for step in range(1, 21):
                    move(round(args['x1'] + (args['x2'] - args['x1']) * step / 20),
                         round(args['y1'] + (args['y2'] - args['y1']) * step / 20))
                    time.sleep(.025)
            finally:
                xtest.fake_input(connection, X.ButtonRelease, 1)
        elif name == 'key_press':
            code = connection.keysym_to_keycode(XK.string_to_keysym(args['key']))
            if not code:
                raise ValueError('Key is absent from X11 keymap')
            xtest.fake_input(connection, X.KeyPress, code)
            connection.sync()
            try:
                time.sleep(.03)
            finally:
                xtest.fake_input(connection, X.KeyRelease, code)
        elif name == 'wait':
            time.sleep(args['seconds'])
        connection.sync()
        if name not in ('wait', 'screenshot'):
            time.sleep(self.settle_seconds)
        return {'ok': True, 'meaning': 'input delivered; inspect the next screenshot to verify its effect'}

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None
        for proc in reversed(self.processes):
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait(timeout=5)
        if self.lease is not None:
            self.lease.close()
            self.lease = None

    def __enter__(self):
        try:
            return self.start()
        except BaseException:
            self.close()
            raise

    def __exit__(self, *args):
        self.close()
