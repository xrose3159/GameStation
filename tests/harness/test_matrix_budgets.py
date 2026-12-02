import pytest
from integrations.suite import catalog
from integrations.validate_suite import resolved_budgets


def test_model_matrix_defaults_to_each_registered_task_budget():
    for task in catalog()['tasks']:
        assert resolved_budgets('run',task)=={k:task[k] for k in ('wall_seconds','max_calls')}
        assert resolved_budgets('smoke',task)=={'wall_seconds':30,'max_calls':8}


def test_pilot_override_does_not_shrink_the_other_budget():
    task=next(t for t in catalog()['tasks'] if t['game']=='spire')
    assert resolved_budgets('run',task,max_calls=24)=={'max_calls':24,'wall_seconds':21600}
    assert resolved_budgets('run',task,wall_seconds=1800)=={'wall_seconds':1800,'max_calls':3000}


@pytest.mark.parametrize('wall,calls',[(0,8),(-1,8),(float('nan'),8),(float('inf'),8),(30,0),(30,1.5),(30,True)])
def test_invalid_budgets_rejected_before_start(wall,calls):
    with pytest.raises(ValueError):resolved_budgets('run',{},wall,calls)


def test_matrix_uses_task_budgets_and_stops_after_catalog_change(tmp_path,monkeypatch):
    import json
    from pathlib import Path
    from types import SimpleNamespace
    from integrations import validate_suite
    locked=tmp_path/'catalog.json';locked.write_text('original catalog snapshot')
    monkeypatch.setattr(validate_suite,'CATALOG',locked)
    monkeypatch.setattr(validate_suite,'source_fingerprint',lambda:'fixed source')
    (tmp_path/'profile.json').write_text('{}')
    output=tmp_path/'matrix';commands=[]
    def child(command,**kwargs):
        commands.append(command)
        assert command[command.index('--wall-seconds')+1]=='7200'
        assert command[command.index('--max-calls')+1]=='800'
        assert command[command.index('--request-interval')+1]=='60.0'
        cell=Path(command[command.index('--output')+1]);cell.mkdir()
        (cell/'task-result.json').write_text(json.dumps({'formal_score':{'score':1},'summary':{'status':'call_budget'}}))
        locked.write_text('changed task configuration')
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(validate_suite.subprocess,'run',child)
    monkeypatch.setattr(validate_suite.sys,'argv',['validate_suite','run','--games','into_the_breach','spire',
        '--modes','gui','--request-interval','60','--profile',str(tmp_path/'profile.json'),'--output',str(output)])
    assert validate_suite.main()==1
    report=json.loads((output/'matrix.json').read_text())
    assert len(commands)==1 and report['status']=='finished'
    assert any('catalog changed' in r.get('infrastructure_error','') for r in report['results'])
    assert report['evaluation_budgets']['spire']=={'wall_seconds':21600,'max_calls':3000}
    assert report['request_interval_seconds']==60


@pytest.mark.parametrize('changed_component',['source','profile','missing_profile'])
def test_matrix_does_not_launch_more_cells_after_configuration_change(tmp_path,monkeypatch,changed_component):
    import json
    from pathlib import Path
    from types import SimpleNamespace
    from integrations import validate_suite
    profile=tmp_path/'profile.json';profile.write_text('{"model":"test-model"}')
    source=['initial source']
    monkeypatch.setattr(validate_suite,'source_fingerprint',lambda:source[0])
    commands=[]
    def child(command,**kwargs):
        commands.append(command)
        cell=Path(command[command.index('--output')+1]);cell.mkdir()
        (cell/'task-result.json').write_text(json.dumps({'summary':{'status':'call_budget'}}))
        if changed_component=='source':source[0]='changed source'
        elif changed_component=='profile':profile.write_text('{"model":"different-model"}')
        else:profile.unlink()
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(validate_suite.subprocess,'run',child)
    output=tmp_path/'matrix'
    monkeypatch.setattr(validate_suite.sys,'argv',['validate_suite','run','--games','into_the_breach',
        '--modes','gui','hybrid','--profile',str(profile),'--output',str(output)])
    assert validate_suite.main()==1
    result=json.loads((output/'matrix.json').read_text())
    assert len(commands)==1
    assert result['configuration_lock']['source_fingerprint']=='initial source'
    assert any('source or model profile changed' in r.get('infrastructure_error','') for r in result['results'])


def test_unchanged_matrix_configuration_runs_both_tracks(tmp_path,monkeypatch):
    import json
    from pathlib import Path
    from types import SimpleNamespace
    from integrations import validate_suite
    monkeypatch.setattr(validate_suite,'source_fingerprint',lambda:'fixed source')
    commands=[]
    def child(command,**kwargs):
        commands.append(command)
        cell=Path(command[command.index('--output')+1]);cell.mkdir()
        (cell/'task-result.json').write_text(json.dumps({'summary':{'status':'call_budget'}}))
        return SimpleNamespace(returncode=0)
    profile=tmp_path/'profile.json';profile.write_text('{}')
    monkeypatch.setattr(validate_suite.subprocess,'run',child)
    monkeypatch.setattr(validate_suite.sys,'argv',['validate_suite','run','--games','into_the_breach',
        '--modes','gui','hybrid','--profile',str(profile),'--output',str(tmp_path/'matrix')])
    assert validate_suite.main()==0 and len(commands)==2


def test_matrix_isolates_corrupt_child_result(tmp_path,monkeypatch):
    import json
    from pathlib import Path
    from types import SimpleNamespace
    from integrations import validate_suite
    monkeypatch.setattr(validate_suite,'source_fingerprint',lambda:'fixed source')
    def child(command,**kwargs):
        cell=Path(command[command.index('--output')+1]);cell.mkdir()
        (cell/'task-result.json').write_text('' if cell.name.endswith('-gui') else '{"summary":{"status":"call_budget"}}')
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(validate_suite.subprocess,'run',child)
    monkeypatch.setattr(validate_suite.sys,'argv',['validate_suite','smoke','--games','portal',
        '--output',str(tmp_path/'matrix')])
    assert validate_suite.main()==1
    report=json.loads((tmp_path/'matrix/matrix.json').read_text())
    assert report['status']=='finished' and len(report['results'])==2
    bad=next(r for r in report['results'] if r['tool_mode']=='gui')
    assert bad['game']=='portal' and bad['returncode']==1 and 'JSONDecodeError' in bad['infrastructure_error']
    assert 'formal_score' not in bad


def test_matrix_low_storage_never_launches_child(tmp_path,monkeypatch):
    import json
    from integrations import validate_suite
    from harness.storage import StorageUnavailable
    monkeypatch.setattr(validate_suite,'source_fingerprint',lambda:'fixed source')
    def low(*args):raise StorageUnavailable('Insufficient storage')
    monkeypatch.setattr(validate_suite,'ensure_free_space',low)
    def child(*args,**kwargs):raise AssertionError('Child must not launch')
    monkeypatch.setattr(validate_suite.subprocess,'run',child)
    monkeypatch.setattr(validate_suite.sys,'argv',['validate_suite','smoke','--games','portal',
        '--output',str(tmp_path/'matrix')])
    assert validate_suite.main()==1
    report=json.loads((tmp_path/'matrix/matrix.json').read_text())
    assert len(report['results'])==2
    assert all('Insufficient storage' in r['infrastructure_error'] for r in report['results'])
