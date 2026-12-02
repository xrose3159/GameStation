import json
import re
import time
from harness.native.frame_math import simulation_frame_ceil
from pathlib import Path
from PIL import ImageGrab
from .base import Adapter
from ..contracts import fields, scene_id, tool
from ..capture import Capture

BIND={'observation_id':{'type':'string'}}
TARGET={'type':'integer','minimum':1,'maximum':6,
        'description':'Living enemy position counted left to right on screen (1 = leftmost). Omit target when no enemy target is needed; do not send null or a string.'}
CARD={**BIND,'card':{'type':'integer','minimum':1,'maximum':10,
                     'description':'Hand position counted left to right (1 = leftmost card in hand).'},'target':TARGET}
OPTION={**BIND,'option':{'type':'integer','minimum':1,
                         'description':'On-screen option number in reading order: top row first, left to right within a row.'}}
POTION={**BIND,'slot':{'type':'integer','minimum':1,'maximum':5,
                       'description':'Potion slot counted left to right in the top bar (1 = leftmost).'},'target':TARGET}
ROW_PIXELS=40
EMPTY_POTION='Potion Slot'
RESUME_VOLATILE=('observed_at_ms','native_clock','gl_renderer','gl_vendor','render_fps')
UNORDERED_PILES=('deck','draw_pile_unordered','discard','exhaust')
UUID=re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')


def plain(text):
    """Drop the game's colour (#g, #r, ...) and NL markup so receipts read like the screen."""
    if text is None:return None
    return ' '.join(re.sub(r'^#[a-z]','',word) for word in str(text).split() if word!='NL')


def position(value,name):
    if type(value) is not int or value<1:raise ValueError(name+' must be a positive integer position')
    return value


def reading_order(options):
    """Rows top to bottom (centres within ROW_PIXELS share a row), then left to right."""
    rows=[]
    for option in sorted(options,key=lambda o:(o['xy'][1],o['xy'][0])):
        if rows and option['xy'][1]-rows[-1][0]['xy'][1]<=ROW_PIXELS:rows[-1].append(option)
        else:rows.append([option])
    return [option for row in rows for option in sorted(row,key=lambda o:o['xy'][0])]


def screen_options(state):
    # Map nodes are positional on the map itself; they are clicked with mouse tools.
    return reading_order([o for o in state.get('choices',[]) if o.get('xy') and not str(o.get('id','')).startswith('map:')])


def living_enemies(state):
    enemies=state.get('enemies',[])
    return sorted(enemies,key=lambda e:e['xy'][0]) if all(e.get('xy') for e in enemies) else list(enemies)


def pick(items,index,what):
    if index>len(items):raise ValueError(f'{what} {index} does not exist; there are {len(items)}')
    return items[index-1]


def card_view(card):
    view={'name':card.get('name'),'cost':card.get('cost_for_turn',card.get('cost'))}
    if card.get('upgrades'):view['upgrades']=card['upgrades']
    for key in ('damage','block','magic'):
        if isinstance(card.get(key),int) and card[key]>=0:view[key]=card[key]
    text=plain(card.get('description')) or ''
    for mark,key in (('!D!','damage'),('!B!','block'),('!M!','magic')):
        if key in view:text=text.replace(mark,str(view[key]))
    view['target']=card.get('target');view['text']=text
    return view


def pile_view(cards):
    """Unordered pile as name counts; never reveals draw order."""
    counts={}
    for card in cards or []:
        view=card_view(card);key=json.dumps(view,sort_keys=True)
        counts.setdefault(key,{**view,'count':0})['count']+=1
    return sorted(counts.values(),key=lambda v:(v['name'] or '',v.get('upgrades',0)))


def powers_view(powers):
    return [{'name':p.get('name'),'amount':p.get('amount'),'text':plain(p.get('description'))} for p in powers or []]


def harness_view(state):
    """Player-visible Spire state for gui_harness: everything here can be read or opened on screen.
    Positions are numbered exactly as the semantic tools count them; internal ids are dropped."""
    view={k:state.get(k) for k in ('screen','room','phase','act','floor','turn','hp','max_hp','block','gold','energy')}
    view['end_turn_enabled']=bool(state.get('end_turn_enabled'))
    view['player_powers']=powers_view(state.get('powers'))
    view['hand']=[{'card':i,**card_view(c)} for i,c in enumerate(state.get('hand',[]),1)]
    view['enemies']=[{'target':i,'name':e.get('name'),'hp':e.get('hp'),'max_hp':e.get('max_hp'),'block':e.get('block'),
                      'intent':e.get('intent'),**({'intent_damage':e['intent_damage']} if 'ATTACK' in str(e.get('intent')) else {}),
                      'intent_text':plain(e.get('intent_description')),'powers':powers_view(e.get('powers'))}
                     for i,e in enumerate(living_enemies(state),1)]
    view['potions']=[{'slot':i,'name':p.get('name'),'needs_target':bool(p.get('target_required')),'text':plain(p.get('description'))}
                     for i,p in enumerate(state.get('potions',[]),1) if p.get('name')!=EMPTY_POTION]
    view['relics']=[{'name':r.get('name'),**({'counter':r['counter']} if r.get('counter',-1)>=0 else {}),'text':plain(r.get('description'))}
                    for r in state.get('relics',[])]
    view['options']=[{'option':i,'text':plain(o.get('text')),**({'disabled':True} if o.get('disabled') else {})}
                     for i,o in enumerate(screen_options(state),1)]
    view['map_nodes']=[{'room':o.get('text'),'xy':o.get('xy')} for o in state.get('choices',[]) if str(o.get('id','')).startswith('map:')]
    for key,name in (('deck','deck'),('draw_pile_unordered','draw_pile'),('discard','discard_pile'),('exhaust','exhaust_pile')):
        view[name]=pile_view(state.get(key))
    return view


def signature(state):
    # Ignore animation coordinates, but invalidate changed choices, targets, cards or resources.
    def clean(value):
        if isinstance(value,dict):return {k:clean(v) for k,v in value.items() if k not in ('sampled_at_ms','xy','end_turn_xy','potion_use_xy','game_clock')}
        if isinstance(value,list):return [clean(v) for v in value]
        return value
    return scene_id(clean(state))


class Spire(Adapter):
    game='spire';native_decision_clock=True
    minimum_advance_ms={'play_card':150,'mouse_drag':150,'mouse_click':67,'mouse_move':1,'mouse_scroll':350,'end_turn':67,'choose_option':67,'use_potion':367}
    objective=('Complete one Ironclad Ascension 20 run by defeating BOTH Act 3 bosses. No restart or save reload. '
        'Read the hand, enemies, deck and piles from the screen (open pile views with mouse tools); under gui_harness the same public facts also arrive as observation.state.game. '
        'Choose all cards, targets, routes and rewards yourself. Semantic tools send physical GUI input only and take on-screen positions. '
        'Use mouse tools for the map and anything choose_option does not cover. Reobserve after each change; old scene actions are rejected.')
    def start(self,output,seed='20261013',spire_task_id=None,**kwargs):
        from integrations.native_spire.session import NativeSession
        from integrations.native_spire.tasks import FULL_RUN_PROTOCOL,GRADIENT_PROTOCOL
        from integrations.native_spire.protocol import bootstrap,objective
        protocol=FULL_RUN_PROTOCOL;settings={};self.game_seconds=None
        if spire_task_id:
            from integrations.native_spire.gradient import select
            task=select(spire_task_id);seed=task['entry']['seed'];protocol=GRADIENT_PROTOCOL
            settings={k:task['entry'][k] for k in ('character','ascension')}
            self.game_seconds=task.get('game_seconds')
            self.objective=objective(protocol,**settings)
        self.session=NativeSession(output,settle_seconds=0,protocol=protocol,public_observer=True,**settings)
        self.session.start();bootstrap(self.session,seed)
        from ..native.frame_clock import FrameClock
        from ..native.window_input import WindowInput
        self.clock=FrameClock(self.session.work.parent,self.session.game_process)
        self.clock.enable();self.session.clock=self.clock
        if self.game_seconds is not None:self.clock.maximum_frames=self.game_seconds*60
        self.input=WindowInput(self.session.connection);self.staged_input={}
        self.session.metadata['clock']='decision_pause_60hz' 
        self.capture=Capture(lambda:ImageGrab.grab(xdisplay=self.session.display_name),20)
        self.metadata={**self.session.metadata,'protocol':protocol,'seed':seed,'public_schema':'spire-player-v1'}
        from integrations.entry import ready_record
        frame=self.capture.latest(1)[0].image;frame.save(self.session.output/'first-observation.png')
        ready_record(self.session.output,protocol,'paused fixed-seed native entry',**self.metadata)
        return self

    def player(self):
        state=json.loads((self.session.output/'private/player.json').read_text())
        age=time.time()-state['sampled_at_ms']/1000
        if self.session.game_process.poll() is not None:raise RuntimeError('Spire exited')
        state['game_clock']=self.clock.state()
        return state,time.monotonic()

    def harness_state(self,state):return harness_view(state)

    def state(self):
        state,stamp=self.player()
        return state,stamp,signature(state),False

    def judge(self):return {**self.session.judge(),'native_clock':self.clock.state()}

    def resume_fingerprint(self):
        """Private replay check for resumed episodes; never shown to the model."""
        # Run state from the native judge plus the public scene (hand, enemies,
        # choices, resources). Timestamps, renderer and clock are checked elsewhere.
        # Card instance ids are random UUIDs per launch, so they are left out;
        # the unordered piles are sorted by those ids and get re-sorted by content.
        def stable(value,key=None):
            if isinstance(value,dict):return {k:stable(v,k) for k,v in value.items() if not (k=='id' and UUID.fullmatch(str(v)))}
            if isinstance(value,list):
                items=[stable(v) for v in value]
                return sorted(items,key=lambda v:json.dumps(v,sort_keys=True)) if key in UNORDERED_PILES else items
            return value
        state={k:v for k,v in self.session.judge().items() if k not in RESUME_VOLATILE}
        player,_=self.player()
        return {**stable(state),'public_scene':signature(stable(player))}

    def terminal(self):
        from integrations.native_spire.protocol import outcome
        return bool(outcome(self.judge(),self.session.protocol,self.session.task['character'],self.session.task['ascension'])) or (self.game_seconds is not None and self.clock.state()['ticks_elapsed']>=self.game_seconds*60)

    def tools(self):
        from integrations.native_spire.protocol import tool_definitions
        basic=[t for t in tool_definitions() if t['function']['name'].startswith('mouse_')]
        for t in basic:
            p=t['function']['parameters'];p['properties'].update(BIND);p['required']+=list(BIND)
        return basic+[
            tool('play_card','Drag the hand card at position card onto enemy position target (or into the play area when target is omitted). '
                 'Requires advance_ms >=150; allow 500ms for animations.',CARD,required=list(BIND)+['card']),
            tool('end_turn','Click the enabled end turn button.',BIND),
            tool('choose_option','Click on-screen option number option. Options are event/dialog buttons, card rewards, combat rewards, '
                 'card selection grids, campfire buttons and shop items, numbered in reading order. Not map nodes.',OPTION),
            tool('use_potion','Click the potion in slot, Use, then the target enemy within the window. Omit target for potions that need no enemy. Requires advance_ms >=367.',POTION,required=list(BIND)+['slot'])]

    def _target(self,state,index):
        return None if index is None else pick(living_enemies(state),position(index,'target'),'Enemy position')

    def _action_target(self,state,args):
        if 'target' not in args:return None
        index=position(args['target'],'target')
        if index>6:raise ValueError('target must be in [1, 6]')
        return self._target(state,index)

    def click_events(self,xy,offset=0):
        if not xy:raise ValueError('Object has no visible GUI hitbox; use screenshot')
        return [(offset,{'xy':xy}),(offset+1,{'button':(1,True)}),(offset+3,{'button':(1,False)})]

    def execute(self,name,args,observation):
        current,_=self.player()
        if signature(current)!=observation.scene:raise ValueError('Stale scene: observe again')
        events=[]
        if name.startswith('mouse_'):
            from integrations.native_spire.session import validate_action
            fields(args,{'mouse_click':('observation_id','x','y'),'mouse_move':('observation_id','x','y'),
                'mouse_drag':('observation_id','x1','y1','x2','y2'),'mouse_scroll':('observation_id','x','y','delta')}.get(name,()))
            a=validate_action(name,{k:v for k,v in args.items() if k!='observation_id'})
            if name=='mouse_click':events=self.click_events([a['x'],a['y']])
            elif name=='mouse_move':events=[(0,{'xy':[a['x'],a['y']]})]
            elif name=='mouse_drag':events=self.drag_events([a['x1'],a['y1']],[a['x2'],a['y2']])
            elif name=='mouse_scroll':
                events=[(0,{'xy':[a['x'],a['y']]})]
                for i in range(abs(a['delta'])):
                    events.extend([(i*2+1,{'button':(5 if a['delta']>0 else 4,True)}),(i*2+2,{'button':(5 if a['delta']>0 else 4,False)})])
        elif name=='play_card':
            fields(args,(*BIND,'card'),optional=('target',))
            if current.get('screen')!='NONE' or not current.get('end_turn_enabled'):raise ValueError('Wait for player turn and draw')
            card=pick(current.get('hand',[]),position(args['card'],'card'),'Hand card')
            target=self._action_target(current,args)
            if card['target']=='ENEMY' and target is None:raise ValueError('This card needs an enemy target')
            events=self.drag_events(card.get('xy'),target.get('xy') if target else [640,320])
            self.staged_input={'events':events}
            return {'staged':name,'card':card.get('name'),**({'target':target.get('name')} if target else {})}
        elif name=='end_turn':
            fields(args,BIND)
            if not current.get('end_turn_enabled') or current.get('screen')!='NONE':raise ValueError('Not a player turn')
            events=self.click_events(current['end_turn_xy'])
        elif name=='choose_option':
            fields(args,('observation_id','option'))
            options=screen_options(current)
            if not options:raise ValueError('No selectable on-screen options here; use mouse tools (map nodes need mouse_click)')
            option=pick(options,position(args['option'],'option'),'Option')
            if option.get('disabled'):raise ValueError('That option is disabled')
            self.staged_input={'events':self.click_events(option.get('xy'))}
            return {'staged':name,'option':plain(option.get('text'))}
        elif name=='use_potion':
            fields(args,('observation_id','slot'),optional=('target',))
            potion=pick(current.get('potions',[]),position(args['slot'],'slot'),'Potion slot')
            if potion.get('name') in (None,EMPTY_POTION):raise ValueError('That potion slot is empty')
            target=self._action_target(current,args)
            if potion.get('target_required') and not target:raise ValueError('This potion needs an enemy target')
            events=self.click_events(potion.get('xy'))
            self.staged_input={'events':events,'potion_target':target.get('xy') if target else None,'potion':True}
            return {'staged':name,'potion':potion.get('name'),**({'target':target.get('name')} if target else {})}
        else:return super().execute(name,args,observation)
        self.staged_input={'events':events}
        return {'staged':name}

    def drag_events(self,start,end):
        if not start or not end:raise ValueError('Missing visible hitbox')
        return [(0,{'xy':start}),(2,{'button':(1,True)}),
                (4,{'xy':end}),(8,{'button':(1,False)})]

    def advance_window(self,advance):
        import math
        frames=simulation_frame_ceil(advance,60);events=self.staged_input.get('events',[])
        potion=self.staged_input.get('potion',False)
        minimum=22 if potion else (events[-1][0]+1 if events else 0)
        if frames<minimum:raise ValueError('This input requires advance_ms >= '+str(math.ceil(minimum*1000/60)))
        # Executed physical input at native frame offsets, for replay of resumed
        # episodes (tools.jsonl only; never part of model observations).
        start=self.clock.state()['ticks_elapsed'];executed=[]
        def apply(event):
            self.input.apply(event)
            executed.append({'frame':self.clock.state()['ticks_elapsed']-start,**event})
        try:
            if potion:
                self.clock.advance_frames(6,events,apply)
                popup,_=self.player();xy=popup.get('potion_use_xy')
                if not xy:
                    self.clock.step(frames-6)
                    return {**self.clock.state(),'input_warning':'Potion menu unavailable; inspect current screen'}
                self.clock.advance_frames(8,self.click_events(xy),apply)
                target=self.staged_input['potion_target']
                return self.clock.advance_frames(frames-14,self.click_events(target) if target else [],apply)
            return self.clock.advance(advance,events,apply)
        finally:
            self.input.release();self.staged_input={}
            advanced=self.clock.state()['ticks_elapsed']-start
            self.semantic_trace={'protocol':'physical-actions-v4','hz':60,'frames':advanced,'requested_ms':advance,
                'keep_held':False,'events':executed,'executed_events':executed,'source':'semantic_tool'} if advanced or executed else None
