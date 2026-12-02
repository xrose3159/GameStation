import time
from harness.native.frame_math import simulation_frame_ceil
import math
from .base import Adapter
from ..capture import Capture
from ..contracts import fields,tool
from integrations.native_baba.session import BabaSession


class Baba(Adapter):
    game='baba_is_you';native_decision_clock=True
    minimum_advance_ms={'move':50,'move_sequence':100,'undo':50,'restart':50,'confirm':50}
    objective=('Solve the untouched original Baba Is You puzzle Out at Sea. Rules are formed by movable words. '
        'Use move for exactly one direction or wait turn, undo to undo one turn, restart to request the same puzzle. In the restart menu, move up/down selects NO/YES and confirm activates the selected option; NO is initially selected. '
        'Undo and restarts are allowed and counted, never restore evaluation budgets. '
        'Completion requires original victory; partial credit follows the public task scoring, never visual proximity. '
        'The puzzle waits while you think. Observe the screenshot after every action.')
    def start(self,output,baba_level='out-at-sea',**kwargs):
        self.gradient=bool(kwargs.get('baba_task_id'))
        self.session=BabaSession(output,level=baba_level,gradient=self.gradient);self.session.start();self.metadata=self.session.metadata
        if self.gradient:
            from integrations.native_baba.gradient import fingerprint
            self.native_score_fingerprint=fingerprint()
        if baba_level!='out-at-sea':
            self.objective=self.objective.replace('puzzle Out at Sea.','puzzle '+self.session.level_name+'.')
        from ..native.window_input import WindowInput
        self.input=WindowInput(self.session.connection);self.staged_input={}
        self.capture=Capture(self.session.capture,15,idle_while_paused=True);return self
    def state(self):
        state=self.session.state()
        public={k:state[k] for k in ('level','won','moves','undos','restarts','width','height')}
        public['board']={'coordinate_system':'zero-based original grid, x right, y down','units':state['objects']}
        public['game_clock']=self.session.clock.state()
        return public,time.monotonic(),state['level'],state['won']
    def judge(self):
        raw={k:v for k,v in self.session.state().items() if k!='objects'}
        if self.gradient:
            from integrations.native_baba.gradient import fingerprint,PROTOCOL
            raw.update(native_score_protocol=PROTOCOL,native_score_fingerprint=self.native_score_fingerprint,original_level_sha256=self.metadata['original_level_sha256'])
        return raw
    def resume_fingerprint(self):
        """Private replay check for resumed episodes; never shown to the model."""
        import hashlib,json
        state=self.session.state()
        # A board whose units were all destroyed is a real state (objects == []).
        if 'objects' not in state:return None
        objects=sorted(json.dumps(o,sort_keys=True) for o in state['objects'])
        result={k:state.get(k) for k in ('level','won','moves','undos','restarts')}
        result['objects_sha256']=hashlib.sha256('\n'.join(objects).encode()).hexdigest()
        return result
    def terminal(self):
        state=self.session.state()
        return state.get('won',False) or state.get('native_goal_kind')=='map_transform'
    def tools(self):
        binding={'observation_id':{'type':'string'}}
        return [tool('move','One grid direction, or one wait turn. In menus, directions navigate and wait activates the selected option.',{**binding,'direction':{'type':'string','enum':['up','down','left','right','wait']}}),
            tool('move_sequence','Execute only your explicitly listed puzzle moves at fixed game-time intervals, then pause. No solver, pathfinding, or retries. advance_ms must cover all directions at step_ms intervals; use single move when intermediate feedback is needed.',{**binding,
                'directions':{'type':'array','minItems':1,'maxItems':50,'items':{'type':'string','enum':['up','down','left','right','wait']}},
                'step_ms':{'type':'integer','minimum':100,'maximum':1000}}),
            tool('undo','Undo one original turn; evaluation counters remain cumulative.',binding),
            tool('restart','Request restart of the same fixed puzzle. If confirmation appears, use move to select NO or YES and confirm to activate it. Evaluation budgets do not reset.',binding),
            tool('confirm','Press space to activate the selected menu option. On the puzzle board this is a wait turn; inspect the screenshot first.',binding)]
    def execute(self,name,args,observation):
        fields(args,('observation_id','direction') if name=='move' else ('observation_id','directions','step_ms') if name=='move_sequence' else ('observation_id',))
        mapping={'up':'Up','down':'Down','left':'Left','right':'Right','wait':'space'}
        if name=='move_sequence':
            directions=args['directions'];ms=args['step_ms']
            if not isinstance(directions,list) or not 1<=len(directions)<=50 or any(not isinstance(d,str) or d not in mapping for d in directions):raise ValueError('Invalid explicit move sequence')
            if type(ms) is not int or not 100<=ms<=1000:raise ValueError('step_ms must be an integer in 100..1000')
            frames=simulation_frame_ceil(ms,60)
            if len(directions)*frames>300:raise ValueError('Move sequence exceeds the 5000ms game window')
            self.staged_input={'keys':[mapping[d] for d in directions],'step_frames':frames}
            return {'staged_moves':len(directions),'minimum_advance_ms':len(directions)*frames*1000/60}
        if name=='move':
            if args['direction'] not in mapping:raise ValueError('Invalid direction')
            key=mapping[args['direction']]
        elif name in ('undo','restart','confirm'):key={'undo':'z','restart':'r','confirm':'space'}[name]
        else:return super().execute(name,args,observation)
        self.staged_input={'key':key}
        return {'staged_key':key}
    def advance_window(self,advance):
        if 'keys' in self.staged_input:
            keys=self.staged_input['keys'];interval=self.staged_input['step_frames']
            if simulation_frame_ceil(advance,60)<len(keys)*interval:raise ValueError('advance_ms does not cover the full explicit move sequence')
            events=[event for i,key in enumerate(keys) for event in ((i*interval,{'keys':[key]}),(i*interval+2,{'keys':[]}))]
            try:return self.session.clock.advance(advance,events,self.input.apply,terminal=self.terminal)
            finally:self.input.release();self.staged_input={}
        key=self.staged_input.get('key')
        if key and advance<50:raise ValueError('A discrete key action requires advance_ms >=50')
        events=[(0,{'keys':[key]}),(2,{'keys':[]})] if key else []
        try:return self.session.clock.advance(advance,events,self.input.apply)
        finally:self.input.release();self.staged_input={}
