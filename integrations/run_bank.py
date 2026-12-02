"""Run a registered native task bank end to end and summarize valid results.

    python -m integrations.run_bank list
    python -m integrations.run_bank doctor --games baba_is_you osu
    python -m integrations.run_bank smoke  --output runs/smoke --games baba_is_you
    python -m integrations.run_bank run    --output runs/qwen --profile model.json

Each task runs in its own ``integrations.suite`` process with a fresh output
directory, exactly as a single manual evaluation would. A failed cell is
recorded as an infrastructure failure and excluded from the mean; it is never
silently scored as zero.
"""
import argparse
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import task_sets
from .suite import ALIASES

DEFAULT = task_sets.DEFAULT
# Tasks without a declared score_unit are scored 0-100. Other units (rally m/s,
# osu native TotalScore) are reported per game and never mixed into the
# cross-game mean.
POINTS = 'points'


def unit_of(task):
    return task.get('score_unit') or POINTS


def load_tasks(catalog):
    data = task_sets.load(catalog)
    return data['tasks']


def select(tasks, task_ids, games):
    want_games = {ALIASES.get(g, g) for g in games} if games else None
    if task_ids:
        known = {t['id'] for t in tasks}
        unknown = sorted(set(task_ids) - known)
        if unknown:
            raise SystemExit('Unknown task IDs: ' + ', '.join(unknown))
        tasks = [t for t in tasks if t['id'] in set(task_ids)]
    if want_games:
        tasks = [t for t in tasks if t['game'] in want_games]
    if not tasks:
        raise SystemExit('No tasks selected')
    return tasks


def command_for(args, task, output):
    cmd = [sys.executable, '-m', 'integrations.suite', args.command,
           '--task-catalog', str(args.catalog), '--game', task['id'],
           '--output', str(output)]
    if args.command == 'run':
        cmd += ['--profile', str(args.profile)]
    if args.wall_seconds is not None:
        cmd += ['--wall-seconds', str(args.wall_seconds)]
    if args.max_calls is not None:
        cmd += ['--max-calls', str(args.max_calls)]
    if args.timeout is not None:
        cmd += ['--timeout', str(args.timeout)]
    if args.tool_mode:
        cmd += ['--tool-mode', args.tool_mode]
    if args.eval_scheme:
        cmd += ['--eval-scheme', args.eval_scheme]
    if args.backend:
        cmd += ['--backend', args.backend]
    if args.inference_budget:
        cmd += ['--inference-budget', args.inference_budget]
    if args.request_interval:
        cmd += ['--request-interval', str(args.request_interval)]
    return cmd


def read_cell(path, task):
    """Return (score, status, reason) for one finished cell."""
    try:
        report = json.loads((path / 'task-result.json').read_text())
    except (OSError, ValueError) as exc:
        return None, 'invalid', f'no task-result.json: {exc}'
    status = (report.get('summary') or {}).get('status') or 'unknown'
    if report.get('task_id') != task['id']:
        return None, status, 'task-result.json belongs to another task'
    key = 'formal_score' if report.get('purpose') == 'agent-evaluation' else 'diagnostic_score'
    scored = report.get(key)
    reason = report.get('score_unavailable_reason')
    if reason:
        return None, status, reason
    if not isinstance(scored, dict) or type(scored.get('score')) not in (int, float):
        return None, status, 'missing score'
    value = float(scored['score'])
    if (not math.isfinite(value) or value < 0
            or unit_of(task) == POINTS and value > 100 + 1e-8
            or scored.get('score_unit', POINTS) != unit_of(task)):
        return None, status, 'score outside the registered unit or range'
    return value, status, None


def mean(values):
    return round(sum(values) / len(values), 6) if values else None


def summarize(cells):
    """Repeats average per task, tasks weigh equally per game, games equally overall."""
    tasks = {}
    for cell in cells:
        tasks.setdefault((cell['game'], cell['task_id']), []).append(cell)
    games = {}
    for (game, task_id), rows in sorted(tasks.items()):
        values = [r['score'] for r in rows if r['score'] is not None]
        games.setdefault(game, []).append({
            'task_id': task_id, 'unit': rows[0]['unit'], 'trials': len(rows),
            'valid_trials': len(values), 'mean': mean(values),
            'failed': [{'output': r['output'], 'status': r['status'], 'reason': r['reason']}
                       for r in rows if r['score'] is None]})
    per_game = {}
    for game, rows in games.items():
        units = {r['unit'] for r in rows}
        scored = [r['mean'] for r in rows if r['mean'] is not None]
        per_game[game] = {
            'unit': units.pop() if len(units) == 1 else 'mixed',
            'tasks': len(rows), 'scored_tasks': len(scored),
            'complete': len(scored) == len(rows),
            'mean': mean(scored), 'per_task': rows,
        }
    point_means = [v['mean'] for v in per_game.values() if v['unit'] == POINTS and v['mean'] is not None]
    complete = all(v['complete'] for v in per_game.values())
    return {
        'games': per_game,
        'overall_points_mean': mean(point_means),
        'overall_points_games': sorted(g for g, v in per_game.items() if v['unit'] == POINTS),
        'complete': complete,
        'overall_note': 'Equal weight per game over games scored 0-100; games with other units '
                        '(art_of_rally m/s, osu native points) are reported only per game. '
                        'Unscored cells are listed and excluded, never zero-filled; '
                        'compare models only when complete is true for both.',
    }


def run_cells(args, tasks):
    output = Path(args.output).resolve()
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f'Output directory must be new or empty: {output}')
    output.mkdir(parents=True, exist_ok=True)
    jobs = []
    for task in tasks:
        for repeat in range(1, args.repeats + 1):
            suffix = f'run-{repeat}' if args.repeats > 1 else 'run'
            cell = output / task['id'] / suffix
            jobs.append((task, cell))
    logs = output / 'logs'
    logs.mkdir(exist_ok=True)

    def execute(job):
        task, cell = job
        cell.parent.mkdir(parents=True, exist_ok=True)
        log = logs / (task['id'] + ('-' + cell.name if args.repeats > 1 else '') + '.log')
        started = time.monotonic()
        with log.open('wb') as stream:
            process = subprocess.run(command_for(args, task, cell), stdout=stream,
                                     stderr=subprocess.STDOUT)
        return task, cell, process.returncode, round(time.monotonic() - started, 1)

    cells = []
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = {pool.submit(execute, job): job for job in jobs}
        for future in as_completed(futures):
            task, cell, code, elapsed = future.result()
            score, status, reason = read_cell(cell, task) if cell.exists() else (None, 'missing', 'no output')
            if code != 0:
                # suite exits non-zero for failed smokes and aborted episodes;
                # such a cell is never counted even if a number was written.
                score, reason = None, reason or f'child exit code {code}'
            cells.append({'task_id': task['id'], 'game': task['game'], 'output': str(cell),
                          'exit_code': code, 'seconds': elapsed, 'score': score,
                          'unit': unit_of(task), 'status': status, 'reason': reason})
            print(f"[{len(cells)}/{len(jobs)}] {task['id']}: "
                  f"{'score=' + str(score) if score is not None else 'no score'} "
                  f"({status}{', ' + reason if reason else ''})", flush=True)
    cells.sort(key=lambda c: (c['game'], c['task_id'], c['output']))
    summary = summarize(cells)
    summary.update({'catalog': str(args.catalog), 'command': args.command,
                    'repeats': args.repeats, 'cells': cells})
    (output / 'bank-result.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['list', 'doctor', 'smoke', 'run'])
    parser.add_argument('--catalog', type=Path, default=DEFAULT)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--profile', type=Path)
    parser.add_argument('--games', nargs='+')
    parser.add_argument('--tasks', nargs='+')
    parser.add_argument('--repeats', type=int, default=1)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--wall-seconds', type=float)
    parser.add_argument('--max-calls', type=int)
    parser.add_argument('--timeout', type=float)
    parser.add_argument('--tool-mode', choices=['gui', 'hybrid'])
    parser.add_argument('--eval-scheme', choices=['pure_gui', 'gui_harness', 'vista_gui'])
    parser.add_argument('--backend', choices=['native', 'vista', 'vista-codex'])
    parser.add_argument('--inference-budget', choices=['included', 'excluded', 'normalized'])
    parser.add_argument('--request-interval', type=float)
    args = parser.parse_args(argv)

    tasks = select(load_tasks(args.catalog), args.tasks, args.games)
    if args.command == 'list':
        print(json.dumps({'catalog': str(args.catalog),
                          'tasks': [{'id': t['id'], 'game': t['game'],
                                     'title': t.get('title')} for t in tasks]},
                         ensure_ascii=False, indent=2))
        return 0
    if args.command == 'doctor':
        not_ready = []
        for task in tasks:
            proc = subprocess.run([sys.executable, '-m', 'integrations.suite', 'doctor',
                                   '--task-catalog', str(args.catalog), '--game', task['id']],
                                  capture_output=True, text=True)
            ready = proc.returncode == 0
            print(f"{task['id']}: {'ready' if ready else 'NOT READY'}", flush=True)
            if not ready:
                not_ready.append(task['id'])
        print(json.dumps({'checked': len(tasks), 'not_ready': not_ready}, ensure_ascii=False, indent=2))
        return 1 if not_ready else 0
    if args.command == 'run' and not args.profile:
        parser.error('run requires --profile with a model profile JSON')
    if args.repeats < 1:
        parser.error('--repeats must be positive')
    if args.output is None:
        parser.error('--output is required')
    summary = run_cells(args, tasks)
    print(json.dumps({k: v for k, v in summary.items() if k != 'cells'},
                     ensure_ascii=False, indent=2))
    return 0 if summary['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
