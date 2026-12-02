import hashlib
import json
import os
import re
import shutil
from pathlib import Path
import time
from integrations.desktop import Desktop
from integrations.entry import ready_record
from integrations.scoring_cache import read_text

LEVELS={k:(v['level'],v['title']) for k,v in json.loads((Path(__file__).resolve().parents[2]/'tasks/baba/original-levels-v1.json').read_text())['levels'].items()}


def original_level_spec(key):
    path=Path(__file__).resolve().parents[2]/'tasks/baba/original-levels-v1.json'
    levels=json.loads(read_text(path))['levels']
    if key not in LEVELS or key not in levels:raise ValueError('Unknown fixed Baba task')
    spec=levels[key]
    if (spec['level'],spec['title'])!=LEVELS[key]:raise ValueError('Baba level definition mismatch')
    return spec


def verify_original_level(source,key):
    spec=original_level_spec(key)
    for suffix,expected in spec['original_files'].items():
        path=Path(source)/'Data/Worlds'/spec['world']/(spec['level']+suffix)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError('Original Baba level bytes differ from locked definition: '+key+suffix)
    return spec


def game_path():
    from integrations.assets import asset_path
    for p in (os.getenv('BABA_GAME_DIR'),'/var/tmp/gamebench-baba-install/Baba Is You',str(asset_path('baba-is-you/Baba Is You'))):
        if p and Path(p,'run.sh').is_file():return Path(p)
    raise FileNotFoundError('Set BABA_GAME_DIR to the extracted original Baba Is You directory')


class BabaSession(Desktop):
    def __init__(self,output,level='out-at-sea',gradient=False):
        super().__init__(output)
        if level not in LEVELS:raise ValueError('Unknown fixed Baba task')
        self.level_key=level;self.level,self.level_name=LEVELS[level]
        self.gradient=gradient
        self.state_path=self.private/'baba-state.json'
        self.log_offset=0;self.log_tail='';self.last_state={}
        self.terminal_state=None

    def state(self):
        if self.game and self.game.poll() is not None:raise RuntimeError('Baba exited; inspect private/game.log')
        if self.terminal_state is not None:return self.terminal_state
        log=self.private/'game.log'
        if not log.exists():return {}
        with log.open(errors='replace') as stream:
            stream.seek(self.log_offset);text=self.log_tail+stream.read();self.log_offset=stream.tell()
        lines=text.split('\n');self.log_tail=lines.pop()
        latest=None
        for line in lines:
            if 'GAMEBENCH_STATE ' in line:
                latest=json.loads(line.split('GAMEBENCH_STATE ',1)[1])
                self.extend_gradient(latest)
                # The native win hook runs before the transition clears CURRLEVEL.
                # Preserve that exact receipt; later animation/menu frames are not
                # a new task outcome. Never infer a missing win or level identity.
                if (latest.get('won') is True or latest.get('native_goal_kind')=='map_transform') and latest.get('level')==self.level:
                    self.last_state=self.terminal_state=self.with_gradient(latest)
                    return self.last_state
        if latest is not None:self.last_state=self.with_gradient(latest)
        return self.last_state

    def extend_gradient(self,state):
        """Apply the snapshots a state line appended (gradient_progress.lua prints each once)."""
        if 'gradient_attempts_append' not in state:return
        attempts=self.gradient_attempts=getattr(self,'gradient_attempts',[])
        for part in state.pop('gradient_attempts_append'):
            if part['start']==0 and len(attempts)==part['attempt']:attempts.append({'id':part['attempt'],'snapshots':[]})
            snapshots=attempts[part['attempt']]['snapshots']
            if attempts[part['attempt']]['id']!=part['attempt'] or len(snapshots)!=part['start']:
                raise RuntimeError('Baba gradient state lines are out of order')
            snapshots.extend(part['snapshots'])
        if len(attempts)!=state.pop('gradient_attempt_count'):raise RuntimeError('Baba gradient attempt count mismatch')
        state['gradient_attempts']=None

    def with_gradient(self,state):
        # Same value the full-tree print produced (Lua prints an empty table as {}).
        if 'gradient_attempts' in state:
            state['gradient_attempts']=[{'id':a['id'],'snapshots':list(a['snapshots']) or {}} for a in self.gradient_attempts] or {}
        return state


    def start(self,bootstrap=True):
        source=game_path();verify_original_level(source,self.level_key);super().start()
        work=self.private/'game';work.mkdir();data=work/'Data';data.mkdir()
        for p in source.iterdir():
            if p.name!='Data':(work/p.name).symlink_to(p,target_is_directory=p.is_dir())
        for p in (source/'Data').iterdir():
            if p.name not in ('load.lua','modsupport.lua','blocks.lua','movement.lua','tools.lua','convert.lua'):(data/p.name).symlink_to(p,target_is_directory=p.is_dir())
        from .instrument_progress import instrument
        self.progress_sources=instrument(source/'Data',data,insulation=self.level_key=='insulation' or self.gradient,gradient=self.gradient)
        loader=(source/'Data/load.lua').read_text()
        loader+='\n-- Setup-only fixed-level selection; original level bytes and rules are unchanged.\n'
        loader+='\nlocal gb_original_firstlevel=firstlevel\nfunction firstlevel()\n local target="__FIXED_LEVEL__"\n if target then\n generaldata.strings[CURRLEVEL]=target\n generaldata.strings[PARENT]=""\n sublevel(target,0,0)\n else gb_original_firstlevel() end\nend\n'
        (data/'load.lua').write_text(loader.replace('__FIXED_LEVEL__',self.level))
        observer=Path(__file__).with_name('observer.lua').read_text()
        progress=Path(__file__).with_name('progress.lua').read_text()
        prison=Path(__file__).with_name('prison_progress.lua').read_text()
        insulation=Path(__file__).with_name('insulation_progress.lua').read_text() if self.level_key=='insulation' else ''
        offlimits=Path(__file__).with_name('offlimits_progress.lua').read_text() if self.level_key=='off-limits' else ''
        gradient=('GamebenchGradientLevel='+json.dumps(self.level)+'\n'+Path(__file__).with_name('gradient_progress.lua').read_text()) if self.gradient else ''
        (data/'modsupport.lua').write_text((source/'Data/modsupport.lua').read_text()+'\n'+progress+'\n'+prison+'\n'+insulation+'\n'+offlimits+'\n'+gradient+'\n'+observer)
        settings=self.private/'home/.local/share/Baba_Is_You'
        settings.mkdir(parents=True,exist_ok=True)
        if self.level_key=='out-at-sea':
            from integrations.suite import ROOT,task_for,fixture_check
            task=task_for('baba_is_you');check=fixture_check(task)
            if not check['ready']:raise RuntimeError('Baba starting fixture is missing')
            fixture=ROOT/task['fixture']['manifest']
            stamp=json.loads(fixture.read_text())
            for suffix,key in (('.l','original_level_sha256'),('.ld','original_level_metadata_sha256')):
                file=source/'Data/Worlds/baba'/(self.level+suffix)
                if hashlib.sha256(file.read_bytes()).hexdigest()!=stamp[key]:raise RuntimeError('Original Baba puzzle fingerprint mismatch')
            for name in ('0ba.ba','ba.ba','SettingsC.txt'):shutil.copy2(fixture.parent/name,settings/name)
        # Only menu/intro flags are seeded. No solved-level flags, moves or
        # board state are imported; the original fixed-level loader below and
        # untouched-puzzle handoff checks still determine the starting state.
        (settings/'ba.ba').write_text('[baba]\nfirsttime=1\n')
        (settings/'0ba.ba').write_text('[baba]\nfirsttime=1\nintro=1\n'+self.level+'_intro=1\nPrevious='+self.level+'\n')
        (settings/'SettingsC.txt').write_text('[settings]\ninit=1\nfullscreen=0\ndelay=10\nsound=0\nmusic=0\n')
        import subprocess
        hook=self.private/'baba-clock.so'
        # SDL dynapi offsets are checked against the original exported stubs.
        disassembly=subprocess.check_output(['objdump','-d',str(source/'bin64/Chowdren')],text=True)
        for symbol,offset in [('SDL_GetTicks','dc0'),('SDL_GetPerformanceCounter','dc8'),('SDL_GetPerformanceFrequency','dd0'),('SDL_Delay','dd8'),('SDL_GL_SwapWindow','1050')]:
            if not re.search(r'<'+symbol+r'>:\n[^\n]+<jump_table\+0x'+offset+r'>',disassembly):raise RuntimeError('Baba SDL clock ABI changed')
        for symbol in ('SDL_GetTicks_REAL','SDL_GetPerformanceCounter_REAL'):
            body=disassembly.split('<'+symbol+'>:\n',1)[-1].split('\n\n',1)[0]
            if '<gettimeofday@plt>' not in body:raise RuntimeError('Baba SDL clock no longer uses the observed gettimeofday clock')
        subprocess.run(['gcc','-shared','-fPIC','-O2',str(Path(__file__).with_name('clock.c')),'-o',str(hook),'-ldl','-pthread'],check=True)
        self.launch([str(source/'bin64/Chowdren')],work,{'SDL_DYNAMIC_API':str(hook),'LD_PRELOAD':str(hook),'GAMEBENCH_BABA_CLOCK':str(self.private),'GAMEBENCH_BABA_STATE':str(self.state_path),'GAMEBENCH_BABA_LEVEL':self.level,'VGL_FPS':'60'})
        if not bootstrap:return self
        deadline=time.monotonic()+120;last_key=0;setup=[]
        while time.monotonic()<deadline:
            state=self.state()
            if state.get('level')==self.level and state.get('width',0)>0 and state.get('objects'):
                time.sleep(.4);break
            if self.focus() and time.monotonic()-last_key>1.5:
                self.key('space');last_key=time.monotonic();setup.append({'key':'space','phase':'menu-only'})
            time.sleep(.1)
        else:
            self.capture().save(self.output/'setup-failed.png')
            raise RuntimeError('Baba did not reach the fixed level')
        initial=self.state()
        if initial.get('won') or initial.get('moves') or initial.get('undos'):
            raise RuntimeError('Baba handoff is not an untouched puzzle')
        window=next((w for w in self.connection.screen().root.query_tree().children if w.get_wm_name()=='Baba Is You'),None)
        if window is None:raise RuntimeError('Missing original Baba window')
        window.configure(x=0,y=0,width=1280,height=720);self.connection.sync();time.sleep(.3)
        geometry=window.get_geometry()
        if (geometry.width,geometry.height)!=(1280,720):raise RuntimeError('Baba viewport resize failed')
        from harness.native.frame_clock import FrameClock
        # Rendering and private evidence writes can make a 3--5 second native
        # window take over 15 host seconds under parallel evaluation. Wait for
        # the same command receipt longer; never resend input or add game frames.
        self.clock=FrameClock(self.private,self.game,boundary_timeout=60);self.clock.enable()
        frame=self.capture();frame.save(self.output/'first-observation.png')
        fingerprints={suffix:hashlib.sha256((source/'Data/Worlds/baba'/(self.level+suffix)).read_bytes()).hexdigest() for suffix in ('.l','.ld')}
        from integrations.native_graphics import verify_native_renderer
        log=(self.private/'game.log').read_text(errors='replace')
        match=re.search(r'Renderer: (.+?) - (.+?) -',log)
        self.graphics=verify_native_renderer(self.graphics,match[1] if match else None,match[2] if match else '')
        self.metadata={'viewport':list(frame.size),'graphics':self.graphics,'native_level':self.level,
            'level_name':self.level_name,'original_level_sha256':fingerprints,'clock':'decision_pause_60hz','native_boundary_timeout_seconds':60,'native_bootstrap_timeout_seconds':120,'setup_save_flags':'menu_intro_only_v1','progress_instrumentation':self.progress_sources,
            'observer':'original-mod-hooks-v1','setup_only_level_selection':True}
        (self.output/'setup-actions.json').write_text(json.dumps(setup))
        ready_record(self.output,'baba-'+self.level_key+'-v1','untouched original puzzle',**self.metadata)
        return self
