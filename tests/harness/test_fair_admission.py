import time
from types import SimpleNamespace

from harness.automatic_recovery import AutomaticRecovery, TenantGate
from harness.task_clock import TaskRunner
from test_provider_recovery import ClockFake
from test_runner import Provider


def test_eligible_fifo_and_dead_waiters(tmp_path):
    gates=[TenantGate(tmp_path,model,tenant_interval=0,interval=0,total=1) for model in ('a','b','c')]
    a,b,c=gates
    held=a.try_acquire()
    assert held and b.try_acquire() is None and c.try_acquire() is None
    held.release()
    assert c.try_acquire() is None  # b arrived first
    b.cancel()                    # cancellation/process death does not block c
    lease=c.try_acquire()
    assert lease
    lease.release()


def test_busy_model_does_not_block_other_models(tmp_path):
    a=TenantGate(tmp_path,'a',tenant_interval=0,interval=0,per_model=1,total=2)
    b=TenantGate(tmp_path,'a',tenant_interval=0,interval=0,per_model=1,total=2)
    c=TenantGate(tmp_path,'c',tenant_interval=0,interval=0,per_model=1,total=2)
    held=a.try_acquire()
    assert held and b.try_acquire() is None
    lease=c.try_acquire()
    assert lease
    lease.release();held.release()
    lease=b.try_acquire()
    assert lease
    lease.release()


def test_admission_accounts_lock_and_status_time_once(tmp_path,monkeypatch):
    monkeypatch.setenv('GAMEBENCH_API_GATE_ROOT',str(tmp_path/'gate'))
    class Runner(AutomaticRecovery,TaskRunner):pass
    provider=Provider(None);provider.metadata={'model':'test','transport':'offline'}
    runner=Runner(ClockFake(),provider,tmp_path/'episode',wall_seconds=10)
    runner.output.mkdir()
    now=[100.0]
    monkeypatch.setattr('harness.shared_api_gate.time',SimpleNamespace(monotonic=lambda:now[0]))
    monkeypatch.setattr('harness.automatic_recovery.time',SimpleNamespace(monotonic=lambda:now[0]))
    attempts=[]
    class Lease:
        def release(self):pass
    def gate():
        now[0]+=80   # slow lock/queue I/O exceeds the original active budget
        attempts.append(1)
        return Lease() if len(attempts)==2 else None
    runner._gate.try_acquire=gate
    class Stop:
        def is_set(self):return False
        def wait(self,seconds):now[0]+=seconds
    runner.stop=Stop();runner.deadline=110;runner.maximum_provider_wait_seconds=1000
    runner.before_model_request()
    assert runner.deadline-now[0]==10
    # Queueing is its own ledger: excluded from active time, not API recovery.
    assert runner.admission_wait_seconds==160.25 and runner.provider_wait_seconds==0
    assert runner.excluded_provider_wait_seconds==160.25
    assert runner.calls==0 and runner.adapter.windows==[]
    runner._batch_lease.release()


def test_cooldown_and_spacing_still_apply_to_fifo(tmp_path):
    a=TenantGate(tmp_path,'a',tenant_interval=30,interval=0)
    b=TenantGate(tmp_path,'b',tenant_interval=30,interval=0)
    lease=a.try_acquire();assert lease;lease.release()
    assert b.try_acquire() is None
    a.transact(cooldown=1800)
    assert a.try_acquire() is None
