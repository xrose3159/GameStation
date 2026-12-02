"""Deterministically assemble current original task definitions; keep draft status.

Does not qualify tasks or invent missing chart/save resources. Run after changing
an individual game's frozen task JSON, so runtime/public registration stay equal.
"""
import json
from pathlib import Path
from integrations import task_bank,task_sets
ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'overcooked2':('tasks/overcooked2/campaign-tasks-v1.json','tasks'),
 'baba_is_you':('tasks/baba/gradient-puzzles-v1.json','tasks'),
 'portal':('tasks/portal/gradient-maps-v1.json','scenarios'),
 'spire':('tasks/spire/gradient-fullruns-v1.json','tasks'),
 'art_of_rally':('tasks/rally/gradient-stages-v1.json','scenarios'),
 'kingdom_rush_frontiers':('tasks/kingdom-frontiers/gradient-campaign-v1.json','tasks'),
 'terraria':('tasks/terraria/diverse-runtime-v1.json','scenarios'),
 'osu':('tasks/osu/gradient-original-charts-v1.json','scenarios'),
}

def build():
    path=task_sets.DEFAULT;data=json.loads(path.read_text())
    for game,(relative,key) in SOURCES.items():
        source=ROOT/relative
        if not source.exists():continue
        rows=json.loads(source.read_text())[key]
        tasks=[r['task'] for r in rows] if key=='scenarios' else rows
        data['tasks']=[t for t in data['tasks'] if t['game']!=game]+tasks
    data['tasks'].sort(key=lambda t:(t['game'],t['id']))
    data['tasks_per_game_overrides']={'spire':{'minimum':12,'maximum':24}}
    data['status']='draft'
    data['scope']='Original task implementation candidates. Counts reflect real task definitions; native execution qualification and empirical difficulty calibration are separate. Missing original charts are not substituted.'
    task_bank.validate(data);task_sets.validate(data)
    for task in data['tasks']:task_sets.implementation(task)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    # Same non-Terraria registration, with the independent combat portfolio.
    # Explicit task-set selection can run these IDs without mixing the two
    # Terraria portfolios into one game mean.
    combat=json.loads((ROOT/'tasks/terraria/combat-extension-v1.json').read_text())
    extension={**data,'id':'native-games-terraria-combat-extension-v1',
        'scope':'Independent Terraria combat portfolio. Excluded from the diverse main aggregate.',
        'tasks':sorted([t for t in data['tasks'] if t['game']!='terraria']+
                       [r['task'] for r in combat['scenarios']],key=lambda t:(t['game'],t['id']))}
    extension_path=path.with_name('native-games-terraria-combat-extension-v1.json')
    task_bank.validate(extension);task_sets.validate(extension)
    extension_path.write_text(json.dumps(extension,ensure_ascii=False,indent=2)+'\n')
    return task_bank.validate(data)

if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False,indent=2))
