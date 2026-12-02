"""Private X11 desktop for native benchmark sessions; never adopts a user window."""
import fcntl
import os
from pathlib import Path
import signal
import subprocess
import time


class Desktop:
    def __init__(self, output):
        self.output=Path(output).resolve()
        self.private=self.output/'private'
        self.processes=[];self.connection=None;self.lease=None;self.game=None

    def spawn(self,name,command,**kwargs):
        with (self.private/(name+'.log')).open('ab') as log:
            process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,
                stderr=subprocess.STDOUT,start_new_session=True,**kwargs)
        self.processes.append(process)
        return process

    def start(self):
        from Xlib import X,display
        self.private.mkdir(parents=True,exist_ok=True);self.private.chmod(0o700)
        for number in range(210,290):
            lease=open('/tmp/gamebench-desktop-%d.lock'%number,'a')
            try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:lease.close();continue
            if Path('/tmp/.X11-unix/X%d'%number).exists() or Path('/tmp/.X%d-lock'%number).exists():
                lease.close();continue
            self.lease=lease;self.display=':%d'%number;break
        else:raise RuntimeError('No private X display available')
        p=self.spawn('xvfb',['Xvfb',self.display,'-screen','0','1280x720x24','-nolisten','tcp','+extension','GLX','+extension','XTEST'])
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            if p.poll() is not None:raise RuntimeError('Private Xvfb failed')
            try:self.connection=display.Display(self.display);break
            except Exception:time.sleep(.1)
        if self.connection is None:raise RuntimeError('Private Xvfb startup timed out')
        self.connection.change_keyboard_control(auto_repeat_mode=X.AutoRepeatModeOff)
        self.connection.sync()
        return self

    def launch(self,command,cwd,extra_env=None):
        from integrations.native_graphics import native_launch
        env=dict(os.environ,DISPLAY=self.display,ALSOFT_DRIVERS='null')
        # A subprocess-local home isolates game saves without changing the host environment.
        home=self.private/'home';home.mkdir(exist_ok=True)
        env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),XDG_DATA_HOME=str(home/'.local/share'))
        for key in list(env):
            if any(s in key.upper() for s in ('API_KEY','TOKEN','SECRET','PASSWORD')):env.pop(key)
        env.update(extra_env or {})
        launch,env,self.graphics=native_launch(command,env)
        self.game=self.spawn('game',launch,cwd=cwd,env=env)
        return self.game

    def focus(self):
        from Xlib import X
        from Xlib.error import BadWindow
        for window in self.connection.screen().root.query_tree().children:
            try:
                if window.get_attributes().map_state==X.IsViewable and window.get_wm_name():
                    window.set_input_focus(X.RevertToParent,X.CurrentTime);self.connection.sync();return window.get_wm_name()
            except BadWindow:
                # Native launchers may destroy their splash window during enumeration.
                continue
        return None

    def key(self,key,hold=.06):
        from Xlib import X,XK
        from Xlib.ext import xtest
        code=self.connection.keysym_to_keycode(XK.string_to_keysym(key))
        if not code:raise ValueError('Unknown X key '+key)
        xtest.fake_input(self.connection,X.KeyPress,code);self.connection.sync()
        time.sleep(hold)
        xtest.fake_input(self.connection,X.KeyRelease,code);self.connection.sync()

    def capture(self):
        from PIL import ImageGrab
        if self.game and self.game.poll() is not None:raise RuntimeError('Native game exited; inspect private/game.log')
        return ImageGrab.grab(xdisplay=self.display)

    def close(self):
        if self.connection:
            try:self.connection.close()
            except Exception:pass
            self.connection=None
        for p in reversed(self.processes):
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGCONT);os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    p.wait(timeout=3)
        if self.lease:self.lease.close();self.lease=None
