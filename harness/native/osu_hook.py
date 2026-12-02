"""Build a read-only per-episode score observer; never patch installed assets."""
import hashlib
import json
import os
from pathlib import Path
import subprocess


def prepare(base, output):
    root = Path(os.environ.get('GAMEBENCH_MONO_ROOT', '/root/.cache/gamebench-harness/mono/root'))
    lib = root/'usr/lib/mono/4.5'
    cecil = root/'usr/lib/mono/gac/Mono.Cecil/0.11.0.0__0738eb9f132ed756/Mono.Cecil.dll'
    mono = root/'usr/bin/mono'
    if not mono.exists(): raise RuntimeError('Run scripts/setup_harness_runtime.py to install the private Mono build tools')
    env = dict(os.environ, MONO_PATH=f'{lib}:{cecil.parent}', LD_LIBRARY_PATH=str(root/'usr/lib64'))
    command = [str(mono), '--config', str(root/'etc/mono/config')]
    directory = Path(output)/'instrumentation'
    directory.mkdir(parents=True)
    source = Path(__file__).parent
    hook, injector = directory/'GamebenchObserver.dll', directory/'InstrumentOsu.exe'
    def run(args): subprocess.run(command + list(map(str,args)), env=env, check=True, capture_output=True)
    run([lib/'mcs.exe', '-target:library', f'-out:{hook}', source/'OsuObserver.cs',source/'OsuClock.cs'])
    run([lib/'mcs.exe', f'-r:{cecil}', f'-out:{injector}', source/'InstrumentOsu.cs'])
    original = Path(base)/'app/usr/bin/osu.Game.dll'
    modified = directory/'osu.Game.dll'
    run([injector, original, hook, modified,Path(base)/'app/usr/bin/osu.Framework.dll',directory/'osu.Framework.dll'])
    config=json.loads((Path(base)/'app/usr/bin/osu!.runtimeconfig.json').read_text())
    config['runtimeOptions']['configProperties']['System.StartupHookProvider.IsSupported']=True
    (directory/'osu!.runtimeconfig.json').write_text(json.dumps(config))
    fingerprint = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    (directory/'manifest.json').write_text(json.dumps({'original_sha256':fingerprint(original),
        'instrumented_sha256':fingerprint(modified),'hook_sha256':fingerprint(hook),
        'hooks':['ScoreProcessor.ApplyResultInternal:return','Player.PerformFail:return',
                 'Player.progressToResults:return','Player.LoadComplete:return',
                 'GameplayClockContainer.StartGameplayClock:return'],
        'gameplay_state_writes':False,'clock_state_writes':True,'timing_sources':'original declared StartTime at native start; 240 fixed UI entry frames with frozen chart, then root handoff; frame gate; 240Hz',
        'framework_original_sha256':fingerprint(Path(base)/'app/usr/bin/osu.Framework.dll'),
        'framework_instrumented_sha256':fingerprint(directory/'osu.Framework.dll')},indent=2))
    return hook, modified
