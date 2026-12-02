import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import time
from harness.native.frame_math import simulation_frame_ceil
from integrations.desktop import Desktop
from .fixture import MAP,instrument_map
from .runtime import launch
from .task import configuration,LEGACY_TASK,ROOT


def game_path(map_name=MAP):
    for value in (os.getenv('PORTAL_GAME_DIR'),'/var/tmp/gamebench-portal-install/Portal/game'):
        if value and Path(value,'hl2_linux').is_file() and Path(value,'portal/maps',map_name+'.bsp').is_file():return Path(value)
    raise FileNotFoundError('Original Portal missing; run scripts/install_games.py --game portal')


def clone(source,destination):
    """Copy mutable loose files; link only immutable content archives and binaries."""
    destination.mkdir(parents=True,exist_ok=True)
    for p in source.iterdir():
        if p.name.lower() in ('save','saves','logs','dumps') or p.suffix=='.log' or p.name=='textwindow_temp.html':continue
        out=destination/p.name
        if p.is_dir():clone(p,out)
        elif p.suffix.lower() in ('.vpk','.bsp','.so') or '.so.' in p.name:out.symlink_to(p.resolve())
        else:shutil.copy2(p,out)


class PortalSession(Desktop):
    def __init__(self,output,diagnostic=False,task_id=LEGACY_TASK):
        self.config=configuration(task_id)
        super().__init__(output);self.diagnostic=diagnostic;self.command_id=0;self.previous={};self.socket_dir=None;self.event_offset=0;self.output_events=[];self.event_signature=None
    def state(self):
        if self.game and self.game.poll() is not None:raise RuntimeError('Original Portal exited; inspect private/game.log')
        try:self.previous=json.loads((self.private/'state.json').read_text())
        except (FileNotFoundError,json.JSONDecodeError):pass
        if self.previous:
            self.previous.update(diagnostic=self.diagnostic,judge_version='portal-native-v1',exit_event=self.config['exit']['receipt'] if self.previous['exit_reached'] else None,fixture_id=self.config['task_id'])
            if self.config['collector']=='portal-native-output-ledger-v2':
                from .gradient import fingerprint,PROTOCOL
                path=self.private/'native-output-events.jsonl'
                if path.exists():
                    stat=path.stat();identity=(stat.st_dev,stat.st_ino)
                    if self.event_signature not in (None,identity) or stat.st_size<self.event_offset:raise RuntimeError('Native Portal output stream replaced or truncated')
                    self.event_signature=identity
                    with path.open() as stream:
                        stream.seek(self.event_offset)
                        while True:
                            pos=stream.tell();line=stream.readline()
                            if not line.endswith('\n'):self.event_offset=pos;break
                            self.output_events.append(json.loads(line))
                self.previous.update(native_score_protocol=PROTOCOL,native_score_fingerprint=self.native_score_fingerprint if hasattr(self,'native_score_fingerprint') else fingerprint(),
                    source_bsp_sha256=self.config['source_bsp_sha256'],native_output_events=list(self.output_events))
        return self.previous
    def start(self):
        config=self.config;map_name=config['map'];source=game_path(map_name)
        from integrations.suite import fixture_check
        bootstrap=ROOT/config['bootstrap']
        if not fixture_check({'id':config['task_id'],'fixture':{'manifest':str(bootstrap.parent/'manifest.json'),'required':['bootstrap.json']}})['ready']:
            raise RuntimeError('Missing Portal bootstrap fixture')
        locked=json.loads(bootstrap.read_text())
        for name,digest in locked['source_sha256'].items():
            if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('Portal binary differs from the verified fixture: '+name)
        if hashlib.sha256((source/'portal/maps'/(map_name+'.bsp')).read_bytes()).hexdigest()!=locked['observer']['source_bsp_sha256']:raise RuntimeError('Portal original BSP differs from the task fixture')
        super().start();work=self.private/'game';clone(source,work)
        bsp=work/'portal/maps'/(map_name+'.bsp');bsp.unlink()
        if config['task_id']==LEGACY_TASK:
            self.fixture=instrument_map(source/'portal/maps'/(map_name+'.bsp'),bsp)
            from .fixture import instrument_progress
            self.progress_fixture=instrument_progress(bsp)
        elif config['collector']=='portal-native-output-ledger-v2':
            from .gradient_fixture import instrument
            from .gradient import fingerprint
            self.native_score_fingerprint=fingerprint()
            self.fixture=instrument(source/'portal/maps'/(map_name+'.bsp'),bsp,config);self.progress_fixture=self.fixture
        else:
            from .chamber13_fixture import instrument
            self.fixture=instrument(source/'portal/maps'/(map_name+'.bsp'),bsp,config)
            self.progress_fixture=self.fixture
        if self.fixture!=locked['observer']:raise RuntimeError('Portal observer differs from the verified bootstrap')
        launch(self,source,work)
        deadline=time.monotonic()+240
        while time.monotonic()<deadline:
            self.focus();state=self.state()
            if state.get('ready') and state.get('paused'):break
            time.sleep(.05)
        else:raise RuntimeError('Portal did not reach a paused native task entry')
        if abs(state['tick_interval']-1/60)>1e-7:raise RuntimeError('Portal native tick rate is not 60 Hz')
        entry=locked['settled_entry']
        if entry is None and not self.diagnostic and not locked.get('entry_candidate'):raise RuntimeError('Portal entry has not been verified')
        if locked.get('entry_candidate'):
            spawn=locked['spawn_entity']
            if abs(state['entry'][0]-spawn[0])>2 or abs(state['entry'][1]-spawn[1])>2 or not spawn[2]-80<=state['entry'][2]<=spawn[2]+2:
                raise RuntimeError('Portal did not settle at its original primary map entrance')
        if entry is not None and any(abs(a-b)>2 for a,b in zip(state['entry'],entry)):raise RuntimeError('Portal is not at the verified primary entrance: '+str(state['entry']))
        log=(self.private/'virgl.log').read_text(errors='replace');renderer=re.search(r'GB_GPU_RENDERER (.+)',log)
        if not renderer or 'NVIDIA' not in renderer[1]:raise RuntimeError('Portal NVIDIA GPU renderer was not verified')
        self.metadata={'viewport':[1280,720],'graphics':{'profile':'gpu','motion_blur':False,'renderer':renderer[1],'bridge':'32-bit Mesa virpipe -> 64-bit NVIDIA EGL'},'clock':'decision_pause_60hz','fixture':self.fixture,'progress_fixture':self.progress_fixture,
                       'mouse_input':{'native_raw_input':True,'degrees_per_count':0.066,'filter':False,'acceleration':False},
                       'own_motion':{'source':'native local-player RecvTable metadata','velocity_units':'world units per second','grounded':'native FL_ONGROUND flag','world_queries':False}}
        self.capture().save(self.output/'first-observation.png')
        from integrations.entry import ready_record
        ready_record(self.output,config['task_id'],'paused native '+config['stage']+' entrance',**self.metadata)
        return self
    def advance(self,advance_ms,forward=0,strafe=0,jump=False,crouch=False,use=False,fire=0,yaw=0,pitch=0,restart=False,gui=False):
        if not math.isfinite(advance_ms) or not 0<=advance_ms<=5000:raise ValueError('advance_ms must be 0..5000')
        if restart and (advance_ms!=0 or not self.state()['dead']):raise ValueError('Restart requires death and advance_ms=0')
        before=self.state()
        # A GUI Return after death reloads the map before acknowledging, like an explicit restart.
        reload=restart or gui and advance_ms==0 and before['dead']
        self.command_id+=1;frames=min(simulation_frame_ceil(advance_ms,60),self.config.get('game_seconds',600)*60-before['ticks_elapsed'])
        values=[self.command_id,frames,forward,strafe,int(jump),int(crouch),int(use),fire,yaw,pitch,int(restart),int(gui)]
        path=self.private/'command.txt';temp=path.with_suffix('.tmp');temp.write_text(','.join(map(str,values)));temp.replace(path)
        deadline=time.monotonic()+max(120 if reload else 30,advance_ms/1000*10)
        while time.monotonic()<deadline:
            state=self.state()
            if state.get('command_id')==self.command_id and state.get('paused'):return state
            time.sleep(.005)
        raise RuntimeError('Portal bounded simulation acknowledgement timed out')
    def close(self):
        super().close()
        if self.socket_dir:shutil.rmtree(self.socket_dir,ignore_errors=True)
