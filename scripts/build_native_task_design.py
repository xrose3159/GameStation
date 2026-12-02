"""Render hand-selected task designs. Does not register or launch native tasks.

Tables below express editorial choices; loops expand meaningful experimental
factors (character/ascension/seed, original normal/advanced chamber), not quotas.
"""
import json
import math
from collections import Counter
from pathlib import Path
from integrations.native_rally.gradient import SCORE_FORMULA as RALLY_SCORE_FORMULA, TIME_POLICY as RALLY_TIME_POLICY
from integrations.native_osu.gradient import SCORE_FORMULA as OSU_SCORE_FORMULA
from integrations.native_terraria.gradient import SCORE_FORMULA as TERRARIA_SCORE_FORMULA

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'tasks/design'
EVIDENCE = ROOT / 'results/native-task-bank-expansion-20261020'


def read(path):
    return json.loads(Path(path).read_text())


def checkpoint(key, points, contract, *alternatives):
    return {'id': key, 'points': points, 'any_of': [key, *alternatives],
            'effect_contract': contract,
            'evidence': 'private native causal history in the same surviving state/attempt; exclude facts already true at bootstrap'}


def task(game, key, title, native, skills, demand, reason, budget, scoring, start):
    return {'id': f'{game}-{key}-design-v1', 'game': game, 'title': title,
            'origin': 'external', 'native': native, 'skills': skills if isinstance(skills,list) else skills.split('|'),
            'demand_hypothesis': demand, 'selection_reason': reason,
            'binding': {'status': 'selected', 'runtime_adapter': 'not_promoted'},
            'start': start, 'budget': budget, 'scoring': scoring,
            'report_separately': ['native_success', 'calls', 'simulated_time', 'score_at_budget_checkpoints'],
            'public_observation': 'GUI screenshots, held-input acknowledgement and remaining budget only; no private facts or scoring state'}


# Twelve original puzzles, excluding the three near-tutorial entry probes.
# Weights attach to causal effects rather than a prescribed sequence of moves.
BABA = [
 ('off-limits', 'introductory', '规则解除|危险识别|通路规划', 300,
  '以一处可改写规则改变通行性，作为规则推理的低门槛锚点。', [
   ('boundary_effect',20,'原生 YOU 推动 (13,10)/(14,10)/(15,10) 的原 WALL/IS/STOP 词块之一并实际改变位置；该回合后原始墙物体仍存在、全部无 STOP 属性、且有存活 YOU。'),
   ('leave_enclosure',25,'上述解除效果之后，同一撤销分支内出现存活 YOU 位于初始连通域之外。初始域从 Baba (9,7) 四邻接扩张，以原 WALL/ROCK/SKULL 为障碍，忽略可推文本；只有移动文本不能越过该定义。'),
   ('hazard_passage',25,'存活 YOU 实际进入初始旗帜 (18,4) 所在的四邻接连通域；域使用同一原始障碍定义，不要求沿指定路线绕过骷髅。'),
   ('winning_contact_available',10,'当前存活 YOU 与同 FLOAT 层 WIN 对象四邻接，目标格无 STOP/PUSH/PULL/DEFEAT/SINK、相关 HOT/MELT 或 OPEN/SHUT 冲突，且 YOU 非 WEAK。本关原始词表不含动态 MOVE/SHIFT/SWAP；这是当前状态条件，不跨状态锁存。')]),
 ('tiny-pond','intermediate','控制权转移|OPEN与SHUT|牺牲顺序',300,
  '在很少的词块中处理控制、开锁与消耗关系；不以普通推箱子代替规则推理。',[
   ('useful_control_transfer',20,'改变 YOU 的承载对象后，该对象实际移动到初始 Baba 无法有效操作的目标区域。'),
   ('opening_effect',25,'OPEN/SHUT 原生交互实际消除阻路水域，且保留可继续解题的受控对象；仅生成 OPEN 规则不计分。'),
   ('pond_crossing',25,'可控存活对象穿越初始水域隔离边界，或合法替代解法使 WIN 对象进入受控可达区域。'),
   ('winning_contact_available',10,'合法 WIN 条件与安全接触同时可实现；不要求某一名词成为 YOU。')]),
 ('crab-storage','intermediate','身份改写|开门资源|规则复用',300,
  '要求区分物体身份、可控性和开门消耗，允许转换或搬运带来的不同解法。',[
   ('useful_object_transport',15,'旗帜或关键词块被实际运入初始不可操纵的规则/通路区域，且仍能继续操作。'),
   ('door_resolved',25,'原生 OPEN/SHUT 或合法身份改写实际解除门阻挡，并保有受控对象。'),
   ('control_and_goal_coexist',25,'在门后的有效可达区域同时保有 YOU 控制与实际可接触的 WIN 对象；孤立造句不算。'),
   ('winning_contact_available',15,'下一步可合法接触目标；替代解法无需保留最初 Baba 身份。')]),
 ('lock-the-door','advanced','SHIFT运输|分层碰撞|受限规则区',300,
  '利用传送带式位移与 TEXT FLOAT 的不同碰撞层，考察间接操纵。',[
   ('carrier_positioned',15,'BUG 或 BELT 经实际移动进入能影响受限词块的位置，不能仅在原地改规则。'),
   ('shift_transport',25,'SHIFT 引发原生位移，把关键对象或词块送过普通推挤无法通过的区域。'),
   ('goal_condition_accessible',25,'在受限目标区实际改变可达性或目标属性，同时保有控制；不强制唯一规则句。'),
   ('winning_contact_available',15,'LOVE 或其他合法 WIN 对象已可安全接触。')]),
 ('walls-of-gold','intermediate','变形|通路重构|阻挡规则',300,
  '结合 ROCK/WALL/WIN 的角色复用，区分理解变形与随机移动词块。',[
   ('object_positioned',15,'ROCK 或等价合法变形对象被运到能改变目标通路的区域，并保持可操作。'),
   ('effective_rewrite',25,'改写后原生变形/碰撞变化实际影响挡路 WALL 或 ROCK；无实际对象效果的句子不计。'),
   ('target_region_accessible',25,'受控对象穿过初始 WALL/ICE 隔离边界，或目标经合法变形进入其可达区域。'),
   ('winning_contact_available',15,'安全接触原生 WIN 对象的操作已经具备。')]),
 ('a-present-for-you','intermediate','HAS生成|运输|危险属性管理',300,
  '要求把箱子中的目标释放出来，同时处理 LOVE/MELT 与 WATER/HOT。',[
   ('box_transport',15,'BOX 被运到能触发合法释放或安全绕行的有效位置，而非任意位移。'),
   ('safe_destruction_setup',20,'实际改变可达性或危险属性，使箱子可被消耗且有可控对象存活。'),
   ('contents_released',30,'BOX 的原生 HAS 事件生成 FLAG，且生成物仍可达；等价合法 WIN 变形路径也可满足。'),
   ('winning_contact_available',15,'LOVE 或其他受控对象能安全接触合法 WIN 目标。')]),
 ('lovely-house','advanced','资源转换|SINK与OPEN|词块分层',300,
  '把有限物体作为消耗资源，处理水、门与浮空文本，而非单纯找出口。',[
   ('usable_key_created',15,'产生可操作 KEY 或等价开门载体，并实际运输；只组成名词变形句不计。'),
   ('water_passage',20,'原生 SINK 消耗或合法替代机制实际建立通往门区的可通行位置。'),
   ('door_passage',25,'OPEN/SHUT 或等价改写实际解除门阻挡，且没有耗尽所有可控对象。'),
   ('leave_house',10,'受控对象实际离开初始 LOVE/门围区进入旗帜侧，或等价转移目标。'),
   ('winning_contact_available',10,'安全接触合法 WIN 目标。')]),
 ('prison','advanced','空间资源运输|控制权切换|受限区域',300,
  '沿用已有原版任务，保留受限空间、多规则与运输组合。',[
   ('transport',20,'采用现有 prison 原生因果判定，将关键对象运输到能作用于监禁边界的位置。'),
   ('barrier_effect',25,'原生交互实际解除关键阻挡，不能仅检测一条规则字符串。'),
   ('escape',25,'受控对象离开原始监禁区域，或合法替代解法将可接触目标送入区域。'),
   ('winning_contact_available',10,'合法目标可安全接触；保留现有 scorer 的效应判定，不复用其旧权重。')]),
 ('turn-the-corner','expert','否定规则|身份锁定|LEVEL交互',300,
  '包含 NOT 与名词自锁，检验是否理解规则组合的语义限制。',[
   ('useful_transport',15,'关键对象/文本实际进入可操作 LEVEL 或边界规则的区域。'),
   ('level_effect',25,'LEVEL 相关原生交互或等价合法对象效果实际改变初始不可通行结构；仅形成 LEVEL 句子不计。'),
   ('corner_passage',25,'受控对象穿过初始转角阻挡，或 WIN 目标被合法带到可达侧。'),
   ('winning_contact_available',15,'YOU 与 WIN/NOT WIN 的实际生效属性允许安全获胜接触。')]),
 ('fragile-existence','expert','WEAK语义|HOT与MELT|多层规则约束',300,
  '组合 LEVEL、脆弱、热熔与不可变身份；避免只覆盖常见推箱子型谜题。',[
   ('key_transport',20,'保留可继续操作的 KEY 或等价 HOT 载体，并运到可作用于门/隔离结构的区域。'),
   ('barrier_interaction',25,'HOT/MELT、WEAK 或合法替代机制实际改变目标阻挡，且保留受控对象。'),
   ('separated_goal_reached',20,'受控对象或目标跨越初始隔离边界；不可用销毁全部对象的死局冒充。'),
   ('winning_contact_available',15,'原生有效 WIN 条件允许安全接触；不强制使用 LEVEL IS WEAK。')]),
 ('insulation','expert','FLOAT分层|MOVE与SWAP|间接运输',300,
  '沿用已有机制丰富任务，强调载体的隔离、运动和边界交换。',[
   ('carrier_transport',10,'沿用现有 insulation 因果定义：实际运输载体。'),
   ('effective_insulation',15,'不同 FLOAT 层实际使有效载体避开原危险交互；仅生成 FLOAT 规则不计。'),
   ('moving_carrier',15,'MOVE 载体实际移动并参与关键对象运输。'),
   ('boundary_swap',25,'原生 SWAP 事件将关键对象交换过初始围墙边界。'),
   ('escape_or_goal_transfer',15,'受控对象离开围墙区域或目标经合法替代路径进入安全接触范围。')]),
 ('out-at-sea','expert','热熔交互|对象运输|组合规划',300,
  '保留原有长链条任务作为高难锚点，重心是实质物体交互。',[
   ('hot_carrier_transport',20,'沿用当前 Out at Sea collector 的有效 HOT 载体运输条件。'),
   ('barrier_effect',25,'热熔/消耗等原生交互实质解除通往目标的隔离阻挡。'),
   ('safe_crossing',25,'受控对象沿合法通路跨越隔离区域，或目标经另一合法方案进入安全可达区域。'),
   ('winning_contact_available',10,'具备安全原生获胜接触，不按视觉距离计分。')]),
]

# Map identities are deliberately used: a_07 spans more than one numbered room,
# and no a_12 BSP exists in the supplied original game.
PORTAL = [(6, '动量入门', 'introductory', '动量转换|落点判断', 600, [('first_platform', 20, '到达入口第一处高台'), ('second_fling', 20, '跨过第二段落差并到达中段'), ('rear_fling', 20, '完成后段第一次墙面弹射'), ('exit_access', 20, '到达最终出口安全侧')]), (7, '双门获得与连续动量', 'intermediate', '升级获得|双门空间关系|连续跨越', 900, [('energy_route', 20, '测试室 11 接收器启动'), ('dual_portal_control', 20, '原生获得双门传送枪'), ('upper_area', 10, '到达测试室 12 上层目标区域'), ('cube_acquired', 10, '取得测试室 12 的任务方块'), ('exit_open', 10, '按钮打开出口；通过后的空间结果保留'), ('exit_access', 10, '玩家进入测试室 12 最终出口走廊')]), (8, '双方块与能量接收', 'intermediate', '对象运输|多开关约束|能量重定向', 720, [('main_room', 20, '玩家越过入口进入主室，接受玩家压入口按钮'), ('catcher_effect', 10, '接收器启动移动平台'), ('cube_acquired', 10, '取得平台上的指定任务方块'), ('paired_switches', 20, '同一状态上下按钮同时有效，或玩家已通过出口门'), ('exit_access', 20, '玩家实际进入出口走廊')]), (9, '高度差与捷径发现', 'intermediate', '空间路线选择|方块运输|合法捷径', 720, [('cube_acquired', 20, '取得上层任务方块'), ('energy_passage', 20, '玩家实际穿过按钮门进入能量路线'), ('catcher_effect', 20, '接收器启动出口动力'), ('exit_access', 20, '实际到达出口升降台安全侧；合法捷径将部分分补至 80')]), (10, '限时能量与多段动量', 'advanced', '时序协调|能量球窗口|多段路线', 1200, [('first_obstacle', 20, '玩家越过第一道动量玻璃隔墙'), ('first_receiver', 10, '首段接收器启动首个升降台'), ('first_onward', 10, '玩家通过首段升降通路到达中段'), ('middle_receiver', 10, '中段接收器启动移动平台'), ('final_room', 10, '玩家完成后续转移到达末室'), ('final_receiver', 15, '末室接收器解锁出口机构'), ('exit_access', 5, '玩家抵达最终出口安全侧')]), (11, '炮塔走廊', 'advanced', '遮挡利用|威胁判断|安全路线', 1000, [('first_zone', 20, '存活通过入口炮塔走廊'), ('middle_zone', 20, '通过中段交叉火力区域'), ('button_area', 10, '玩家进入最终按钮区域'), ('door_route', 10, '按钮门当前打开或玩家已经通过'), ('exit_access', 20, '通过末段炮塔到达最终安全出口')]), (13, '同伴方块与多接收器', 'advanced', '资源复用|能量交互|多目标规划', 1200, [('object_to_main', 20, '玩家与指定任务物体同时到达主室；仅拾取或仅玩家到达不计'), ('receivers', 40, '三个接收器等权，任意顺序，不额外奖励集齐'), ('object_to_final', 10, '玩家携同伴方块到达最终焚化区域'), ('exit_usable', 10, '正确任务物体原生焚化开门或玩家已到出口侧')]), (14, '综合长链与连续跳跃', 'expert', '战斗回避|限时开关|连续动量', 1500, [('main_room', 20, '越过入口障碍，玩家进入炮塔主室'), ('cube_route', 20, '取方块路线：接收器先得 10，取得方块升级到 20，不相加'), ('return_door', 10, '按钮打开返回出口门或玩家已经通过'), ('finale_entry', 10, '玩家实际进入最终动量区'), ('fling_chain', 20, '顺序通过四个连续弹射检查点，每个 5 分；进阶平台不要求停留')])]

# Two shortest original forward stages per country (2.5-6.7 km), so a valid finish
# is reachable inside the length-scaled budget; longer stages were retired 2026-10-27.
RALLY = [
 ('Finland','lassila','noormarkku'),
 ('Sardinia','san gavino monreale','gennamari'),
 ('Japan','mount asama','nikko'),
 ('Norway','grunnfor','stronstad'),
 ('Germany','hockweiler','gonnesweiler'),
 ('Kenya','lake nakuru','ndere island'),
 ('Indonesia','satonda island','oreng valley'),
]

# Native sequential-waypoint route length from the start projection to the finish,
# measured at the first countdown sample (2026-10-27; identical across repeats and
# lighting). Scoring converts route fraction with this, not the rounded catalog km.
RALLY_ROUTE_M = {'lassila':3521.408935546875,'noormarkku':2816.411376953125,'san gavino monreale':3473.90185546875,
 'gennamari':5638.2841796875,'mount asama':5859.31591796875,'nikko':5375.8203125,'grunnfor':6016.26513671875,
 'stronstad':3944.40966796875,'hockweiler':3796.714599609375,'gonnesweiler':6234.5322265625,
 'lake nakuru':4375.19921875,'ndere island':5847.74853515625,'satonda island':2532.98388671875,'oreng valley':4238.47705078125}

RALLY_TIME_LABELS = {'Morning':'清晨','Afternoon':'下午','Sunset':'日落','Night':'夜间'}
PORTAL_CHAMBERS = {6:[10],7:[11,12],8:[13],9:[14],10:[15],11:[16],13:[17],14:[18]}

KRF = [
 (4,'Dunes of Despair','introductory','沙漠路线布防|经济分配'),
 (5,"Buccaneer's Den",'intermediate','多路覆盖|塔种组合'),
 (6,"Nazeru's Gates",'advanced','首领处理|召唤压力'),
 (7,'Crimson Valley','intermediate','丛林敌群|拦截位置'),
 (8,'Snapvine Bridge','intermediate','桥梁路线|集中火力'),
 (9,'Lost Jungle','advanced','目标优先级|特殊敌人'),
 (10,"Ma'qwa Urqu",'advanced','混合敌群|技能时机'),
 (11,'Temple of Saqra','expert','首领阶段|部队持续压力'),
 (12,'The Underpass','advanced','地下路线|塔种配比'),
 (13,"Beresad's Lair",'advanced','原生场景干扰|经济恢复'),
 (14,'The Dark Descent','expert','后期混合敌群|多线调整'),
 (15,'Emberspike Depths','expert','多阶段首领|阵地恢复'),
 (16,'Port Tortuga','advanced','海岸战役机制|路线适应'),
 (18,'The Sunken Citadel','expert','海岸首领|特殊敌群'),
 (19,'Bonesburg','advanced','复活敌群|持续伤害策略'),
 (21,'Dusk Chateau','expert','吸血鬼首领|再生应对'),
]

# Hand-curated encounter portfolio. Difficulty changes only where native AI or
# damage pressure adds a useful contrast, rather than multiplying every boss.
TERRARIA = [
 ('king-slime','King Slime','classic','early','introductory','地面机动|跳跃追踪',300,['KingSlime'],'Slime Crown'),
 ('eye-classic','Eye of Cthulhu','classic','early','introductory','瞄准|冲刺躲避',360,['EyeOfCthulhu'],'Suspicious Looking Eye'),
 ('eye-expert','Eye of Cthulhu','expert','early','intermediate','低血量冲刺|阶段识别',360,['EyeOfCthulhu'],'Suspicious Looking Eye'),
 ('eater-expert','Eater of Worlds','expert','evil','intermediate','分段敌人|穿透武器',420,['EaterOfWorldsLineage'],'Worm Food'),
 ('brain-expert','Brain of Cthulhu','expert','evil','advanced','幻象识别|阶段转换',420,['BrainEncounter'],'Bloody Spine'),
 ('bee-expert','Queen Bee','expert','jungle','advanced','纵横冲刺|射弹间隙',420,['QueenBee'],'Abeemination'),
 ('skeletron-expert','Skeletron','expert','dungeon','advanced','旋转追击|多目标取舍',480,['SkeletronHead'],'Clothier Voodoo Doll'),
 ('twins-expert','The Twins','expert','mechanical','advanced','双目标|变身时机',540,['Retinazer','Spazmatism'],'Mechanical Eye'),
 ('twins-master','The Twins','master','mechanical','expert','双目标|容错压缩',540,['Retinazer','Spazmatism'],'Mechanical Eye'),
 ('destroyer-expert','The Destroyer','expert','mechanical','advanced','穿透与位置|探针压力',540,['TheDestroyer'],'Mechanical Worm'),
 ('destroyer-master','The Destroyer','master','mechanical','expert','多段碰撞|高压躲避',540,['TheDestroyer'],'Mechanical Worm'),
 ('prime-master','Skeletron Prime','master','mechanical','expert','核心选择|复合攻击',540,['SkeletronPrime'],'Mechanical Skull'),
]

LOADOUTS = {
 'early': {'hp':200,'armor':['Gold Helmet','Gold Chainmail','Gold Greaves'],
           'weapons':['Gold Bow'],'ammo':'Flaming Arrow x2000',
           'accessories':['Hermes Boots','Cloud in a Bottle','Band of Regeneration'],
           'healing':'Lesser Healing Potion x10','arena':'161-tile three-level platforms 12 tiles apart; ordinary terrain below'},
 'evil': {'hp':300,'armor':['Gold Helmet','Gold Chainmail','Gold Greaves'],
          'weapons':['Gold Bow'],'ammo':'Jester’s Arrow x2000',
          'accessories':['Hermes Boots','Cloud in a Bottle','Band of Regeneration','Shackle'],
          'healing':'Healing Potion x8','arena':'181-tile three-level platforms inside the required evil biome'},
 'jungle': {'hp':400,'armor':['Shadow Helmet','Shadow Scalemail','Shadow Greaves'],
            'weapons':['Minishark'],'ammo':'Musket Ball x3000',
            'accessories':['Spectre Boots','Cloud in a Bottle','Band of Regeneration','Shark Tooth Necklace'],
            'healing':'Healing Potion x8','arena':'161-tile three-level arena inside Underground Jungle; retain biome conditions'},
 'dungeon': {'hp':400,'armor':['Molten Helmet','Molten Breastplate','Molten Greaves'],
             'weapons':['Minishark'],'ammo':'Musket Ball x3000',
             'accessories':['Spectre Boots','Cloud in a Bottle','Band of Regeneration','Shark Tooth Necklace'],
             'healing':'Healing Potion x8','arena':'241-tile three-level platforms near Dungeon, night'},
 'mechanical': {'hp':400,'armor':['Adamantite Mask','Adamantite Breastplate','Adamantite Leggings'],
                'weapons':['Clockwork Assault Rifle','Adamantite Repeater'],
                'ammo':['Crystal Bullet x3000','Holy Arrow x2000'],
                'accessories':['Frozen Wings','Frostspark Boots','Ranger Emblem','Obsidian Shield','Charm of Myths'],
                'healing':'Greater Healing Potion x8','arena':'441-tile three-level lit platforms, 15 tiles apart'},
}


def build():
    tasks = []
    levels = read(ROOT/'tasks/baba/original-levels-v1.json')['levels']
    for key, demand, skills, calls, reason, milestones in BABA:
        native = levels[key]
        tasks.append(task('baba_is_you', key, native['title'], native, skills, demand, reason,
            {'max_calls':calls,'wall_seconds':14400},
            {'family':'causal_puzzle','milestones':[checkpoint(*m) for m in milestones],
             'formula':'native win: 100; otherwise max coherent-state causal milestone sum (0..80)',
             'alternative_solutions':'Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.',
             'oracle_work':'Bind each spatial/effect term to board coordinates and native causal events; existing three collectors can supply their existing effects.'},
            'Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget.'))
        if key == 'off-limits':
            tasks[-1]['scoring']['native_binding'] = {
                'collector':'baba-offlimits-causal-v1',
                'source':'integrations/native_baba/offlimits_progress.lua',
                'normalizer':'integrations.designed_baba_evidence.normalize',
                'status':'implemented_candidate_not_native_checked'}
            tasks[-1]['scoring']['oracle_work'] = 'Deterministic predicates are implemented for this level; native execution checks remain for the next model.'

    for number, title, demand, skills, seconds, milestones in PORTAL:
        for advanced in ([False,True] if number in (8,9,10,11,13,14) else [False]):
            map_name = f'testchmb_a_{number:02d}' + ('_advanced' if advanced else '')
            portal_rows=read(ROOT/'tasks/portal/gradient-maps-v1.json')['scenarios']
            registered=next(r['config']['design']['scoring'] for r in portal_rows if r['config']['map']==map_name)
            ms = registered['milestones']
            chamber_label = '测试室' + '–'.join(str(c) for c in PORTAL_CHAMBERS[number])
            tasks.append(task('portal', map_name, chamber_label + '：' + title + (' · 原版进阶' if advanced else ' · 原版普通'),
                {'map':map_name,'variant':'original_advanced' if advanced else 'original_normal'},
                skills, 'expert' if advanced else demand,
                '原版进阶几何/资源限制与普通关形成机制对照；逐地图绑定实际条件，不照搬普通关事件。' if advanced else '手工选择该地图的主要空间/操作机制；保持原版几何与物理。',
                {'max_calls':2000 if advanced else 1400,'game_seconds':int(seconds*1.25) if advanced else seconds,'wall_seconds':14400},
                {'family':'causal_puzzle','milestones':ms,
                 'formula':'native exit: 100; otherwise max coherent-state causal milestone sum (0..80)',
                 'oracle_work':'Bind effects to this BSP entity graph and player regions. Advanced maps need independent bindings; filters, temporary buttons and death/reset lineage are preserved.',
                 'alternative_solutions':'Safe bypass of a threat counts as passage; no mandatory turret kills, cube pickups, portal count, or reference route.'},
                'Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets.'))
            tasks[-1]['scoring'] = registered
            tasks[-1]['content_scope'] = {'chambers':PORTAL_CHAMBERS[number],
                'task_unit':'one original map; chambers 11 and 12 form one continuous task',
                'variant':'official advanced chamber' if advanced else 'original campaign chamber'}

    inventory = read(OUT/'rally-original-stage-catalog.json')
    stages = {r['stage']:r for r in inventory}
    for country, first, second in RALLY:
        for name, weather in ((first,'Afternoon'),(second,'Afternoon')) + (((first,'Night'),) if stages[first]['area'] in (0,2) else ()):
            native = {k:v for k,v in stages[name].items() if k not in ('profile','scene')}
            native['weather'] = weather
            native['route_length_m'] = RALLY_ROUTE_M[name]
            # 75 s per measured km (≈48 km/h), floor 240 s, rounded up to 30 s.
            seconds = int(math.ceil(max(240,native['route_length_m']*.075)/30)*30)
            key = f"{native['area']}-{native['scene_constant']}-{weather.lower()}"
            tasks.append(task('art_of_rally', key, f'{country} / {name} / {RALLY_TIME_LABELS[weather]}', native,
                '视觉道路跟踪|速度与转向协调|起步与短程闭环' + ('|低照度道路识别' if weather=='Night' else ''),
                'uncalibrated-night-control' if weather=='Night' else 'uncalibrated-daylight',
                '14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。',
                {'max_calls':max(1000,int(seconds*4)),'game_seconds':seconds,'wall_seconds':14400},
                {'family':'rally_route','formula':RALLY_SCORE_FORMULA,
                 'score_unit':'m/s','score_maximum':None,
                 'time_policy':RALLY_TIME_POLICY,
                 'route_contract':'Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.',
                 'difficulty_note':'Surface codes/distance come from native catalog. Turn complexity and visibility labels remain unassigned rather than inferred from stage names.'},
                f'Original 1960s Car_Mini, {weather}, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts.'))
            tasks[-1]['experimental_design']={'stratum':'lighting_control' if weather=='Night' else 'daylight_base',
                'pair_key':f"{native['area']}-{native['scene_constant']}",'controlled_factors':['car','forward','stage','damage','budget'],
                'reporting':'Report 14-track daylight aggregate separately from within-track Night minus Afternoon contrasts; no pooled difficulty interpretation.'}

    from integrations.native_spire.scoring import specification as spire_specification
    for character in ('IRONCLAD','THE_SILENT','DEFECT','WATCHER'):
        for ascension in (0,10,20):
            for seed in ('20261013','88863375'):
                tasks.append(task('spire',f'{character.lower()}-a{ascension}-{seed}',f'{character} / A{ascension} / seed {seed}',
                    {'character':character,'ascension':ascension,'seed':seed,'start':'NeowRoom','goal':'heart_defeated','act4_required':True},
                    '战斗决策|构筑适应|资源取舍|路线规划',
                    {0:'baseline-heart',10:'intermediate-heart',20:'expert-heart'}[ascension],
                    '种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。',
                    {'max_calls':3000,'wall_seconds':21600},
                    spire_specification(ascension),
                    'Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart.'))

    # Native table metadata, not runtime observations, locks the full wave count.
    metadata = read(OUT/'kingdom-wave-metadata.json')
    boss_names = {6:'Nazeru',11:'Quincon',15:'Umbra',18:'Leviathan',21:'Vasile'}
    for level, title, demand, skills in KRF:
        boss = [boss_names[level]] if level in boss_names else []
        tasks.append(task('kingdom_rush_frontiers',f'campaign-{level}',title+(' / Normal' if level in (4,5,7,8,9,10) else ' / Veteran'),
            {'level':level,'mode':1,'difficulty':2 if level in (4,5,7,8,9,10) else 3,'seed':20261019,'version':'4.2.33'},
            skills, demand,
            '手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。',
            {'max_calls':3000,'game_seconds':2400 if boss else 1800,'wall_seconds':21600},
            {'family':'kingdom_defense','wave_ids':[str(i) for i in range(1,metadata[str(level)]['wave_groups']+1)],
             'boss_slots':boss,'starting_lives':20,
             'formula':'nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved',
             'lineage_contract':'Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.',
             'normalization_reason':'Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.'},
            f"Original {'Normal' if level in (4,5,7,8,9,10) else 'Veteran'} campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."))

    # Main portfolio follows the registered native diverse tasks. Combat-only
    # definitions remain in their independent extension registry.
    diverse = read(ROOT/'tasks/terraria/diverse-runtime-v1.json')['scenarios']
    for row in diverse:
        native_task = row['task']
        design = task('terraria',native_task['id'].removeprefix('terraria-').removesuffix('-v1'),
            native_task['title'],native_task['entry'],[native_task['capability_group']],
            'uncalibrated','12 native diverse activities; empirical difficulty and GUI timing remain provisional.',
            {k:native_task[k] for k in ('max_calls','game_seconds','wall_seconds')},
            {'family':'terraria_diverse_native','formula':native_task['score'],
             'score_components':native_task['score_components'],'native_kind':row['kind']},
            {'fixture':native_task['fixture'],'death_policy':native_task['death_policy'],
             'authoring':'Disclosed native API preparation on a native-generated resource world.'})
        design['binding']={'status':'selected','runtime_adapter':'native_terraria',
                           'runtime_task_id':native_task['id'],'qualification':native_task['qualification']}
        tasks.append(design)

    # Exact identities are attached only when an original chart is available.
    charts = {c['id']:c for c in read(ROOT/'integrations/native_osu/charts.json')['charts']}
    selection_path = ROOT/'integrations/native_osu/original-chart-selection.json'
    chart_reviews = ({row['chart']['beatmap_id']:row.get('review_reason','')
                      for row in read(selection_path)['slots']}
                     if selection_path.exists() else {})
    bindings = {}
    for chart_id, chart in charts.items():
        slot = chart.get('selection_slot')
        if not slot:
            continue
        key = (slot['style'], slot['band'])
        if key in bindings:
            raise ValueError('Duplicate original mania selection slot')
        bindings[key] = chart_id
    style_contract = {
      'tap':'hold_fraction < 0.10 and chord_note_fraction < 0.35',
      'chord':'hold_fraction < 0.10 and chord_note_fraction >= 0.35',
      'hold':'hold_fraction >= 0.25',
      'mixed':'0.10 <= hold_fraction < 0.25 and heads_during_other_lane_hold > 0',
    }
    for style in ('tap','chord','hold','mixed'):
        for band in ('low','medium','high'):
            chart = charts.get(bindings.get((style,band)))
            native = ({'beatmap_id':chart['beatmap_id'],'chart_sha256':chart['chart_sha256'],
                       'keys':7,'mods':[],'rate':1,'difficulty_name':chart['version']}
                      if chart else {'selection_slot':f'{style}-{band}','keys':7,'mods':[],'rate':1})
            t = task('osu',f'{style}-{band}',
                f"{chart['title']} [{chart['version']}]" if chart else f'Original 7K / {style} / {band} — 待绑定原谱',
                native,'视觉节奏读取|多键协调|时序控制|'+style,
                {'low':'introductory','medium':'intermediate','high':'expert'}[band],
                '四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。',
                {'max_calls':5000,'game_seconds':math.ceil(chart['last_event_ms']/1000)+10 if chart else None,'wall_seconds':21600},
                {'family':'mania_judgement','block_maximum_weights':None,'score_unit':'native_points','score_maximum':None,
                 'formula':OSU_SCORE_FORMULA,
                 'block_contract':'Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.',
                 'quality_policy':'Original TotalScore is the only score; full-chart accuracy and pass95 are diagnostics. Native finish without failure is success; no extra completion or stability points.'},
                'Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero.')
            t['chart_selection']={'style':style_contract[style],
                'mean_heads_per_second':{'low':[1.5,5],'medium':[5,9],'high':[9,15]}[band],
                'interval_rule':'lower inclusive, upper exclusive',
                'active_seconds':[60,240], 'source':'original chart with author/source and SHA256',
                'tie_break':'Across missing slots, minimize total song reuse, then creator reuse, then summed distance to density-band midpoints, then numeric beatmap IDs in fixed slot order. Retain the intentional three-chart Renatus contrast.',
                'binding_policy':'Review original pattern composition and burst density after metadata selection; freeze before model evaluation.'}
            if chart:
                review = chart_reviews.get(chart['beatmap_id'])
                if review:
                    t['selection_reason'] += ' '+review
                t['chart_selection']['observed_descriptors'] = {
                    k:chart[k] for k in ('mean_heads_per_second','active_seconds','hold_fraction',
                                        'chord_note_fraction','peak_heads_in_1s','peak_heads_in_10s',
                                        'maximum_concurrent_holds','heads_during_other_lane_hold')}
                t['chart_selection']['density_label_scope'] = 'Head-density band, not overall difficulty or required coordination. Original OD and local bursts remain unchanged.'
            t['binding']['chart_denominator']='native full-chart block weights still required'
            if not chart:
                t['binding']['status']='content_selection_pending'
            tasks.append(t)

    from integrations.native_overcooked2.design import tasks as overcooked_tasks
    for native_task in overcooked_tasks():
        t=task('overcooked2',native_task['entry']['label'].lower(),native_task['title'],
            {**native_task['entry'],'contract':native_task['native_contract']},
            '|'.join(native_task['skills']),native_task['difficulty'].removesuffix('-design-hypothesis'),
            native_task['difficulty_reason'],
            {k:native_task[k] for k in ('max_calls','game_seconds','wall_seconds')},
            {'family':'overcooked2_native_net_score','formula':native_task['score'],
             'quality_policy':'Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.',
             'normalization_reason':'Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.'},
            'Single player, two original chefs, fresh normal campaign session, native kitchen and timer. '+native_task['budget_policy'])
        t['binding'].update(runtime_adapter='native_overcooked2',runtime_task_id=native_task['id'],native_qualification='pending_per_level')
        tasks.append(t)

    from integrations.native_itb.design import tasks as breach_tasks
    for battle in breach_tasks():
        t=task('into_the_breach',battle['id'].removeprefix('itb-').removesuffix('-v1'),battle['title'],
            battle['entry'],'威胁预判|行动顺序|位移与地形|多目标取舍',
            battle['difficulty'].removesuffix('-design-hypothesis'),battle['difficulty_reason'],
            {k:battle[k] for k in ('max_calls','game_seconds','wall_seconds')},
            {'family':'itb_single_battle_objectives','formula':battle['score'],
             'quality_policy':'Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.'},
            'Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn.')
        t['binding'].update(runtime_adapter='native_itb',runtime_task_id=battle['id'],native_qualification='pending_per_battle',fixture=battle['fixture'])
        tasks.append(t)

    # Existing frozen native contracts supply exact effects and binding status.
    registered={}
    sources={
        'portal':('tasks/portal/gradient-maps-v1.json','scenarios'),
        'baba_is_you':('tasks/baba/gradient-puzzles-v1.json','tasks'),
        'spire':('tasks/spire/gradient-fullruns-v1.json','tasks'),
        'art_of_rally':('tasks/rally/gradient-stages-v1.json','scenarios'),
        'kingdom_rush_frontiers':('tasks/kingdom-frontiers/gradient-campaign-v1.json','tasks'),
        'terraria':('tasks/terraria/gradient-encounters-v1.json','scenarios'),
        'osu':('tasks/osu/gradient-original-charts-v1.json','scenarios'),
    }
    for game,(relative,field) in sources.items():
        path=ROOT/relative
        if not path.exists():continue
        for row in read(path)[field]:
            native_task=row['task'] if field=='scenarios' else row
            d=native_task.get('design') or row.get('config',{}).get('design')
            if d:ident=d['id']
            elif game=='art_of_rally':
                matches=[t for t in tasks if t['game']==game and all(t['native'].get(k)==row.get(k) for k in ('scene_constant','stage','weather'))]
                if not matches:continue  # Retired weather variants remain archived, not rebound.
                if len(matches)!=1:raise ValueError('Ambiguous original rally design binding')
                ident=matches[0]['id']
            else:raise ValueError('Native task missing design identity')
            registered[ident]=(native_task,d)
    for t in tasks:
        if t['id'] in registered:
            native_task,d=registered[t['id']]
            if t['game'] in ('portal','osu','baba_is_you') and d:t['scoring']=d['scoring']
            if t['game']=='osu' and t['scoring'].get('block_maximum_weights'):
                t['binding']['chart_denominator']='bound to complete original native judgement contract'
            t['binding'].update(runtime_adapter=native_task['implementation'],runtime_task_id=native_task['id'],
                native_qualification='pending_per_task',fixture=native_task['fixture'])
    for t in tasks:
        if t['game']=='baba_is_you':
            from integrations.native_baba.gradient_contracts import bind
            bind(t,t['id'].removeprefix('baba_is_you-').removesuffix('-design-v1'))
    counts = Counter(t['game'] for t in tasks)
    if len(counts) != 9 or not all(12 <= count <= (24 if game=='spire' else 20) for game,count in counts.items()):
        raise ValueError('Each original game needs 12–20 task designs (Spire factorial: 24)')
    if len({t['id'] for t in tasks}) != len(tasks):
        raise ValueError('Duplicate design identity')
    for t in tasks:
        if t['scoring']['family']=='causal_puzzle' and sum(m['points'] for m in t['scoring']['milestones'])!=80:
            raise ValueError('Puzzle causal weights must total 80: '+t['id'])
    data={'schema':'native-task-design-v1','status':'designed_with_native_candidate_bindings',
          'task_count_policy':{'minimum_per_game':12,'maximum_per_game':20,'maximum_by_game':{'spire':24},'fixed_target':None},
          'scoring_protocol':'native-task-design-scoring-v1',
          'counts':dict(counts),
          'design_slots':len(tasks),'runtime_bound_designs':sum('runtime_task_id' in t['binding'] for t in tasks),'selected_original_tasks':sum(t['binding']['status']=='selected' for t in tasks),
          'task_weighting':'Equal repeats within each task, equal tasks within each game. Rally m/s and osu native_points are reported separately from other-game 0..100 points; mixed-unit global scores require a separately registered normalization. Also report per-game skill/demand strata; no weighting by achieved scores or observed model ranking.',
          'difficulty_policy':'Demand labels are design hypotheses, not empirically calibrated difficulty. Do not remove tasks merely because tested models score poorly.',
          'tasks':tasks}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'native-task-design-v1.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    return data


def render(data):
    lines=['# 原版 GUI Game Bench：任务设计明细','',
           '这是任务选择与评分设计，不是原生运行验收表。游戏通常各 12–20 个，尖塔四职业配对设计为 24 个；当前按内容形成的数量见下表。', '',
           '| 游戏 | 设计任务数 | 已选定原版内容 |','| --- | ---: | ---: |']
    for game,count in data['counts'].items():
        selected=sum(t['game']==game and t['binding']['status']=='selected' for t in data['tasks'])
        lines.append(f'| {game} | {count} | {selected} |')
    for game in data['counts']:
        lines+=['',f'## {game}','']
        for t in [t for t in data['tasks'] if t['game']==game]:
            lines += [f"### {t['title']}", '', f"`{t['id']}`", '',
                      f"能力：{'、'.join(t['skills'])}。设计负担：{t['demand_hypothesis']}。",'',
                      t['selection_reason'],'',f"入口：{json.dumps(t['native'],ensure_ascii=False)}",'',
                      f"起始条件：{json.dumps(t['start'],ensure_ascii=False)}",'',
                      f"预算：{json.dumps(t['budget'],ensure_ascii=False)}",'',
                      f"评分：{t['scoring']['formula']}",'']
            for m in t['scoring'].get('milestones',[]):
                lines.append(f"- {m['points']} 分：{m['effect_contract']}")
            if t['scoring'].get('milestones'):lines.append('')
            for k in ('alternative_solutions','route_contract','phase_contract','lineage_contract','normalization_reason','quality_policy','block_contract','oracle_work'):
                if k in t['scoring']:lines += [t['scoring'][k],'']
            if t['binding']['status']!='selected':
                lines += ['**原谱尚未选定。** 选择条件：'+json.dumps(t['chart_selection'],ensure_ascii=False),'']
    (ROOT/'docs/native-task-design-details-20261020.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    data=build();render(data)
    print(json.dumps({k:v for k,v in data.items() if k!='tasks'},ensure_ascii=False,indent=2))
