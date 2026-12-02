#!/usr/bin/env python3
"""Download the pinned osu!mania beatmap archives at first run.

No chart or song is shipped with the benchmark. Each archive is fetched from
the URL recorded for its beatmapset and verified against the SHA-256 in
``integrations/native_osu/charts.json`` before it is used. Music and beatmaps
remain the property of their authors; check their licence before redistributing
anything you download.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'integrations/native_osu/charts.json'
MIRROR = 'https://txy1.sayobot.cn/beatmaps/download/novideo/{set_id}?server=auto'
# The Renatus archive used by the fixed tasks is the one committed to ppy/osu's
# test resources, not the full beatmapset mirror.
PINNED = {
    241526: 'https://github.com/ppy/osu/raw/987dbea6db79b60c5dd56f23b31ef4aa8832b5a5/'
            'osu.Game.Tests/Resources/Archives/241526%20Soleily%20-%20Renatus.osz',
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def charts():
    data = json.loads(REGISTRY.read_text())
    return data['charts']


def archive_url(chart):
    return PINNED.get(chart['beatmap_set_id']) or MIRROR.format(set_id=chart['beatmap_set_id'])


def download(url, destination, expected, attempts=3):
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + '.part')
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'gamebench-benchmark/1'})
            with urllib.request.urlopen(request, timeout=120) as response, partial.open('wb') as out:
                shutil.copyfileobj(response, out, 1024 * 1024)
            actual = sha256(partial)
            if actual != expected:
                partial.unlink()
                raise ValueError(f'Checksum mismatch: expected {expected}, got {actual}')
            partial.replace(destination)
            return
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            if attempt == attempts:
                raise
            time.sleep(2 * attempt)


def install(chart, dest, offline=None):
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / chart['archive_file']
    if target.is_file() and sha256(target) == chart['archive_sha256']:
        return {'archive': chart['archive_file'], 'status': 'present'}
    if offline:
        for candidate in Path(offline).rglob('*'):
            if candidate.is_file() and candidate.suffix in ('.osz', '.zip') and sha256(candidate) == chart['archive_sha256']:
                shutil.copy2(candidate, target)
                return {'archive': chart['archive_file'], 'status': 'copied', 'source': str(candidate)}
        raise FileNotFoundError(f'{chart["archive_file"]} not found under {offline}')
    url = archive_url(chart)
    download(url, target, chart['archive_sha256'])
    return {'archive': chart['archive_file'], 'status': 'downloaded', 'url': url}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dest', type=Path,
                        default=Path(os.environ.get('OSU_DOWNLOADS_DIR',
                                    Path(os.environ.get('OSU_GAME_ROOT', '/opt/gamebench/osu-lazer')) / 'downloads')))
    parser.add_argument('--chart', action='append', default=[], help='chart id (repeatable); default: every registered chart')
    parser.add_argument('--offline', type=Path, help='directory containing already downloaded .osz archives')
    parser.add_argument('--check', action='store_true', help='verify only, never download')
    args = parser.parse_args(argv)
    wanted = set(args.chart)
    rows = [chart for chart in charts() if not wanted or chart['id'] in wanted]
    if wanted - {chart['id'] for chart in rows}:
        raise SystemExit('Unknown chart id: ' + ', '.join(sorted(wanted - {chart['id'] for chart in rows})))
    results, errors = [], []
    for chart in rows:
        target = args.dest / chart['archive_file']
        if target.is_file() and sha256(target) == chart['archive_sha256']:
            results.append({'archive': chart['archive_file'], 'status': 'present'})
            continue
        if args.check:
            results.append({'archive': chart['archive_file'], 'status': 'missing'})
            continue
        try:
            record = install(chart, args.dest, args.offline)
            results.append(record)
        except (OSError, ValueError) as error:
            record = {'archive': chart['archive_file'], 'error': str(error)}
            errors.append(record)
        print(json.dumps(record, ensure_ascii=False), file=sys.stderr, flush=True)
    summary = {'dest': str(args.dest), 'charts': len(rows), 'results': results, 'errors': errors}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if errors or (args.check and any(row['status'] == 'missing' for row in results)) else 0


if __name__ == '__main__':
    sys.exit(main())
