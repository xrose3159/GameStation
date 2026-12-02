"""Locked original native tasks, evidence and score fingerprints."""
import hashlib
import json
from pathlib import Path
from .scoring import evaluate, require

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROTOCOL = 'kingdom-frontiers-native-hp-v1'


def fingerprint():
    files = ['manifest.json', 'fixed-profile-receipt.json', 'fixed-profile-slot.lua',
             'global.lua', 'settings.lua', 'observer.lua', 'session.py', 'clock.py', 'scoring.py', 'tasks.py']
    payload = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in files}
    payload['contracts'] = hashlib.sha256((ROOT / 'tasks/kingdom-frontiers/native-contract-locks-v1.json').read_bytes()).hexdigest()
    payload['rules'] = hashlib.sha256((ROOT / 'tasks/kingdom-frontiers/original-campaign-v1.json').read_bytes()).hexdigest()
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def select(task_id):
    tasks = json.loads((ROOT / 'tasks/kingdom-frontiers/original-campaign-v1.json').read_text())['tasks']
    matches = [task for task in tasks if task['id'] == task_id]
    require(len(matches) == 1, 'Unknown original Kingdom Rush task')
    return matches[0]


def verify_task(task):
    require(task == select(task['id']), 'Kingdom Rush task differs from locked original task')
    return task


def verify_identity(task, raw):
    verify_task(task)
    require(raw.get('native_score_protocol') == PROTOCOL, 'Missing Kingdom Rush native evidence')
    require(raw.get('native_score_fingerprint') == fingerprint(), 'Changed Kingdom Rush native observer or scoring')
    expected = task['entry']
    manifest = json.loads((HERE / 'manifest.json').read_text())
    from .session import MOUNT_SCRIPT
    receipt=raw.get('source_receipt', {})
    expected_main=hashlib.sha256((MOUNT_SCRIPT+(HERE/'observer.lua').read_text()).encode()).hexdigest()
    require(receipt.get('main.lua') == expected_main, 'Mounted native observer changed')
    require(receipt.get('conf.lua') == manifest['native_entry_hashes']['conf.lua'] and
            receipt.get('gamebench_original_main.lua') == manifest['native_entry_hashes']['main.lua'], 'Original native entry changed')
    require(raw.get('source_receipt', {}).get('archive') == manifest['executable']['sha256'], 'Wrong original game archive')
    require(raw.get('source_receipt', {}).get('profile') == json.loads((HERE / 'fixed-profile-receipt.json').read_text())['profile_sha256'], 'Wrong native profile')
    require(raw.get('source_receipt', {}).get('bundled_libraries') == manifest['bundled_libraries'], 'Wrong original bundled libraries')
    require(raw['contract']['level'] == expected['level'], 'Wrong native original level')
    contracts=json.loads((ROOT/'tasks/kingdom-frontiers/native-contract-locks-v1.json').read_text())['sha256']
    contract_sha=hashlib.sha256(json.dumps(raw['contract'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    require(contract_sha == contracts[str(expected['level'])], 'Original native wave or HP contract changed')
    budget = raw.get('task_budget', {})
    require(budget.get('game_seconds') == task['game_seconds'], 'Wrong Kingdom Rush simulation budget')
    require(budget.get('advanced_frames') == raw['final']['frame'] - budget.get('initial_frame', -1) and
            0 <= budget['advanced_frames'] <= task['game_seconds']*60, 'Native simulation budget exceeded')
    initial = raw['initial']
    state = initial['state']
    require((state['level_idx'], state['level_mode'], state['level_difficulty'], state['tick'], state['wave_group_number'], state['lives'], state['player_gold']) ==
            (expected['level'], 1, 3, 120, 0, 20, manifest['levels'][str(expected['level'])]['initial_gold']), 'Wrong initial native entry')
    require(initial['progression']['native_progress'] == 66 and set(initial['progression']['upgrades'].values()) == {5}, 'Wrong native upgrade profile')
    require(state['selected_hero'] == 'hero_alric', 'Wrong native selected hero')
    return {'level': expected['level'], 'mode': 1, 'difficulty': 3, 'seed': manifest['seed'], 'version': manifest['version']}


def manifest_gold(task):
    manifest=json.loads((HERE/'manifest.json').read_text())
    return manifest['levels'][str(task['entry']['level'])]['initial_gold']


def event_stream(raw):
    if 'events' in raw:
        return raw['events']
    reference = raw['native_event_stream']
    path = Path(reference['path'])
    require(path.is_absolute() and path.name == 'native-events.jsonl' and path.parent.name == 'private', 'Invalid private native stream reference')
    require(type(reference['bytes']) is int and reference['bytes'] >= 0, 'Invalid native stream prefix length')
    with path.open('rb') as stream:
        prefix = stream.read(reference['bytes'])
    require(len(prefix) == reference['bytes'] and hashlib.sha256(prefix).hexdigest() == reference['sha256'], 'Native stream prefix changed or is incomplete')
    require(not prefix or prefix.endswith(b'\n'), 'Native stream prefix ends in an incomplete event')
    return [json.loads(line) for line in prefix.splitlines()]


def score(task, raw):
    identity = verify_identity(task, raw)
    events = event_stream(raw)
    require([e['seq'] for e in events] == list(range(1, len(events)+1)), 'Native event log is incomplete')
    require(len(events) == raw['final']['event_seq'], 'Incomplete final native acknowledgement')
    attempts = raw.get('attempts', [{'initial':raw['initial'], 'final':raw['final']}])
    require(bool(attempts), 'No acknowledged native attempt')
    require(attempts[0]['initial'] == raw['initial'], 'First native attempt is missing its fixed handoff')
    require(attempts[-1]['final'] == raw['final'], 'Final native attempt is missing its acknowledged boundary')
    seen = set(); results = []
    for attempt in attempts:
        episode = attempt['initial']['episode']
        require(episode not in seen, 'Duplicate native attempt')
        seen.add(episode)
        require(attempt['initial']['state']['player_gold'] == manifest_gold(task), 'Restart initial economy changed')
        require(attempt['final']['event_seq'] <= len(events), 'Attempt exceeds native event log')
        result = evaluate(raw['contract'], attempt['initial'], attempt['final'], events[:attempt['final']['event_seq']], infrastructure_ok=True)
        result['episode'] = episode
        results.append(result)
    result = dict(max(results, key=lambda value: value['score']))
    result['attempt_scores'] = [{'episode':r['episode'], 'score':r['score'], 'won':r['won']} for r in results]
    result['restart_policy'] = 'best complete attempt; HP pools never merge across episodes'
    result.update(task_id=task['id'], game=task['game'], protocol=PROTOCOL)
    evidence = {'native_task_identity': identity, 'events': len(events),
                'final_event_seq': raw['final']['event_seq'], 'native_score_fingerprint': fingerprint(),
                'fixed_native_wave_hp': result['fixed_native_wave_hp'], 'group_net_hp': result['group_net_hp'],
                'source_receipt': raw['source_receipt']}
    return result, evidence
