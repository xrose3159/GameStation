"""Independent native desktop, original profile and exact-build frame bridge."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from integrations.desktop import Desktop

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).parent
DEFAULT_GAME=ROOT/'assets/native/into-the-breach-1.2.93/game'
EXE_SHA='f8c30eeba7e3a48b84df6b11c5a82f9707837208e624350ffff1cc2cb6a76f4f'

def game_path():
    return Path(os.environ.get('INTO_THE_BREACH_GAME_DIR',DEFAULT_GAME))


class BreachSession(Desktop):
    def __init__(self,output,task,*,generate=False,freeze_restore=False):
        super().__init__(output)
        self.task=task;self.generate=generate;self.freeze_restore=freeze_restore;self.command=0;self.clock=self

    def click(self,x,y):
        from Xlib import X
        from Xlib.ext import xtest
        self.focus();time.sleep(.1)
        # The opening animation may consume the initial motion. Repeating a
        # click at identical X coordinates does not generate a motion event,
        # leaving the native menu without a hovered button.
        xtest.fake_input(self.connection,X.MotionNotify,x=x+2,y=y+2);self.connection.sync();time.sleep(.05)
        xtest.fake_input(self.connection,X.MotionNotify,x=x,y=y);self.connection.sync();time.sleep(.05)
        xtest.fake_input(self.connection,X.ButtonPress,1);self.connection.sync();time.sleep(.25)
        xtest.fake_input(self.connection,X.ButtonRelease,1);self.connection.sync()

    def request(self,code,timeout=10):
        response=self.private/'response.json';response.unlink(missing_ok=True)
        path=self.private/'request.lua';path.with_suffix('.tmp').write_text(code);path.with_suffix('.tmp').replace(path)
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            self.check_process()
            if response.exists():
                result=json.loads(response.read_text())
                if not result['ok']:raise RuntimeError(str(result.get('result')))
                return result.get('result')
            time.sleep(.05)
        raise TimeoutError('Native bootstrap query did not complete')

    def start(self):
        try:
            from .tasks import fingerprint, verify_resources, verify_fixture
            # Builder sessions produce fixtures, never evaluable scores. Their
            # manifest is intentionally still being constructed.
            self.scoring_fingerprint=None if (self.generate or self.freeze_restore) else fingerprint()
            self.private.mkdir(parents=True,exist_ok=True)
            source=game_path()
            if hashlib.sha256((source/'Breach').read_bytes()).hexdigest()!=EXE_SHA:
                raise ValueError('Into the Breach executable differs from the locked ABI')
            self.rules_sha=verify_resources(source)
            fixture=None if self.generate else verify_fixture(self.task,allow_pending=self.freeze_restore)
            work=self.private/'game';work.mkdir()
            for p in source.iterdir():
                if p.name=='scripts':shutil.copytree(p,work/p.name)
                else:(work/p.name).symlink_to(p)
            (work/'scripts/modloader.lua').write_bytes((HERE/'observer.lua').read_bytes())
            e=self.task['entry']
            self.setup={k:e[k] for k in ('mission','map','island','difficulty','seed')}
            if e.get('bonus') is not None:self.setup['bonus']=e['bonus']
            (self.private/'setup.lua').write_text('return {'+','.join('['+json.dumps(k)+']='+json.dumps(v) for k,v in self.setup.items())+'}')
            profile=self.private/'home/.local/share/IntoTheBreach'
            (profile/'profile_Alpha').mkdir(parents=True)
            baseline=ROOT/'tasks/saves/itb-world-baseline'
            for name in ('profile.lua','saveData.lua','settings.lua'):
                data=(baseline/name).read_text()
                if name=='profile.lua':
                    data=re.sub(r'\["unlocked_island"\] = \d+', '["unlocked_island"] = 4',data)
                    data=data.replace('["hide_tutorials"] = false','["hide_tutorials"] = true')
                if name=='saveData.lua':
                    if fixture:data=(ROOT/fixture['save']).read_text()
                    data=re.sub(r'\["difficulty"\] = \d+', '["difficulty"] = '+str(e['difficulty']),data)
                    data=re.sub(r'\["seed"\] = \d+', '["seed"] = '+str(e['seed']),data)
                if name=='settings.lua':
                    data=data.replace('["io_failed"] = 1','["io_failed"] = 0')
                (profile/name if name=='settings.lua' else profile/'profile_Alpha'/name).write_text(data)
            library=self.private/'libgamebench_itb.so'
            subprocess.run(['g++','-shared','-fPIC','-O2','-D_GLIBCXX_USE_CXX11_ABI=0',str(HERE/'clock.cpp'),'-o',str(library),'-ldl'],check=True,capture_output=True)
            super().start()
            self.launch([str(work/'Breach')],work,{'GAMEBENCH_ITB_DIR':str(self.private),'LD_PRELOAD':str(library),'SDL_AUDIODRIVER':'dummy'})
            (self.private/'desktop.json').write_text(json.dumps({'display':self.display,'pid':self.game.pid}))
            deadline=time.monotonic()+90
            # The original start menu's Continue loads our isolated native save.
            while time.monotonic()<deadline:
                self.check_process();self.click(150,230);time.sleep(.6)
                if self.generate:self.capture().resize((960,540)).save(self.private/'setup-screen.png')
                try:
                    if self.request('return Game~=nil',2):break
                except TimeoutError:pass
            else:raise TimeoutError('Original campaign profile did not load')
            if not fixture:self.enter_battle()
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                self.check_process()
                p=self.private/'bootstrap-state.json'
                if p.exists():
                    state=json.loads(p.read_text())
                    if state.get('mission')==e['mission'] and state.get('power_start',0)>0 and state['turn']==0 and not state['busy']:
                        break
                time.sleep(.2)
            else:raise TimeoutError('Selected original mission did not reach deployment')
            (self.private/'native-command').write_text('save')
            deadline=time.monotonic()+10
            while not (self.private/'native-save.lua').exists() and time.monotonic()<deadline:time.sleep(.05)
            if not (self.private/'native-save.lua').exists():raise RuntimeError('Native save export missing')
            self.native_identity=self.request('''
local env=setmetatable({}, {__index=_G})
local fn=assert(loadfile(os.getenv('GAMEBENCH_ITB_DIR')..'/native-save.lua'))
setfenv(fn,env);fn()
local candidates={}
for k,r in pairs(env.RegionData) do
 if type(r)=='table' and r.player and r.player.iState==3 and r.player.iCurrentTurn==0 then
  local p=r.player;local index=tonumber(p.sMission:match('Mission(%d+)'))
  candidates[#candidates+1]={map=p.map_data.name,mission=env.GAME.Missions[index].ID,
   island=env.RegionData.island,sector=env.RegionData.sector,difficulty=env.GameData.difficulty,
   seed=env.GameData.seed,turn=p.iCurrentTurn,team=p.iTeamTurn,reset_turns=p.iUndoTurn,
   advanced_content=env.GameData.new_enemies+env.GameData.new_missions+env.GameData.new_equip+env.GameData.new_abilities,
   grid=env.GameData.network}
 end
end
assert(#candidates==1,'Native save does not have exactly one deployed battle')
GB.entry_identity=candidates[1];return GB.entry_identity
''')
            for k in ('map','mission','island','difficulty','seed'):
                if self.native_identity[k]!=e[k]:raise RuntimeError('Wrong native entry '+k)
            from integrations.native_graphics import verify_native_renderer
            self.graphics=verify_native_renderer(self.graphics,**json.loads((self.private/'renderer.json').read_text()))
            (self.private/'arm').write_text(str(e['seed']))
            deadline=time.monotonic()+10
            while not (self.private/'state.json').exists() and time.monotonic()<deadline:time.sleep(.05)
            self.initial=self.private_state()
            from .tasks import initial_digest
            if fixture and not self.freeze_restore and initial_digest(self.initial)!=fixture['initial_sha256']:
                raise RuntimeError('Restored native deployment differs from the frozen fixture')
            self.metadata={'game':'Into the Breach','version':'1.2.93','entry':e,'viewport':[1280,720],
                'clock':'native-presented-frames-60hz','original_executable_sha256':EXE_SHA,'graphics':self.graphics}
            self.capture().save(self.output/'first-observation.png')
            return self
        except BaseException:
            if self.connection and self.game and self.game.poll() is None:
                self.capture().resize((960,540)).save(self.private/'setup-failure.png')
            self.close();raise

    def enter_battle(self):
        e=self.task['entry'];time.sleep(1)
        (self.private/'native-command').write_text('seed '+str(e['seed']));time.sleep(.3)
        points={0:(350,215),1:(450,480),2:(800,345),3:(1090,555)}
        self.click(*points[e['island']]);time.sleep(2)
        self.click(1025,649);time.sleep(1)
        screenshot=self.capture().resize((320,180))
        red=[(x,y) for y in range(30,165) for x in range(60,310)
             if (lambda c: 100<c[0]<200 and 40<c[1]<110 and abs(c[1]-c[2])<25 and c[0]>1.5*c[1])(screenshot.getpixel((x,y))[:3])]
        if not red:raise RuntimeError('No original reachable region visible')
        x,y=red[len(red)//2]
        self.click(x*4,y*4);time.sleep(1);self.click(820,430)

    def check_process(self):
        if self.game and self.game.poll() is not None:raise RuntimeError('Into the Breach exited; inspect private/game.log')
        error=self.private/'bridge-error.txt'
        if error.exists():raise RuntimeError(error.read_text())

    def private_state(self):
        self.check_process()
        return json.loads((self.private/'state.json').read_text())

    def state(self):
        s=self.private_state();n=s['frames']
        return {'paused':True,'command_id':s['command'],'advanced_frames':n,'ticks_elapsed':n,
                'remaining_frames':0,'game_advance_ms':n*1000/60,'elapsed_game_seconds':n/60}

    def step(self,frames,**kwargs):
        if type(frames) is not int or not 0<=frames<=300:raise ValueError('Use 0..300 native frames')
        before=self.private_state()
        frames=min(frames,max(0,self.task['game_seconds']*60-before['frames']))
        if not frames or before['ended'] or before['power']<=0:return self.state()
        self.command+=1
        p=self.private/'clock-command';tmp=p.with_suffix('.tmp');tmp.write_text(f'{self.command} {frames}');tmp.replace(p)
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            s=self.private_state()
            if s['command']==self.command:
                if s['frames']!=before['frames']+frames:raise RuntimeError('Wrong frame acknowledgement')
                return self.state()
            time.sleep(.02)
        raise TimeoutError('Native frame command still pending')

    def score_evidence(self):
        from .tasks import PROTOCOL
        return {'task_id':self.task['id'],'native_score_protocol':PROTOCOL,
                'native_score_fingerprint':self.scoring_fingerprint,'original_executable_sha256':EXE_SHA,
                'original_rules_sha256':self.rules_sha,'fixture_sha256':(self.task.get('fixture') or {}).get('save_sha256'),
                'initial':self.initial,'final':self.private_state()}
