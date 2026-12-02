#!/usr/bin/env python3
"""Native idle controls for score interpretation, never a model evaluation.

Only observe(advance_ms=5000) is issued. Action-driven Baba/Spire are checked
for ten simulated seconds; timed games run to terminal or their game-time cap.
No gameplay mutations, private-state policy, model API, or score early stopping.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from harness.adapters import create
from harness.task_clock import TaskRunner
from integrations.scoring_dispatch import evaluate,fingerprint
from integrations.suite import CATALOG,catalog,task_start_options


class IdleProvider:
    metadata={'model':'no-input-reference','transport':'offline','sdk_retries':0}
    def complete(self,messages,tools,timeout):
        return {'choices':[{'message':{'tool_calls':[{'type':'function','id':'idle',
            'function':{'name':'observe','arguments':'{"advance_ms":5000}'}}]}}]}
    def close(self):pass


def run(task,root):
    protocol=catalog()['scoring_protocol']
    game=task['game'];output=root/game
    seconds=10 if game in ('baba_is_you','spire') else task.get('game_seconds',600)
    calls=math.ceil(seconds/5)
    adapter=create(game,tool_mode='gui')
    adapter.objective+='\nPublic task objective: '+task['objective']+'\nPublic scoring: '+task['score']
    rules=fingerprint(protocol);stamp=hashlib.sha256(CATALOG.read_bytes()).hexdigest()
    class IdleRunner(TaskRunner):
        def backend_metadata(self):
            return {**super().backend_metadata(),'purpose':'no-input-baseline',
                'active_suite':{'task':task,'catalog_sha256':stamp,'scoring':protocol,'scoring_fingerprint':rules}}
    result=IdleRunner(adapter,IdleProvider(),output,wall_seconds=max(600,seconds*2),
                      max_calls=calls,timeout=30).run(**task_start_options(task))
    receipts=[json.loads(s) for s in (output/'tools.jsonl').read_text().splitlines()]
    assert all(r.get('tool')=='observe' and 'error' not in r for r in receipts),receipts[-1:]
    if result['error'] or result['status'] not in ('game_terminal','call_budget'):
        raise RuntimeError('Incomplete idle control: '+str(result))
    raw=json.loads((output/'private/outcome.json').read_text())
    scored,normalized=evaluate(protocol,task,raw,rules)
    (output/'private/scoring-evidence.json').write_text(json.dumps(normalized,indent=2))
    record={'purpose':'no-input-baseline','api_calls':0,'game':game,'task_id':task['id'],
        'tool_mode':'gui','scope':'ten-second action-driven idle check' if game in ('baba_is_you','spire') else 'native terminal or full simulation cap',
        'baseline_score':scored,'scoring_fingerprint':rules,'requested_game_seconds':seconds,
        'observations':len(receipts),'paused_after_every_window':all(r['result']['game_clock']['paused'] for r in receipts),
        'status':result['status'],'output':str(output),'formal_model_score':None}
    (output/'baseline-result.json').write_text(json.dumps(record,indent=2)+'\n')
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--games',nargs='+',default=[t['game'] for t in catalog()['tasks']])
    p.add_argument('--archive-root',type=Path,help='Verify and archive each closed native runtime clone after its baseline finishes')
    args=p.parse_args();tasks={t['game']:t for t in catalog()['tasks']}
    if len(set(args.games))!=len(args.games) or any(g not in tasks for g in args.games):p.error('Use distinct registered games')
    args.output.mkdir(parents=True,exist_ok=False)
    report={'purpose':'no-input controls, not model acceptance','api_calls':0,'results':[]}
    for game in args.games:
        try:row=run(tasks[game],args.output)
        except Exception as exc:row={'game':game,'error':str(exc),'baseline_score':None}
        if args.archive_root:
            from integrations.episode_archive import archive_runtime
            try:row['runtime_archive']=archive_runtime(args.output/game,args.archive_root)
            except Exception as exc:row['archive_error']=f'{type(exc).__name__}: {exc}'
        report['results'].append(row)
        (args.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({'game':game,'baseline_score':row.get('baseline_score'),'error':row.get('error')},ensure_ascii=False),flush=True)
    return int(any('error' in r for r in report['results']))


if __name__=='__main__':raise SystemExit(main())
