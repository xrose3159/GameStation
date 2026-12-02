"""Parent proxy for a scheduler isolated from Python/GIL work in the runner."""
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import threading


class ProcessScheduler:
    def __init__(self,url):
        runtime=os.environ.get('GAMEBENCH_RUNTIME_ROOT')
        executable=str(Path(runtime)/'bin/python') if runtime else sys.executable
        env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ('API_KEY','TOKEN','SECRET','PASSWORD'))}
        self.process=subprocess.Popen([executable,'-m','harness.input_worker',url],stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,bufsize=1,env=env)
        self.lock=threading.RLock();self.closed=False;self.records=[];self.acks=[];self._error=None
        try:
            if not self._read().get('ready'):raise RuntimeError('Input process not ready')
        except Exception:
            self.process.kill();self.process.wait();raise

    def _read(self):
        if not select.select([self.process.stdout],[],[],8)[0]:raise RuntimeError('Input process response timeout')
        line=self.process.stdout.readline()
        if not line:raise RuntimeError('Input process exited')
        return json.loads(line)

    def _call(self,method,**arguments):
        with self.lock:
            self.process.stdin.write(json.dumps({'method':method,'arguments':arguments})+'\n');self.process.stdin.flush()
            reply=self._read()
            if 'error' in reply:
                exception=ValueError if reply.get('type')=='ValueError' else RuntimeError
                raise exception(reply['error'])
            return reply['result']

    @property
    def error(self):
        return self._error or ('Input process exited' if not self.closed and self.process.poll() is not None else None)

    def submit(self,events,base,valid_for_ms,*,resume_elapsed=False):
        return self._call('submit',events=events,base=base,valid_for_ms=valid_for_ms,resume_elapsed=resume_elapsed)

    def submit_relative(self,events,duration_ms):
        return self._call('submit_relative',events=events,duration_ms=duration_ms)

    def snapshot(self):
        result=self._call('snapshot');self._error=result['error'];return result

    def cancel(self,plan_id=None):return self._call('cancel',plan_id=plan_id)

    def close(self):
        if self.closed:return
        try:
            if self.process.poll() is None:
                result=self._call('close');self.records=result['records'];self.acks=result['acks']
        finally:
            self.closed=True
            self.process.stdin.close();self.process.stdout.close()
            try:self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=3)
