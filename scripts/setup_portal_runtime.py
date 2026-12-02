#!/usr/bin/env python3
"""Prepare Portal's private runtime view from packages installed on this system.

Portal is a 32-bit game that the benchmark renders through a private
32-bit-Mesa -> 64-bit-EGL bridge. Instead of downloading packages, this script
exposes the distribution packages already present in the container (or on the
host) as the runtime root that ``integrations/native_portal/runtime.py`` expects.

Requirements (Debian/Ubuntu names):
  libc6:i386 libstdc++6:i386 libgcc-s1:i386 libx11-6:i386 libxext6:i386
  libxcursor1:i386 libxrandr2:i386 libxi6:i386 libxinerama1:i386 libxrender1:i386
  libxfixes3:i386 libxxf86vm1:i386 libasound2:i386 libpulse0:i386
  libfontconfig1:i386 libfreetype6:i386 libgl1:i386 libgl1-mesa-dri:i386
  libegl1:i386 libglu1-mesa:i386 libxtst6:i386 libxv1:i386 libxcb-glx0:i386
  libnss3:i386 libusb-1.0-0:i386 libbz2-1.0:i386 libgtk2.0-0:i386 libudev1:i386
  libvulkan1:i386 libturbojpeg:i386
  virgl-server libepoxy0 libgbm1 libdrm2 libegl1 libgl1 libglx0 libopengl0 libegl-dev

The GPU path additionally needs a working NVIDIA/VirtualGL EGL stack; see
docs/gpu-rendering.md. The software-only path is for inspection, not scored
runs: Portal requires the GL bridge.
"""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {
    'i386': (
        'libc6:i386 libstdc++6:i386 libgcc-s1:i386 libx11-6:i386 libxext6:i386 '
        'libxcursor1:i386 libxrandr2:i386 libxi6:i386 libxinerama1:i386 libxrender1:i386 '
        'libxfixes3:i386 libxxf86vm1:i386 libasound2:i386 libpulse0:i386 libfontconfig1:i386 '
        'libfreetype6:i386 libgl1:i386 libgl1-mesa-dri:i386 libegl1:i386 libglu1-mesa:i386 '
        'libxtst6:i386 libxv1:i386 libxcb-glx0:i386 libnss3:i386 libusb-1.0-0:i386 '
        'libbz2-1.0:i386 libgtk2.0-0:i386 libudev1:i386 libvulkan1:i386 libturbojpeg:i386'),
    'amd64': 'virgl-server libepoxy0 libgbm1 libdrm2 libegl1 libgl1 libglx0 libopengl0 libegl-dev',
}
REQUIRED = (
    'lib/i386-linux-gnu/ld-linux.so.2',
    'usr/lib/i386-linux-gnu/dri/swrast_dri.so',
    'usr/bin/virgl_test_server',
    'usr/lib/x86_64-linux-gnu/libGL.so.1',
    'usr/lib/x86_64-linux-gnu/libEGL.so.1',
    'usr/include/EGL/egl.h',
)


def link(target, source):
    """Expose an absolute path underneath the private root without copying it."""
    if target.is_symlink():
        if Path(os.readlink(target)) == source:
            return
        target.unlink()
    elif target.exists():
        raise ValueError(f'{target} exists and is not a symlink; move it aside')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(source)


def prepare(root, mesa_compat, egl_vendor=None):
    root.mkdir(parents=True, exist_ok=True)
    link(root / 'root', Path('/'))
    missing = [relative for relative in REQUIRED if not (root / 'root' / relative).exists()]
    if mesa_compat:
        mesa_compat.mkdir(parents=True, exist_ok=True)
        link(mesa_compat / 'root', Path('/'))
    vendor = None
    if egl_vendor:
        egl_vendor = Path(egl_vendor)
        if not egl_vendor.is_file():
            raise ValueError('EGL vendor file not found: ' + str(egl_vendor))
        vendor = egl_vendor
    else:
        for candidate in ('/usr/share/glvnd/egl_vendor.d/50_mesa.json',
                          '/usr/share/glvnd/egl_vendor.d/10_nvidia.json'):
            if Path(candidate).is_file():
                vendor = Path(candidate)
                break
    return missing, vendor


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', type=Path,
                        default=Path(os.environ.get('GAMEBENCH_PORTAL_RUNTIME', '/opt/gamebench/portal-runtime')))
    parser.add_argument('--mesa-compat', type=Path,
                        default=Path(os.environ.get('GAMEBENCH_RUNTIME_ROOT',
                                                   '/opt/gamebench/runtime')) / 'mesa-compat/root')
    parser.add_argument('--egl-vendor', type=Path,
                        help='EGL vendor JSON (default: 50_mesa.json or 10_nvidia.json if present)')
    parser.add_argument('--no-mesa-compat', action='store_true', help='do not create the Mesa view')
    parser.add_argument('--allow-missing', action='store_true', help='write the manifest even when files are missing')
    args = parser.parse_args()
    missing, vendor = prepare(args.root, None if args.no_mesa_compat else args.mesa_compat, args.egl_vendor)
    manifest = {'schema': 'gamebench-portal-runtime-v1', 'root': str(args.root),
                'mesa_compat': None if args.no_mesa_compat else str(args.mesa_compat),
                'egl_vendor': str(vendor) if vendor else None,
                'required_packages': PACKAGES, 'missing': missing,
                'ready': not missing and bool(vendor)}
    (args.root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))
    if missing:
        print('\nMissing files; install the packages listed under required_packages '
              '(on Ubuntu enable i386 first: dpkg --add-architecture i386).', file=sys.stderr)
    if not args.allow_missing and (missing or not vendor):
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
