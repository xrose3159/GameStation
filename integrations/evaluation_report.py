"""Aggregate the active suite's actual run directories under one strict evaluation contract.

Development pilot coverage belongs in validation_report, not in this mean.
"""
import argparse
import hashlib
import json
from pathlib import Path

from .suite import catalog, rescore
from .suite_scoring import ScoreError, aggregate
from harness.evaluation_validity import require_clean_serving


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def contract(manifest):
    required = ('version', 'variant', 'flags', 'provider', 'source_hashes',
                'backend', 'clock_mode', 'tool_mode', 'public_plan_memory',
                'observation_timing', 'provider_recovery', 'speed', 'latency_injection_ms')
    if any(key not in manifest for key in required) or not manifest['source_hashes']:
        raise ScoreError('Missing reproducible harness configuration')
    value = {key: manifest[key] for key in required}
    value['evaluation_scheme'] = manifest.get('evaluation_scheme',{'name':'legacy-unlabelled'})
    value['memory_contract'] = manifest.get('memory_contract')
    value['provider_pacing'] = manifest.get('provider_pacing')
    value['model_response_policy'] = manifest.get('model_response_policy')
    value['action_binding'] = manifest.get('action_binding',{'mode':'explicit'})
    value['vista'] = manifest.get('vista')
    value['request_timeout'] = manifest['budgets'].get('request_timeout')
    if not value['request_timeout']:
        raise ScoreError('Missing request timeout')
    # Native tick rate and the derived retry ceiling legitimately vary by game.
    value['observation_timing'] = {k: v for k, v in value['observation_timing'].items()
                                   if k != 'simulation_hz'}
    value['provider_recovery'] = {k: v for k, v in value['provider_recovery'].items()
                                  if k != 'maximum_retries_per_episode'}
    return digest(value)


def summarize(outputs):
    paths = [Path(p).resolve() for p in outputs]
    active = catalog()
    count = len(active['tasks'])
    if len(paths) != count or len(set(paths)) != count:
        raise ScoreError(f'Exactly {count} distinct run directories are required')
    tasks = {task['game']: task for task in active['tasks']}
    rows = []
    contracts = set()
    evidence = []
    for path in paths:
        try:
            report = json.loads((path / 'task-result.json').read_text())
            manifest = json.loads((path / 'manifest.json').read_text())
        except (OSError, ValueError) as exc:
            raise ScoreError('Missing or malformed run evidence: ' + str(path)) from exc
        provider = manifest.get('provider', {})
        if (report.get('purpose') != 'agent-evaluation' or not provider.get('model')
                or provider.get('transport') not in ('responses/native-tools', 'chat.completions/native-tools')):
            raise ScoreError('Only real API agent evaluations can enter the mean; offline runs are excluded')
        game = report.get('game')
        task = tasks.get(game)
        stamped = manifest.get('active_suite', {})
        if (not task or stamped.get('task') != task or report.get('task_id') != task['id']
                or manifest.get('game') != game):
            raise ScoreError('Task snapshot must match the current suite')
        if (stamped.get('scoring') != active['scoring_protocol']
                or report.get('protocol') != stamped['scoring']
                or report.get('scoring_fingerprint') != stamped.get('scoring_fingerprint')):
            raise ScoreError('Scoring protocol and fingerprint must match')
        if report.get('evaluation_scheme') != manifest.get('evaluation_scheme'):
            raise ScoreError('Evaluation scheme evidence must agree')
        mode = manifest.get('tool_mode')
        if mode not in ('gui', 'hybrid') or report.get('tool_mode') != mode or stamped.get('tool_mode') != mode:
            raise ScoreError('Tool mode evidence must agree')
        budgets = manifest.get('budgets', {})
        if {key: budgets.get(key) for key in ('wall_seconds', 'max_calls')} != {
                key: task[key] for key in ('wall_seconds', 'max_calls')}:
            raise ScoreError('Short pilots and archived budgets cannot enter a standard-budget mean')
        summary = report.get('summary', {})
        if summary.get('error') or summary.get('status') not in ('game_terminal', 'wall_budget', 'call_budget'):
            raise ScoreError('Infrastructure-unavailable evaluations cannot enter the mean')
        try:
            require_clean_serving(path, summary)
        except ValueError as exc:
            raise ScoreError(str(exc)) from exc
        contracts.add(contract(manifest))
        row = rescore(path)
        if row.get('offline') is not False:
            raise ScoreError('Offline or unspecified provenance cannot enter the mean')
        original = report.get('formal_score')
        if not original or any(original.get(key) != row.get(key) for key in
                               ('score', 'won', 'progress_points', 'completion_points', 'quality_points')):
            raise ScoreError('Recorded and recomputed scores disagree')
        rows.append(row)
        evidence.append({'game': game, 'output': str(path), 'score': row['score'],
                         'manifest_sha256': hashlib.sha256((path / 'manifest.json').read_bytes()).hexdigest()})
    if len(contracts) != 1:
        raise ScoreError('Model, source, memory, tools, timeout or recovery configurations differ')
    return {**aggregate(rows), 'schema': 'gamebench-standard-evaluation-report-v1',
            'accepted': False, 'configuration_fingerprint': contracts.pop(), 'runs': evidence,
            'scope': f'One complete standard-budget {count}-game replicate; difficulty and repeatability calibration remain separate'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        report = summarize(args.runs)
    except (ScoreError, OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(1, 'Evaluation report unavailable: ' + str(exc) + '\n')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix('.tmp')
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(args.output)
    print(json.dumps({'mean_score': report['mean_score'], 'accepted': False}))


if __name__ == '__main__':
    main()
