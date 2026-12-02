#!/usr/bin/env python3
"""Create VISTA's isolated core runtime; does not install CLI/game dependencies."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=Path, default=Path.home()/'.cache/gamebench-vista/python')
    parser.add_argument('--python', help='Existing Python 3.12; creates a venv instead of using conda')
    args = parser.parse_args()
    prefix = args.prefix.resolve()
    interpreter = prefix/'bin/python'
    env = dict(os.environ)
    for name in ('PYTHONHOME', 'PYTHONPATH', 'LD_LIBRARY_PATH'):
        env.pop(name, None)
    if not interpreter.exists():
        if args.python:
            subprocess.run([args.python, '-c', 'import sys; assert sys.version_info[:2] == (3, 12)'],
                           env=env, check=True)
            subprocess.run([args.python, '-m', 'venv', str(prefix)], env=env, check=True)
        else:
            conda = shutil.which('conda')
            if not conda:
                parser.error('Supply --python /path/to/python3.12 or install conda first')
            subprocess.run([conda, 'create', '-y', '-p', str(prefix), 'python=3.12', 'pip',
                            'pillow=12.2.0', 'jsonschema=4.26.0'], env=env, check=True)
    subprocess.run([str(interpreter), '-c',
                    'import sys; assert sys.version_info[:2] == (3, 12)'], env=env, check=True)
    if args.python:
        subprocess.run([str(interpreter), '-m', 'pip', 'install', 'Pillow==12.2.0',
                        'jsonschema==4.26.0'], env=env, check=True)
    subprocess.run([str(interpreter), '-c',
                    'import PIL, jsonschema; print("VISTA core dependencies ready")'], env=env, check=True)
    print('VISTA interpreter:', interpreter)
    print('Set GAMEBENCH_VISTA_PYTHON to this path if using a nondefault prefix.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
