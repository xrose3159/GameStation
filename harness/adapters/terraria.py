import time
from .base import Adapter
from ..capture import Capture
from ..contracts import fields,number,tool
from integrations.native_terraria.session import TerrariaSession

TRACE='terraria-control-v1'
# No resume_fingerprint: original Terraria reseeds Main.rand from DateTime.Ticks in WorldFile.LoadWorld and
# Player.LoadPlayer, so a fresh game diverges on the first random draw (measured 2026-10-27: 20 identical
# actions placed different tiles). Control windows are still traced and replayable via replay_trace.

class Terraria(Adapter):
    game='terraria';native_decision_clock=True
    semantic_replay_tools=('control',)
    objective=('Defeat both Twins in original Terraria Master mode within 540 game seconds, one life. '
        'You start at 19:30 on a three-layer platform arena, 400 HP, pre-mechanical ranged equipment. '
        'Slot 1: Clockwork Assault Rifle; slot 2: Mechanical Eye (use it to summon); slot 3: 5 Greater Healing Potions; '
        'slots 4..7: one Ironskin, Regeneration, Swiftness and Endurance potion respectively. '
        '3000 Crystal Bullets, Adamantite ranged armor, Frozen Wings, Frostspark Boots, Ranger Emblem, '
        'Obsidian Shield, Charm of Myths, Star Veil, Worm Scarf. No nurse, restart or automatic combat. '
        'Aim in 1280x720 screenshot pixels. Hold jump to fly; release to land/rearm jump; down drops through platforms. '
        'Every tool advances only advance_ms (0..5000), rounded up to 1/60 second, then pauses the simulation. '
        'Model inference consumes no game time. Native item use, cooldowns and switching restrictions apply.')
    def start(self,output,**kwargs):
        ident=kwargs.get('terraria_scenario','twins')
        self.diverse=ident.startswith('terraria-diverse-')
        self.gradient=not self.diverse and ident not in ('twins','destroyer','prime')
        if self.diverse:
            from integrations.native_terraria.diverse_runtime import select
            spec=select(ident);self.objective=spec['task']['objective']+' Native simulation pauses during decisions.'
        elif self.gradient:
            from integrations.native_terraria.gradient import select
            spec=select(ident);self.objective=spec['task']['objective']+' Aim in 1280x720 screenshot pixels. Native simulation pauses during decisions.'
        else:
            from integrations.terraria_scenarios import select
            spec=select(ident)
            self.objective=self.objective.replace('both Twins',{'twins':'both Twins','destroyer':'The Destroyer','prime':'Skeletron Prime'}[spec['scenario']]).replace('Mechanical Eye',spec['summoning_item_name'])
        self.diverse_task=(spec['kind'],spec['task']) if self.diverse else None
        self.scenario=spec['scenario']
        self.session=TerrariaSession(output,scenario=ident);self.session.start();self.metadata=self.session.metadata
        self.capture=Capture(self.session.capture,30);self.staged_input={};return self
    def state(self):
        s=self.session.state()
        public={k:s[k] for k in ('hp','dead','elapsed_game_seconds','paused','selected_slot','hotbar','ammo','buffs')}
        return public,time.monotonic(),getattr(self,'scenario','twins')+'_arena',s['terminal']
    def judge(self):return self.session.state()
    def terminal(self):return self.session.state().get('terminal',False)
    def evaluation_complete(self):
        # Task completion is checked by the GUI wrapper between full actions.
        # Native terminal() stays unchanged so a transient success cannot cut
        # off later movement/death in the same requested input window.
        # Diverse scores are read from the final state, so ending at the first
        # success latches it: later edits (moving the sword, breaking a house) cannot undo it.
        if not getattr(self,'diverse_task',None):return False
        from integrations.native_terraria.diverse_runtime import reduce_native
        kind,task=self.diverse_task
        try:return reduce_native(kind,self.session.state(),task['game_seconds']*60)['success']
        except (KeyError,ValueError):return False
    def tools(self):
        return [tool('control','Hold explicit movement, aim and item controls for advance_ms, then pause. slot=0 keeps current item; use=true uses selected item (gun, summon item or potion). heal=true is native quick-heal. All keys release at the next action unless requested again.',{
            'observation_id':{'type':'string'},'move':{'type':'integer','enum':[-1,0,1],'description':'-1 left, 0 neutral, 1 right'},
            **{k:{'type':'boolean'} for k in ('jump','down','use','heal')},
            'slot':{'type':'integer','minimum':0,'maximum':10},
            'aim_x':{'type':'integer','minimum':0,'maximum':1279},'aim_y':{'type':'integer','minimum':0,'maximum':719}})]
    def execute(self,name,args,observation):
        if name!='control':return super().execute(name,args,observation)
        keys=('observation_id','move','jump','down','use','heal','slot','aim_x','aim_y');fields(args,keys)
        for key in ('jump','down','use','heal'):
            if type(args[key]) is not bool:raise ValueError(key+' must be boolean')
        for key,lo,hi in (('move',-1,1),('slot',0,10),('aim_x',0,1279),('aim_y',0,719)):
            number(args[key],lo,hi,key)
            if type(args[key]) is not int:raise ValueError(key+' must be integer')
        self.staged_input={k:v for k,v in args.items() if k!='observation_id'}
        return {'controls':self.staged_input.copy()}
    def advance_window(self,advance):
        controls=dict(self.staged_input or {})
        s=self.session.advance(advance,**controls);self.staged_input={}
        # Exact executed control window: the native session derives the same frames from requested_ms.
        self.semantic_trace={'protocol':TRACE,'hz':60,'requested_ms':advance,'controls':controls,'source':'semantic_tool'}
        return {k:s[k] for k in ('paused','command_id','ticks_elapsed','remaining_frames','elapsed_game_seconds')}
    def replay_trace(self,trace):
        if trace.get('protocol')!=TRACE:raise ValueError('Unsupported terraria replay protocol: '+str(trace.get('protocol')))
        s=self.session.advance(trace['requested_ms'],**trace['controls'])
        return {k:s[k] for k in ('paused','command_id','ticks_elapsed','remaining_frames','elapsed_game_seconds')}
