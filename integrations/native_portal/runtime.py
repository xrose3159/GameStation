"""Private 32-bit Mesa client -> 64-bit NVIDIA EGL VTest bridge."""
import os
import json
from pathlib import Path
import subprocess
import tempfile
import time

HERE=Path(__file__).resolve().parent

def validate_native_command(arguments):
    """The locked libtier0 BuildCmdLine uses 519 bytes, optionally adds ' -steam'.

    Its own 512-byte check omits separators. Count the actual UTF-8 payload,
    reserve the optional seven bytes plus NUL, and fail before native launch.
    """
    size=len(' '.join(arguments).encode())
    if size>511:
        raise ValueError('Portal native command exceeds the 511-byte safe payload limit')
    return size

def runtime_path():
    path=Path(os.getenv('GAMEBENCH_PORTAL_RUNTIME','/var/tmp/gamebench-portal-runtime'))
    for relative in ('root/lib/i386-linux-gnu/ld-linux.so.2','root/usr/bin/virgl_test_server','root/usr/lib/x86_64-linux-gnu/libGL.so.1'):
        if not (path/relative).is_file():raise FileNotFoundError('Portal runtime missing: run scripts/setup_portal_runtime.py for --arch i386 and --arch amd64')
    return path

def build(destination,config=None):
    from .task import configuration
    config=config or configuration()
    destination.mkdir(parents=True,exist_ok=True)
    (destination/"task_config.h").write_text("\n".join([
        "#define GB_PORTAL_MAP "+json.dumps(config["map"]),
        "#define GB_PORTAL_COLLECTOR "+json.dumps(config["collector"]),
        "#define GB_PORTAL_MILESTONES {"+",".join(json.dumps(m["id"]) for m in (config["milestones"] if config["collector"] != "portal-native-output-ledger-v2" else []))+"}",
        "#define GB_PORTAL_GRADIENT "+str(int(config['collector']=='portal-native-output-ledger-v2')),
        "#define GB_PORTAL_BUDGET_FRAMES "+str(config.get('game_seconds',600)*60),
        "#define GB_PORTAL_REGIONS {"+','.join("{"+str(next(i for i,s in enumerate(config['signals']) if s['id']==r['id']))+","+str(int(r.get('latch',False)))+",{"+','.join(str(x) for x in r['bounds'][:3])+"},{"+','.join(str(x) for x in r['bounds'][3:])+"}}" for r in config.get('player_regions',[]))+"}",
        "#define GB_PORTAL_SIGNALS {"+','.join(json.dumps(s['id']) for s in config.get('signals',[]))+"}"
    ])+"\n")
    subprocess.run(['g++','-std=c++11','-m32','-shared','-fPIC','-O2','-fno-exceptions','-fno-rtti','-fno-threadsafe-statics','-nostdlib','-I'+str(destination),str(HERE/'control.cpp'),'-o',str(destination/'control.so')],check=True)
    for arch in ('32','64'):
        subprocess.run(['gcc','-m'+arch,'-shared','-fPIC','-O2','-nostdlib',str(HERE/'socket_redirect.c'),'-o',str(destination/('socket'+arch+'.so'))],check=True)
    include=Path(os.getenv('GAMEBENCH_EGL_INCLUDE',str(runtime_path()/'root/usr/include')))
    if not (include/'EGL/egl.h').is_file():include=Path('/root/.cache/gamebench-gpu/native-build/deps/usr/include')
    subprocess.run(['gcc','-shared','-fPIC','-O2','-I'+str(include),str(HERE/'egl_device.c'),'-ldl','-o',str(destination/'libEGL.so.1')],check=True)
    return destination

def launch(session,source,work):
    runtime=runtime_path();root=runtime/'root';built=build(session.private/'instrumentation',session.config)
    from integrations.assets import runtime_path as shared_runtime
    mesa=shared_runtime('mesa-compat/root')
    gpu=Path(os.getenv('BENCH_GPU_RUNTIME','/root/.cache/gamebench-gpu'))/'sysroot'
    socket_dir=Path(tempfile.mkdtemp(prefix='gb-portal-',dir='/tmp'));session.socket_dir=socket_dir
    sock=socket_dir/'vtest.sock'
    # Keep the native command short even for deeply nested evidence directories.
    # This private alias only redirects the console log into the real episode.
    episode_alias=socket_dir/'episode';episode_alias.symlink_to(session.private,target_is_directory=True)
    env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ('API_KEY','TOKEN','SECRET','PASSWORD'))}
    for k in ('LD_PRELOAD','LD_LIBRARY_PATH','PYTHONHOME','LIBGL_ALWAYS_SOFTWARE','GALLIUM_DRIVER','LIBGL_DRIVERS_PATH'):env.pop(k,None)
    env.update(DISPLAY=session.display,GAMEBENCH_VTEST_SOCKET=str(sock),TMPDIR=str(socket_dir))
    bridge_env=dict(env,LD_PRELOAD=str(built/'socket64.so'),GAMEBENCH_REAL_EGL=str(root/'usr/lib/x86_64-linux-gnu/libEGL.so.1'),__EGL_VENDOR_LIBRARY_FILENAMES=str(gpu/'usr/share/glvnd/egl_vendor.d/10_nvidia.json'))
    libs=':'.join(map(str,(built,gpu/'usr/lib64',root/'usr/lib/x86_64-linux-gnu',mesa/'usr/lib/x86_64-linux-gnu',mesa/'lib/x86_64-linux-gnu')))
    server=session.spawn('virgl',[str(mesa/'lib/x86_64-linux-gnu/ld-linux-x86-64.so.2'),'--library-path',libs,str(root/'usr/bin/virgl_test_server'),'--use-egl-surfaceless','--multi-clients'],env=bridge_env)
    deadline=time.monotonic()+10
    while not sock.exists():
        if server.poll() is not None or time.monotonic()>deadline:raise RuntimeError('Portal GPU bridge failed; inspect private/virgl.log')
        time.sleep(.02)
    steam=source.parent/'steam-runtime';home=session.private/'home';home.mkdir(exist_ok=True)
    client_libs=':'.join(map(str,(root/'lib/i386-linux-gnu',root/'usr/lib/i386-linux-gnu',steam/'lib/i386-linux-gnu',steam/'usr/lib/i386-linux-gnu',work/'bin')))
    env.pop('GAMEBENCH_PORTAL_DIAGNOSTIC',None)
    if session.diagnostic:env['GAMEBENCH_PORTAL_DIAGNOSTIC']='1'
    env.update(HOME=str(home),XDG_DATA_HOME=str(home/'.local/share'),XDG_CONFIG_HOME=str(home/'.config'),SteamAppId='400',SteamGameId='400',LD_LIBRARY_PATH=client_libs,LD_PRELOAD=str(built/'socket32.so')+':'+str(built/'control.so'),GAMEBENCH_PORTAL_DIR=str(session.private),GAMEBENCH_PORTAL_GAME_DIR=str(work),LIBGL_DRIVERS_PATH=str(root/'usr/lib/i386-linux-gnu/dri'),LIBGL_ALWAYS_SOFTWARE='1',GALLIUM_DRIVER='virpipe',MESA_GL_VERSION_OVERRIDE='3.3COMPAT',MESA_GLSL_VERSION_OVERRIDE='330',SDL_AUDIODRIVER='dummy')
    command=[str(root/'lib/i386-linux-gnu/ld-linux.so.2'),'./hl2_linux','-game','portal','-novid','-nosound','-insecure','-windowed','-w','1280','-h','720','-port',str(27000+int(session.display[1:])),'-tickrate','60','+sv_lan','1','+host_framerate','60','+mat_motion_blur_enabled','0','+mat_antialias','0','+mat_vsync','0','+fps_max','0','+con_logfile',str(episode_alias/'console.log'),'+map',session.config['map']]
    # Fix ordinary native mouse settings so GUI agents can plan relative input
    # without spending the episode rediscovering a machine-dependent sensitivity.
    # Raw motion preserves relative counts even when the desktop cursor reaches
    # a window edge between bounded frames. With m_rawinput=0, two dy=-208
    # events were clipped to -360 total instead of -416 on the 720px display.
    command[-2:-2]=['+m_rawinput','1','+sensitivity','3','+m_yaw','0.022','+m_pitch','0.022','+m_filter','0','+m_customaccel','0']
    size=validate_native_command(command[1:])
    (session.private/'launch-command.json').write_text(json.dumps({'command':command,'cwd':str(work),
        'native_payload_bytes':size,'console_log_target':str(session.private/'console.log')},indent=2)+'\n')
    session.game=session.spawn('game',command,cwd=work,env=env)
