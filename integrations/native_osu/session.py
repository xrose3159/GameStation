"""Deterministic original osu!mania task entry; no model-driven menu navigation."""
from __future__ import annotations
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import time
import zipfile

from ..entry import ready_record
from . import PROTOCOL
from .charts import DEFAULT_CHART, select

from integrations.assets import asset_path, runtime_path
BASE=Path(os.environ.get('OSU_GAME_ROOT', str(asset_path('osu-lazer'))))
DOWNLOADS=Path(os.environ.get('OSU_DOWNLOADS_DIR', str(BASE/'downloads')))
CHART='Soleily - Renatus (ExPew) [Normal].osu'
CHART_SHA='f07c4956667b537993788769ceaf5fc70e917ac9602cf157149752b292780d3d'
ARCHIVE_SHA='b154d121d4a8e1bbc51c196ecbf95d2c3b1e2b3b4bf77e3dfaeb2df3db625594'
TITLE='Soleily - Renatus (ExPew) [Normal]'

def namespace_path(path):
    """Keep host /tmp assets reachable after the game mounts its private /tmp."""
    path=Path(path).absolute()
    if path==Path('/tmp') or Path('/tmp') in path.parents:
        return Path(f'/proc/{os.getpid()}/root')/str(path).lstrip('/')
    return path

def selected_chart_matches(text, title=TITLE):
    updates=[line for line in text.splitlines() if 'Game-wide working beatmap updated to ' in line]
    return bool(updates and updates[-1].endswith(title))

def gameplay_started(text):
    index=text.rfind('entered SoloPlayer')
    return index>=0 and 'GameplayClockContainer started via call to StartGameplayClock' in text[index:]


def graphics_from_log(metadata, text):
    from integrations.native_graphics import verify_native_renderer
    renderers = re.findall(r'GL Renderer:\s*([^\r\n]+)', text)
    vendors = re.findall(r'GL Vendor:\s*([^\r\n]+)', text)
    return verify_native_renderer(metadata, renderers[-1].strip() if renderers else None,
                                  vendors[-1].strip() if vendors else '')

def playfield_visible(frame):
    """Pinned 1280x720 default skin: all seven unpressed receptor bars visible.

    This is an entry guard, not a note detector or an agent observation filter.
    Reject the background-only transition even after the gameplay log fires.
    """
    if frame.size!=(1280,720):return False
    pixels=frame.convert('RGB')
    for x in (437,495,553,640,726,784,842):
        bar=[pixels.getpixel((x+dx,585)) for dx in range(-12,13)]
        if sum(min(rgb)>=170 and max(rgb)-min(rgb)<=12 for rgb in bar)<23:return False
    return True

def stage_chart(source,destination,chart_id=DEFAULT_CHART):
    """Single-chart library; preserve original chart/audio/art bytes exactly."""
    config=select(chart_id)
    if hashlib.sha256(Path(source).read_bytes()).hexdigest()!=config['archive_sha256']:
        raise ValueError('Original archive fingerprint mismatch')
    with zipfile.ZipFile(source) as src,zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as dst:
        if hashlib.sha256(src.read(config['archive_member'])).hexdigest()!=config['chart_sha256']:raise ValueError('Chart mismatch')
        for info in src.infolist():
            if not info.filename.endswith('.osu') or info.filename==config['archive_member']:dst.writestr(info,src.read(info))

class OsuSession:
    def __init__(self,output,base=BASE,score_observer=False,chart_id=DEFAULT_CHART,gradient=False):
        self.gradient=gradient
        self.config=select(chart_id);self.chart_id=chart_id
        self.score_observer=score_observer
        self.output=Path(output).resolve();self.base=Path(base)
        self.xvfb=self.game=self.connection=self.lease=None
        self.ready=False;self.started=False;self.events=[]

    def log_text(self):
        return '\n'.join(p.read_text(errors='replace') for p in sorted(self.logs.glob('*.runtime.log')))

    def capture(self,path):
        from PIL import ImageGrab
        ImageGrab.grab(xdisplay=self.display).save(path)

    def key(self,name,hold=.05):
        from Xlib import X,XK
        from Xlib.ext import xtest
        code=self.connection.keysym_to_keycode(XK.string_to_keysym(name))
        xtest.fake_input(self.connection,X.KeyPress,code);self.connection.sync()
        try:time.sleep(hold)
        finally:xtest.fake_input(self.connection,X.KeyRelease,code);self.connection.sync()

    def click(self,x,y):
        from Xlib import X
        from Xlib.ext import xtest
        xtest.fake_input(self.connection,X.MotionNotify,x=x,y=y)
        xtest.fake_input(self.connection,X.ButtonPress,1);self.connection.sync()
        try:time.sleep(.06)
        finally:xtest.fake_input(self.connection,X.ButtonRelease,1);self.connection.sync()

    def wait_log(self,predicate,timeout=45):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if self.game.poll() is not None:raise RuntimeError('osu! exited during setup')
            text=self.log_text()
            if predicate(text):return text
            time.sleep(.05)
        self.capture(self.output/'setup-failure.png')
        raise RuntimeError('osu! did not reach the required task screen; inspect setup-failure.png and private logs')

    def start(self):
        self._launch()
        return self.begin()

    def _launch(self):
        from Xlib import display,X
        if self.gradient:
            from .gradient import load
            for name,digest in load()['original_scoring_assemblies'].items():
                if hashlib.sha256((self.base/'app/usr/bin'/name).read_bytes()).hexdigest()!=digest:
                    raise ValueError('Original native mania scoring assembly changed: '+name)
        self.output.mkdir(parents=True,exist_ok=False)
        self.profile=self.output/'profile';data=self.profile/'data/osu';data.mkdir(parents=True)
        self.logs=data/'logs'
        # New Realm database: no scores, resumes, enabled mods or account copied.
        (data/'game.ini').write_text('Ruleset = mania\nShowFirstRunSetup = False\nShowMobileDisclaimer = False\nVersion = 2026.1005.0-lazer\nShowConvertedBeatmaps = False\nAutomaticallyDownloadMissingBeatmaps = False\nMenuMusic = False\nMenuVoice = False\nAudioOffset = 0\nAutomaticallyAdjustBeatmapOffset = False\n')
        (data/'framework.ini').write_text('WindowedSize = 1280x720\nWindowMode = Windowed\nWindowedPositionX = 0\nWindowedPositionY = 0\nRenderer = OpenGL\nFrameSync = Limit2x\nExecutionMode = SingleThread\nConfineMouseMode = Never\nVolumeUniversal = 0\n')
        # Disable relative pointer mode only; retain the game's original bindings.
        (data/'input.json').write_text(json.dumps({'InputHandlers':[{'$type':'osu.Framework.Input.Handlers.Mouse.MouseHandler, osu.Framework','UseRelativeMode':False,'Enabled':True}]}))
        archive=self.output/'task.osz';stage_chart(DOWNLOADS/self.config['archive_file'],archive,self.chart_id)
        for number in range(185,215):
            lease=open(f'/tmp/gamebench-osu-entry-{number}.lock','a')
            try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:lease.close();continue
            if Path(f'/tmp/.X11-unix/X{number}').exists() or Path(f'/tmp/.X{number}-lock').exists():lease.close();continue
            self.lease=lease;self.display=f':{number}';break
        else:raise RuntimeError('No free private display')
        self.xvfb=subprocess.Popen(['Xvfb',self.display,'-screen','0','1280x720x24','-nolisten','tcp',
                                   '+extension','GLX','+extension','XTEST'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(60):
            try:self.connection=display.Display(self.display);break
            except Exception:time.sleep(.1)
        if self.connection is None:raise RuntimeError('Private display failed')
        self.connection.change_keyboard_control(auto_repeat_mode=X.AutoRepeatModeOff)
        self.connection.sync()
        compat=Path(os.environ.get('OSU_MESA_COMPAT_ROOT', str(runtime_path('mesa-compat/root'))))
        env=os.environ.copy()
        for k in list(env):
            if any(s in k.upper() for s in ('API_KEY','TOKEN','SECRET','PASSWORD')):env.pop(k)
        env.update(DISPLAY=self.display,
          LIBGL_DRIVERS_PATH=str(namespace_path(compat/'usr/lib/x86_64-linux-gnu/dri')),DOTNET_PROCESSOR_COUNT='4',SDL_VIDEODRIVER='x11',OSU_EXTERNAL_UPDATE_PROVIDER='gamebench-pinned-local')
        for key,sub in [('XDG_DATA_HOME','data'),('XDG_CONFIG_HOME','config'),('XDG_CACHE_HOME','cache'),('XDG_RUNTIME_DIR','run')]:
            path=self.profile/sub;path.mkdir(exist_ok=True);env[key]=str(namespace_path(path))
        (self.profile/'run').chmod(0o700)
        # .NET's global mutex uses /tmp/.dotnet even when TMPDIR is changed.
        # A private mount namespace isolates BOTH mutexes and named pipes.
        ipc=self.output/'private-tmp';ipc.mkdir()
        (ipc/'.X11-unix').symlink_to(f'/proc/{os.getpid()}/root/tmp/.X11-unix')
        env.update(TMPDIR='/tmp',TMP='/tmp',TEMP='/tmp')
        libs=[self.base/'sysroot/lib/x86_64-linux-gnu',compat/'usr/lib/x86_64-linux-gnu',compat/'lib/x86_64-linux-gnu',self.base/'libs',self.base/'app/usr/bin']
        library_path=':'.join(str(namespace_path(p)) for p in libs)+':/lib64:/usr/lib64'
        # Host unshare/mount/nsenter must use the host libc. The osu! loader
        # receives its newer libc via --library-path, not the host environment.
        env['LD_LIBRARY_PATH']=str(namespace_path(self.base/'libs'))
        for k in ('MESA_GL_VERSION_OVERRIDE','MESA_GLSL_VERSION_OVERRIDE'):env.pop(k,None)
        cmd=[str(namespace_path(self.base/'app/usr/bin/osu-ld.so')),'--library-path',library_path,str(namespace_path(self.base/'app/usr/bin/osu!'))]
        from integrations.native_graphics import native_launch
        cmd,env,self.graphics=native_launch(cmd,env)
        if self.graphics['profile']=='gpu':
            # An explicit loader search path takes precedence over LD_LIBRARY_PATH.
            # Put NVIDIA ahead of the legacy Mesa compatibility libraries here too.
            index=cmd.index('--library-path')+1
            cmd[index]=env.get('LD_LIBRARY_PATH','')+':'+cmd[index]
        self.command=cmd;self.env=env;self.archive=archive
        isolated=['unshare','--mount','--propagation','private','--','sh','-c',
                  'mount --bind "$1" /tmp && shift && exec "$@"','osu-entry',str(ipc),*cmd]
        if self.score_observer:
            from harness.native.osu_hook import prepare
            hook,modified=prepare(self.base,self.output)
            private=self.output/'private';private.mkdir(exist_ok=True);private.chmod(0o700)
            env['DOTNET_STARTUP_HOOKS']=str(namespace_path(hook))
            env['GAMEBENCH_OSU_CLOCK']=str(namespace_path(private))
            if self.gradient:env['GAMEBENCH_OSU_GRADIENT']='1'
            env['GAMEBENCH_OSU_JUDGE']=str(namespace_path(private/'judgements.jsonl'))
            isolated=['unshare','--mount','--propagation','private','--','sh','-c',
                      'mount --bind "$1" /tmp && mount --bind "$2" "$3" && mount --bind "$4" "$5" && mount --bind "$6" "$7" && shift 7 && exec "$@"',
                      'osu-harness',str(ipc),str(namespace_path(modified)),
                      str(namespace_path(self.base/'app/usr/bin/osu.Game.dll')),
                      str(namespace_path(modified.parent/'osu!.runtimeconfig.json')),
                      str(namespace_path(self.base/'app/usr/bin/osu!.runtimeconfig.json')),
                      str(namespace_path(modified.parent/'osu.Framework.dll')),str(namespace_path(self.base/'app/usr/bin/osu.Framework.dll')),*cmd]
        with (self.output/'process.log').open('wb') as log:
            self.game=subprocess.Popen(isolated,cwd=self.base/'app',env=env,stdout=log,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+100
        while time.monotonic()<deadline:
            for w in self.connection.screen().root.query_tree().children:
                if w.get_attributes().map_state==X.IsViewable and 'osu!' in (w.get_wm_name() or '').lower():
                    w.configure(x=0,y=0,width=1280,height=720);w.set_input_focus(X.RevertToParent,X.CurrentTime);self.connection.sync();self.window=w
                    startup_log=self.wait_log(lambda t:'MainMenu' in t,timeout=100)
                    self.graphics=graphics_from_log(self.graphics,startup_log)
                    with (self.output/'import.log').open('wb') as log:
                        subprocess.run(['nsenter',f'--mount=/proc/{self.game.pid}/ns/mnt','--',*self.command,str(namespace_path(self.archive))],cwd=self.base/'app',env=self.env,stdout=log,stderr=subprocess.STDOUT,timeout=45,check=True)
                    return self._select_chart()
            if self.game.poll() is not None:raise RuntimeError('osu! launch failed')
            time.sleep(.1)
        raise RuntimeError('osu! window not ready')

    def _select_chart(self):
        self.wait_log(lambda t:'MainMenu' in t or 'SoloSongSelect' in t,timeout=100)
        # Native import may present the chart directly; otherwise enter Solo.
        for _ in range(12):
            text=self.log_text()
            if 'entered SoloSongSelect' in text or 'loading SoloSongSelect' in text:break
            buttons=[line for line in text.splitlines() if "ButtonSystem's state changed" in line]
            if buttons and (buttons[-1].endswith(' to Play') or buttons[-1].endswith(' to TopLevel')):
                self.click(590,380)
            else:self.click(640,380)
            time.sleep(.5)
        text=self.wait_log(lambda t:'entered SoloSongSelect' in t and selected_chart_matches(t,self.config['selection_title']),timeout=45)
        # Only the locked original chart is installed. Confirm the actual selected map.
        updates=[line for line in text.splitlines() if 'Game-wide working beatmap updated to ' in line]
        if not updates or not updates[-1].endswith(self.config['selection_title']):raise RuntimeError('Wrong selected chart')
        self.capture(self.output/'setup-selected.png')
        self.ready=True
        return {'selected_chart':self.config['selection_title'],'chart_sha256':self.config['chart_sha256'],'model_calls':0,'status':'prepared'}

    def begin(self):
        if not self.ready or self.started:raise RuntimeError('Task must be prepared exactly once before begin')
        if self.score_observer:
            from harness.native.frame_clock import FrameClock
            self.clock=FrameClock(self.output/'private',self.game,hz=240)
            (self.output/'private'/'arm').touch()
            # Arm before native start, so host screenshot polling cannot choose
            # either the chart phase or the amount of entry animation rendered.
            (self.output/'private'/'enable').touch()
        self.key('Return');self.wait_log(gameplay_started,timeout=45)
        from PIL import ImageGrab
        render_start=time.monotonic()
        if self.score_observer:
            self.clock.wait(timeout=30)
            frame=ImageGrab.grab(xdisplay=self.display)
            if not playfield_visible(frame):
                frame.save(self.output/'setup-failure.png')
                raise RuntimeError('osu! playfield not visible at fixed native entry')
        else:
            while True:
                frame=ImageGrab.grab(xdisplay=self.display)
                if playfield_visible(frame):break
                if self.game.poll() is not None or time.monotonic()-render_start>1:
                    frame.save(self.output/'setup-failure.png')
                    raise RuntimeError('osu! playfield not visible within opening lead-in')
                time.sleep(.02)
        self.started=True
        frame.save(self.output/'first-observation.png')
        return ready_record(self.output,PROTOCOL,self.config['selection_title']+' / 7K gameplay',
            graphics=self.graphics,clock='decision_pause_240hz' if self.score_observer else 'native_realtime',
            chart_sha256=self.config['chart_sha256'],mods=[],speed=1,audio_observation=False,
            playfield_visible=True,render_ready_wait_s=time.monotonic()-render_start,
            entry_render_frames=240 if self.score_observer else None,
            first_observation='first-observation.png',score_runner_available=self.score_observer)

    def close(self):
        if self.connection:self.connection.close();self.connection=None
        for p in (self.game,self.xvfb):
            if p is not None and p.poll() is None:
                p.terminate()
                try:p.wait(timeout=8)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
        if self.lease:self.lease.close();self.lease=None
