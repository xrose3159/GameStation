"""Keep private X11 input/capture displays while rendering native OpenGL on a GPU."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from bench.graphics import SOFTWARE_ENV, runtime_environment, is_hardware_renderer


def verify_native_renderer(metadata, renderer, vendor=''):
    hardware = bool(renderer and is_hardware_renderer(f'{vendor} {renderer}'))
    if metadata['profile'] == 'gpu' and not hardware:
        raise RuntimeError(f'Native GPU rendering requested but game reports {renderer!r}; software fallback rejected.')
    return {**metadata, 'renderer': renderer, 'vendor': vendor, 'hardware_accelerated': hardware, 'verified': True}


def native_launch(command, env):
    child = dict(env)
    profile = child.get('BENCH_NATIVE_RENDERER', 'gpu')
    if profile == 'software':
        child.update(LIBGL_ALWAYS_SOFTWARE='1', GALLIUM_DRIVER='llvmpipe', LP_NUM_THREADS='4')
        return list(command), child, {'profile': 'software', 'transport': 'Xvfb/llvmpipe'}
    if profile != 'gpu':
        raise ValueError('BENCH_NATIVE_RENDERER must be gpu or software')
    root = Path(child.get('BENCH_GPU_RUNTIME', str(Path.home() / '.cache/gamebench-gpu')))
    private = root / 'virtualgl/bin/vglrun'
    executable = child.get('BENCH_VGLRUN') or (str(private) if private.is_file() else shutil.which('vglrun'))
    if not executable or not os.path.isfile(executable) or not os.access(executable, os.X_OK):
        raise RuntimeError('Native GPU rendering requires VirtualGL 3+ (vglrun with EGL support). '
                           'Set BENCH_VGLRUN to its executable; see docs/gpu-rendering.md. '
                           'Explicit CPU fallback: BENCH_NATIVE_RENDERER=software.')
    child = runtime_environment(child)
    child['PATH'] = str(Path(executable).resolve().parent) + ':' + child.get('PATH', os.defpath)
    for key in SOFTWARE_ENV:
        child.pop(key, None)
    if child.get('BENCH_LIBRARY_PATH'):
        child['LD_LIBRARY_PATH'] = ':'.join(filter(None, (
            child['BENCH_LIBRARY_PATH'], child.get('LD_LIBRARY_PATH'))))
    vgl_libraries = Path(executable).resolve().parent.parent / 'lib64'
    if (vgl_libraries / 'libvglfaker.so').is_file():
        child['LD_LIBRARY_PATH'] = str(vgl_libraries) + ':' + child.get('LD_LIBRARY_PATH', '')
    device = child.get('BENCH_VGL_DEVICE', 'egl')
    # vglrun keeps DISPLAY on the episode's Xvfb and redirects GL rendering only.
    # Do not call this "verified": actual game/driver logs need runtime validation.
    return [executable, '-d', device, *command], child, {
        'profile': 'gpu', 'transport': 'VirtualGL', 'device': device, 'verified': False}
