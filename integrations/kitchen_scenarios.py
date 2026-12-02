"""Registered authored kitchen layouts and native identity, independent of scores."""
import json
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / 'tasks/kitchen/scenarios-v1.json'


def load():
    data = json.loads(CATALOG.read_text())
    if data.get('schema') != 'gamebench-kitchen-scenarios-v1':
        raise ValueError('Unknown kitchen scenario catalog')
    scenarios = data.get('scenarios', [])
    if len(scenarios) != 3 or len({s['map'] for s in scenarios}) != 3:
        raise ValueError('Kitchen requires three distinct registered layouts')
    if len({s['task_id'] for s in scenarios}) != 3:
        raise ValueError('Duplicate kitchen task ID')
    return data


def select(map_id):
    matches = [s for s in load()['scenarios'] if s['map'] == map_id]
    if len(matches) != 1:
        raise ValueError('Unknown kitchen scenario: ' + str(map_id))
    return matches[0]


def entry(scenario):
    return {'type': 'fresh', 'map': scenario['map'], 'orders': scenario['orders'],
            'seed': int(load()['seed']), 'speed': 1.0}


def expected_identity(scenario):
    data = load()
    orders = []
    for recipe, count in data['rules']['order_batch'].items():
        for _ in range(count):
            orders.append({'id': len(orders) + 1, 'recipe': recipe})
    return {'map': scenario['map'], 'orders': scenario['orders'], 'seed': data['seed'],
            'stations': [{k: s[k] for k in ('id','kind','x','z','food','side') if k in s}
                         for s in scenario['stations']],
            'order_batch': orders, 'rules': data['rules']}


def verify_task(task):
    scenario = select(task['entry'].get('map'))
    if task['id'] != scenario['task_id'] or json.dumps(task['entry'], sort_keys=True) != json.dumps(entry(scenario), sort_keys=True):
        raise ValueError('Unregistered kitchen task or entry configuration')
    return scenario


def verify_identity(scenario, raw):
    # JSON comparison retains numeric-vs-boolean distinctions in timing fields.
    actual = json.dumps(raw.get('scenario_identity'), sort_keys=True)
    expected = json.dumps(expected_identity(scenario), sort_keys=True)
    if actual != expected:
        raise ValueError('Native kitchen layout, orders or rules differ from task')
