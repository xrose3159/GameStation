"""Registered dock scenarios share enemy and economic rules, not route geometry."""
import json
from pathlib import Path

CATALOG=Path(__file__).resolve().parents[1]/'tasks/tower-defense/scenarios-v1.json'

def load():
    data=json.loads(CATALOG.read_text())
    if data.get('schema')!='gamebench-defense-scenarios-v1':raise ValueError('Unknown defense catalog')
    scenarios=data.get('scenarios',[])
    if len(scenarios)!=3 or len({s['map'] for s in scenarios})!=3 or len({s['task_id'] for s in scenarios})!=3:raise ValueError('Defense requires three distinct scenarios')
    return data

def select(map_id):
    matches=[s for s in load()['scenarios'] if s['map']==map_id]
    if len(matches)!=1:raise ValueError('Unknown defense scenario: '+str(map_id))
    return matches[0]

def entry(scenario):
    return {'type':'fresh','map':scenario['map'],'waves':scenario['waves'],'seed':int(load()['seed']),'speed':1.0}

def expected_identity(scenario):
    data=load()
    return {'map':scenario['map'],'waves':scenario['waves'],'seed':data['seed'],
            'definition':scenario['definition'],'wave_set':data['waves'],'rules':data['rules']}

def verify_task(task):
    scenario=select(task['entry'].get('map'))
    if task['id']!=scenario['task_id'] or task['objective']!=scenario['objective'] or json.dumps(task['entry'],sort_keys=True)!=json.dumps(entry(scenario),sort_keys=True):raise ValueError('Unregistered defense task or entry')
    return scenario

def verify_identity(scenario,raw):
    if json.dumps(raw.get('scenario_identity'),sort_keys=True)!=json.dumps(expected_identity(scenario),sort_keys=True):raise ValueError('Native defense layout, waves or rules differ from task')
