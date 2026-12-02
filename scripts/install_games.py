#!/usr/bin/env python3
"""Install user-supplied original games into a private cache; never downloads games.

The public release ships no commercial game binaries. Point ``--source`` at a
directory containing the installers or archives you obtained legally, and this
script verifies each file against ``docker/games.lock.json``, extracts it into
``--dest`` and writes the ``*_GAME_DIR`` environment file consumed by the
benchmark. Nothing here contacts the network or starts a model.

Supported formats:
  tar.gz / tar.xz      plain archives (Baba Is You, Portal)
  makeself-zip         GOG-style self-extracting installer whose ZIP payload
                       lives under ``data/noarch/game/`` (art of rally,
                       Terraria, Kingdom Rush Frontiers, Into the Breach)
  makeself-zst         self-extracting installer with a zstd-compressed tar
                       payload (Overcooked! 2)
  directory            an already installed game directory (Slay the Spire)
  appimage / root      an osu!lazer AppImage or extracted root (osu!mania)
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import shutil
import subprocess
import sys
import tarfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = Path('/games')
DEFAULT_DEST = Path(os.environ.get('GAMEBENCH_GAMES_DIR', '/opt/gamebench/games'))
DEFAULT_LOCK = ROOT / 'docker/games.lock.json'
LOCK_SCHEMA = 'gamebench-games-lock-v1'
MANIFEST_SCHEMA = 'gamebench-games-install-v1'
SKIP_NAMES = ('.debug', 'DoNotShip')


class Game:
    """One original game: where it installs and how to recognise a valid copy."""

    def __init__(self, key, title, env, subdir, markers, formats, *, prefix='', needs=None, executable=None):
        self.key, self.title, self.env = key, title, env
        self.subdir, self.markers, self.formats = subdir, markers, formats
        self.prefix, self.needs, self.executable = prefix, needs or 0, executable

    def target(self, dest):
        """Where the archive is unpacked (also what --force replaces)."""
        return Path(dest) / self.subdir

    def game_dir(self, dest):
        """What the GAME_DIR environment variable points at."""
        return self.target(dest) / self.prefix if self.prefix else self.target(dest)

    def bases(self, dest):
        """Where a valid copy may live: the install cache and the declared env var."""
        root = os.environ.get(self.env)
        if root:
            yield Path(root)
        yield self.game_dir(dest)

    def installed(self, dest):
        return next((base for base in self.bases(dest)
                     if all((base / marker).exists() for marker in self.markers)), None)

    def ready(self, dest):
        return self.installed(dest) is not None

    def reason(self, dest):
        base = self.game_dir(dest)
        missing = [marker for marker in self.markers if not (base / marker).exists()]
        return f'missing {", ".join(missing)} under {base}' if missing else ''


GAMES = {
    'baba_is_you': Game(
        'baba_is_you', 'Baba Is You', 'BABA_GAME_DIR', 'baba-is-you',
        ['run.sh'], ('tar.gz', 'tgz'), prefix='Baba Is You'),
    'art_of_rally': Game(
        'art_of_rally', 'art of rally', 'RALLY_GAME_DIR', 'art-of-rally',
        ['artofrally.x64'], ('makeself-zip',), needs=3 * 1024**3),
    'terraria': Game(
        'terraria', 'Terraria', 'TERRARIA_GAME_DIR', 'terraria',
        ['Terraria.exe', 'Content/Images'], ('makeself-zip',), needs=1 * 1024**3),
    'kingdom_rush_frontiers': Game(
        'kingdom_rush_frontiers', 'Kingdom Rush Frontiers', 'KINGDOM_FRONTIERS_GAME_DIR',
        'kingdom-rush-frontiers', ['Kingdom Rush Frontiers'], ('makeself-zip',), needs=1 * 1024**3),
    'into_the_breach': Game(
        'into_the_breach', 'Into the Breach', 'INTO_THE_BREACH_GAME_DIR', 'into-the-breach',
        ['Breach'], ('makeself-zip',), needs=1 * 1024**3,
        executable=('Breach', 'f8c30eeba7e3a48b84df6b11c5a82f9707837208e624350ffff1cc2cb6a76f4f')),
    'overcooked2': Game(
        'overcooked2', 'Overcooked! 2', 'OVERCOOKED2_GAME_DIR', 'overcooked2',
        ['Overcooked2'], ('makeself-zst',), needs=10 * 1024**3),
    'portal': Game(
        'portal', 'Portal', 'PORTAL_GAME_DIR', 'portal',
        ['portal/maps/testchmb_a_14_advanced.bsp'], ('tar.xz', 'txz'), prefix='Portal/game', needs=6 * 1024**3),
    'slay_the_spire': Game(
        'slay_the_spire', 'Slay the Spire', 'SPIRE_GAME_DIR', 'slay-the-spire',
        ['desktop-1.0.jar'], ('directory',)),
    'osu': Game(
        'osu', 'osu!lazer (osu!mania)', 'OSU_GAME_ROOT', 'osu-lazer',
        ['app/usr/bin/osu.Game.dll'], ('appimage', 'directory')),
}
ALIASES = {'baba': 'baba_is_you', 'rally': 'art_of_rally', 'kingdom': 'kingdom_rush_frontiers',
           'itb': 'into_the_breach', 'spire': 'slay_the_spire', 'osu!mania': 'osu'}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def safe_relative(name):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or not path.parts:
        raise ValueError('Unsafe archive path: ' + name)
    return path


def _check_space(target, needed):
    if needed and target.exists():
        stats = os.statvfs(target)
        if stats.f_bavail * stats.f_frsize < needed:
            raise ValueError(f'Need {needed / 1024**3:.0f} GiB free under {target}')


def _clear(target, dest_root):
    target = target.resolve()
    root = Path(dest_root).resolve()
    if target == root or root not in target.parents:
        raise ValueError('Refusing to replace a directory outside the install root: ' + str(target))
    if Path(target).is_symlink():
        Path(target).unlink()
    else:
        shutil.rmtree(target)


def extract_tar(path, target, compression='*'):
    marks = []
    with tarfile.open(path, 'r:' + compression) as archive:
        for member in archive.getmembers():
            safe_relative(member.name)
            if member.issym():
                safe_relative(posixpath.normpath(posixpath.join(posixpath.dirname(member.name), member.linkname)))
            elif member.islnk():
                safe_relative(member.linkname)
            elif not (member.isfile() or member.isdir()):
                raise ValueError('Unsupported archive entry: ' + member.name)
            marks.append(member.name)
        archive.extractall(target)
    return len(marks)


def extract_zip_prefix(path, target, prefix='data/noarch/game/', skip=SKIP_NAMES):
    count = 0
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            if not member.filename.startswith(prefix) or member.is_dir():
                continue
            relative = safe_relative(member.filename[len(prefix):])
            if any(part in str(relative) for part in skip):
                continue
            out = target / relative
            out.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, out.open('wb') as destination:
                shutil.copyfileobj(source, destination, 1024 * 1024)
            mode = (member.external_attr >> 16) & 0o777
            out.chmod(0o755 if mode & 0o111 else 0o644)
            count += 1
    if not count:
        raise ValueError(f'No {prefix} payload in {path}; is this the original Linux installer?')
    return count


def _zstd_payload_offset(path):
    """Find the zstd frame inside a self-extracting package, if the header size is unknown."""
    magic = b'\x28\xb5\x2f\xfd'
    with Path(path).open('rb') as stream:
        data = stream.read(2 * 1024 * 1024)
    index = data.find(magic)
    if index < 0:
        raise ValueError('No zstandard frame found in ' + str(path))
    return index


def extract_zst(path, target, header_bytes=0):
    try:
        import zstandard
    except ImportError as error:
        raise SystemExit('zstandard is required for this installer: pip install zstandard') from error

    offset = header_bytes or _zstd_payload_offset(path)
    count = 0
    with Path(path).open('rb') as source:
        source.seek(offset)
        with zstandard.ZstdDecompressor().stream_reader(source) as stream:
            with tarfile.open(fileobj=stream, mode='r|') as archive:
                for member in archive:
                    safe_relative(member.name)
                    if not (member.isfile() or member.isdir() or member.issym() or member.islnk()):
                        raise ValueError('Unsupported archive entry: ' + member.name)
                    if member.issym() or member.islnk():
                        link = PurePosixPath(member.linkname)
                        resolved = (target / PurePosixPath(member.name).parent / member.linkname).resolve()
                        if link.is_absolute() or target.resolve() not in resolved.parents:
                            raise ValueError('Archive link escapes the install root: ' + member.name)
                    member.mode &= 0o777
                    archive.extract(member, target, set_attrs=True)
                    count += 1
    return count


def extract_appimage(path, target):
    """Extract an osu!lazer AppImage without FUSE (osu-lazer needs --appimage-extract)."""
    path = Path(path)
    if not os.access(path, os.X_OK):
        path.chmod(0o755)
    result = subprocess.run([str(path), '--appimage-extract'], cwd=target, capture_output=True, text=True)
    squash = target / 'squashfs-root'
    if result.returncode or not squash.is_dir():
        raise ValueError('AppImage extraction failed: ' + (result.stderr or result.stdout)[-2000:])
    for child in squash.iterdir():
        shutil.move(str(child), str(target / child.name))
    squash.rmdir()
    return 1


def install_directory(source, target):
    """Reference an already installed directory in place (large jars/JREs stay put)."""
    if Path(source).resolve() == Path(target).resolve():
        return 0
    if target.exists():
        raise ValueError('Install target already exists: ' + str(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        target.symlink_to(Path(source).resolve(), target_is_directory=True)
    except OSError:
        shutil.copytree(source, target)
    return 1


def extract(spec, source, target, lock):
    source = Path(source)
    fmt = spec[0]
    if fmt in ('tar.gz', 'tgz'):
        return extract_tar(source, target, 'gz')
    if fmt in ('tar.xz', 'txz'):
        return extract_tar(source, target, 'xz')
    if fmt == 'makeself-zip':
        return extract_zip_prefix(source, target)
    if fmt == 'makeself-zst':
        return extract_zst(source, target, int(lock.get('header_bytes') or 0))
    if fmt == 'appimage':
        return extract_appimage(source, target)
    if fmt == 'directory':
        return install_directory(source, target)
    raise ValueError('Unknown archive format: ' + str(fmt))


def verify_executable(spec, target):
    if not spec.executable:
        return
    name, expected = spec.executable
    path = target / name
    if not path.is_file():
        raise ValueError(f'Original executable missing: {path}')
    actual = sha256(path)
    if actual != expected:
        raise ValueError(f'{spec.title} executable fingerprint mismatch: {actual} != {expected}')


def load_lock(path):
    data = json.loads(Path(path).read_text())
    if data.get('schema') != LOCK_SCHEMA:
        raise ValueError(f'{path} is not a {LOCK_SCHEMA} file')
    for key in data['games']:
        if key not in GAMES:
            raise ValueError('Unknown game in lock file: ' + key)
    return data['games']


def wanted_keys(requested):
    if not requested or 'all' in requested:
        return list(GAMES)
    keys = []
    for value in requested:
        for part in value.split(','):
            part = part.strip()
            key = ALIASES.get(part.lower(), part)
            if key not in GAMES:
                raise SystemExit('Unknown game: ' + part + '; choose from ' + ', '.join(GAMES))
            if key not in keys:
                keys.append(key)
    return keys


def index_source(source):
    """Index every plausible archive by SHA-256 and by file name."""
    source = Path(source)
    if not source.exists():
        raise SystemExit(f'Game source not found: {source}')
    if source.is_file():
        return {sha256(source): source}, {source.name: source}
    by_sha, by_name = {}, {}
    for path in sorted(source.rglob('*')):
        if not path.is_file() or path.name.startswith('.') or path.suffix in ('.json', '.txt', '.md', '.sha256'):
            continue
        by_sha.setdefault(sha256(path), path)
        by_name.setdefault(path.name, path)
    return by_sha, by_name


def install(key, entry, files, names, dest, args):
    spec = GAMES[key]
    lock = entry.get(key) or {}
    fmt = lock.get('format') or (spec.formats[0] if len(spec.formats) == 1 else None)
    pinned = lock.get('sha256')
    target = spec.target(dest)

    if spec.ready(dest) and not args.force:
        return {'game': key, 'status': 'already-installed', 'path': str(spec.installed(dest)),
                'env': spec.env, 'sha256': pinned}

    if args.dry_run:
        return {'game': key, 'status': 'would-install', 'path': str(spec.game_dir(dest)), 'env': spec.env}

    # Directory installs can come from an explicit flag instead of the lock hash.
    manual = args.spire_dir if key == 'slay_the_spire' and args.spire_dir else None
    if manual is None and key == 'osu' and args.osu_root:
        manual = args.osu_root
    if manual is not None:
        source = Path(manual)
        if not source.exists():
            raise SystemExit(f'{spec.title} directory not found: {source}')
        fmt = 'directory'
        actual = None
    else:
        source = files.get(pinned) if pinned else None
        if source is None and args.allow_unpinned and lock.get('filename'):
            source = names.get(lock['filename'])
        if source is None:
            return {'game': key, 'status': 'not-provided', 'env': spec.env,
                    'expected_sha256': pinned, 'formats': list(spec.formats)}
        actual = next((digest for digest, path in files.items() if path == Path(source)), sha256(source))
        declared = lock.get('size')
        if declared and Path(source).stat().st_size != declared:
            raise SystemExit(f'{spec.title}: {source} is {Path(source).stat().st_size} bytes, expected {declared}')

    if pinned and actual and actual != pinned and not args.allow_unpinned:
        raise SystemExit(
            f'{spec.title}: archive fingerprint mismatch\n  expected {pinned}\n  actual   {actual}\n'
            'Re-download the original installer, or pass --allow-unpinned to override.')

    if fmt not in spec.formats and fmt != 'directory':
        raise SystemExit(f'{spec.title}: {source} format {fmt!r} is not accepted; expected {", ".join(spec.formats)}')

    if target.exists():
        if not args.force:
            raise SystemExit(f'{spec.title}: target exists but is not usable ({spec.reason(dest)}); '
                             'pass --force to replace it')
        _clear(target, dest)
    if fmt == 'directory':
        target.parent.mkdir(parents=True, exist_ok=True)
    else:
        target.mkdir(parents=True, exist_ok=True)
    _check_space(target.parent if fmt == 'directory' else target,
                 spec.needs if not args.skip_space_check else 0)

    started = time.monotonic()
    entries = extract((fmt,), source, target, lock)
    verify_executable(spec, target)
    if not spec.ready(dest):
        raise SystemExit(f'{spec.title}: extraction finished but {spec.reason(dest)}; the archive is not the expected build')

    manifest = {'schema': MANIFEST_SCHEMA, 'game': key, 'title': spec.title, 'format': fmt,
                'source': str(Path(source).resolve()) if actual else str(Path(source)),
                'archive_sha256': actual, 'installed': str(spec.game_dir(dest)), 'env': spec.env,
                'entries': entries, 'seconds': round(time.monotonic() - started, 1)}
    (Path(dest) / f'{key}.install.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return {'game': key, 'status': 'installed', 'path': str(spec.game_dir(dest)), 'env': spec.env,
            'sha256': actual, 'entries': entries}


def write_env(dest, records):
    lines = ['# Generated by scripts/install_games.py -- source this before running the benchmark.']
    for record in records:
        if record['status'] in ('installed', 'already-installed'):
            lines.append(f'export {record["env"]}={json.dumps(record["path"])}')
    path = Path(dest) / 'env.sh'
    path.write_text('\n'.join(lines) + '\n')
    path.chmod(0o644)
    return path


def doctor(dest, keys):
    rows = []
    for key in keys:
        spec = GAMES[key]
        found = spec.installed(dest)
        rows.append({'game': key, 'ready': found is not None,
                     'path': str(found or spec.game_dir(dest)),
                     'reason': '' if found else spec.reason(dest), 'env': spec.env})
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE,
                        help='directory holding the installers you legally obtained (default: /games)')
    parser.add_argument('--dest', type=Path, default=DEFAULT_DEST,
                        help='install cache (default: $GAMEBENCH_GAMES_DIR or /opt/gamebench/games)')
    parser.add_argument('--lock', type=Path, default=DEFAULT_LOCK, help='pinned fingerprint file')
    parser.add_argument('--game', action='append', default=[],
                        help='install only these games (repeatable, comma separated, or "all")')
    parser.add_argument('--spire-dir', type=Path, help='already installed Slay the Spire directory')
    parser.add_argument('--osu-root', type=Path, help='already extracted osu!lazer root')
    parser.add_argument('--force', action='store_true', help='replace an existing, incomplete install')
    parser.add_argument('--allow-unpinned', action='store_true',
                        help='accept an archive whose SHA-256 is not the pinned one (version may differ)')
    parser.add_argument('--skip-space-check', action='store_true', help='skip the free-space preflight')
    parser.add_argument('--dry-run', action='store_true', help='report what would happen, change nothing')
    parser.add_argument('--strict', action='store_true', help='exit non-zero unless every requested game is ready')
    parser.add_argument('--list', action='store_true', help='list known games and exit')
    parser.add_argument('--verify', action='store_true', help='check installed games and exit')
    args = parser.parse_args(argv)

    if args.list:
        print(json.dumps([{'game': key, 'title': spec.title, 'env': spec.env,
                           'formats': list(spec.formats), 'markers': list(spec.markers)}
                          for key, spec in GAMES.items()], indent=2))
        return 0

    keys = wanted_keys(args.game)
    if args.spire_dir and 'slay_the_spire' not in keys:
        keys.append('slay_the_spire')
    if args.osu_root and 'osu' not in keys:
        keys.append('osu')
    args.dest.mkdir(parents=True, exist_ok=True)

    if args.verify:
        rows = doctor(args.dest, keys)
        print(json.dumps({'schema': MANIFEST_SCHEMA, 'games': rows}, indent=2))
        return 0 if all(row['ready'] for row in rows) else 1

    lock = load_lock(args.lock)
    missing = [key for key in keys if key not in lock]
    if missing:
        raise SystemExit('No fingerprint entry for: ' + ', '.join(missing))
    by_sha, by_name = index_source(args.source) if not args.dry_run else ({}, {})

    records = []
    for key in keys:
        try:
            records.append(install(key, lock, by_sha, by_name, args.dest, args))
        except (ValueError, OSError, SystemExit) as error:
            message = str(error) or error.__class__.__name__
            if args.strict:
                raise
            records.append({'game': key, 'status': 'failed', 'env': GAMES[key].env, 'error': message})
        print(json.dumps(records[-1], ensure_ascii=False), file=sys.stderr, flush=True)

    env_path = None if args.dry_run else write_env(args.dest, records)
    ready = [record for record in records if record['status'] in ('installed', 'already-installed')]
    summary = {'schema': MANIFEST_SCHEMA, 'dest': str(args.dest), 'env_file': str(env_path) if env_path else None,
               'ready': [record['game'] for record in ready],
               'records': records}
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if args.strict and len(ready) != len(keys):
        return 1
    return 0 if ready else (1 if args.strict else 0)


if __name__ == '__main__':
    sys.exit(main())
