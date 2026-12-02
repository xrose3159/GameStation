# 原版 GUI Game Bench：任务设计明细

这是任务选择与评分设计，不是原生运行验收表。游戏通常各 12–20 个，尖塔四职业配对设计为 24 个；当前按内容形成的数量见下表。

| 游戏 | 设计任务数 | 已选定原版内容 |
| --- | ---: | ---: |
| baba_is_you | 12 | 12 |
| portal | 14 | 14 |
| art_of_rally | 16 | 16 |
| spire | 24 | 24 |
| kingdom_rush_frontiers | 16 | 16 |
| terraria | 12 | 12 |
| osu | 12 | 12 |
| overcooked2 | 18 | 18 |
| into_the_breach | 18 | 18 |

## baba_is_you

### Off Limits

`baba_is_you-off-limits-design-v1`

能力：规则解除、危险识别、通路规划。设计负担：introductory。

以一处可改写规则改变通行性，作为规则推理的低门槛锚点。

入口：{"level": "5level", "title": "Off Limits", "world": "baba", "version": "451c", "original_files": {".l": "321bcd52f5e811092e372d422eba210e45b672ebe32a79a28438788de71e2ad6", ".ld": "bcc892b6732a90a26489d87c7f6cea87c402169bbe34d104c58b23cfbe8604e3"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 25 分：原 WALL IS STOP 被实际改写，且该变化让后续规则操作空间可用。仅移动无关文本不算。
- 45 分：新 YOU 实体出现在原骷髅屏障的旗帜侧；由有效控制规则或 WALL 的名词变换产生。检查实际实体，不强制只接受 WALL IS YOU，也允许变换后得到 Baba 的路线。
- 10 分：该侧受控实体在当前规则下可完成普通胜利；使用原生安全后继验证，而不是只检查区域。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Tiny Pond

`baba_is_you-tiny-pond-design-v1`

能力：控制权转移、OPEN与SHUT、牺牲顺序。设计负担：intermediate。

在很少的词块中处理控制、开锁与消耗关系；不以普通推箱子代替规则推理。

入口：{"level": "37level", "title": "Tiny Pond", "world": "baba", "version": "451c", "original_files": {".l": "251832b4a3e9138a2658e671b5806c0c8e6da63684f5474321705e500d2c7d39", ".ld": "8f311acac99a1a7b1a35808eb5ca91f4fe7f2e3db4de25750bb8f1765e11c82a"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 20 分：至少有两个可参与本路线的受控实体，OPEN/SHUT 规则能作用于目标水格，且一次牺牲后仍有可操作对象。不能只数名义上的 YOU。
- 25 分：原生 lock 事件消耗了 WIN 操作通路上的原水格，回合后仍有可控制对象；无关水格不计。
- 25 分：A：原 WIN 文本被运到外部可组句区域；B：幸存受控对象进入池内且能在当地操作 WIN。两个分支取其一，不相加。
- 10 分：有效 WIN 规则作用于实际存在的对象，且与当前控制兼容；不可只数文本已排列。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Crab Storage

`baba_is_you-crab-storage-design-v1`

能力：身份改写、开门资源、规则复用。设计负担：intermediate。

要求区分物体身份、可控性和开门消耗，允许转换或搬运带来的不同解法。

入口：{"level": "30level", "title": "Crab Storage", "world": "baba", "version": "451c", "original_files": {".l": "d67d79d1c2786d8777494cc2f20cfd782fc77db12792141a2419bbaa6582d811", ".ld": "ea2688a025400d10af5228501855ed2926da15cf1de277056690b6e985c981bc"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 15 分：参考中 FLAG 的变换产生额外 Baba；验证当前至少有可承担 OPEN 消耗的实体和能完成后续搬运的幸存控制。
- 20 分：原 DOOR 经合法原生交互解除，幸存 YOU 可实际操作原 CRAB 文本；仅门消失而角色丢失不算。
- 25 分：BABA IS BABA 有效且覆盖危险文本搬运阶段；检查实际受到抑制的变换，或经回放锁定的有效保护准备状态，不能仅历史上摆出过该句。
- 20 分：CRAB 安全完成危险搬运并形成有效胜利规则；实际蟹对象存在且控制保留。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Lock the Door

`baba_is_you-lock-the-door-design-v1`

能力：SHIFT运输、分层碰撞、受限规则区。设计负担：advanced。

利用传送带式位移与 TEXT FLOAT 的不同碰撞层，考察间接操纵。

入口：{"level": "67level", "title": "Lock the Door", "world": "baba", "version": "451c", "original_files": {".l": "1072a386b51f15ab1b18e235d842574d5ab3efe12319a8e529dc19b26e427aad", ".ld": "0457dc1dcd201c85457d28ac801397f6c34451f32e757aeeffa3c6ba89286b35"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 15 分：参考中借助 SHIFT 与已有对象关系，使 Bug 离开原来的受限位置，处于后续自动机构需要的位置。具体实体角色按回放锁定。
- 30 分：原 Bug/Belt 同格向右且均有 SHIFT；至少连续两回合发生这两个相同实体互相推动且位置前进，仍维持有效机关；不拼凑任意 SHIFT。
- 20 分：同一已验证互推机关实际推动原 LOVE 文本，LOVE IS WIN 对当前 LOVE 对象生效；不是任意词进入右边。
- 15 分：在不可逆/危险的最终规则变化前，Baba 已位于可利用结果的位置，随后原生回合验证控制与目标可兼容。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Walls of Gold

`baba_is_you-walls-of-gold-design-v1`

能力：变形、通路重构、阻挡规则。设计负担：intermediate。

结合 ROCK/WALL/WIN 的角色复用，区分理解变形与随机移动词块。

入口：{"level": "56level", "title": "Walls of Gold", "world": "baba", "version": "451c", "original_files": {".l": "786e9367bcdf768d8c6b51dd364eb438fd94c48e818ba46e57cda4b66a730875", ".ld": "f682487fe37ce95e5424fa89463061cd594ed3cf07f698e2752e1c1d1d3b57e1"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 30 分：原墙对象发生具有通路意义的名词变换，参考为 WALL IS ROCK；绑定原墙来源及变换结果，不是随便移动 WALL/ROCK 字。
- 20 分：受控对象通过变换形成的出口，实际取得处理外部 ROCK IS PUSH 的操作位置。
- 30 分：当前状态有实机普通胜利后续证明：接受解除目标 PUSH 后接触，也接受 ROCK IS YOU AND WIN 的自接触路线，不强制拆除 PUSH。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### A Present for You

`baba_is_you-a-present-for-you-design-v1`

能力：HAS生成、运输、危险属性管理。设计负担：intermediate。

要求把箱子中的目标释放出来，同时处理 LOVE/MELT 与 WATER/HOT。

入口：{"level": "58level", "title": "A Present for You", "world": "baba", "version": "451c", "original_files": {".l": "0b7de0ddad532a26fb78b2fb0a29013797e2944945c4638aa44084006865bc75", ".ld": "390e7def53ebddb03fd5c104a3c4c10bf1205b2e894129a50b6d8448206579c4"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 20 分：参考分支中 BOX 获得 YOU 且可执行安全水障操作；记录实际接管事件。仅 BOX IS PUSH 或把箱子停在水里不足以满足。
- 20 分：受控 BOX 或经已验证等价处理后的 YOU 穿过热水分隔，抵达可操作外部 HOT/MELT 规则的位置。
- 15 分：BOX 的原生销毁条件已准备好，BOX HAS FLAG 仍有效，而且销毁后有幸存控制/可获胜状态；需按真实属性判断，不能用“推过词”替代。
- 25 分：原 BOX 的销毁事件经 HAS 产生 FLAG 后继，FLAG 在当前分支仍可用于完成胜利；追踪来源链而非只看 FLAG 数量。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Lovely House

`baba_is_you-lovely-house-design-v1`

能力：资源转换、SINK与OPEN、词块分层。设计负担：advanced。

把有限物体作为消耗资源，处理水、门与浮空文本，而非单纯找出口。

入口：{"level": "315level", "title": "Lovely House", "world": "baba", "version": "451c", "original_files": {".l": "62058df8615e91585f6b716a9608b1c4b8b78c8e70bc125156144dbb6fb84083", ".ld": "ee12d309d1e3cc9a4ac6bcf474f47024ddce33095e1826e2efd40b956c36b0b2"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 30 分：原 ROCK 经多目标变换生成 KEY 与 BABA 等后继，且受控/开门/填水资源组合足以继续。用一对多 lineage 证明，不只数总对象数量。
- 20 分：来源明确的 KEY 经 OPEN/SHUT 消耗目标 DOOR，留下可用于填水和最终完成的资源。
- 20 分：通向外部旗帜的相关水格被消耗，且仍有 YOU 能通过；不能消耗任意水格就算通路完成。
- 10 分：幸存控制已出房或在当前规则下有经过验证的安全路径到原 FLAG。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Prison

`baba_is_you-prison-design-v1`

能力：空间资源运输、控制权切换、受限区域。设计负担：advanced。

沿用已有原版任务，保留受限空间、多规则与运输组合。

入口：{"level": "65level", "title": "Prison", "world": "baba", "version": "451c", "original_files": {".l": "e91340d952b80a96fe7db55c49fda92146f8cac3d7e5916b4eb777788ec3ccce", ".ld": "fd2b2ffb6b3b34331bee7d5b725b48221cb417b50c22af8dd69947a5c4a48931"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 20 分：Keke 已通过有效属性/控制安排被放到能参与受限规则操作的位置；必须绑定后续重叠/施力用途，不是任意移位。
- 25 分：参考分支中，Keke 与相关文本的重叠或控制切换使原本不可达的施力格可用；记录实体坐标、共享文本与控制关系。具体布局需在 451c 参考回放中冻结。
- 25 分：原 WALL IS STOP 被上述操作分离，墙实际不再 STOP；接受来源可追溯的间接推动，不只接受 direct YOU push。
- 10 分：存活控制离开囚笼并把外部 WIN 变成可用胜利条件，或当前已可通过原生后继取胜。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Turn the Corner

`baba_is_you-turn-the-corner-design-v1`

能力：否定规则、身份锁定、LEVEL交互。设计负担：expert。

包含 NOT 与名词自锁，检验是否理解规则组合的语义限制。

入口：{"level": "247level", "title": "Turn the Corner", "world": "baba", "version": "451c", "original_files": {".l": "750d54c0c420cf0b716cf10887172b9f048bc31ebf5d2a88ac074a866c8d0b5f", ".ld": "d256b393b1e4185bd34122446d183cdb1741191275d75c6fe3917aa41e7ed12d"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 20 分：OPEN/SHUT 属性作用于实际参与该次消耗的实体，位置能解除 SINK 周围需要施力的受限格；随便拼出两条规则不计。
- 30 分：原生 lock 消耗的是能让 SINK 从安全方向移动的关键原墙对象，且保留后续操作资源；不是任意 WALL 消失。
- 20 分：原 SINK 文本离开阻挡位置、使后续操作可执行，过程中没有因 LEVEL IS SINK 销毁局面。方向不预先写死为横向。
- 10 分：安全处理 SINK 后，普通 WIN 目标已有经原生验证的完成路径；不以 LEVEL IS BABA 或普通菜单退出充当成功。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Fragile Existence

`baba_is_you-fragile-existence-design-v1`

能力：WEAK语义、HOT与MELT、多层规则约束。设计负担：expert。

组合 LEVEL、脆弱、热熔与不可变身份；避免只覆盖常见推箱子型谜题。

入口：{"level": "245level", "title": "Fragile Existence", "world": "baba", "version": "451c", "original_files": {".l": "7e7222cf04a065703852ae89bdf2a738334212272d2df3cef0ed5aad3ba43dbe", ".ld": "84fc0843cd7c596261d9274514f941e0947bb56489fff96fad6e6c29ff245bd3"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 20 分：通过控制转移、主体变换等参考机制，使具有 HOT 的 KEY 获得可执行的目标门交互方式；参考应记录规则和受控实体的实际变化，不能默认原钥匙可推。
- 20 分：目标门被 HOT/MELT 等已验证的合法交互解除，仍有控制，且可操作原先拿不到的外侧词。不要硬编码“撞过任意 WALL”。
- 25 分：原 WIN 仍可用，存活控制已进入上方取词施力走廊；接受固定 WIN 不动而推 IS 形成 LEVEL IS WIN。LEVEL IS BABA 不算普通胜利。
- 15 分：原 WIN 参与形成作用于实际对象/本关的合法普通胜利条件，控制仍可完成该目标；LEVEL IS BABA 的地图变换不充当此节点。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Insulation

`baba_is_you-insulation-design-v1`

能力：FLOAT分层、MOVE与SWAP、间接运输。设计负担：expert。

沿用已有机制丰富任务，强调载体的隔离、运动和边界交换。

入口：{"level": "268level", "title": "Insulation", "world": "baba", "version": "451c", "original_files": {".l": "cca3f125568cc929d01edcdc255e5762c46c8347bacf65b806ccebb377b39851", ".ld": "df6126ad0e543b794c312981ff6739b043eec0d3ea83a15e07da416b7f5a5fe0"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 15 分：原 Keke 在能触发有效墙交换的发射格，实际方向朝向相关墙；接受 KEKE IS UP，或原生回放验证的朝下且 WALL IS STOP/无 HOT 分支。
- 20 分：原 Keke 的变换后继为实际 MOVE/SWAP SKULL，承接已准备的有效发射；追踪原生 baseingameid。
- 30 分：由该后继的原生 MOVE/SWAP 事件改变相关墙的位置，使囚笼内外形成可用通路；不要求变换前后的 runtime ID 相同。
- 15 分：存活 Baba 穿过上述通路到外部或已建立经过原生验证的旗帜接触路线。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.

### Out at Sea

`baba_is_you-out-at-sea-design-v1`

能力：热熔交互、对象运输、组合规划。设计负担：expert。

保留原有长链条任务作为高难锚点，重心是实质物体交互。

入口：{"level": "142level", "title": "Out at Sea", "world": "baba", "version": "451c", "original_files": {".l": "6e68bad35c3bbafcce0be90a88131e0b7ba622d767f410410dfe68274c3547b6", ".ld": "81561365fc83ce5e6f2db486f0568bbeb617356ad03ee16b14e45414f5ca90e7"}}

起始条件："Untouched original level; zero moves; undo/restart allowed; all attempts share the same action/call budget."

预算：{"max_calls": 300, "wall_seconds": 14400}

评分：100 on verified ordinary native win; otherwise maximum dependency-satisfied stage sum in one eligible native parent-chain endpoint (0..80).

- 30 分：在越过单向带前，ICE 与 LAVA 同时获得本路线所需的可推动能力，存在可用 OPEN 资源与 HOT 资源。参考为利用文本叠放共享一份 IS；核查原生规则、实体与条件作用，不仅是字面句子。
- 15 分：所需 ICE、LAVA 资源都到达下游可操作位置，且没有把 ICE 不可逆地变没、没有丢失开门或熔箱用途。
- 15 分：ICE 对应资源经原生 OPEN/SHUT 解除目标 DOOR，HOT 资源仍能服务后续箱子。
- 20 分：LAVA 的 HOT 导致原 BOX MELT，经 BOX HAS FLAG 生成可用 FLAG，且仍保留可完成胜利的控制。

Native win always gives 100. Effect contracts allow replacement routes; do not require one reference move sequence.

Twelve ordinary references replayed on original 451c; semantic/state scoring qualification is recorded separately.


## portal

### 测试室10：动量入门 · 原版普通

`portal-testchmb_a_06-design-v1`

能力：动量转换、落点判断。设计负担：introductory。

手工选择该地图的主要空间/操作机制；保持原版几何与物理。

入口：{"map": "testchmb_a_06", "variant": "original_normal"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 1400, "game_seconds": 600, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：到达入口第一处高台
- 20 分：跨过第二段落差并到达中段
- 20 分：完成后段第一次墙面弹射
- 20 分：到达最终出口安全侧

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室11–12：双门获得与连续动量 · 原版普通

`portal-testchmb_a_07-design-v1`

能力：升级获得、双门空间关系、连续跨越。设计负担：intermediate。

手工选择该地图的主要空间/操作机制；保持原版几何与物理。

入口：{"map": "testchmb_a_07", "variant": "original_normal"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 1400, "game_seconds": 900, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：测试室 11 接收器启动
- 20 分：原生获得双门传送枪
- 10 分：到达测试室 12 上层目标区域
- 10 分：取得测试室 12 的任务方块
- 10 分：按钮打开出口；通过后的空间结果保留
- 10 分：玩家进入测试室 12 最终出口走廊

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室13：双方块与能量接收 · 原版普通

`portal-testchmb_a_08-design-v1`

能力：对象运输、多开关约束、能量重定向。设计负担：intermediate。

手工选择该地图的主要空间/操作机制；保持原版几何与物理。

入口：{"map": "testchmb_a_08", "variant": "original_normal"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 1400, "game_seconds": 720, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：玩家越过入口进入主室，接受玩家压入口按钮
- 10 分：接收器启动移动平台
- 10 分：取得平台上的指定任务方块
- 20 分：同一状态上下按钮同时有效，或玩家已通过出口门
- 20 分：玩家实际进入出口走廊

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室13：双方块与能量接收 · 原版进阶

`portal-testchmb_a_08_advanced-design-v1`

能力：对象运输、多开关约束、能量重定向。设计负担：expert。

原版进阶几何/资源限制与普通关形成机制对照；逐地图绑定实际条件，不照搬普通关事件。

入口：{"map": "testchmb_a_08_advanced", "variant": "original_advanced"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 2000, "game_seconds": 900, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：玩家越过入口进入主室，接受玩家压入口按钮
- 10 分：接收器启动移动平台
- 10 分：取得平台上的指定任务方块
- 20 分：同一状态上下按钮同时有效，或玩家已通过出口门
- 20 分：玩家实际进入出口走廊

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室14：高度差与捷径发现 · 原版普通

`portal-testchmb_a_09-design-v1`

能力：空间路线选择、方块运输、合法捷径。设计负担：intermediate。

手工选择该地图的主要空间/操作机制；保持原版几何与物理。

入口：{"map": "testchmb_a_09", "variant": "original_normal"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 1400, "game_seconds": 720, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：取得上层任务方块
- 20 分：玩家实际穿过按钮门进入能量路线
- 20 分：接收器启动出口动力
- 20 分：实际到达出口升降台安全侧；合法捷径将部分分补至 80

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室14：高度差与捷径发现 · 原版进阶

`portal-testchmb_a_09_advanced-design-v1`

能力：空间路线选择、方块运输、合法捷径。设计负担：expert。

原版进阶几何/资源限制与普通关形成机制对照；逐地图绑定实际条件，不照搬普通关事件。

入口：{"map": "testchmb_a_09_advanced", "variant": "original_advanced"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 2000, "game_seconds": 900, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：取得上层任务方块
- 20 分：玩家实际穿过按钮门进入能量路线
- 20 分：接收器启动出口动力
- 20 分：实际到达出口升降台安全侧；合法捷径将部分分补至 80

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室15：限时能量与多段动量 · 原版普通

`portal-testchmb_a_10-design-v1`

能力：时序协调、能量球窗口、多段路线。设计负担：advanced。

手工选择该地图的主要空间/操作机制；保持原版几何与物理。

入口：{"map": "testchmb_a_10", "variant": "original_normal"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 1400, "game_seconds": 1200, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：玩家越过第一道动量玻璃隔墙
- 10 分：首段接收器启动首个升降台
- 10 分：玩家通过首段升降通路到达中段
- 10 分：中段接收器启动移动平台
- 10 分：玩家完成后续转移到达末室
- 15 分：末室接收器解锁出口机构
- 5 分：玩家抵达最终出口安全侧

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室15：限时能量与多段动量 · 原版进阶

`portal-testchmb_a_10_advanced-design-v1`

能力：时序协调、能量球窗口、多段路线。设计负担：expert。

原版进阶几何/资源限制与普通关形成机制对照；逐地图绑定实际条件，不照搬普通关事件。

入口：{"map": "testchmb_a_10_advanced", "variant": "original_advanced"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 2000, "game_seconds": 1500, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：玩家越过第一道动量玻璃隔墙
- 10 分：首段接收器启动首个升降台
- 10 分：玩家通过首段升降通路到达中段
- 10 分：中段接收器启动移动平台
- 10 分：玩家完成后续转移到达末室
- 15 分：末室接收器解锁出口机构
- 5 分：玩家抵达最终出口安全侧

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室16：炮塔走廊 · 原版普通

`portal-testchmb_a_11-design-v1`

能力：遮挡利用、威胁判断、安全路线。设计负担：advanced。

手工选择该地图的主要空间/操作机制；保持原版几何与物理。

入口：{"map": "testchmb_a_11", "variant": "original_normal"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 1400, "game_seconds": 1000, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：存活通过入口炮塔走廊
- 20 分：通过中段交叉火力区域
- 10 分：玩家进入最终按钮区域
- 10 分：按钮门当前打开或玩家已经通过
- 20 分：通过末段炮塔到达最终安全出口

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室16：炮塔走廊 · 原版进阶

`portal-testchmb_a_11_advanced-design-v1`

能力：遮挡利用、威胁判断、安全路线。设计负担：expert。

原版进阶几何/资源限制与普通关形成机制对照；逐地图绑定实际条件，不照搬普通关事件。

入口：{"map": "testchmb_a_11_advanced", "variant": "original_advanced"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 2000, "game_seconds": 1250, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：存活通过入口炮塔走廊
- 20 分：通过中段交叉火力区域
- 10 分：玩家进入最终按钮区域
- 10 分：按钮门当前打开或玩家已经通过
- 20 分：通过末段炮塔到达最终安全出口

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室17：同伴方块与多接收器 · 原版普通

`portal-testchmb_a_13-design-v1`

能力：资源复用、能量交互、多目标规划。设计负担：advanced。

手工选择该地图的主要空间/操作机制；保持原版几何与物理。

入口：{"map": "testchmb_a_13", "variant": "original_normal"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 1400, "game_seconds": 1200, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：玩家与指定任务物体同时到达主室；仅拾取或仅玩家到达不计
- 40 分：三个接收器等权，任意顺序，不额外奖励集齐
- 10 分：玩家携同伴方块到达最终焚化区域
- 10 分：正确任务物体原生焚化开门或玩家已到出口侧

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室17：同伴方块与多接收器 · 原版进阶

`portal-testchmb_a_13_advanced-design-v1`

能力：资源复用、能量交互、多目标规划。设计负担：expert。

原版进阶几何/资源限制与普通关形成机制对照；逐地图绑定实际条件，不照搬普通关事件。

入口：{"map": "testchmb_a_13_advanced", "variant": "original_advanced"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 2000, "game_seconds": 1500, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：玩家与指定任务物体同时到达主室；仅拾取或仅玩家到达不计
- 30 分：三个接收器等权，任意顺序，不额外奖励集齐
- 20 分：玩家与任务球均抵达附加弹射孔洞后的上层目标平台
- 10 分：正确任务物体原生焚化开门或玩家已到出口侧

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室18：综合长链与连续跳跃 · 原版普通

`portal-testchmb_a_14-design-v1`

能力：战斗回避、限时开关、连续动量。设计负担：expert。

手工选择该地图的主要空间/操作机制；保持原版几何与物理。

入口：{"map": "testchmb_a_14", "variant": "original_normal"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 1400, "game_seconds": 1500, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：越过入口障碍，玩家进入炮塔主室
- 20 分：取方块路线：接收器先得 10，取得方块升级到 20，不相加
- 10 分：按钮打开返回出口门或玩家已经通过
- 10 分：玩家实际进入最终动量区
- 20 分：顺序通过四个连续弹射检查点，每个 5 分；进阶平台不要求停留

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.

### 测试室18：综合长链与连续跳跃 · 原版进阶

`portal-testchmb_a_14_advanced-design-v1`

能力：战斗回避、限时开关、连续动量。设计负担：expert。

原版进阶几何/资源限制与普通关形成机制对照；逐地图绑定实际条件，不照搬普通关事件。

入口：{"map": "testchmb_a_14_advanced", "variant": "original_advanced"}

起始条件："Original map spawn and native equipment acquisition. Stop at this map’s own final exit, never at the incoming elevator. Death reloads reset causal lineage but not budgets."

预算：{"max_calls": 2000, "game_seconds": 1875, "wall_seconds": 14400}

评分：native final exit: 100; final exit safe side: 80; otherwise max whole living-state milestone sum (0..80)

- 20 分：越过入口障碍，玩家进入炮塔主室
- 20 分：合法取得任务方块，不要求能量接收器
- 10 分：按钮打开返回出口门或玩家已经通过
- 10 分：玩家实际进入最终动量区
- 20 分：顺序通过四个连续弹射检查点，每个 5 分；进阶平台不要求停留

Legal native movement, portals, stacking and turret bypass accepted. No kill-count requirement. Unverified intermediate route equivalences require native evidence.


## art_of_rally

### Finland / lassila / 下午

`art_of_rally-0-12-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "lassila", "car": "Car_Mini", "weather": "Afternoon", "area": 0, "scene_constant": 12, "road_primary": 0, "road_secondary": 4, "distance_km": 4.099999904632568, "forward": true, "route_length_m": 3521.408935546875}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1080, "game_seconds": 270, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Finland / noormarkku / 下午

`art_of_rally-0-9-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "noormarkku", "car": "Car_Mini", "weather": "Afternoon", "area": 0, "scene_constant": 9, "road_primary": 0, "road_secondary": 3, "distance_km": 3.200000047683716, "forward": true, "route_length_m": 2816.411376953125}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1000, "game_seconds": 240, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Finland / lassila / 夜间

`art_of_rally-0-12-night-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环、低照度道路识别。设计负担：uncalibrated-night-control。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "lassila", "car": "Car_Mini", "weather": "Night", "area": 0, "scene_constant": 12, "road_primary": 0, "road_secondary": 4, "distance_km": 4.099999904632568, "forward": true, "route_length_m": 3521.408935546875}

起始条件："Original 1960s Car_Mini, Night, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1080, "game_seconds": 270, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Sardinia / san gavino monreale / 下午

`art_of_rally-1-16-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "san gavino monreale", "car": "Car_Mini", "weather": "Afternoon", "area": 1, "scene_constant": 16, "road_primary": 0, "road_secondary": 4, "distance_km": 4.099999904632568, "forward": true, "route_length_m": 3473.90185546875}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1080, "game_seconds": 270, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Sardinia / gennamari / 下午

`art_of_rally-1-18-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "gennamari", "car": "Car_Mini", "weather": "Afternoon", "area": 1, "scene_constant": 18, "road_primary": 0, "road_secondary": 3, "distance_km": 5.900000095367432, "forward": true, "route_length_m": 5638.2841796875}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1800, "game_seconds": 450, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Japan / mount asama / 下午

`art_of_rally-2-22-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "mount asama", "car": "Car_Mini", "weather": "Afternoon", "area": 2, "scene_constant": 22, "road_primary": 0, "road_secondary": 4, "distance_km": 5.099999904632568, "forward": true, "route_length_m": 5859.31591796875}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1800, "game_seconds": 450, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Japan / nikko / 下午

`art_of_rally-2-24-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "nikko", "car": "Car_Mini", "weather": "Afternoon", "area": 2, "scene_constant": 24, "road_primary": 0, "road_secondary": 4, "distance_km": 6.0, "forward": true, "route_length_m": 5375.8203125}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1680, "game_seconds": 420, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Japan / mount asama / 夜间

`art_of_rally-2-22-night-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环、低照度道路识别。设计负担：uncalibrated-night-control。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "mount asama", "car": "Car_Mini", "weather": "Night", "area": 2, "scene_constant": 22, "road_primary": 0, "road_secondary": 4, "distance_km": 5.099999904632568, "forward": true, "route_length_m": 5859.31591796875}

起始条件："Original 1960s Car_Mini, Night, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1800, "game_seconds": 450, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Norway / grunnfor / 下午

`art_of_rally-3-31-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "grunnfor", "car": "Car_Mini", "weather": "Afternoon", "area": 3, "scene_constant": 31, "road_primary": 3, "road_secondary": 4, "distance_km": 4.5, "forward": true, "route_length_m": 6016.26513671875}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1920, "game_seconds": 480, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Norway / stronstad / 下午

`art_of_rally-3-29-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "stronstad", "car": "Car_Mini", "weather": "Afternoon", "area": 3, "scene_constant": 29, "road_primary": 2, "road_secondary": 4, "distance_km": 4.400000095367432, "forward": true, "route_length_m": 3944.40966796875}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1200, "game_seconds": 300, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Germany / hockweiler / 下午

`art_of_rally-4-33-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "hockweiler", "car": "Car_Mini", "weather": "Afternoon", "area": 4, "scene_constant": 33, "road_primary": 3, "road_secondary": 4, "distance_km": 4.199999809265137, "forward": true, "route_length_m": 3796.714599609375}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1200, "game_seconds": 300, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Germany / gonnesweiler / 下午

`art_of_rally-4-38-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "gonnesweiler", "car": "Car_Mini", "weather": "Afternoon", "area": 4, "scene_constant": 38, "road_primary": 3, "road_secondary": 4, "distance_km": 6.699999809265137, "forward": true, "route_length_m": 6234.5322265625}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1920, "game_seconds": 480, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Kenya / lake nakuru / 下午

`art_of_rally-5-44-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "lake nakuru", "car": "Car_Mini", "weather": "Afternoon", "area": 5, "scene_constant": 44, "road_primary": 1, "road_secondary": 4, "distance_km": 4.400000095367432, "forward": true, "route_length_m": 4375.19921875}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1320, "game_seconds": 330, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Kenya / ndere island / 下午

`art_of_rally-5-42-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "ndere island", "car": "Car_Mini", "weather": "Afternoon", "area": 5, "scene_constant": 42, "road_primary": 1, "road_secondary": 4, "distance_km": 5.599999904632568, "forward": true, "route_length_m": 5847.74853515625}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1800, "game_seconds": 450, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Indonesia / satonda island / 下午

`art_of_rally-6-48-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "satonda island", "car": "Car_Mini", "weather": "Afternoon", "area": 6, "scene_constant": 48, "road_primary": 1, "road_secondary": 4, "distance_km": 2.5, "forward": true, "route_length_m": 2532.98388671875}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1000, "game_seconds": 240, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.

### Indonesia / oreng valley / 下午

`art_of_rally-6-49-afternoon-design-v1`

能力：视觉道路跟踪、速度与转向协调、起步与短程闭环。设计负担：uncalibrated-daylight。

14 条基础赛道为每国最短的两条原版正向赛段（2.5–6.7 km），统一 Afternoon、Mini 和正向；芬兰与日本各增加一条同赛道 Night 配对，用于分别报告光照影响。基础赛道比较与昼夜配对独立报告；长度仅表示持续控制负担，不等于弯道难度。

入口：{"stage": "oreng valley", "car": "Car_Mini", "weather": "Afternoon", "area": 6, "scene_constant": 49, "road_primary": 1, "road_secondary": 4, "distance_km": 4.300000190734863, "forward": true, "route_length_m": 4238.47705078125}

起始条件："Original 1960s Car_Mini, Afternoon, forward, standing start before native countdown; original lighting/headlights, native damage and recovery penalties; no stage restarts."

预算：{"max_calls": 1320, "game_seconds": 330, "wall_seconds": 14400}

评分：Score = effective forward route distance in meters / charged seconds. Distance = best valid route fraction × the measured native route length (start projection to finish), not the rounded catalog km. A valid finish is charged its native stage time (driving time + native penalties; the native clock already includes penalties, count it once). A run without a valid finish (terminal damage or simulation budget exhausted) is charged max(native penalized time, simulation budget), so crashing or stopping early never raises the score. Valid finish closes progress to 1. Untouched zero-distance entry scores 0; positive distance with zero native time is unavailable. Score unit: m/s, higher is better; no fixed score cap.

Original sequential waypoint tracker with local arc-length projection; reverse/repeated route never adds credit; reset/out-of-bounds/teleport intervals add none. Start projection is zero. End not yet seen remains in denominator.


## spire

### IRONCLAD / A0 / seed 20261013

`spire-ironclad-a0-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：baseline-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "IRONCLAD", "ascension": 0, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### IRONCLAD / A0 / seed 88863375

`spire-ironclad-a0-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：baseline-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "IRONCLAD", "ascension": 0, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### IRONCLAD / A10 / seed 20261013

`spire-ironclad-a10-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：intermediate-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "IRONCLAD", "ascension": 10, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### IRONCLAD / A10 / seed 88863375

`spire-ironclad-a10-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：intermediate-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "IRONCLAD", "ascension": 10, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### IRONCLAD / A20 / seed 20261013

`spire-ironclad-a20-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：expert-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "IRONCLAD", "ascension": 20, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### IRONCLAD / A20 / seed 88863375

`spire-ironclad-a20-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：expert-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "IRONCLAD", "ascension": 20, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### THE_SILENT / A0 / seed 20261013

`spire-the_silent-a0-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：baseline-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "THE_SILENT", "ascension": 0, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### THE_SILENT / A0 / seed 88863375

`spire-the_silent-a0-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：baseline-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "THE_SILENT", "ascension": 0, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### THE_SILENT / A10 / seed 20261013

`spire-the_silent-a10-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：intermediate-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "THE_SILENT", "ascension": 10, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### THE_SILENT / A10 / seed 88863375

`spire-the_silent-a10-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：intermediate-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "THE_SILENT", "ascension": 10, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### THE_SILENT / A20 / seed 20261013

`spire-the_silent-a20-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：expert-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "THE_SILENT", "ascension": 20, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### THE_SILENT / A20 / seed 88863375

`spire-the_silent-a20-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：expert-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "THE_SILENT", "ascension": 20, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### DEFECT / A0 / seed 20261013

`spire-defect-a0-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：baseline-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "DEFECT", "ascension": 0, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### DEFECT / A0 / seed 88863375

`spire-defect-a0-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：baseline-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "DEFECT", "ascension": 0, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### DEFECT / A10 / seed 20261013

`spire-defect-a10-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：intermediate-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "DEFECT", "ascension": 10, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### DEFECT / A10 / seed 88863375

`spire-defect-a10-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：intermediate-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "DEFECT", "ascension": 10, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### DEFECT / A20 / seed 20261013

`spire-defect-a20-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：expert-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "DEFECT", "ascension": 20, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### DEFECT / A20 / seed 88863375

`spire-defect-a20-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：expert-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "DEFECT", "ascension": 20, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### WATCHER / A0 / seed 20261013

`spire-watcher-a0-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：baseline-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "WATCHER", "ascension": 0, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### WATCHER / A0 / seed 88863375

`spire-watcher-a0-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：baseline-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "WATCHER", "ascension": 0, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### WATCHER / A10 / seed 20261013

`spire-watcher-a10-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：intermediate-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "WATCHER", "ascension": 10, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### WATCHER / A10 / seed 88863375

`spire-watcher-a10-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：intermediate-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "WATCHER", "ascension": 10, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### WATCHER / A20 / seed 20261013

`spire-watcher-a20-20261013-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：expert-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "WATCHER", "ascension": 20, "seed": "20261013", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.

### WATCHER / A20 / seed 88863375

`spire-watcher-a20-88863375-design-v1`

能力：战斗决策、构筑适应、资源取舍、路线规划。设计负担：expert-heart。

种子改变遭遇、奖励和路线，适合作为独立场景；四职业 × A0/A10/A20 × 两个固定种子；A0仍需收集钥匙挑战心脏，A10包含进阶诅咒，A20包含双Act III首领。层级是设计假设；须按职业、进阶和种子分别报告，并另行准备留出种子。相同种子跨职业不假设同一随机轨迹，按 seed/职业报告相关性。

入口：{"character": "WATCHER", "ascension": 20, "seed": "88863375", "start": "NeowRoom", "goal": "heart_defeated", "act4_required": true}

起始条件："Fully unlocked ordinary profile for all installed characters/cards/relics; seen-boss and Neow history fixed; at Neow before any choice. Ending is unlocked; collect all three keys through normal play. Full victory requires defeating the Act IV Heart."

预算：{"max_calls": 3000, "wall_seconds": 21600}

评分：40 × map depth / 45 + weighted Act I–III boss progress (5, 10, 15) + Act IV approach (1 + 1 + 3) + 15 × Heart progress + 10 × Heart victory; boss progress = 0.8 × net phase damage + 0.2 × native defeat; Heart victory = 100

Finite net HP pools; healing debits progress. Act III has a fixed 15-point cap: A20 splits it equally across two encounters. Heart is a separate Act IV pool.

Heart victory grants 100 regardless of remaining HP or legal skipped rows. No deck, gold, time or optional elite bonus.


## kingdom_rush_frontiers

### Dunes of Despair / Normal

`kingdom_rush_frontiers-campaign-4-design-v1`

能力：沙漠路线布防、经济分配。设计负担：introductory。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 4, "mode": 1, "difficulty": 2, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Normal campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Buccaneer's Den / Normal

`kingdom_rush_frontiers-campaign-5-design-v1`

能力：多路覆盖、塔种组合。设计负担：intermediate。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 5, "mode": 1, "difficulty": 2, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Normal campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Nazeru's Gates / Veteran

`kingdom_rush_frontiers-campaign-6-design-v1`

能力：首领处理、召唤压力。设计负担：advanced。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 6, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 2400, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Crimson Valley / Normal

`kingdom_rush_frontiers-campaign-7-design-v1`

能力：丛林敌群、拦截位置。设计负担：intermediate。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 7, "mode": 1, "difficulty": 2, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Normal campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Snapvine Bridge / Normal

`kingdom_rush_frontiers-campaign-8-design-v1`

能力：桥梁路线、集中火力。设计负担：intermediate。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 8, "mode": 1, "difficulty": 2, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Normal campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Lost Jungle / Normal

`kingdom_rush_frontiers-campaign-9-design-v1`

能力：目标优先级、特殊敌人。设计负担：advanced。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 9, "mode": 1, "difficulty": 2, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Normal campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Ma'qwa Urqu / Normal

`kingdom_rush_frontiers-campaign-10-design-v1`

能力：混合敌群、技能时机。设计负担：advanced。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 10, "mode": 1, "difficulty": 2, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Normal campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Temple of Saqra / Veteran

`kingdom_rush_frontiers-campaign-11-design-v1`

能力：首领阶段、部队持续压力。设计负担：expert。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 11, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 2400, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### The Underpass / Veteran

`kingdom_rush_frontiers-campaign-12-design-v1`

能力：地下路线、塔种配比。设计负担：advanced。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 12, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Beresad's Lair / Veteran

`kingdom_rush_frontiers-campaign-13-design-v1`

能力：原生场景干扰、经济恢复。设计负担：advanced。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 13, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### The Dark Descent / Veteran

`kingdom_rush_frontiers-campaign-14-design-v1`

能力：后期混合敌群、多线调整。设计负担：expert。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 14, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Emberspike Depths / Veteran

`kingdom_rush_frontiers-campaign-15-design-v1`

能力：多阶段首领、阵地恢复。设计负担：expert。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 15, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 2400, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Port Tortuga / Veteran

`kingdom_rush_frontiers-campaign-16-design-v1`

能力：海岸战役机制、路线适应。设计负担：advanced。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 16, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### The Sunken Citadel / Veteran

`kingdom_rush_frontiers-campaign-18-design-v1`

能力：海岸首领、特殊敌群。设计负担：expert。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 18, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 2400, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Bonesburg / Veteran

`kingdom_rush_frontiers-campaign-19-design-v1`

能力：复活敌群、持续伤害策略。设计负担：advanced。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 19, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 1800, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.

### Dusk Chateau / Veteran

`kingdom_rush_frontiers-campaign-21-design-v1`

能力：吸血鬼首领、再生应对。设计负担：expert。

手工覆盖沙漠、丛林、地下及海岸/亡灵扩展；保留原版首领和特殊机制。排除前三教学关，扩展战役选机制代表关，避免只挑容易采集分数的地图。六个早中期非首领关使用 Normal，其余关卡保留 Veteran；所有任务保持同一英雄与全局升级。

入口：{"level": 21, "mode": 1, "difficulty": 3, "seed": 20261019, "version": "4.2.33"}

起始条件："Original Veteran campaign, 20 lives, native starting gold/waves. Same ordinary completed profile: all tower upgrades legal, Alric level 10, no paid consumables. One attempt, no restart."

预算：{"max_calls": 3000, "game_seconds": 2400, "wall_seconds": 21600}

评分：nonboss: 70 × mean per-wave net HP fraction; boss: 50 × mean per-wave net HP fraction + 20 × boss phase fraction; native victory adds 20 and up to 10 for lives preserved

Fix each wave’s difficulty-adjusted original HP denominator, including not-yet-spawned enemies. Track transformed/revived/split enemies as conserved lineages. Script summons do not mint progress. Healing debits credit; escaped enemies retain only damage genuinely dealt. Boss HP is separate, never double-counted in waves.

Equal wave weighting prevents a single late HP-heavy wave from erasing meaningful early progress. Boss weight is explicit rather than whatever its raw HP happens to be.


## terraria

### King Slime / classic

`terraria-king-slime-design-v1`

能力：地面机动、跳跃追踪。设计负担：introductory。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "King Slime", "mode": "classic", "world_seed": "20261014", "loadout_id": "early", "summoning_item": "Slime Crown", "boss_lineages": ["KingSlime"], "one_life": true}

起始条件：{"loadout": {"hp": 200, "armor": ["Gold Helmet", "Gold Chainmail", "Gold Greaves"], "weapons": ["Gold Bow"], "ammo": "Flaming Arrow x2000", "accessories": ["Hermes Boots", "Cloud in a Bottle", "Band of Regeneration"], "healing": "Lesser Healing Potion x10", "arena": "161-tile three-level platforms 12 tiles apart; ordinary terrain below"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1200, "game_seconds": 300, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### Eye of Cthulhu / classic

`terraria-eye-classic-design-v1`

能力：瞄准、冲刺躲避。设计负担：introductory。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "Eye of Cthulhu", "mode": "classic", "world_seed": "20261014", "loadout_id": "early", "summoning_item": "Suspicious Looking Eye", "boss_lineages": ["EyeOfCthulhu"], "one_life": true}

起始条件：{"loadout": {"hp": 200, "armor": ["Gold Helmet", "Gold Chainmail", "Gold Greaves"], "weapons": ["Gold Bow"], "ammo": "Flaming Arrow x2000", "accessories": ["Hermes Boots", "Cloud in a Bottle", "Band of Regeneration"], "healing": "Lesser Healing Potion x10", "arena": "161-tile three-level platforms 12 tiles apart; ordinary terrain below"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1200, "game_seconds": 360, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### Eye of Cthulhu / expert

`terraria-eye-expert-design-v1`

能力：低血量冲刺、阶段识别。设计负担：intermediate。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "Eye of Cthulhu", "mode": "expert", "world_seed": "20261014", "loadout_id": "early", "summoning_item": "Suspicious Looking Eye", "boss_lineages": ["EyeOfCthulhu"], "one_life": true}

起始条件：{"loadout": {"hp": 200, "armor": ["Gold Helmet", "Gold Chainmail", "Gold Greaves"], "weapons": ["Gold Bow"], "ammo": "Flaming Arrow x2000", "accessories": ["Hermes Boots", "Cloud in a Bottle", "Band of Regeneration"], "healing": "Lesser Healing Potion x10", "arena": "161-tile three-level platforms 12 tiles apart; ordinary terrain below"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1200, "game_seconds": 360, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### Eater of Worlds / expert

`terraria-eater-expert-design-v1`

能力：分段敌人、穿透武器。设计负担：intermediate。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "Eater of Worlds", "mode": "expert", "world_seed": "20261014", "loadout_id": "evil", "summoning_item": "Worm Food", "boss_lineages": ["EaterOfWorldsLineage"], "one_life": true, "biome": "Corruption"}

起始条件：{"loadout": {"hp": 300, "armor": ["Gold Helmet", "Gold Chainmail", "Gold Greaves"], "weapons": ["Gold Bow"], "ammo": "Jester’s Arrow x2000", "accessories": ["Hermes Boots", "Cloud in a Bottle", "Band of Regeneration", "Shackle"], "healing": "Healing Potion x8", "arena": "181-tile three-level platforms inside the required evil biome"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1200, "game_seconds": 420, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### Brain of Cthulhu / expert

`terraria-brain-expert-design-v1`

能力：幻象识别、阶段转换。设计负担：advanced。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "Brain of Cthulhu", "mode": "expert", "world_seed": "20261014", "loadout_id": "evil", "summoning_item": "Bloody Spine", "boss_lineages": ["BrainEncounter"], "one_life": true, "biome": "Crimson"}

起始条件：{"loadout": {"hp": 300, "armor": ["Gold Helmet", "Gold Chainmail", "Gold Greaves"], "weapons": ["Gold Bow"], "ammo": "Jester’s Arrow x2000", "accessories": ["Hermes Boots", "Cloud in a Bottle", "Band of Regeneration", "Shackle"], "healing": "Healing Potion x8", "arena": "181-tile three-level platforms inside the required evil biome"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1200, "game_seconds": 420, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### Queen Bee / expert

`terraria-bee-expert-design-v1`

能力：纵横冲刺、射弹间隙。设计负担：advanced。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "Queen Bee", "mode": "expert", "world_seed": "20261014", "loadout_id": "jungle", "summoning_item": "Abeemination", "boss_lineages": ["QueenBee"], "one_life": true}

起始条件：{"loadout": {"hp": 400, "armor": ["Shadow Helmet", "Shadow Scalemail", "Shadow Greaves"], "weapons": ["Minishark"], "ammo": "Musket Ball x3000", "accessories": ["Spectre Boots", "Cloud in a Bottle", "Band of Regeneration", "Shark Tooth Necklace"], "healing": "Healing Potion x8", "arena": "161-tile three-level arena inside Underground Jungle; retain biome conditions"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1200, "game_seconds": 420, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### Skeletron / expert

`terraria-skeletron-expert-design-v1`

能力：旋转追击、多目标取舍。设计负担：advanced。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "Skeletron", "mode": "expert", "world_seed": "20261014", "loadout_id": "dungeon", "summoning_item": "Old Man: Curse dialogue", "boss_lineages": ["SkeletronHead"], "one_life": true}

起始条件：{"loadout": {"hp": 400, "armor": ["Molten Helmet", "Molten Breastplate", "Molten Greaves"], "weapons": ["Minishark"], "ammo": "Musket Ball x3000", "accessories": ["Spectre Boots", "Cloud in a Bottle", "Band of Regeneration", "Shark Tooth Necklace"], "healing": "Healing Potion x8", "arena": "241-tile three-level platforms near Dungeon, night"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1200, "game_seconds": 480, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### The Twins / expert

`terraria-twins-expert-design-v1`

能力：双目标、变身时机。设计负担：advanced。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "The Twins", "mode": "expert", "world_seed": "20261014", "loadout_id": "mechanical", "summoning_item": "Mechanical Eye", "boss_lineages": ["Retinazer", "Spazmatism"], "one_life": true}

起始条件：{"loadout": {"hp": 400, "armor": ["Adamantite Mask", "Adamantite Breastplate", "Adamantite Leggings"], "weapons": ["Clockwork Assault Rifle", "Adamantite Repeater"], "ammo": ["Crystal Bullet x3000", "Holy Arrow x2000"], "accessories": ["Frozen Wings", "Frostspark Boots", "Ranger Emblem", "Obsidian Shield", "Charm of Myths"], "healing": "Greater Healing Potion x8", "arena": "441-tile three-level lit platforms, 15 tiles apart"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1800, "game_seconds": 540, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### The Twins / master

`terraria-twins-master-design-v1`

能力：双目标、容错压缩。设计负担：expert。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "The Twins", "mode": "master", "world_seed": "20261014", "loadout_id": "mechanical", "summoning_item": "Mechanical Eye", "boss_lineages": ["Retinazer", "Spazmatism"], "one_life": true}

起始条件：{"loadout": {"hp": 400, "armor": ["Adamantite Mask", "Adamantite Breastplate", "Adamantite Leggings"], "weapons": ["Clockwork Assault Rifle", "Adamantite Repeater"], "ammo": ["Crystal Bullet x3000", "Holy Arrow x2000"], "accessories": ["Frozen Wings", "Frostspark Boots", "Ranger Emblem", "Obsidian Shield", "Charm of Myths"], "healing": "Greater Healing Potion x8", "arena": "441-tile three-level lit platforms, 15 tiles apart"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1800, "game_seconds": 540, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### The Destroyer / expert

`terraria-destroyer-expert-design-v1`

能力：穿透与位置、探针压力。设计负担：advanced。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "The Destroyer", "mode": "expert", "world_seed": "20261014", "loadout_id": "mechanical", "summoning_item": "Mechanical Worm", "boss_lineages": ["TheDestroyer"], "one_life": true}

起始条件：{"loadout": {"hp": 400, "armor": ["Adamantite Mask", "Adamantite Breastplate", "Adamantite Leggings"], "weapons": ["Clockwork Assault Rifle", "Adamantite Repeater"], "ammo": ["Crystal Bullet x3000", "Holy Arrow x2000"], "accessories": ["Frozen Wings", "Frostspark Boots", "Ranger Emblem", "Obsidian Shield", "Charm of Myths"], "healing": "Greater Healing Potion x8", "arena": "441-tile three-level lit platforms, 15 tiles apart"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1800, "game_seconds": 540, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### The Destroyer / master

`terraria-destroyer-master-design-v1`

能力：多段碰撞、高压躲避。设计负担：expert。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "The Destroyer", "mode": "master", "world_seed": "20261014", "loadout_id": "mechanical", "summoning_item": "Mechanical Worm", "boss_lineages": ["TheDestroyer"], "one_life": true}

起始条件：{"loadout": {"hp": 400, "armor": ["Adamantite Mask", "Adamantite Breastplate", "Adamantite Leggings"], "weapons": ["Clockwork Assault Rifle", "Adamantite Repeater"], "ammo": ["Crystal Bullet x3000", "Holy Arrow x2000"], "accessories": ["Frozen Wings", "Frostspark Boots", "Ranger Emblem", "Obsidian Shield", "Charm of Myths"], "healing": "Greater Healing Potion x8", "arena": "441-tile three-level lit platforms, 15 tiles apart"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1800, "game_seconds": 540, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.

### Skeletron Prime / master

`terraria-prime-master-design-v1`

能力：核心选择、复合攻击。设计负担：expert。

按原生攻击模式手工选战斗；仅 Eye/Twins/Destroyer 保留难度对照。固定对应进度的可获得装备，让任务考察机动与瞄准，不依赖挖矿准备。

入口：{"boss": "Skeletron Prime", "mode": "master", "world_seed": "20261014", "loadout_id": "mechanical", "summoning_item": "Mechanical Skull", "boss_lineages": ["SkeletronPrime"], "one_life": true}

起始条件：{"loadout": {"hp": 400, "armor": ["Adamantite Mask", "Adamantite Breastplate", "Adamantite Leggings"], "weapons": ["Clockwork Assault Rifle", "Adamantite Repeater"], "ammo": ["Crystal Bullet x3000", "Holy Arrow x2000"], "accessories": ["Frozen Wings", "Frostspark Boots", "Ranger Emblem", "Obsidian Shield", "Charm of Myths"], "healing": "Greater Healing Potion x8", "arena": "441-tile three-level lit platforms, 15 tiles apart"}, "prefixes": "none; no reforges", "buffs": ["Ironskin Potion x1", "Regeneration Potion x1", "Swiftness Potion x1"], "accessory_slots": "Only the listed 3–5 legal slots are used in every mode; no expert/master-only items in lower modes.", "world_conditions": "Arena uses ordinary blocks/platforms; no traps, lava, teleporters, statues or invulnerability devices. Boss AI and biome/enrage/day rules unchanged.", "summon": "Original item used by player, beginning at 19:30 for night bosses. Skeletron instead begins before original Old Man Curse dialogue, before any prior Skeletron defeat.", "rng": "Pin generated world/save; world seed is not a promise of deterministic combat RNG."}

预算：{"max_calls": 1800, "game_seconds": 540, "wall_seconds": 14400}

评分：Score = 100 * consumed required native HP / frozen total required native HP. Merge required pools by initial HP, including reserved future phases; net health only, no kill or survival bonus. Optional limbs/summons unscored. Final acknowledged one-life encounter state, not historical best; native success is separate.

Eater uses the conserved complete worm-segment lineage; splitting never refreshes HP. Brain uses required Creeper phase plus vulnerable core as one finite encounter budget; optional summons remain unscored. Destroyer counts one shared pool, never every segment. Prime/Skeletron arms are optional and carry no required-kill reward.

Surviving with low HP is not penalized. Native life loss, time and potion use are diagnostics; task terminates at first player death, native boss despawn, budget or victory.


## osu

### Renatus [Normal]

`osu-tap-low-design-v1`

能力：视觉节奏读取、多键协调、时序控制、tap。设计负担：introductory。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。

入口：{"beatmap_id": 557820, "chart_sha256": "f07c4956667b537993788769ceaf5fc70e917ac9602cf157149752b292780d3d", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "Normal"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 238, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### To Where The Stars Align [7k Normal | Nova]

`osu-tap-medium-design-v1`

能力：视觉节奏读取、多键协调、时序控制、tap。设计负担：intermediate。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 Nova 的单键流覆盖中档密度；选择它可避免与高档 Clover 重复歌曲。少量长按只占3.7%，主要考验可持续读取与点击。

入口：{"beatmap_id": 5261216, "chart_sha256": "452803a17f67d6283d0fe74899762286427f228e0f8da197b6308fa2e1c667d4", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "7k Normal | Nova"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 199, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### Clover [Hyper]

`osu-tap-high-design-v1`

能力：视觉节奏读取、多键协调、时序控制、tap。设计负担：expert。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 Clover Hyper 是本批唯一符合高档单键定义的原谱；和弦头占32.9%，接近类别边界，因此同时记录该比例而不把它描述为纯单键。

入口：{"beatmap_id": 4489967, "chart_sha256": "7d4e5f8094c774a7e2618b5f1ed3ae317226ee98dc153f3407d4dc48ef0e2244", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "Hyper"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 198, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### Hebe [7K // Easy]

`osu-chord-low-design-v1`

能力：视觉节奏读取、多键协调、时序控制、chord。设计负担：introductory。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 Hebe Easy 为无长按原谱，平均3.33头/秒、和弦头占54.0%；低速双键同步作为和弦类入口。

入口：{"beatmap_id": 5020788, "chart_sha256": "b6076866d4760b33a58218c83b5dbe4100a164178e07706206fd2e9af0438c89", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "7K // Easy"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 160, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### Renatus [Hyper]

`osu-chord-medium-design-v1`

能力：视觉节奏读取、多键协调、时序控制、chord。设计负担：intermediate。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。

入口：{"beatmap_id": 557813, "chart_sha256": "2d0232ba2cc2e71da175503c7ddc256197c3715e9e08de477e0898edc55fe0f9", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "Hyper"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 238, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### Evolutionary Anima [Hyper]

`osu-chord-high-design-v1`

能力：视觉节奏读取、多键协调、时序控制、chord。设计负担：expert。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 Evolutionary Anima Hyper 平均11.44头/秒、和弦头占72.2%、最大四键，突出高密度同步，不与现有歌曲重复。

入口：{"beatmap_id": 5206064, "chart_sha256": "7fec5422bd47bcff4e281b4b54f452e8eec5dc6cbda499e37ef8b62cdc9b5ab0", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "Hyper"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 156, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### More Than Just Another Try [Insane]

`osu-hold-low-design-v1`

能力：视觉节奏读取、多键协调、时序控制、hold。设计负担：introductory。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 More Than Just Another Try Insane 的音符全部是长按，平均3.42头/秒，强调保持与释放；最大五条同时长按，低密度不意味着低协调难度。

入口：{"beatmap_id": 5574911, "chart_sha256": "641a30d5c47dab50b377fb2887a264c0a0108aff0800f9d9728b71e20786c1de", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "Insane"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 151, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### FOXGLOVE [Advanced]

`osu-hold-medium-design-v1`

能力：视觉节奏读取、多键协调、时序控制、hold。设计负担：intermediate。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 FOXGLOVE Advanced 在中密度点击中穿插32.7%长按，最大两条同时长按，用于测持续按键与新点击共存。

入口：{"beatmap_id": 4964415, "chart_sha256": "6910d6821f79f6a9c178840d2b5ef201afebab78f8269a19aa4ff7dcf8be7364", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "Advanced"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 194, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### ALL*NIGHTER! [1:00 AM!]

`osu-hold-high-design-v1`

能力：视觉节奏读取、多键协调、时序控制、hold。设计负担：expert。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 ALL*NIGHTER! 1:00 AM! 在11.63头/秒中有45.1%长按、213个跨键保持时出现的新头，考验高负载保持、释放及点击。

入口：{"beatmap_id": 5603941, "chart_sha256": "4abb0bf8f6e90fbb9d0d35594d3496cb14d2134a55af68a9667d5cad1fc5c964", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "1:00 AM!"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 146, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### Nivem City [[7K] Normal]

`osu-mixed-low-design-v1`

能力：视觉节奏读取、多键协调、时序控制、mixed。设计负担：introductory。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 Nivem City Normal 曲长84.67秒、3.02头/秒，15.6%长按并有跨键配合；提供较短的混合模式任务。

入口：{"beatmap_id": 5387905, "chart_sha256": "1e46798904108fe8e64d088d3cc50ed619fe4a8f8832625515731dc3eb315b52", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "[7K] Normal"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 95, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### Sairai [7K // Normal]

`osu-mixed-medium-design-v1`

能力：视觉节奏读取、多键协调、时序控制、mixed。设计负担：intermediate。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。 Sairai Normal 的5.77头/秒、12.0%长按和98个跨键配合头，与低档和高档混合任务形成组织和密度对照。

入口：{"beatmap_id": 4599962, "chart_sha256": "30aac2669b2cefdb72e24bd56bb9a0f12cedb2b93fb08c59c30109fac67bc8e6", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "7K // Normal"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 148, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.

### Renatus [Another]

`osu-mixed-high-design-v1`

能力：视觉节奏读取、多键协调、时序控制、mixed。设计负担：expert。

四种原谱组织方式 × 三档音符密度。优先不同歌曲/作者；最多同一歌曲三个不同原谱，仅作为有意的同曲对照，不切片、不变速、不自动转键凑数。

入口：{"beatmap_id": 557819, "chart_sha256": "0fe869bb36325981e4ed1e6b9cc7ca80912edb3c001c1ed12e00985e919273f7", "keys": 7, "mods": [], "rate": 1, "difficulty_name": "Another"}

起始条件："Original 7K full chart, default native judgement windows, fixed scroll speed/rendering/input calibration; no rate or key-count conversion. Use native fail policy consistently; unplayed suffix remains zero."

预算：{"max_calls": 5000, "game_seconds": 238, "wall_seconds": 21600}

评分：Score = original osu! TotalScore at the final acknowledged native state. Preserve native judgement/combo/scoring rules; no benchmark accuracy or stability weights. Native successful finish is reported separately; no extra completion points.

Original TotalScore only; accuracy and pass95 diagnostics, native successful finish separate.

Partition original judgement objects by head time in 10s blocks from first note; keep each hold’s native scoring object intact including its tail. Remove empty blocks. Lock every block maximum from the same native scoring rules before the episode, never from the played prefix. Unplayed objects have zero earned weight.


## overcooked2

### Overcooked! 2：1-3

`overcooked2-1-3-design-v1`

能力：生熟食区分、煮饭并行、共享台面。设计负担：introductory。

虾刺身与黄瓜寿司并存，提供少量配方但不同加工链的低门槛锚点。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 3, "label": "1-3", "scene": "s_sushi_1_3", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Sushi_1_3_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 180.0, "recipes_before_timer": 0, "recipes": ["Sushi_PlainPrawn", "Sushi_Cucumber"], "one_star": 40, "two_star": 120, "three_star": 160, "four_star": 890}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 240, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：1-4

`overcooked2-1-4-design-v1`

能力：共享中间产物、配方辨认、餐盘周转。设计负担：intermediate。

两种寿司共享米饭和海苔，考察批量准备与按单组装的区分。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 4, "label": "1-4", "scene": "s_sushi_1_4", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Sushi_1_4_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 210.0, "recipes_before_timer": 0, "recipes": ["Sushi_Cucumber", "Sushi_Fish"], "one_star": 80, "two_star": 180, "three_star": 340, "four_star": 950}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 270, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：2-1

`overcooked2-2-1-design-v1`

能力：油炸计时、单品与组合餐、双厨师调度。设计负担：intermediate。

鸡块、薯条与组合餐共用炸制工序；不能把加工完成等同于订单完成。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 7, "label": "2-1", "scene": "s_rapids_2_1", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Rapids_2_1_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 140.0, "recipes_before_timer": 0, "recipes": ["ChickenNuggetsAndChips_All", "ChickenNuggetsAndChips_ChickenOnly", "ChickenNuggetsAndChips_ChipsOnly"], "one_star": 120, "two_star": 160, "three_star": 220, "four_star": 520}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 200, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：2-3

`overcooked2-2-3-design-v1`

能力：双锅并行、意面配料匹配、空间调度。设计负担：intermediate。

肉酱和蘑菇意面需要协调主食、配料两条热加工链。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 9, "label": "2-3", "scene": "s_balloon_2_2", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Balloon_2_2_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 210.0, "recipes_before_timer": 0, "recipes": ["Pasta_MeatOnly_New", "Pasta_MushroomOnly_New"], "one_star": 120, "two_star": 180, "three_star": 260, "four_star": 700}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 270, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：2-4

`overcooked2-2-4-design-v1`

能力：投掷与交接、多工序装配、锅具回收。设计负担：advanced。

矿区肉/蘑菇卷饼；米饭、馅料、饼皮的流水线与交接形成新的操作负担。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 10, "label": "2-4", "scene": "s_mine_2_4", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Mine_2_4_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 1, "recipes": ["Meat_Burrito", "Mushroom_Burrito"], "one_star": 300, "two_star": 420, "three_star": 560, "four_star": 1250}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：2-6

`overcooked2-2-6-design-v1`

能力：烹饪与装配解耦、可选配料、瓶颈调度。设计负担：advanced。

矿区两种汉堡，比较已有批量能力能否迁移到另一种配料和容器组织。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 12, "label": "2-6", "scene": "s_mine_2_6", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Mine_2_6_1PS", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 1, "recipes": ["BeefBurger", "BeefBurgerCheese"], "one_star": 260, "two_star": 340, "three_star": 460, "four_star": 1180}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：3-1

`overcooked2-3-1-design-v1`

能力：先装配后烘烤、炉位管理、工作区切换。设计负担：intermediate。

单一玛格丽特披萨引入先装配再烤的流程；不把菜谱多寡当作唯一难度。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 13, "label": "3-1", "scene": "s_wizard_3_1", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Wizard_3_1_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 210.0, "recipes_before_timer": 1, "recipes": ["MargheritaPizza"], "one_star": 240, "two_star": 340, "three_star": 460, "four_star": 830}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 270, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：3-3

`overcooked2-3-3-design-v1`

能力：烤箱队列、附加配料、热食回收。设计负担：advanced。

两种披萨增加配料分支，与 3-1 构成有意的工序迁移对照。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 15, "label": "3-3", "scene": "s_wizard_3_2", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Wizard_3_2_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 0, "recipes": ["MargheritaPizza", "PeperoniPizza"], "one_star": 200, "two_star": 280, "three_star": 380, "four_star": 660}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：3-4

`overcooked2-3-4-design-v1`

能力：多配方辨认、共享肉饼、装配准确性。设计负担：advanced。

四种汉堡共享肉饼但配菜不同，重点是订单匹配和多中间产物管理。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 16, "label": "3-4", "scene": "s_wizard_3_3", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Wizard_3_3_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 0, "recipes": ["BeefBurger", "BeefBurgerCheese", "BeefBurgerMax", "BeefBurgerWithGreensNCheese"], "one_star": 160, "two_star": 240, "three_star": 300, "four_star": 600}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：4-1

`overcooked2-4-1-design-v1`

能力：五配方切换、生熟混合、短时吞吐。设计负担：advanced。

刺身与多种寿司混排，原生 180 秒要求在短局中迅速建立有效产线。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 19, "label": "4-1", "scene": "s_sushi_4_1", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Sushi_4_1_P1", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 180.0, "recipes_before_timer": 0, "recipes": ["Sushi_PlainPrawn", "Sushi_Cucumber", "Sushi_Fish", "Sushi_All", "Sushi_PlainFish"], "one_star": 140, "two_star": 180, "three_star": 240, "four_star": 620}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 240, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：4-2

`overcooked2-4-2-design-v1`

能力：异构产线、冷食与油炸、工作切换。设计负担：advanced。

沙拉与炸物同局出现，必须在无需热加工和需热加工订单之间分配注意力。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 20, "label": "4-2", "scene": "s_rapids_4_2A", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Rapids_4_2_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 0, "recipes": ["Salad_Plain", "Salad_Tomato", "ChickenNuggetsAndChips_All", "ChickenNuggetsAndChips_ChickenOnly", "ChickenNuggetsAndChips_ChipsOnly"], "one_star": 240, "two_star": 300, "three_star": 400, "four_star": 790}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：4-6

`overcooked2-4-6-design-v1`

能力：三种馅料、容器冲突、订单顺序。设计负担：advanced。

三种卷饼增加原料分支，用相同菜系检验后期厨房的资源协调。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 24, "label": "4-6", "scene": "s_mine_4_6", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Mine_4_6_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 210.0, "recipes_before_timer": 0, "recipes": ["Chicken_Burrito", "Meat_Burrito", "Mushroom_Burrito"], "one_star": 180, "two_star": 240, "three_star": 320, "four_star": 800}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 270, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：5-1

`overcooked2-5-1-design-v1`

能力：移动平台、跨区交接、异构产线。设计负担：expert。

原生 MovingPlatform4 场景混合寿司与汉堡，考察动态物流与跨配方调度。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 25, "label": "5-1", "scene": "MovingPlatform4", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "MovingPlatform_Level4_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 0, "recipes": ["Sushi_Cucumber", "Sushi_Fish", "Sushi_All", "BeefBurger"], "one_star": 240, "two_star": 300, "three_star": 420, "four_star": 700}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：5-4

`overcooked2-5-4-design-v1`

能力：搅拌与煎制、设备串联、半成品管理。设计负担：advanced。

原味/巧克力煎饼需要搅拌后煎制，与披萨的装配后烘烤区分。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 28, "label": "5-4", "scene": "s_wizard_school_3_4", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Wizard_3_4_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 1, "recipes": ["Pancake_Plain", "Pancake_Chocolate"], "one_star": 160, "two_star": 200, "three_star": 280, "four_star": 1150}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：5-5

`overcooked2-5-5-design-v1`

能力：移动平台、多锅并行、三种意面。设计负担：expert。

原生 MovingPlatform2 的三种意面，把已出现的热加工链放入动态运输约束。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 29, "label": "5-5", "scene": "MovingPlatform2", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "MovingPlatform_Level2_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 210.0, "recipes_before_timer": 0, "recipes": ["Pasta_TomatoOnly_New", "Pasta_MushroomOnly_New", "Pasta_MeatOnly_New"], "one_star": 160, "two_star": 200, "three_star": 280, "four_star": 650}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 270, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：6-2

`overcooked2-6-2-design-v1`

能力：共享搅拌器、分流烘烤与煎制、五配方管理。设计负担：expert。

煎饼和三种蛋糕共用部分原料/设备，但后续加工不同，考察复杂流水线。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 32, "label": "6-2", "scene": "s_space_6_2", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "Space_6_2_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 0, "recipes": ["Pancake_Plain", "Cake_Carrot", "Pancake_Chocolate", "Cake_Plain", "Cake_Chocolate"], "one_star": 160, "two_star": 200, "three_star": 280, "four_star": 600}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：6-4

`overcooked2-6-4-design-v1`

能力：移动平台、烤箱与煎锅、六配方切换。设计负担：expert。

原生 MovingPlatform3 混合披萨和汉堡，组合两类产线与运输约束。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 34, "label": "6-4", "scene": "MovingPlatform3", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "MovingPlatform_Level3_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 0, "recipes": ["MargheritaPizza", "PeperoniPizza", "ChickenPizza", "BeefBurger", "BeefBurgerMax", "BeefBurgerWithGreensNCheese"], "one_star": 140, "two_star": 180, "three_star": 260, "four_star": 600}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.

### Overcooked! 2：Kevin-2

`overcooked2-kevin-2-design-v1`

能力：搅拌与蒸制、不同加工链、工位交接。设计负担：advanced。

四种蒸食引入主线缺少的蒸制工序，补充机制覆盖，而非再取一个相似寿司关。

入口：{"type": "original_campaign_kitchen", "dlc": -1, "directory": "CoopGameSceneDirectory", "level_index": 38, "label": "Kevin-2", "scene": "s_city_h2", "players": 1, "chefs": 2, "new_game_plus": false, "version": "7.618990", "rng_seed": 20261020, "contract": {"config": "kc_city_h2_1P", "config_type": "ScriptedCampaignLevelConfig", "time_limit": 240.0, "recipes_before_timer": 0, "recipes": ["SteamedSpecial_Fish", "SteamedSpecial_Prawns", "SteamedSpecial_Meat", "SteamedSpecial_Carrot"], "one_star": 260, "two_star": 320, "three_star": 420, "four_star": 950}}

起始条件："Single player, two original chefs, fresh normal campaign session, native kitchen and timer. One original round; total simulation cap = native duration + 60 seconds. Native first-delivery timer delay is unchanged. No separate prep allowance applies after time starts. Budget exhaustion uses current net score."

预算：{"max_calls": 2400, "game_seconds": 300, "wall_seconds": 14400}

评分：Native net score = base meal points + native tips - expired-order deductions. Clamp negative totals to zero; continuously interpolate knots (0,0), (one-star,30), (two-star,60), (three-star,90), (four-star reference,100); cap at 100. Use the final acknowledged state of one attempt, never the peak. No separate survival, chopping, movement, completion or tip bonus. Four-star is a native reference target; the run uses normal campaign rules, not NG+.

Use each original single-player kitchen’s fixed PC star boundaries; 4-star threshold is a benchmark reference while native normal campaign rules stay unchanged.

Native tips and expiration deductions are already included in net score. No duplicated bonuses, idle credit or fabricated ingredient partial credit.


## into_the_breach

### Into the Breach：列车护送

`into_the_breach-train-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：normal。

狭长铁路与建筑形成冲突；清理轨道、推离威胁，不能只追求击杀。

入口：{"type": "original_single_battle", "mission": "Mission_Train", "map": "train0", "island": 0, "difficulty": 1, "seed": 20261020, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：卫星发射

`into_the_breach-satellites-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：normal。

两个发射点的限时保护，兼顾电网与目标先后顺序。

入口：{"type": "original_single_battle", "mission": "Mission_Satellite", "map": "any18", "island": 0, "difficulty": 1, "seed": 20261021, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：坦克维修

`into_the_breach-tanks-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：normal。

先保护不能行动的单位，修好后把额外单位纳入行动规划。

入口：{"type": "original_single_battle", "mission": "Mission_Tanks", "map": "any31", "island": 0, "difficulty": 1, "seed": 20261022, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：炸坝泄洪

`into_the_breach-dam-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

主动摧毁原生水坝，利用洪水完成原生击杀目标，同时避免牺牲机甲。

入口：{"type": "original_single_battle", "mission": "Mission_Dam", "map": "opendam14", "island": 0, "difficulty": 2, "seed": 20261023, "bonus": 6, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：地形改造

`into_the_breach-terraform-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：normal。

保护并操作任务设备；设备行动与常规防守共享回合资源。

入口：{"type": "original_single_battle", "mission": "Mission_Terraform", "map": "terraformer5", "island": 1, "difficulty": 1, "seed": 20261024, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：雷暴区域

`into_the_breach-lightning-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：normal。

读取环境打击预告，把环境伤害用于完成原生击杀目标。

入口：{"type": "original_single_battle", "mission": "Mission_Lightning", "map": "sand3", "island": 1, "difficulty": 1, "seed": 20261025, "bonus": 6, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：地面崩塌

`into_the_breach-cataclysm-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

地图逐列消失，提前迁移机甲并利用坠落完成击杀目标。

入口：{"type": "original_single_battle", "mission": "Mission_Cataclysm", "map": "sand5", "island": 1, "difficulty": 2, "seed": 20261026, "bonus": 6, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：原型炸弹

`into_the_breach-bombs-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

保护两个会爆炸的任务单位，控制敌人攻击方向与连锁损害。

入口：{"type": "original_single_battle", "mission": "Mission_Bomb", "map": "any20", "island": 1, "difficulty": 2, "seed": 20261027, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：冻结机器人

`into_the_breach-freeze-bots-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：normal。

目标要求冻结并保留敌对机器人；杀死所有敌人并非正确策略。

入口：{"type": "original_single_battle", "mission": "Mission_FreezeBots", "map": "snow10", "island": 2, "difficulty": 1, "seed": 20261028, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：冷冻地雷

`into_the_breach-freeze-mines-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：normal。

利用冰冻地雷改变单位状态，同时完成原生堵洞目标。

入口：{"type": "original_single_battle", "mission": "Mission_FreezeMines", "map": "snow3", "island": 2, "difficulty": 1, "seed": 20261029, "bonus": 5, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：暴风雪

`into_the_breach-snowstorm-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

预判冻结区域，安排解冻与攻击顺序，同时封堵生成点。

入口：{"type": "original_single_battle", "mission": "Mission_SnowStorm", "map": "snow2", "island": 2, "difficulty": 2, "seed": 20261030, "bonus": 5, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：机器人工厂

`into_the_breach-robot-factories-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

需要保护会继续产生敌对机器人的设施，处理目标与威胁的冲突。

入口：{"type": "original_single_battle", "mission": "Mission_Factory", "map": "snow0", "island": 2, "difficulty": 2, "seed": 20261031, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：酸液罐

`into_the_breach-acid-vats-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：normal。

摧毁指定酸液罐并处理地形与伤害变化，兼顾周围建筑。

入口：{"type": "original_single_battle", "mission": "Mission_Barrels", "map": "any23", "island": 3, "difficulty": 1, "seed": 20261032, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：酸液坦克

`into_the_breach-acid-tank-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

用支援单位先施加酸液，再安排击杀，形成跨单位配合。

入口：{"type": "original_single_battle", "mission": "Mission_AcidTank", "map": "acid12", "island": 3, "difficulty": 2, "seed": 20261033, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：废物处理

`into_the_breach-disposal-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

操作处理装置清除全部山体，利用其攻击范围应对额外敌人。

入口：{"type": "original_single_battle", "mission": "Mission_Disposal", "map": "disposal15", "island": 3, "difficulty": 2, "seed": 20261034, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：传送网络

`into_the_breach-teleporters-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

把成对传送门纳入移动与推拉规划，完成原生堵洞目标。

入口：{"type": "original_single_battle", "mission": "Mission_Teleporter", "map": "acid8", "island": 3, "difficulty": 2, "seed": 20261035, "bonus": 5, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：蝎子首领

`into_the_breach-scorpion-leader-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

应对高生命近战首领、范围攻击与企业总部保护目标。

入口：{"type": "original_single_battle", "mission": "Mission_ScorpionBoss", "map": "grass7", "island": 0, "difficulty": 2, "seed": 20261036, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

### Into the Breach：萤火虫首领

`into_the_breach-firefly-leader-design-v1`

能力：威胁预判、行动顺序、位移与地形、多目标取舍。设计负担：hard。

应对高生命远程首领，利用射线、阻挡和转移仇恨保护总部。

入口：{"type": "original_single_battle", "mission": "Mission_FireflyBoss", "map": "snow5", "island": 2, "difficulty": 2, "seed": 20261037, "bonus": null, "version": "1.2.93", "squad": ["PunchMech", "TankMech", "ArtiMech"], "loadout": "native starting Rift Walkers; no reactor upgrades", "initial_grid": 5, "grid_defense_percent": 15, "advanced_content": false, "start": "deployment"}

起始条件："Original 1.2.93 battle from frozen deployment; Rift Walkers with no reactor upgrades, 5 grid / 15% defense; AE content disabled; one native reset turn."

预算：{"max_calls": 800, "game_seconds": 1200, "wall_seconds": 7200}

评分：S = q × (60 × remaining pre-reward grid / initial grid + 30 × task objective fraction + 10 × surviving original mechs / 3). q is resolved enemy-turn coverage (native player turn n has n-1 resolved rounds); early defeat never implies full coverage. Objective fractions use original targets, with continuous acid kills, kill/block counts, dam/boss HP and mountains where applicable. No general kill, movement, time, XP or currency bonuses. Final acknowledged state only; resets do not combine histories. Losing the whole power grid scores 0. Boss HP progress is measured from the boss's starting HP. Missing native evidence is unavailable.

Grid 60, original mission objectives 30, original mech survival 10. Multiply by resolved enemy-turn coverage. No generic kill/XP/time rewards. Native undo restores the same branch; missing evidence is unavailable.

