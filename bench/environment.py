"""Explicit local environment loading; never evaluates shell expressions."""
import os
import re
from pathlib import Path

from bench.config import REPO_ROOT


def load_environment(path: Path | None = None):
    path = path or REPO_ROOT / '.env'
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', key):
            os.environ.setdefault(key, value.strip().strip('\"\''))
