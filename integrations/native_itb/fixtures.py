"""Build original deployment saves; no gameplay modifications or model actions."""
import argparse
import json
import shutil
from pathlib import Path
from .design import ROOT, tasks, main as write_tasks
from .tasks import sha, initial_digest, reduce

MANIFEST=ROOT/'tasks/into-the-breach/fixtures-v1.json'

def bind(task, output):
    source=Path(output)
    state=json.loads((source/'initial.json').read_text())
    assert reduce(task,state,state)['score']==0
    dest=ROOT/'tasks/saves/itb-battles'/task['id'];dest.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source/'private/native-save.lua',dest/'saveData.lua')
    shutil.copyfile(source/'initial.json',dest/'initial.json')
    item={'save':str((dest/'saveData.lua').relative_to(ROOT)),
          'save_sha256':sha(dest/'saveData.lua'),'initial':str((dest/'initial.json').relative_to(ROOT)),
          'initial_sha256':initial_digest(state),'canonical_reload_verified':False,
          'status':'generated_pending_native_reload'}
    data=json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {'schema':'itb-deployment-fixtures-v1','fixtures':{}}
    data['fixtures'][task['id']]=item
    MANIFEST.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    write_tasks()
    return item

def main():
    from .session import BreachSession
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True)
    parser.add_argument('--task',action='append');args=parser.parse_args()
    for task in tasks():
        if args.task and task['id'] not in args.task:continue
        if task['fixture'] and task['fixture'].get('canonical_reload_verified'):continue
        out=Path(args.output)/task['id']
        if not task['fixture']:
            session=BreachSession(out,task,generate=True)
            try:
                session.start()
                (out/'initial.json').write_text(json.dumps(session.initial,indent=2)+'\n')
                item=bind(task,out)
                print(json.dumps({'task':task['id'],'fixture':item['save_sha256'][:12]},ensure_ascii=False),flush=True)
            finally:session.close()
        # Native load performs its own terrain normalization. The canonical
        # start is the state every evaluator gets on loading this exact save.
        from .tasks import select
        restored=BreachSession(out/'restore',select(task['id']),freeze_restore=True)
        try:
            restored.start()
            canonicalize(task['id'],restored.initial)
        finally:restored.close()

def canonicalize(task_id,state):
    data=json.loads(MANIFEST.read_text());item=data['fixtures'][task_id]
    (ROOT/item['initial']).write_text(json.dumps(state,indent=2)+'\n')
    item['initial_sha256']=initial_digest(state)
    item.update(canonical_reload_verified=True,status='native_deployment_frozen; per-battle play qualification pending')
    MANIFEST.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    write_tasks()

if __name__=='__main__':main()
