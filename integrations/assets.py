"""Resolve bundled native resources relative to this checkout, never another machine."""
from pathlib import Path
import os


def asset_path(relative):
    root = Path(os.environ.get('GAMEBENCH_ASSET_ROOT', Path(__file__).resolve().parents[2]))
    return root / relative


def runtime_path(relative):
    root = Path(os.environ.get('GAMEBENCH_RUNTIME_ROOT', asset_path('gamebench-runtime')))
    return root / relative
