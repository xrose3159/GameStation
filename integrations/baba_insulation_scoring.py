"""Draft Insulation scoring from private native receipts; not registered for formal runs."""
import hashlib
import json
from pathlib import Path
from .fine_scoring import EvidenceError,flag,milestone_progress,num

SPEC_PATH=Path(__file__).resolve().parents[1]/'tasks/baba/insulation-scoring-v1.json'

def fingerprint():
    files=[Path(__file__),SPEC_PATH,Path(__file__).with_name('fine_scoring.py')]
    files.extend(Path(__file__).parent/'native_baba'/name for name in
                 ('insulation_progress.lua','prison_progress.lua','progress.lua','instrument_progress.py','observer.lua'))
    return hashlib.sha256(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},sort_keys=True).encode()).hexdigest()

def evaluate(raw,expected_fingerprint):
    if expected_fingerprint!=fingerprint():raise EvidenceError('Missing or changed Insulation scoring fingerprint')
    spec=json.loads(SPEC_PATH.read_text())
    if raw.get('level')!=spec['level'] or raw.get('progress_collector')!=spec['collector']:
        raise EvidenceError('Missing Insulation native task identity or collector')
    if raw.get('infrastructure_error'):raise EvidenceError('Infrastructure record is not a task score')
    won=flag(raw,'won');actions=num(raw,'native_puzzle_actions',0,integer=True)
    moves=num(raw,'moves',0,integer=True);undos=num(raw,'undos',0,integer=True)
    restarts=num(raw,'restarts',0,integer=True)
    if actions!=moves+undos:raise EvidenceError('Native action accounting differs')
    ledger=raw.get('progress_attempts')
    if not isinstance(ledger,list) or len(ledger)!=restarts+1:
        raise EvidenceError('Restart/attempt accounting differs')
    if [a.get('id') for a in ledger if isinstance(a,dict)]!=list(range(len(ledger))):
        raise EvidenceError('Noncontiguous attempt IDs')
    progress,detail=milestone_progress('insulation',{'attempts':ledger},{'games':{'insulation':spec}})
    if won:progress=70
    completion=20*won;quality=10*max(0,1-actions/spec['quality_action_budget'])*won
    return {'protocol':spec['protocol'],'score':round(progress+completion+quality,6),'won':won,
            'progress':progress,'completion':completion,'quality':quality,'detail':detail}
