"""Physical input transitions staged at simulation-frame boundaries."""
from Xlib import X, XK
from Xlib.ext import xtest


class WindowInput:
    def __init__(self,connection):self.connection=connection;self.keys=set();self.buttons=set()
    def apply(self,event):
        # A full held-state chord has one canonical wire order across processes.
        # Release old inputs before pressing new ones; never depend on hash seeds.
        if 'xy' in event:xtest.fake_input(self.connection,X.MotionNotify,x=event['xy'][0],y=event['xy'][1])
        if 'relative' in event:xtest.fake_input(self.connection,X.MotionNotify,detail=1,x=event['relative'][0],y=event['relative'][1])
        if event.get('wheel'):
            button=5 if event['wheel']>0 else 4
            for _ in range(abs(event['wheel'])):
                xtest.fake_input(self.connection,X.ButtonPress,button);xtest.fake_input(self.connection,X.ButtonRelease,button)
        if 'buttons' in event:
            target=set(event['buttons'])
            for button in sorted(self.buttons-target):xtest.fake_input(self.connection,X.ButtonRelease,button)
            for button in sorted(target-self.buttons):xtest.fake_input(self.connection,X.ButtonPress,button)
            self.buttons=target
        if 'keys' in event:
            target=set(event['keys'])
            for key in sorted(self.keys-target):self.key(key,False)
            for key in sorted(target-self.keys):self.key(key,True)
            self.keys=target
        if 'button' in event:
            button,down=event['button'];xtest.fake_input(self.connection,X.ButtonPress if down else X.ButtonRelease,button)
            if down:self.buttons.add(button)
            else:self.buttons.discard(button)
        self.connection.sync()
    def key(self,key,down):
        code=self.connection.keysym_to_keycode(XK.string_to_keysym(key))
        if not code:raise ValueError('Unmapped key: '+key)
        xtest.fake_input(self.connection,X.KeyPress if down else X.KeyRelease,code)
    def release(self):
        for key in sorted(self.keys):self.key(key,False)
        for button in sorted(self.buttons):xtest.fake_input(self.connection,X.ButtonRelease,button)
        self.keys.clear();self.buttons.clear();self.connection.sync()
