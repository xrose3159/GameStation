"""Dedicated racing input process: no screenshot encoding or model work."""
import json
import sys
from .io import CDPInput
from .scheduler import Scheduler


def main():
    sink=None;scheduler=None
    try:
        sink=CDPInput(sys.argv[1])
        def key(key,down):
            code={'w':('ArrowUp',38),'s':('ArrowDown',40),'a':('ArrowLeft',37),
                  'd':('ArrowRight',39),'r':('r',82),'t':('t',84)}[key]
            sink.send('Input.dispatchKeyEvent',{'type':'keyDown' if down else 'keyUp',
                'key':code[0],'code':code[0] if key in 'wasd' else 'Key'+key.upper(),
                'windowsVirtualKeyCode':code[1],'nativeVirtualKeyCode':code[1]})
        scheduler=Scheduler(key,'wasdrt',max_duration_ms=5000)
        print(json.dumps({'ready':True}),flush=True)
        for line in sys.stdin:
            request=json.loads(line);name=request['method']
            try:
                if name=='close':
                    scheduler.close();sink.close();result={'records':scheduler.records,'acks':sink.acks}
                elif name=='snapshot':
                    result=scheduler.snapshot();result['error']=result['error'] or sink.error
                else:result=getattr(scheduler,name)(**request['arguments'])
                print(json.dumps({'result':result}),flush=True)
            except Exception as exc:print(json.dumps({'error':str(exc),'type':type(exc).__name__}),flush=True)
            if name=='close':break
    finally:
        if scheduler:scheduler.close()
        if sink:sink.close()

if __name__=='__main__':main()
