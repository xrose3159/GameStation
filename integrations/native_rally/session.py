import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import time
from harness.native.frame_math import simulation_frame_ceil
from integrations.desktop import Desktop
from integrations.entry import ready_record
from integrations.native_graphics import verify_native_renderer
from .build import prepare


def game_path():
    from integrations.assets import asset_path
    for p in (os.getenv('RALLY_GAME_DIR'),'/var/tmp/gamebench-art-of-rally-install',str(asset_path('art-of-rally/game'))):
        if p and Path(p,'artofrally.x64').is_file():return Path(p)
    raise FileNotFoundError('Set RALLY_GAME_DIR to an installed original art of rally directory')


class RallySession(Desktop):
    def __init__(self,output,profile='benchmark',discover_catalog=False):
        from .profiles import PROFILES
        if profile not in PROFILES:raise ValueError('Unknown rally profile')
        self.profile=profile
        self.discover_catalog=bool(discover_catalog)
        super().__init__(output);self.command_id=0;self.previous=None
        self.input_reset_seq=0

    def restore_gui_after_native_reset(self,state,keys,buttons):
        sequence=state.get('native_input_reset_seq',0)
        if sequence==self.input_reset_seq:return
        if type(sequence) is not int or sequence<self.input_reset_seq:
            raise RuntimeError('Native Rally input reset sequence moved backward')
        if state.get('paused') is not True or state.get('remaining_frames')!=0:
            raise RuntimeError('Physical Rally input may only be restored at a paused boundary')
        from Xlib import X,XK
        from Xlib.ext import xtest
        from harness.tool_modes import KEYS
        # Recovery calls the game's original ResetInputAxes. X11 still holds
        # those keys, so repeated full-state events otherwise emit no keydown.
        # Release and re-press physical keys only; no simulation or axes injection.
        self.focus()
        for key in KEYS['art_of_rally']:
            code=self.connection.keysym_to_keycode(XK.string_to_keysym(key))
            xtest.fake_input(self.connection,X.KeyRelease,code)
        for button in (1,2,3):xtest.fake_input(self.connection,X.ButtonRelease,button)
        self.connection.sync();time.sleep(.05)
        for key in keys:
            code=self.connection.keysym_to_keycode(XK.string_to_keysym(key))
            xtest.fake_input(self.connection,X.KeyPress,code)
        for button in buttons:xtest.fake_input(self.connection,X.ButtonPress,button)
        self.connection.sync()
        self.input_reset_seq=sequence

    def state(self):
        if self.game and self.game.poll() is not None:raise RuntimeError('art of rally exited; inspect private/game.log')
        path=self.private/'state.json'
        try:value=json.loads(path.read_text())
        except (FileNotFoundError,json.JSONDecodeError):return self.previous or {}
        if value.get('error'):raise RuntimeError(value['error'])
        self.previous=value
        return value

    def start(self):
        from integrations.suite import ROOT,fixture_check
        from .profiles import profile_fixture
        task=profile_fixture(self.profile);check=fixture_check(task)
        if not check['ready']:raise RuntimeError('Rally starting fixture is missing')
        fixture=ROOT/task['fixture']['manifest']
        source=game_path()
        from .profiles import PROFILES
        if 'fixture_manifest' in PROFILES[self.profile]:
            from integrations.rally_scenarios import load
            digest=hashlib.sha256((source/'artofrally_Data/Managed/Assembly-CSharp.dll').read_bytes()).hexdigest()
            if digest!=load()['original_assembly_sha256']:raise RuntimeError('Original rally assembly differs from registered catalog')
        super().start()
        if 'fixture_manifest' in PROFILES[self.profile]:
            (self.private/'registered-stage.json').write_text(json.dumps(PROFILES[self.profile]))
        shutil.copy2(fixture.parent/'season.json',self.private/'starting-season.json')
        built=prepare(source,self.private/'instrumentation')
        work=self.private/'game';work.mkdir()
        for p in source.iterdir():
            if p.name=='artofrally.x64':shutil.copy2(p,work/p.name)
            elif p.name!='artofrally_Data':(work/p.name).symlink_to(p,target_is_directory=p.is_dir())
        data=work/'artofrally_Data';data.mkdir()
        for p in (source/'artofrally_Data').iterdir():
            if p.name!='Managed':(data/p.name).symlink_to(p,target_is_directory=p.is_dir())
        managed=data/'Managed';managed.mkdir()
        for p in (source/'artofrally_Data/Managed').iterdir():
            target=built/p.name if p.name=='Assembly-CSharp.dll' else p
            (managed/p.name).symlink_to(target,target_is_directory=target.is_dir())
        (managed/'GamebenchRally.dll').symlink_to(built/'GamebenchRally.dll')
        self.launch([str(work/'artofrally.x64'),'-screen-fullscreen','0','-screen-width','1280','-screen-height','720','-force-glcore','-logFile',str(self.private/'unity.log')],work,{'GAMEBENCH_RALLY_DIR':str(self.private),'GAMEBENCH_RALLY_PROFILE':self.profile,'GAMEBENCH_RALLY_DISCOVER_CATALOG':'1' if self.discover_catalog else '0'})
        deadline=time.monotonic()+150
        while time.monotonic()<deadline:
            state=self.state();self.focus()
            if state.get('ready') and state.get('paused'):break
            time.sleep(.2)
        else:
            self.capture().save(self.output/'setup-failed.png')
            raise RuntimeError('art of rally did not reach the paused starting line')
        from .profiles import PROFILES,validate_profile_state
        validate_profile_state(self.profile,state)
        if state.get('startup_settled') is not True or type(state.get('startup_settle_frames')) is not int or state['startup_settle_frames']<=0:
            raise RuntimeError('Rally native startup settlement did not complete')
        if state['native_time_ms']!=0 or state['advanced_frames']!=0 or state['finished'] or state['terminal_damage']:
            raise RuntimeError('Rally handoff was not a clean starting line')
        if state.get('intro_active') or not state.get('stage_camera_active'):
            raise RuntimeError('Rally handoff still has an active cinematic or inactive gameplay camera')
        if state.get('screen_fade_alpha') != 0:
            raise RuntimeError('Rally handoff still has an active screen fade')
        self.graphics=verify_native_renderer(self.graphics,state['renderer'],state['vendor'])
        self.metadata={'profile':self.profile,'viewport':[1280,720],'graphics':self.graphics,'stage':state['stage'],
            'car':state['car'],'weather':state['weather'],'clock':'decision_pause_60hz',
            'original_assembly_sha256':hashlib.sha256((source/'artofrally_Data/Managed/Assembly-CSharp.dll').read_bytes()).hexdigest(),
            'controller':'explicit native axes; no automatic steering','online_score_uploads':False,
            'camera':'native gameplay camera; cinematic fully closed; camera pauses with simulation'}
        self.capture().save(self.output/'first-observation.png')
        ready_record(self.output,PROFILES[self.profile]['task_id'],'paused native pre-start countdown',**self.metadata)
        return self

    def advance(self,advance_ms,**axes):
        if axes.get('gui'):
            from harness.tool_modes import KEYS
            keys=axes.pop('gui_keys', None);buttons=axes.pop('gui_buttons', None)
            if keys is None or buttons is None:
                raise ValueError('Rally GUI simulation requires explicit physical held-input acknowledgement')
            if any(k not in KEYS['art_of_rally'] for k in keys) or any(type(b) is not int or b not in (1,2,3) for b in buttons):
                raise ValueError('Invalid Rally GUI held input')
            self.restore_gui_after_native_reset(self.state(),keys,buttons)
            axes['gui_key_mask']=sum(1<<i for i,k in enumerate(KEYS['art_of_rally']) if k in keys)
            axes['gui_button_mask']=sum(1<<(b-1) for b in set(buttons))
        self.command_id+=1
        command={'id':self.command_id,'advance_ms':advance_ms,'frame_count':simulation_frame_ceil(advance_ms,60),'throttle':0,'brake':0,'steering':0,'handbrake':0,**axes}
        path=self.private/'command.json';path.with_suffix('.tmp').write_text(json.dumps(command));path.with_suffix('.tmp').replace(path)
        # Generous: a CPU-throttled container can stall the game for tens of seconds.
        deadline=time.monotonic()+max(60,advance_ms/1000*20)
        while time.monotonic()<deadline:
            state=self.state()
            if state.get('command_id')==self.command_id and state.get('paused') and state.get('remaining_frames')==0:return state
            time.sleep(.01)
        raise RuntimeError('Rally simulation-window acknowledgement timed out')
