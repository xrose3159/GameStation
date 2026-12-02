"""Reproducible eight-game, two-track smoke or explicitly authorized API pilots.

Every cell owns a fresh fixture and output directory. Failed infrastructure is
reported separately from model scores; short pilots are never standard-budget results.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from .suite import CATALOG,catalog,task_for
from harness.storage import ensure_free_space, write_json_atomic, START_RESERVE_BYTES
from .episode_archive import archive_runtime


def resolved_budgets(command,task,wall_seconds=None,max_calls=None):
    """Model evaluations default to task budgets; smoke stays deliberately short."""
    defaults={'wall_seconds':30,'max_calls':8} if command=='smoke' else task
    values={'wall_seconds':wall_seconds if wall_seconds is not None else defaults['wall_seconds'],
            'max_calls':max_calls if max_calls is not None else defaults['max_calls']}
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in values.values()):
        raise ValueError('Evaluation budgets must be finite and positive')
    if type(values['max_calls']) is not int:raise ValueError('max_calls must be an integer')
    return values


def source_fingerprint():
    from harness.runner import hashes
    return hashlib.sha256(json.dumps(hashes(),sort_keys=True).encode()).hexdigest()


def configuration_stamp(profile):
    return {'source_fingerprint':source_fingerprint(),
            'profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest() if profile else None}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['smoke','run'])
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--profile',type=Path)
    parser.add_argument('--archive-root',type=Path,help='After each episode exits, verify and archive its runtime clone here to reclaim local disk; screenshots and scoring evidence remain in the episode directory')
    parser.add_argument('--games',nargs='+',default=[t['game'] for t in catalog()['tasks']])
    parser.add_argument('--modes',nargs='+',choices=['gui','hybrid'],default=['gui','hybrid'])
    parser.add_argument('--backend',choices=['native','vista'],default='vista')
    parser.add_argument('--public-note-channel',choices=['assistant_text','tool_argument'],default='assistant_text')
    parser.add_argument('--observation-binding',choices=['explicit','request'],default='explicit')
    parser.add_argument('--output-limit-policy',choices=['abort','reject'],default='abort')
    parser.add_argument('--jobs',type=int,choices=[1,2],default=1)
    parser.add_argument('--wall-seconds',type=float,help='Override each task budget. Default: registered task budget for run, 30 for smoke.')
    parser.add_argument('--max-calls',type=int,help='Override each task budget. Default: registered task budget for run, 8 for smoke.')
    parser.add_argument('--timeout',type=float,default=180)
    parser.add_argument('--provider-wait-budget',choices=['included','separate'],default='separate',help='separate excludes explicit API pacing/backoff from the task wall budget, with a wait allowance of 4 times that budget; inference and game limits remain charged')
    parser.add_argument('--request-interval',type=float,default=0,help='Minimum seconds between API request starts; included in the existing wall budget')
    args=parser.parse_args()
    if args.command=='run' and not args.profile:parser.error('API run requires --profile')
    if not math.isfinite(args.timeout) or args.timeout<=0:parser.error('timeout must be finite and positive')
    if not math.isfinite(args.request_interval) or args.request_interval<0:parser.error('request-interval must be finite and nonnegative')
    try:
        tasks=[task_for(game) for game in args.games]
        budgets={t['game']:resolved_budgets(args.command,t,args.wall_seconds,args.max_calls) for t in tasks}
    except ValueError as exc:parser.error(str(exc))
    if len({t['game'] for t in tasks})!=len(tasks) or len(set(args.modes))!=len(args.modes):
        parser.error('Each game and tool mode must occur only once')
    stamp=hashlib.sha256(CATALOG.read_bytes()).hexdigest()
    try:configuration=configuration_stamp(args.profile)
    except OSError as exc:parser.error('Cannot lock evaluation configuration: '+str(exc))
    args.output.mkdir(parents=True,exist_ok=False)
    cells=[(t['game'],m) for t in tasks for m in args.modes]
    manifest={'command':args.command,'backend':args.backend,'cells':cells,'request_interval_seconds':args.request_interval,
              'provider_wait_budget':args.provider_wait_budget,
              'public_note_channel':args.public_note_channel,
              'observation_binding':args.observation_binding,
              'output_limit_policy':args.output_limit_policy,
              'budget_overrides':{'wall_seconds':args.wall_seconds,'max_calls':args.max_calls},
              'evaluation_budgets':budgets,'catalog_sha256':stamp,'configuration_lock':configuration,
              'tasks':tasks,'status':'running','results':[],
              'runtime_archive_root':str(args.archive_root.resolve()) if args.archive_root else None}
    def save():
        write_json_atomic(args.output/'matrix.json', manifest)
    save()
    def run_cell_unchecked(game,mode):
        cell=f'{game}-{mode}';output=args.output/cell
        ensure_free_space(output, START_RESERVE_BYTES)
        if hashlib.sha256(CATALOG.read_bytes()).hexdigest()!=stamp:
            return {'game':game,'tool_mode':mode,'returncode':1,'output':str(output),
                    'infrastructure_error':'Task catalog changed during this matrix; remaining cells were not started'}
        try:changed=configuration_stamp(args.profile)!=configuration
        except OSError:changed=True
        if changed:
            return {'game':game,'tool_mode':mode,'returncode':1,'output':str(output),
                    'infrastructure_error':'Harness source or model profile changed during this matrix; remaining cells were not started'}
        budget=budgets[game]
        cmd=[sys.executable,'-m','integrations.suite',args.command,'--game',game,'--tool-mode',mode,'--backend',args.backend,'--output',str(output),'--wall-seconds',str(budget['wall_seconds']),'--max-calls',str(budget['max_calls']),'--timeout',str(args.timeout)]
        cmd+=['--request-interval',str(args.request_interval),'--provider-wait-budget',args.provider_wait_budget]
        cmd+=['--public-note-channel',args.public_note_channel]
        cmd+=['--observation-binding',args.observation_binding]
        cmd+=['--output-limit-policy',args.output_limit_policy]
        if args.profile:cmd+=['--profile',str(args.profile.resolve())]
        start=time.monotonic()
        with (args.output/(cell+'.log')).open('w') as log:
            process=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        report=json.loads((output/'task-result.json').read_text()) if (output/'task-result.json').exists() else {}
        if not report:
            return {'game':game,'tool_mode':mode,'returncode':process.returncode or 1,'output':str(output),
                    'infrastructure_error':'Child did not produce a task-result.json; process success alone is not evaluation evidence'}
        receipts=[json.loads(line) for line in (output/'tools.jsonl').read_text().splitlines()] if (output/'tools.jsonl').exists() else []
        progressed=any(r.get('observation_timing',{}).get('advance_ms',0)>0 and r.get('result',{}).get('game_clock',{}).get('paused') is True for r in receipts)
        return {'game':game,'tool_mode':mode,'returncode':process.returncode,'wall_seconds_used':round(time.monotonic()-start,2),'advanced_and_paused':progressed,'output':str(output),**report}
    def run_cell(game,mode):
        output=args.output/f'{game}-{mode}'
        try:
            row=run_cell_unchecked(game,mode)
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
            row={'game':game,'tool_mode':mode,'output':str(output),'returncode':1,
                 'infrastructure_error':f'{type(exc).__name__}: {exc}'}
        if args.archive_root:
            try:row['runtime_archive']=archive_runtime(output,args.archive_root)
            except Exception as exc:
                # A valid game result is still valid; retain the local clone on failure.
                row['archive_error']=f'{type(exc).__name__}: {exc}'
        return row
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for future in as_completed([pool.submit(run_cell,*cell) for cell in cells]):
            try:row=future.result()
            except Exception as exc:row={'infrastructure_error':str(exc)}
            manifest['results'].append(row)
            save()
            print(json.dumps({k:row.get(k) for k in ('game','tool_mode','returncode','advanced_and_paused','smoke_passed','formal_score','infrastructure_error')},ensure_ascii=False),flush=True)
    manifest['status']='finished';save()
    return int(any(r.get('returncode')!=0 or args.command=='smoke' and (not r.get('smoke_passed') or not r.get('advanced_and_paused')) for r in manifest['results']))

if __name__=='__main__':raise SystemExit(main())
