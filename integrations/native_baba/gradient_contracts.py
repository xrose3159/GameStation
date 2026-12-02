"""Versioned stage contracts, derived from walkthroughs and original 451c replay."""
import copy,json
from pathlib import Path
from integrations import scoring_cache
PATH=Path(__file__).resolve().parents[2]/'tasks/baba/stage-design-v2.json'

def bind(design,key):
    rows=json.loads(scoring_cache.read_text(PATH))['tasks'];t=next(t for t in rows if t['key']==key)
    milestones=[{'id':m['id'],'points':m['points'],'title':m['title'],'any_of':[m['id']],
                 'requires':list(m['requires']),'effect_contract':m['predicate']} for m in t['milestones']]
    design['scoring'].update(milestones=milestones,stage_policy='baba-solution-stages-v2',
        formula='100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).',
        predicate_source='integrations/native_baba/stage_facts.py:effects',
        predicate_policy='Current resources, causal consumed-resource receipts and rule/transform provenance in one native ancestor chain; undo/reset never merge. Original ordinary victory always100. Near-win requires a verified semantic state certificate.',
        oracle_work='Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.')
    design['scoring'].pop('native_binding',None)
    design['reference_strategy']=t['route'];design['reference_source']=t['guide']['source']
    return design
