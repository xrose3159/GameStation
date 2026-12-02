"""Instrument an isolated copy; original native assemblies remain unchanged."""
import os
from pathlib import Path
import subprocess


def prepare(source, output):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    root=Path(os.environ.get('GAMEBENCH_MONO_ROOT','/root/.cache/gamebench-harness/mono/root'))
    lib=root/'usr/lib/mono/4.5';cecil=root/'usr/lib/mono/gac/Mono.Cecil/0.11.0.0__0738eb9f132ed756/Mono.Cecil.dll'
    env=dict(os.environ,MONO_PATH=str(lib)+':'+str(cecil.parent),LD_LIBRARY_PATH=str(root/'usr/lib64'))
    cmd=[str(root/'usr/bin/mono'),'--config',str(root/'etc/mono/config')]
    managed=Path(source)/'Overcooked2_Data/Managed';here=Path(__file__).parent
    refs=['mscorlib.dll','System.dll','System.Core.dll','Assembly-CSharp.dll','UnityEngine.dll','UnityEngine.CoreModule.dll','UnityEngine.JSONSerializeModule.dll','UnityEngine.PhysicsModule.dll','UnityEngine.InputModule.dll']
    refs += [p.name for p in managed.glob('Team17*.dll')]
    hook=output/'GamebenchOvercooked.dll';inject=output/'InstrumentOvercooked.exe'
    for args in [[lib/'mcs.exe','-nostdlib','-target:library','-out:'+str(hook),*['-r:'+str(managed/n) for n in refs],here/'GamebenchOvercooked.cs',here/'Clock.cs'],
                 [lib/'mcs.exe','-r:'+str(cecil),'-out:'+str(inject),here/'InstrumentOvercooked.cs'],
                 [inject,managed/'Assembly-CSharp.dll',hook,output/'Assembly-CSharp.dll']]:
        result=subprocess.run(cmd+list(map(str,args)),env=env,capture_output=True,text=True)
        if result.returncode:raise RuntimeError(result.stdout+'\n'+result.stderr)
    return output
