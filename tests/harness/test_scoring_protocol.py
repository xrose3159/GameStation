import copy
import json
from types import SimpleNamespace

import pytest

from integrations import suite, fine_scoring
from integrations.scoring_protocol import evaluate, fingerprint, FINE, LEGACY
from integrations.suite_scoring import ScoreError, aggregate


def rally():
    return dict(stage='hockweiler', car='Car_Mini', weather='Afternoon', scene='Germany1',
                profile='bright', native_time_ms=10000, game_advance_ms=10000,
                finished=False, terminal_damage=False,
                route_collector='native-local-route-arc-v2', best_valid_route_fraction=.2)


def test_partial_route_is_primary_and_missing_collector_never_falls_back():
    task=suite.task_for('art_of_rally')
    score,evidence=evaluate(FINE,task,rally(),fingerprint(FINE))
    assert score['score']==14 and evidence['protocol']==FINE
    assert evaluate(LEGACY,task,rally())[0]['score']==0
    raw=rally();raw.pop('route_collector')
    with pytest.raises(ScoreError,match='evidence unavailable'):
        evaluate(FINE,task,raw,fingerprint(FINE))
    with pytest.raises(ScoreError,match='fingerprint'):
        evaluate(FINE,task,rally(),'outdated')


def test_rule_fingerprint_ignores_audit_notes_but_locks_weights(tmp_path,monkeypatch):
    spec=json.loads(fine_scoring.SPEC_PATH.read_text())
    budget=fine_scoring.SPEC_PATH.parent/'td-dock60-hp-budget.json'
    (tmp_path/budget.name).write_bytes(budget.read_bytes())
    path=tmp_path/'fine-v3.json';path.write_text(json.dumps(spec))
    monkeypatch.setattr(fine_scoring,'SPEC_PATH',path)
    original=fingerprint(FINE)
    spec['games']['portal']['collector_validation']='updated audit evidence'
    path.write_text(json.dumps(spec));assert fingerprint(FINE)==original
    spec['games']['portal']['milestones'][0]['points']=5
    path.write_text(json.dumps(spec));assert fingerprint(FINE)!=original


def test_rescore_obeys_recorded_protocol_and_rejects_drift(tmp_path):
    task=suite.task_for('art_of_rally');private=tmp_path/'private';private.mkdir()
    (private/'outcome.json').write_text(json.dumps(rally()))
    (tmp_path/'summary.json').write_text(json.dumps({'status':'call_budget','error':None}))
    manifest={'active_suite':{'task':task,'scoring':FINE,'scoring_fingerprint':fingerprint(FINE)},
              'tool_mode':'gui','provider':{'transport':'offline'},'budgets':{'wall_seconds':30,'max_calls':8}}
    path=tmp_path/'manifest.json';path.write_text(json.dumps(manifest))
    assert suite.rescore(tmp_path)['score']==14
    manifest['active_suite']['scoring_fingerprint']='old';path.write_text(json.dumps(manifest))
    with pytest.raises(ScoreError,match='fingerprint'):suite.rescore(tmp_path)
    archived=json.loads((suite.ROOT/'tasks/archive/active-suite-before-fine-v3-v2.2.json').read_text())
    manifest['active_suite']={'task':next(t for t in archived['tasks'] if t['game']=='art_of_rally'),'scoring':LEGACY}
    path.write_text(json.dumps(manifest));result=suite.rescore(tmp_path)
    assert result['score']==0 and result['protocol']==LEGACY


def test_aggregate_cannot_mix_changed_v3_rules():
    rows=[{'game':t['game'],'tool_mode':'gui','score':10,'protocol':FINE,
           'scoring_fingerprint':fingerprint(FINE)} for t in suite.catalog()['tasks']]
    assert aggregate(rows)['mean_score']==10
    rows[0]['scoring_fingerprint']='old'
    with pytest.raises(ScoreError,match='fingerprint'):aggregate(rows)
