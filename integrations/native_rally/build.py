import os
from pathlib import Path
import subprocess


def prepare(source,output):
    root=Path(os.environ.get('GAMEBENCH_MONO_ROOT','/root/.cache/gamebench-harness/mono/root'))
    lib=root/'usr/lib/mono/4.5';cecil=root/'usr/lib/mono/gac/Mono.Cecil/0.11.0.0__0738eb9f132ed756/Mono.Cecil.dll'
    env=dict(os.environ,MONO_PATH=f'{lib}:{cecil.parent}',LD_LIBRARY_PATH=str(root/'usr/lib64'))
    cmd=[str(root/'usr/bin/mono'),'--config',str(root/'etc/mono/config')]
    def run(args):
        result=subprocess.run(cmd+list(map(str,args)),env=env,capture_output=True,text=True)
        if result.returncode:raise RuntimeError(result.stdout+'\n'+result.stderr)
    output=Path(output);output.mkdir(parents=True,exist_ok=True);src=Path(__file__).parent
    managed=Path(source)/'artofrally_Data/Managed'
    refs=['UnityEngine.dll','Assembly-CSharp.dll','Assembly-CSharp-firstpass.dll','UnityEngine.CoreModule.dll','UnityEngine.InputLegacyModule.dll','UnityEngine.UI.dll','UnityEngine.UIModule.dll','UnityEngine.PhysicsModule.dll','UnityEngine.JSONSerializeModule.dll','ACTk.Runtime.dll','Rewired_Core.dll']
    hook=output/'GamebenchRally.dll';inject=output/'InstrumentRally.exe'
    run([lib/'mcs.exe','-target:library',f'-out:{hook}',*[f'-r:{managed/name}' for name in refs],src/'GamebenchRally.cs'])
    run([lib/'mcs.exe',f'-r:{cecil}',f'-out:{inject}',src/'InstrumentRally.cs'])
    run([inject,managed/'Assembly-CSharp.dll',hook,output/'Assembly-CSharp.dll'])
    return output
