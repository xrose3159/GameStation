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
from integrations.entry import ready_record
from integrations.native_graphics import verify_native_renderer
from .build import prepare


def game_path():
    from integrations.assets import asset_path
    for path in (os.getenv('TERRARIA_GAME_DIR'),'/var/tmp/gamebench-terraria-install',str(asset_path('terraria/game'))):
        if path and Path(path,'Terraria.exe').is_file() and Path(path,'Content/Images').is_dir():return Path(path)
    raise FileNotFoundError('Original Terraria missing; run scripts/install_games.py --game terraria')


class TerrariaSession(Desktop):
    def __init__(self,output,scenario='twins'):
        self.diverse=scenario.startswith('terraria-diverse-') and not scenario.startswith('terraria-diverse-proposal-')
        self.gradient=not self.diverse and (scenario.endswith('-gradient-v1') or scenario not in ('twins','destroyer','prime'))
        if self.diverse:
            from .diverse_runtime import select
        elif self.gradient:
            from .gradient import select
        else:
            from integrations.terraria_scenarios import select
        self.scenario=select(scenario)
        super().__init__(output);self.command_id=0;self.previous={}

    def state(self):
        crash=self.private/'game/client-crashlog.txt'
        if crash.is_file():raise RuntimeError('Native Terraria crash: '+crash.read_text(errors='replace')[-4000:])
        if self.game and self.game.poll() is not None:raise RuntimeError('Terraria exited; inspect private/game.log')
        try:state=json.loads((self.private/'state.json').read_text())
        except (FileNotFoundError,json.JSONDecodeError):return self.previous
        if state.get('error'):raise RuntimeError(state['error'])
        if self.diverse:
            from .diverse_runtime import PROTOCOL
            state['native_score_protocol']=PROTOCOL;state['native_score_fingerprint']=self.runtime_fingerprint
            state['original_assembly_sha256']=self.original_sha
            ledger=self.private/'diverse-events.jsonl'
            state['native_events']=[json.loads(line) for line in ledger.read_text().splitlines()] if ledger.exists() else []
        if self.gradient:
            from .gradient import PROTOCOL,fingerprint
            state['native_score_protocol']=PROTOCOL;state['native_score_fingerprint']=self.runtime_fingerprint
            state['original_assembly_sha256']=self.original_sha
            ledger=self.private/'encounter-events.jsonl'
            state['encounter_events']=[json.loads(line) for line in ledger.read_text().splitlines()] if ledger.exists() else []
        self.previous=state;return state

    def start(self,build_world=None):
        if self.diverse:
            from .diverse_runtime import fingerprint
            self.runtime_fingerprint=fingerprint()
        if self.gradient:
            from .gradient import fingerprint
            self.runtime_fingerprint=fingerprint()
        source=game_path();self.original_sha=hashlib.sha256((source/'Terraria.exe').read_bytes()).hexdigest();super().start()
        if build_world:
            shutil.copy2(build_world,self.private/'world.wld')
        else:
            from integrations.suite import ROOT,fixture_check
            task=self.scenario['task'];check=fixture_check(task)
            if not check['ready']:raise RuntimeError('Terraria starting fixture is missing')
            fixture=(ROOT/task['fixture']['manifest']).parent
            expected=json.loads((fixture/'manifest.json').read_text())['source_assembly_sha256']
            if hashlib.sha256((source/'Terraria.exe').read_bytes()).hexdigest()!=expected:raise RuntimeError('Terraria version differs from the verified task fixture')
            for name in ('world.wld','player.plr'):shutil.copy2(fixture/name,self.private/name)
            if self.diverse:
                for name in ('survey.json','survey.txt'):shutil.copy2(fixture/name,self.private/name)
        built=prepare(source,self.private/'instrumentation')
        work=self.private/'game';work.mkdir()
        for p in source.iterdir():
            if p.name=='Terraria.exe':(work/p.name).symlink_to(built/p.name)
            elif p.name=='Terraria.bin.x86_64':shutil.copy2(p,work/p.name)
            else:(work/p.name).symlink_to(p,target_is_directory=p.is_dir())
        (work/'GamebenchTerraria.dll').symlink_to(built/'GamebenchTerraria.dll')
        saves=self.private/'saves';saves.mkdir(exist_ok=True)
        (saves/'config.json').write_text(json.dumps({'Language':'en-US','DisplayWidth':1280,'DisplayHeight':720,'Fullscreen':False,'WindowBorderless':True,'FrameSkipMode':0,'LightingMode':3,'GraphicsQuality':1,'AutoSave':False,'AutoPause':False,'LastLaunchedVersion':319}))
        extra={}
        if self.diverse:
            extra={'GAMEBENCH_TERRARIA_DIVERSE':'1','GAMEBENCH_TERRARIA_KIND':self.scenario['kind'],
                   'GAMEBENCH_TERRARIA_SECONDS':str(self.scenario['task']['game_seconds'])}
        if self.gradient:
            extra={'GAMEBENCH_TERRARIA_GRADIENT':'1',**{'GAMEBENCH_TERRARIA_'+k:str(v) for k,v in {
                'ENCOUNTER':self.scenario['encounter'],'TIER':self.scenario['tier'],'HP':self.scenario['hp'],
                'MODE':self.scenario['mode'],'SECONDS':self.scenario['task']['game_seconds']}.items()}}
        self.launch([str(work/'Terraria.bin.x86_64'),'-savedirectory',str(self.private/'saves'),'-width','1280','-height','720'],work,
            {'GAMEBENCH_TERRARIA_DIR':str(self.private),'GAMEBENCH_TERRARIA_BUILD':'1' if build_world else '0','GAMEBENCH_TERRARIA_SCENARIO':self.scenario['scenario'],'FNA3D_FORCE_DRIVER':'OpenGL','SDL_VIDEODRIVER':'x11','SDL_AUDIODRIVER':'dummy','VGL_FPS':'60','MONO_IOMAP':'all',**extra})
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            self.focus();state=self.state()
            if state.get('ready') and state.get('paused') and state.get('presented_ticks')==0:break
            time.sleep(.1)
        else:
            self.capture().save(self.output/'setup-failed.png');raise RuntimeError('Terraria did not reach paused task entry')
        if self.diverse:
            from .diverse_runtime import verify_identity
        elif self.gradient:
            from .gradient import verify_identity
        else:
            from integrations.terraria_scenarios import verify_identity
        verify_identity(self.scenario['task'],state)
        log=(self.private/'game.log').read_text(errors='replace')
        renderer=re.search(r'OpenGL Renderer: (.+)',log)
        vendor=re.search(r'OpenGL Vendor: (.+)',log)
        self.graphics=verify_native_renderer(self.graphics,renderer[1] if renderer else '',vendor[1] if vendor else '')
        self.metadata={'viewport':[1280,720],'graphics':self.graphics,'version':'1.4.5.6','clock':'decision_pause_60hz',
            'controller':'explicit player input after native trigger sampling; no automatic aiming/combat',
            'original_assembly_sha256':hashlib.sha256((source/'Terraria.exe').read_bytes()).hexdigest()}
        self.capture().save(self.output/'first-observation.png')
        ready_record(self.output,self.scenario['task']['id'],'paused '+self.scenario['task']['title']+' native encounter entry',**self.metadata)
        return self

    def advance(self,advance_ms,move=0,jump=False,down=False,use=False,heal=False,hook=False,slot=0,aim_x=640,aim_y=300,gui=False):
        if advance_ms>0 and not gui:
            self.connection.screen().root.warp_pointer(aim_x,aim_y);self.connection.sync()
        self.command_id+=1
        frames=min(simulation_frame_ceil(advance_ms,60),self.scenario['task']['game_seconds']*60-self.state().get('ticks_elapsed',0))
        values=[self.command_id,frames,move,int(jump),int(down),int(use),int(heal),int(hook),slot,aim_x,aim_y,int(gui)]
        path=self.private/'command.txt';path.with_suffix('.tmp').write_text(','.join(map(str,values)));path.with_suffix('.tmp').replace(path)
        deadline=time.monotonic()+max(15,advance_ms/1000*6)
        while time.monotonic()<deadline:
            state=self.state()
            if state.get('command_id')==self.command_id and state.get('paused') and state.get('presented_ticks')==state.get('ticks_elapsed'):return state
            time.sleep(.01)
        raise RuntimeError('Terraria bounded simulation window acknowledgement timed out')
