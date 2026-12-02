"""Isolated original Overcooked! 2 process and native task entry."""
import json
import os
from pathlib import Path
import shutil
import time
import hashlib
from integrations.desktop import Desktop
from .build import prepare


def game_path():
    path = Path(os.environ.get('OVERCOOKED2_GAME_DIR',
        Path(__file__).resolve().parents[2]/'assets/native/overcooked2-7.618990/Overcooked! 2'))
    if not (path / 'Overcooked2').is_file():
        raise FileNotFoundError('Set OVERCOOKED2_GAME_DIR to the original Linux game')
    return path


class OvercookedSession(Desktop):
    def __init__(self, output, task_id='overcooked2-1-3-v1'):
        super().__init__(output)
        from .tasks import select
        self.task = select(task_id)
        self.previous = {}
        self.clock = None

    def start(self):
        from .tasks import fingerprint, verify_state
        from .clock import OvercookedClock
        from integrations.entry import ready_record
        from integrations.native_graphics import verify_native_renderer
        source = game_path()
        self.original_sha = hashlib.sha256((source/'Overcooked2_Data/Managed/Assembly-CSharp.dll').read_bytes()).hexdigest()
        if self.original_sha != self.task['original_assembly_sha256']:
            raise ValueError('Original Overcooked assembly differs from selected version')
        self.score_fingerprint = fingerprint()
        self.setup = {'index':self.task['entry']['level_index'], 'dlc':-1,
                      'rng_seed':self.task['entry']['rng_seed']}
        try:
            self.launch_original()
            (self.private/'setup.json').write_text(json.dumps(self.setup))
            deadline = time.monotonic()+150
            next_key = time.monotonic()+15
            while time.monotonic()<deadline:
                value = self.state()
                self.focus()
                if value.get('ready') and value.get('paused'):
                    break
                if time.monotonic()>next_key and value.get('scene')=='StartScreen' and not value.get('frontend'):
                    self.key('space',.12)
                    next_key = time.monotonic()+3
                time.sleep(.15)
            else:
                raise RuntimeError('Original Overcooked kitchen did not reach the paused entry')
            verify_state(self.task,value,initial=True)
            self.initial = value
            self.graphics = verify_native_renderer(self.graphics,value['renderer'],value['vendor'])
            self.clock = OvercookedClock(self,self.task['game_seconds']*60)
            self.metadata = {'task_id':self.task['id'], 'entry':self.task['entry'],
                             'clock':'decision_pause_60hz', 'graphics':self.graphics,
                             'viewport':[1280,720], 'language':'english',
                             'controller':'original single-player keyboard; one model switches both chefs',
                             'focus_policy':'exclusive private X display; Unity headless focus gate corrected; physical key acknowledgement required',
                             'original_assembly_sha256':self.original_sha,
                             'native_score_fingerprint':self.score_fingerprint}
            self.capture().save(self.output/'first-observation.png')
            ready_record(self.output,self.task['id'],'paused original kitchen before first simulation step',**{k:v for k,v in self.metadata.items() if k!='task_id'})
            return self
        except BaseException:
            self.close()
            raise

    def launch_original(self):
        source = game_path()
        super().start()
        built = prepare(source, self.private / 'instrumentation')
        work = self.private / 'game'
        work.mkdir()
        for path in source.iterdir():
            if path.name == 'Overcooked2':
                shutil.copy2(path, work / path.name)
            elif path.name not in ('Overcooked2_Data', 'language.txt'):
                (work / path.name).symlink_to(path, target_is_directory=path.is_dir())
        (work / 'language.txt').write_text('english\n')
        data = work / 'Overcooked2_Data'
        data.mkdir()
        for path in (source / 'Overcooked2_Data').iterdir():
            if path.name == 'Plugins':
                shutil.copytree(path, data / path.name)
                language = data / 'Plugins/x86_64/GoldbergSE/settings/language.txt'
                if language.is_file():
                    language.write_text('english\n')
            elif path.name != 'Managed':
                (data / path.name).symlink_to(path, target_is_directory=path.is_dir())
        managed = data / 'Managed'
        managed.mkdir()
        for path in (source / 'Overcooked2_Data/Managed').iterdir():
            (managed / path.name).symlink_to(built / path.name if path.name == 'Assembly-CSharp.dll' else path)
        (managed / 'GamebenchOvercooked.dll').symlink_to(built / 'GamebenchOvercooked.dll')
        self.launch([str(work / 'Overcooked2'), '-screen-fullscreen', '0',
                     '-screen-width', '1280', '-screen-height', '720', '-force-glcore',
                     '-logFile', str(self.private / 'unity.log')], work,
                    {'GAMEBENCH_OVERCOOKED_DIR': str(self.private)})
        return self

    def state(self):
        if self.game and self.game.poll() is not None:
            raise RuntimeError('Overcooked! 2 exited; inspect private/unity.log')
        error = self.private/'observer-error.txt'
        if error.exists():
            raise RuntimeError('Native Overcooked observer failed: '+error.read_text()[:1000])
        try:
            value = json.loads((self.private / 'state.json').read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            return self.previous
        if value.get('error'):
            raise RuntimeError(value['error'])
        self.previous = value
        return value

    def budget_exhausted(self):
        return self.state().get('advanced_frames',0)>=self.task['game_seconds']*60

    def score_evidence(self):
        from .design import PROTOCOL
        return {'task_id':self.task['id'], 'native_score_protocol':PROTOCOL,
                'native_score_fingerprint':self.score_fingerprint,
                'original_assembly_sha256':self.original_sha, 'setup':self.setup,
                'game_seconds':self.task['game_seconds'],
                'initial':self.initial, 'final':self.state()}
