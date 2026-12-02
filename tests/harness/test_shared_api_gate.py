import time
from harness.shared_api_gate import Gate

def test_shared_model_and_global_limits_and_release(tmp_path):
 a=Gate(tmp_path,'a',per_model=2,total=3,interval=0)
 b=Gate(tmp_path,'b',per_model=2,total=3,interval=0)
 x=a.try_acquire();y=a.try_acquire();assert x and y and a.try_acquire() is None
 z=b.try_acquire();assert z and b.try_acquire() is None
 x.release();x.release();w=b.try_acquire();assert w
 assert a.try_acquire() is None
 for lease in [y,z,w]:lease.release()
 assert a.try_acquire() is not None

def test_spacing_shared_by_separate_gate_instances(tmp_path):
 a=Gate(tmp_path,'a',interval=.1);b=Gate(tmp_path,'a',interval=.1)
 x=a.try_acquire();assert x;x.release();assert b.try_acquire() is None
 time.sleep(.11);x=b.try_acquire();assert x;x.release()

def test_scheduler_sets_batch_limits_through_environment(monkeypatch):
 from harness.shared_api_gate import limits
 from harness.automatic_recovery import tenant_interval
 assert limits()=={'per_model':2,'total':6,'interval':15} and tenant_interval()==10
 for name,value in (('PER_MODEL','4'),('TOTAL','16'),('MODEL_INTERVAL','5'),('TENANT_INTERVAL','3')):
  monkeypatch.setenv('GAMEBENCH_API_GATE_'+name,value)
 assert limits()=={'per_model':4,'total':16,'interval':5.0} and tenant_interval()==3.0
