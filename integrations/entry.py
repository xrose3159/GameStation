"""Handoff records: task selection is environment setup, never an agent action."""
import json
from pathlib import Path
import time

def ready_record(output,task_id,opening,**evidence):
    record={'schema':'gamebench-task-entry-v1','status':'ready','task_id':task_id,
            'opening':opening,'selection_by':'environment','model_calls_during_setup':0,
            'setup_charged_to_agent':False,'ready_monotonic':time.monotonic(),**evidence}
    Path(output,'handoff.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    return record
