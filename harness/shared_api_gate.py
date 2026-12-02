"""Cross-process admission for a parallel evaluation batch, outside inference time."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import threading
import time

from .provider_recovery import PausedProviderRecovery
from .runner import append, WallBudgetExpired, EvaluationStopped


class Lease:
    def __init__(self, files):
        self.files=files
        self.lock=threading.Lock()
    def release(self):
        with self.lock:
            for file in self.files:file.close()
            self.files=[]


# Batch-wide admission limits; the scheduler sets them for every episode it launches.
LIMIT_ENV={'per_model':('GAMEBENCH_API_GATE_PER_MODEL',int,2),'total':('GAMEBENCH_API_GATE_TOTAL',int,6),
           'interval':('GAMEBENCH_API_GATE_MODEL_INTERVAL',float,15)}


def limits():
    return {key:cast(os.environ.get(env,default)) for key,(env,cast,default) in LIMIT_ENV.items()}


class Gate:
    def __init__(self, root, model, per_model=2, total=6, interval=15):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.model=hashlib.sha256(model.encode()).hexdigest()[:16]
        self.per_model=per_model;self.total=total;self.interval=interval
    def slot(self, name, count):
        for i in range(count):
            file=(self.root/f'{name}-{i}.lock').open('a+')
            try:fcntl.flock(file,fcntl.LOCK_EX|fcntl.LOCK_NB);return file
            except BlockingIOError:file.close()
        return None
    def try_acquire(self):
        model=self.slot(self.model,self.per_model)
        if model is None:return None
        total=self.slot('all',self.total)
        if total is None:model.close();return None
        with (self.root/'starts.lock').open('a+') as mutex:
            fcntl.flock(mutex,fcntl.LOCK_EX)
            path=self.root/f'{self.model}.json'
            previous=json.loads(path.read_text())['at'] if path.exists() else -1e30
            now=time.monotonic()
            if now<previous+self.interval:
                model.close();total.close();return None
            path.write_text(json.dumps({'at':now}))
        return Lease([model,total])


class SharedPacedRecovery(PausedProviderRecovery):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if not self.controlled or self.provider_wait_budget!='separate':
            raise ValueError('Shared API gate requires a paused game and separate waiting budget')
        self._batch_lease=None
        # Queueing for a fair API slot is neither inference nor API recovery;
        # it never draws on the recovery allowance.
        self.admission_wait_seconds=0
        self._gate=Gate(os.environ['GAMEBENCH_API_GATE_ROOT'],self.provider.metadata['model'],**limits())
    def backend_metadata(self):
        value=super().backend_metadata()
        value['shared_api_admission']={'version':'shared-gate-v1','scope':'new parallel batch',
            'per_model_inflight':self._gate.per_model,'batch_inflight':self._gate.total,
            'minimum_model_start_interval_seconds':self._gate.interval,
            'wait_counts_as_inference':False,'late_transport_retains_slot':True,
            'admission_wait_ledger':'admission_wait_seconds; excluded from active time, not charged to the API recovery allowance'}
        return value
    def before_model_request(self):
        super().before_model_request()
        started=time.monotonic();announced=False;last_notice=started-10
        measured=started;waited=self.provider_wait_seconds
        suspended=getattr(self,'provider_suspended_seconds',0)
        admitted=False
        def account():
            # The boundary includes lock contention and queue/status I/O, not
            # just the explicit sleep. Subtract waits already accounted below
            # and funded suspension time so neither is charged twice.
            nonlocal measured,waited,suspended
            now=time.monotonic()
            pause=getattr(self,'provider_suspended_seconds',0)
            overhead=max(0,now-measured-(self.provider_wait_seconds-waited)-(pause-suspended))
            self.admission_wait_seconds+=overhead
            self.excluded_provider_wait_seconds+=overhead
            self.deadline+=overhead
            measured=now;waited=self.provider_wait_seconds;suspended=pause
        try:
            while not self.stop.is_set():
                account()
                if time.monotonic()>=self.deadline:raise WallBudgetExpired('Budget expired before API admission')
                # The automatic policy suspends before another attempt when
                # the separate recovery allowance has been exhausted.
                if hasattr(self,'_provider_suspended'):
                    while self.provider_wait_seconds+getattr(self,'provider_failed_request_seconds',0)>=self.maximum_provider_wait_seconds:
                        self._provider_suspended(.25)
                    account()
                lease=self._gate.try_acquire()
                account()
                if lease is not None:
                    self._batch_lease=lease
                    append(self.output/'shared-api-waits.jsonl',{'before_call':self.calls+1,
                        'wait_seconds':time.monotonic()-started,'advances_game':False,
                        'counts_toward_wall_budget':False,'accounting':'entire_admission_boundary'})
                    account()
                    admitted=True
                    return
                self.stop.wait(.25)
            raise EvaluationStopped()
        finally:
            account()
            if not admitted:
                cancel=getattr(self._gate,'cancel',None)
                if cancel:cancel()
                if self._batch_lease is not None:self._batch_lease.release();self._batch_lease=None
    def _request(self,messages,timeout,result):
        # Captured by this transport worker. An abandoned late worker must retain
        # its own slot until it exits, even when the owning runner has retried.
        lease=self._batch_lease;self._batch_lease=None
        try:return super()._request(messages,timeout,result)
        finally:
            if lease is not None:lease.release()
    def before_episode_close(self,judge,status,error):
        if self._batch_lease is not None:self._batch_lease.release();self._batch_lease=None
        return super().before_episode_close(judge,status,error)
