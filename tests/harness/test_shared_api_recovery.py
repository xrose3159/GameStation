import json
from harness.shared_api_gate import SharedPacedRecovery,Gate
from harness.task_clock import TaskRunner
from test_provider_recovery import ClockFake
from test_runner import Provider

class Runner(SharedPacedRecovery,TaskRunner):pass

def test_request_worker_releases_slot_and_records_admission(tmp_path,monkeypatch):
 monkeypatch.setenv('GAMEBENCH_API_GATE_ROOT',str(tmp_path/'gate'))
 gate=Gate(tmp_path/'gate','test',per_model=1,total=1,interval=0)
 monkeypatch.setattr('harness.shared_api_gate.Gate',lambda *a,**k:gate)
 provider=Provider(lambda m:{'choices':[{'message':{'tool_calls':[{'function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]})
 provider.metadata={'transport':'offline','model':'test'}
 adapter=ClockFake();runner=Runner(adapter,provider,tmp_path/'run',max_calls=2,wall_seconds=10,provider_wait_budget='separate')
 result=runner.run();assert result['completed_calls']==2 and adapter.windows==[100,100]
 lease=gate.try_acquire();assert lease;lease.release()
 manifest=json.loads((tmp_path/'run/manifest.json').read_text());assert manifest['shared_api_admission']['late_transport_retains_slot']
