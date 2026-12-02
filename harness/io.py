"""Separate transport connections for input and screen capture."""
import json
import threading


class XInput:
    def __init__(self, display_name):
        from Xlib import display
        self.connection = display.Display(display_name)
        self.lock = threading.RLock()

    def __call__(self, key, down):
        from Xlib import X, XK
        from Xlib.ext import xtest
        with self.lock:
            code = self.connection.keysym_to_keycode(XK.string_to_keysym(key))
            if not code: raise ValueError('Key not mapped on this display: '+key)
            xtest.fake_input(self.connection, X.KeyPress if down else X.KeyRelease, code)
            self.connection.sync()

    def close(self): self.connection.close()


class CDP:
    def __init__(self, url):
        import websocket
        self.ws = websocket.create_connection(url, timeout=5, suppress_origin=True)
        self.lock = threading.RLock()
        self.sequence = 0

    def call(self, method, params=None):
        with self.lock:
            self.sequence += 1
            self.ws.send(json.dumps({'id':self.sequence,'method':method,'params':params or {}}))
            while True:
                reply = json.loads(self.ws.recv())
                if reply.get('id') != self.sequence: continue
                if 'error' in reply: raise RuntimeError(str(reply['error']))
                return reply.get('result', {})

    def close(self): self.ws.close()


class CDPInput:
    """Nonblocking dispatch; browser acknowledgement has its own reader/metrics."""
    def __init__(self,url):
        import websocket
        self.ws=websocket.create_connection(url,timeout=.2,suppress_origin=True)
        self.sequence=0;self.error=None;self.stopped=False;self.acks=[];self.pending={}
        self.lock=threading.RLock()
        self.thread=threading.Thread(target=self._read,daemon=True,name='harness-cdp-acks')
        self.thread.start()

    def send(self,method,params):
        import time
        with self.lock:
            if self.error:raise RuntimeError(self.error)
            self.sequence+=1;sent=time.monotonic();self.pending[self.sequence]=sent
            self.ws.send(json.dumps({'id':self.sequence,'method':method,'params':params}))

    def _read(self):
        import time
        import websocket
        while not self.stopped:
            try:
                reply=json.loads(self.ws.recv())
                with self.lock:
                    sent=self.pending.pop(reply.get('id'),None)
                    if sent is not None:self.acks.append({'id':reply['id'],'sent_at':sent,'ack_at':time.monotonic()})
                    if 'error' in reply:self.error=str(reply['error'])
            except websocket.WebSocketTimeoutException:continue
            except Exception as exc:
                if not self.stopped:self.error=f'CDP input connection: {exc}'
                return

    def close(self):
        self.stopped=True;self.ws.close();self.thread.join(timeout=2)
