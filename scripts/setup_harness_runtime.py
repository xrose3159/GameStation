#!/usr/bin/env python3
"""Check the Mono build tools needed to instrument Terraria and osu! (no downloads).

The benchmark compiles small read-only observer assemblies against the installed
game binaries. That needs Mono (``mono``, ``mcs.exe``) and Mono.Cecil. In the
Docker image these come from the distribution package ``mono-complete``; on a
desktop install them with your package manager, then run this check.

Set ``GAMEBENCH_MONO_ROOT`` (or pass ``--mono-root``) when Mono lives outside the
system prefix. The default system layout is ``/usr/bin/mono`` with
``/usr/lib/mono/4.5`` and ``/etc/mono/config``.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys


def cecil_path(root):
    folder = root / 'usr/lib/mono/gac/Mono.Cecil'
    candidates = sorted(folder.glob('*/Mono.Cecil.dll')) if folder.is_dir() else []
    return candidates[0] if candidates else None


def check(root):
    mono = root / 'usr/bin/mono'
    if not mono.is_file():
        mono = Path(shutil.which('mono') or mono)
    lib = root / 'usr/lib/mono/4.5'
    config = root / 'etc/mono/config'
    cecil = cecil_path(root)
    return {
        'mono_root': str(root),
        'mono': str(mono) if Path(mono).is_file() else None,
        'mcs': str(lib / 'mcs.exe') if (lib / 'mcs.exe').is_file() else None,
        'config': str(config) if config.is_file() else None,
        'mono_cecil': str(cecil) if cecil else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--mono-root', type=Path,
                        default=Path(os.environ.get('GAMEBENCH_MONO_ROOT', '/')),
                        help='prefix containing usr/bin/mono (default: system root)')
    parser.add_argument('--receipt', type=Path, help='write the check result here')
    args = parser.parse_args()
    result = check(args.mono_root)
    ready = all(result[key] for key in ('mono', 'mcs', 'config', 'mono_cecil'))
    result['ready'] = ready
    if args.receipt:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    if not ready:
        print('\nInstall the Mono build tools:\n'
              '  Debian/Ubuntu:  sudo apt-get install mono-complete mono-devel\n'
              '  Fedora/RHEL:    sudo dnf install mono-complete mono-devel\n'
              'Docker users already have them in the benchmark image.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
