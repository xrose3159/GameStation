"""Rendering environment shared by the native game launchers.

The benchmark renders on a private Xvfb. ``BENCH_NATIVE_RENDERER=software``
selects Mesa's llvmpipe; ``gpu`` expects the VirtualGL/EGL runtime described in
``docs/gpu-rendering.md``. Only the variables needed by native games live here;
the old Chromium helpers were removed with the web backend.
"""
from __future__ import annotations

import os
import json
import re
from pathlib import Path


SOFTWARE_ENV = ('LIBGL_ALWAYS_SOFTWARE', 'LIBGL_ALWAYS_INDIRECT', 'GALLIUM_DRIVER',
                'LIBGL_DRIVERS_PATH', 'LP_NUM_THREADS', 'MESA_GL_VERSION_OVERRIDE',
                'MESA_GLSL_VERSION_OVERRIDE')


def runtime_environment(env: dict | None = None) -> dict:
    """Expose the private GPU runtime's EGL vendor, without touching os.environ."""
    child = dict(os.environ if env is None else env)
    root = Path(child.get('BENCH_GPU_RUNTIME', str(Path.home() / '.cache/gamebench-gpu')))
    try:
        manifest = json.loads((root / 'manifest.json').read_text())
        kernel = Path('/proc/driver/nvidia/version').read_text()
        actual = re.search(r'Kernel Module\s+(\S+)', kernel)
        if not actual or actual[1] != manifest['kernel_driver']:
            return child
    except (OSError, ValueError, KeyError, TypeError):
        return child
    base = root / 'sysroot'
    vendor = base / 'usr/share/glvnd/egl_vendor.d/10_nvidia.json'
    if vendor.is_file():
        child.setdefault('__EGL_VENDOR_LIBRARY_FILENAMES', str(vendor))
    libraries = base / 'usr/lib64'
    if libraries.is_dir():
        child.setdefault('BENCH_LIBRARY_PATH', str(libraries))
    return child


def is_hardware_renderer(renderer: str) -> bool:
    value = renderer.lower()
    if any(word in value for word in ('swiftshader', 'llvmpipe', 'softpipe', 'lavapipe',
                                      'software', 'microsoft basic', 'unknown')):
        return False
    return any(word in value for word in ('nvidia', 'radeon', 'amd', 'intel', 'apple',
                                          'adreno', 'mali', 'powervr', 'tegra'))
