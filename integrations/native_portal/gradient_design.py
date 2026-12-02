"""Map-specific 2026-10-21 contracts. Passive observers never drive game entities.

Original BSP geometry/outputs are preserved; brush observers only emit private
receipts. Ordinary and advanced BSPs are bound independently. Spatial contracts
remain candidates until reference gameplay qualifies them.
"""
import copy, hashlib, re, struct
from pathlib import Path
from .session import game_path

ROOT=Path(__file__).resolve().parents[2]
COLLECTOR='portal-native-output-ledger-v2'
EXITS={6:'391210',7:'496708',8:'537281',9:'539525',10:'434415',11:'250013',13:'382822',14:'271621'}
# 5 + 5 points. Maps with a 20-point exit_access milestone fund these from
# it (exit-safe already overrides to 80); others fund them from the first milestone.
EARLY=[('portal_placed',5,'玩家自己成功放置一个传送门（预置/机关激活的门不计）'),
       ('portal_traversal',5,'玩家穿过一对相连的传送门（其中至少一扇由玩家放置）')]
PRIMARY_SPAWNS={6:'69',7:'898',8:'2685',9:'146',10:'380701',11:'12450',13:'22031',14:'830'}

def original_entities(path):
    data=Path(path).read_bytes()
    if data[:4]!=b'VBSP':raise ValueError('Not an original BSP')
    offset,length=struct.unpack_from('<ii',data,8)
    blocks=re.findall(r'\{[^{}]*\}',data[offset:offset+length].rstrip(b'\0').decode('ascii'))
    return [(dict(pairs),pairs) for block in blocks for pairs in [re.findall(r'"([^"\n]+)" "([^"\n]*)"',block)]]

def anyof(*rules):return {'any_of':list(rules)}
def allof(*rules):return {'all_of':list(rules)}
def fraction(*rules):return {'fraction_of':list(rules)}

def make_config(design):
    name=design['native']['map'];number=int(name.split('_')[2]);advanced=name.endswith('_advanced')
    bsp=game_path(name)/'portal/maps'/f'{name}.bsp';data=bsp.read_bytes();entities=original_entities(bsp)
    by_id={v['hammerid']:(v,p) for v,p in entities if 'hammerid' in v}
    definitions=[];signals=[];derived=[];regions=[];ms=[];filters={}
    def contract(v):return {k:v[k] for k in ('classname','spawnflags','filtername','targetname','origin','model','StartDisabled') if k in v}
    def signal(ident,latch):
        if ident in {s['id'] for s in signals}:raise ValueError('Duplicate signal '+ident)
        signals.append({'id':ident,'latch':latch});return ident
    def output(ident,hammer,event='OnTrigger',latch=True,pickup=False):
        hammer=str(hammer);v,pairs=by_id[hammer]
        if pickup:
            if v['classname']!='prop_physics':raise ValueError('Pickup is not a task physics object')
        elif event not in v:raise ValueError(f'Missing original output {name}:{hammer}:{event}')
        row={'id':ident,'hammerid':hammer,'event':event,'contract':contract(v),'latch':latch,'value':True,
             'guard_output':next((x for k,x in pairs if k==event),None),'supported_pickup':pickup}
        definitions.append(row);signal(ident,latch)
        if not latch:
            release='OnEndTouchAll'
            if release not in v:raise ValueError('Missing button release')
            definitions.append({**row,'id':ident+'_released','signal':ident,'event':release,'value':False,'guard_output':v[release]})
        return ident
    def region(ident,hammer,latch=True,object_filter=None,origin=None):
        hammer=str(hammer);v,_=by_id[hammer]
        if not v.get('model','').startswith('*'):raise ValueError('Observer needs original brush')
        model=int(v['model'][1:]);offset,_=struct.unpack_from('<ii',data,8+16*14)
        bounds=list(struct.unpack_from('<6f',data,offset+48*model))
        row={'id':ident,'hammerid':hammer,'contract':contract(v),'observer':'passive_brush',
             'origin':origin or v.get('origin','0 0 0'),'model_bounds':bounds,'object_filter':object_filter,
             'latch':latch,'value':True,'event':'OnStartTouch'}
        definitions.append(row);signal(ident,latch);return ident
    def spatial(ident,bounds,note,permanent=False):
        signal(ident,permanent);regions.append({'id':ident,'bounds':bounds,'evidence':note,'latch':permanent});return ident
    def latch(ident,rule):
        derived.append({'id':ident,'predicate':rule});return ident
    def milestone(ident,points,title,rule=None):
        ms.append({'id':ident,'points':points,'title':title,'effect_contract':title,
                   'native_predicate':rule or {'signal':ident},'requires':[],'any_of':[ident]})
    def buttons(box,player):
        a=by_id[str(box)][0];event='OnStartTouch' if 'OnStartTouch' in a else 'OnTrigger'
        b=by_id[str(player)][0];event_b='OnStartTouch' if 'OnStartTouch' in b else 'OnTrigger'
        return anyof(output('button_box_'+str(box),box,event,False),output('button_player_'+str(player),player,event_b,False))
    def transport(ident,hammer,origins=None):
        # Player and correct task object must coexist in the destination union.
        ps=[];obs=[]
        for i,origin in enumerate(origins or [None]):
            ps.append(region(ident+'_player_'+str(i),hammer,False,origin=origin))
            obs.append(region(ident+'_object_'+str(i),hammer,False,'filter_boxes',origin))
        return latch(ident,allof(anyof(*ps),anyof(*obs)))
    # Early skill receipts emitted by control.cpp in the native frame loop, per
    # attempt while alive. Pre-placed/map-activated portals never count.
    for ident,points,title in EARLY:
        signal(ident,True);milestone(ident,points,title)
    exit_region={6:77348,7:329731,8:74950,9:17591,10:381494,11:183063,13:326000,14:249870}[number]
    if number==9:
        spatial('exit_access',[328,448,120,440,576,224],'Player feet on the native exit lift safe side; platform top z=120. Hull-only contact from below is insufficient.',True)
    else:region('exit_access',exit_region)
    if number==6:
        for ident,hammer,points,title in [('first_platform',1919,5,'走进测试室（原入口触发器）'),('second_fling',100386,35,'跨过第二段落差并到达中段'),('rear_fling',345095,20,'完成后段第一次墙面弹射'),('exit_access',None,10,'到达最终出口安全侧')]:
            if hammer:region(ident,hammer)
            milestone(ident,points,title)
    elif number==7:
        output('energy_route',428);output('dual_portal_control',1165,'OnPlayerPickup')
        region('upper_area',287943);output('cube_acquired',552839,'OnPlayerPickup',pickup=True)
        door=buttons(249020,249023)
        for args in [('energy_route',10,'测试室 11 接收器启动'),('dual_portal_control',20,'原生获得双门传送枪'),('upper_area',10,'到达测试室 12 上层目标区域'),('cube_acquired',10,'取得测试室 12 的任务方块'),('exit_open',10,'按钮打开出口；通过后的空间结果保留',anyof(door,'exit_access')),('exit_access',10,'玩家进入测试室 12 最终出口走廊')]:milestone(*args)
    elif number==8:
        region('main_room',301335);output('catcher_effect',488241);output('cube_acquired',128097,'OnPlayerPickup',pickup=True)
        upper=buttons(9958,9955);lower=buttons(9952,9949)
        milestone('main_room',20,'玩家越过入口进入主室，接受玩家压入口按钮')
        milestone('catcher_effect',10,'接收器启动移动平台');milestone('cube_acquired',10,'取得平台上的指定任务方块')
        milestone('paired_switches',20,'同一状态上下按钮同时有效，或玩家已通过出口门',anyof(allof(upper,lower),'exit_access'))
        milestone('exit_access',10,'玩家实际进入出口走廊')
    elif number==9:
        output('cube_acquired',578648,'OnPlayerPickup',pickup=True);region('energy_passage',554896);output('catcher_effect',477072)
        for args in [('cube_acquired',20,'取得上层任务方块'),('energy_passage',20,'玩家实际穿过按钮门进入能量路线'),('catcher_effect',20,'接收器启动出口动力'),('exit_access',10,'实际到达出口升降台安全侧；合法捷径将部分分补至 80')]:milestone(*args)
    elif number==10:
        spatial('first_obstacle_here',[-864,-3072,-384,-128,-2432,192],'Beyond first glass wall x=-896; independently bound to original BSP. Player feet, not object touch.')
        latch('first_obstacle','first_obstacle_here');region('first_onward',382210);region('final_room',381631)
        output('first_receiver',524356);output('middle_receiver',382456);output('final_receiver',381371)
        for args in [('first_obstacle',10,'玩家越过第一道动量玻璃隔墙'),('first_receiver',10,'首段接收器启动首个升降台'),('first_onward',10,'玩家通过首段升降通路到达中段'),('middle_receiver',10,'中段接收器启动移动平台'),('final_room',10,'玩家完成后续转移到达末室'),('final_receiver',15,'末室接收器解锁出口机构'),('exit_access',5,'玩家抵达最终出口安全侧')]:milestone(*args)
    elif number==11:
        region('first_zone',103888);region('middle_zone',241119)
        spatial('button_area_here',[640,-448,0,880,-160,144],'Final button centered at (768,-255,24), before exit door x=910.81.')
        latch('button_area','button_area_here');door=buttons(203224,203227);region('past_button_door',70157)
        for args in [('first_zone',20,'存活通过入口炮塔走廊'),('middle_zone',20,'通过中段交叉火力区域'),('button_area',10,'玩家进入最终按钮区域'),('door_route',10,'按钮门当前打开或玩家已经通过',anyof(door,'past_button_door')),('exit_access',10,'通过末段炮塔到达最终安全出口')]:milestone(*args)
    elif number==13:
        transport('object_to_main',359496)
        for i,h in enumerate((22472,406735,406784),1):output('catcher_'+str(i),h)
        output('incinerated',495323,'OnStartTouch')
        milestone('object_to_main',10,'玩家与指定任务物体同时到达主室；仅拾取或仅玩家到达不计')
        milestone('receivers',30 if advanced else 40,'三个接收器等权，任意顺序，不额外奖励集齐',fraction('catcher_1','catcher_2','catcher_3'))
        if advanced:
            # Hole landing: original world floor [896,1056,256]..[1152,1200,256].
            # Three overlapping original 112x128x128 exit brushes cover that landing.
            transport('ball_through_hole',326000,['952 1120 320','1040 1120 320','1096 1120 320'])
            milestone('ball_through_hole',20,'玩家与任务球均抵达附加弹射孔洞后的上层目标平台')
        else:
            # Final button approach, before the incinerator switch/exit. Tile the
            # native 128x128x112 brush; do not count object-only incinerator touch.
            transport('object_to_final',403953,['1504 192 0','1632 192 0','1504 64 0','1632 64 0','1504 -64 0','1632 -64 0'])
            milestone('object_to_final',10,'玩家携同伴方块到达最终焚化区域')
        milestone('exit_usable',10,'正确任务物体原生焚化开门或玩家已到出口侧',anyof('incinerated','exit_access'))
    elif number==14:
        region('main_room',118829);output('cube_acquired',20250,'OnPlayerPickup',pickup=True)
        door=buttons(223936,223933);region('finale_entry',732293)
        milestone('main_room',10,'越过入口障碍，玩家进入炮塔主室')
        if advanced:milestone('cube_route',20,'合法取得任务方块，不要求能量接收器',{'signal':'cube_acquired'})
        else:
            output('cube_receiver',45440)
            milestone('cube_route',20,'取方块路线：接收器先得 10，取得方块升级到 20，不相加',anyof({'scaled':.5,'predicate':'cube_receiver'},'cube_acquired'))
        milestone('return_door',10,'按钮打开返回出口门或玩家已经通过',anyof(door,'finale_entry'))
        milestone('finale_entry',10,'玩家实际进入最终动量区')
        checkpoints=[]
        if advanced:
            for i,h in enumerate((876536,876683,876762,876765),1):checkpoints.append(region('fling_touch_'+str(i),h,False))
        else:
            for i,bounds in enumerate(([-2176,512,1536,-1920,768,1632],[-2688,512,1920,-2432,768,2016],[-2176,-128,2432,-1920,128,2528],[-1280,576,3000,-1024,800,3240]),1):
                checkpoints.append(spatial('fling_touch_'+str(i),bounds,'Frozen native finale platform surface/angled final panel; successful spatial crossing, no required dwell.'))
        prev='finale_entry';steps=[]
        for i,point in enumerate(checkpoints,1):
            step='fling_step_'+str(i);derived.append({'id':step,'predicate':point,'previous':prev});prev=step;steps.append(step)
        milestone('fling_chain',20,'顺序通过四个连续弹射检查点，每个 5 分；进阶平台不要求停留',fraction(*steps))
    exit_values,exit_pairs=by_id[EXITS[number]];event='OnStartTouch'
    guard=next(v for k,v in exit_pairs if k==event and (',UpdateStats,' in v or ',StartForward,' in v))
    exit_spec={'id':'native_exit','hammerid':EXITS[number],'event':event,'contract':contract(exit_values),'guard_output':guard,'receipt':exit_values['targetname']+':'+event+':'+guard}
    for item in definitions:
        for filter_name in (item['contract'].get('filtername'),item.get('object_filter')):
            if not filter_name:continue
            rows=[v for v,p in entities if v.get('targetname')==filter_name]
            if len(rows)!=1:raise ValueError('Ambiguous native filter '+filter_name)
            filters[filter_name]=rows[0]
    spawn=by_id[PRIMARY_SPAWNS[number]][0]
    spec=copy.deepcopy(design)
    if number==8:spec['title']=spec['title'].replace('双方块','按钮协同')
    if number==13 and advanced:spec['title']=spec['title'].replace('同伴方块','任务球')
    spec['scoring']={'family':'causal_puzzle','milestones':ms,'exit_safe_predicate':{'signal':'exit_access'},
        'formula':'native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)',
        'history_policy':'Death-only restart at fixed original entrance; clear attempt ledger, retain whole-state best; all budgets cumulative. No save-load or cross-branch union.',
        'alternative_solutions':'Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.',
        'qualification':'candidate; BSP contracts checked; full GUI reference and failure trajectories pending; chamber 18 advanced reference solution remains unverified'}
    return {'task_id':f'portal-{name}-gradient-v1','map':name,'collector':COLLECTOR,'stage':spec['title'],
        'bootstrap':f'tasks/saves/portal-gradient/{name}/bootstrap.json','game_seconds':design['budget']['game_seconds'],
        'milestones':definitions,'signals':signals,'derived_latches':derived,'player_regions':regions,'exit':exit_spec,
        'original_filters':filters,'source_bsp_sha256':hashlib.sha256(data).hexdigest(),'primary_spawn':spawn,'design':spec,'variant':advanced}
