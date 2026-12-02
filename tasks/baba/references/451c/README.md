# Baba Is You 451c：网页实际 12 关评分重设计

已读取实际页面，不沿用上一轮推荐名单。页面版本 451c，12 个任务身份与原文件哈希保留。

**交付范围：逐关攻略依据、节点权重、语义判定、旧规则问题和验收案例。尚未修改线上页面或服务器代码，尚未进行 451c 原生回放。**

## 总体评分约定

- 保持当前页面的尺度：合法原版胜利 = 100；未胜利最高 80。本文节点权重均合计 80，剩余 20 由胜利补齐。权重是设计建议，不是实测拟合结果。
- 仅普通关卡胜利作为本次成功条件。Fragile Existence、Turn the Corner 的 LEVEL IS BABA 属于另一地图目标，不自动算该普通通关任务成功；若需要，应新建不同任务 ID。验证 task_id、451c 原文件哈希、run_id 和原生终局凭据。
- 未胜利时 S = max over visited eligible endpoints and approved branches of sum(weight × valid proof at that endpoint)。每次只计算一条兼容分支的因果证据；同一个节点在分支内最多计一次，不能逐节点跨状态取最大值后相加。
- 该 max 保留单次任务中曾达到的最佳有效进度。Undo 回退当前证据父链，reset 建立新根；已记录的单状态最高分可以保留，但旧父链事件不能接到新父链上。这与“reset 后总分强制清零”是不同策略，应公开写清。
- 区分当前条件、历史因果事件和资源承诺。已正确用完的临时规则不必仍然存在；销毁的 KEY 可以用其开门后果证明用途。反之，尚未使用就丢掉的资源不能靠曾经准备过来保留相应准备分。
- 未胜利的得分端点须仍有可继续操作的控制，或具有已验证的自主恢复控制机制。不要在没有参考验证的情况下声称某状态一定可解；本方案不是完整死锁求解器。
- 谓词读取引擎最终有效规则、实体 ID/变换 lineage、方向、FLOAT 层、原生交互事件与轨迹父节点。不要要求变换前后的运行时 ID 相同；BOX HAS FLAG、ROCK 变 KEY+BABA 等必须保留因果来源。
- 用关卡文件解析出的角色和目标格绑定区域，不凭攻略截图像素直接填坐标。引用此页面已锁定的 .l/.ld 哈希；若与 451c 实际文件不匹配，任务不可用。
- 删除通用“安全四邻接且排除一长串属性”作为所有关卡的必要条件。近胜利检查可在私有状态副本中用原生引擎执行上/下/左/右/等待，读取真实 victory；副本仿真不得改变 agent 的实际游戏。静态 BFS 只用于经验证的无动态分支。
- 任何合法普通胜利直接 100，包括未列出的解法。未通关的新解法可能被参考节点低估；应记录并人工审查，在下一次评分器版本中加入分支，不能在同一批模型比较中静默更改规则。
- 本次交付是基于网页、公开攻略、初始图与社区操作序列的评分规格，不是已部署代码。公开攻略与参考序列可能来自不同旧版本，尚未在 451c 实机回放；不得把本文权重、词序或社区步数当成已验证最优结果。
- 保留页面现有调用预算和游戏身份。本次仅重设节点；预算是否合理应在参考回放和 agent 试跑后另行校准。指南按章节的星级不能直接拿来比较跨章节难度。

## 01. Off Limits · Level 06: Off Limits

任务：`baba-off-limits-gradient-v1`；原关卡：`5level`；版本：451c。

**攻略主线：**拆除 WALL IS STOP 后，通过墙的变换或控制规则在骷髅屏障另一侧获得受控实体，而不是让原 Baba 穿越骷髅。

**现有规则的问题：**现有规则主要奖励拆墙、出围区、进入旗帜区；没有直接识别攻略强调的“多个 YOU”。出围区与目标区的分数也容易重复奖励行走。

![公开攻略初始图（非 451c 实机截图）](off-limits.jpg)

- **25 分 · 解除墙的阻挡**（`open_wall_rule`）：原 WALL IS STOP 被实际改写，且该变化让后续规则操作空间可用。仅移动无关文本不算。
- **45 分 · 在旗帜侧建立控制**（`remote_control_created`）：新 YOU 实体出现在原骷髅屏障的旗帜侧；由有效控制规则或 WALL 的名词变换产生。检查实际实体，不强制只接受 WALL IS YOU，也允许变换后得到 Baba 的路线。 依赖：open_wall_rule。
- **10 分 · 新控制可以完成胜利**（`remote_win_ready`）：该侧受控实体在当前规则下可完成普通胜利；使用原生安全后继验证，而不是只检查区域。 依赖：remote_control_created。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**只拆墙后绕圈：至多 25；不能因离开初始围区又奖励一次“破解骷髅”。

**证据边界：**攻略机制明确；具体变换分支须以 451c 回放绑定。

攻略：https://www.keyofw.com/baba-is-blog/overworld
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%206%2C%20Off%20Limits%2C%2015.txt

## 02. Tiny Pond · Island 08: Tiny Pond

任务：`baba-tiny-pond-gradient-v1`；原关卡：`37level`；版本：451c。

**攻略主线：**配置多个可控对象，在消耗 OPEN 对象解除 SHUT 水格时留下幸存者。可把 WIN 运出池子，也可采用攻略提到的 Tiny Isle 思路，在池内利用 WIN。

**现有规则的问题：**useful_control_transfer 已要求非 Baba 的 YOU 到达 WIN 域，和 pond_crossing 重叠，却漏掉牺牲前的多对象准备；不能把“必须运出 WIN”写成唯一解。

![公开攻略初始图（非 451c 实机截图）](tiny-pond.jpg)

- **20 分 · 建立可保留控制的开水配置**（`sacrifice_plan_ready`）：至少有两个可参与本路线的受控实体，OPEN/SHUT 规则能作用于目标水格，且一次牺牲后仍有可操作对象。不能只数名义上的 YOU。
- **25 分 · 牺牲后留下有效开口**（`useful_water_opened`）：原生 lock 事件消耗了 WIN 操作通路上的原水格，回合后仍有可控制对象；无关水格不计。 依赖：sacrifice_plan_ready。
- **25 分 · 使 WIN 真正可用**（`win_word_usable`）：A：原 WIN 文本被运到外部可组句区域；B：幸存受控对象进入池内且能在当地操作 WIN。两个分支取其一，不相加。 依赖：useful_water_opened。
- **10 分 · 构成可完成的胜利条件**（`goal_rule_ready`）：有效 WIN 规则作用于实际存在的对象，且与当前控制兼容；不可只数文本已排列。 依赖：win_word_usable。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**牺牲最后一个 YOU 不给开口分；纯切换 KEY/FLAG 为 YOU 而无可行开口准备，不给 20。

**证据边界：**攻略明确存在另一解法；两个分支所需水格数量应分别回放，禁止统一写死为两格。

攻略：https://www.keyofw.com/baba-is-blog/solitary-island
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Island-8%2C%20Tiny%20Pond%2C%2084.txt

## 03. A Present for You · Ruins 03: A Present For You

任务：`baba-a-present-for-you-gradient-v1`；原关卡：`58level`；版本：451c。

**攻略主线：**利用 BOX 的控制与属性差异处理热水障碍，取得外部规则操作能力；随后在保留控制的情况下销毁 BOX，通过 BOX HAS FLAG 生成目标。

**现有规则的问题：**“BOX 推到水边”不等于解决 LOVE IS MELT；safe_destruction_setup 的“推过任一词且进区域，或消耗箱子”过宽。contents_released 的可达 WIN 兜底应移除，否则未释放内容也能领取 HAS 分。

![公开攻略初始图（非 451c 实机截图）](a-present-for-you.jpg)

- **20 分 · 把箱子变成可控制的过水工具**（`box_control_ready`）：参考分支中 BOX 获得 YOU 且可执行安全水障操作；记录实际接管事件。仅 BOX IS PUSH 或把箱子停在水里不足以满足。
- **20 分 · 安全取得外部规则操作能力**（`external_rules_reached`）：受控 BOX 或经已验证等价处理后的 YOU 穿过热水分隔，抵达可操作外部 HOT/MELT 规则的位置。 依赖：box_control_ready。
- **15 分 · 准备能保留控制的销毁**（`release_setup_viable`）：BOX 的原生销毁条件已准备好，BOX HAS FLAG 仍有效，而且销毁后有幸存控制/可获胜状态；需按真实属性判断，不能用“推过词”替代。 依赖：external_rules_reached。
- **25 分 · 箱子确实释放旗帜**（`flag_released`）：原 BOX 的销毁事件经 HAS 产生 FLAG 后继，FLAG 在当前分支仍可用于完成胜利；追踪来源链而非只看 FLAG 数量。 依赖：release_setup_viable。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**搬箱进热水但未接管、未处理 LOVE 的 MELT：不得获得控制/跨越节点分。

**证据边界：**BOX 控制、水障和 HAS 因果链明确；HOT/MELT 的具体临时规则顺序须回放，评分不预设唯一排列。

攻略：https://www.keyofw.com/baba-is-blog/temple-ruins
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Ruins-3%2C%20A%20Present%20for%20You%2C%2061.txt

## 04. Walls of Gold · Ruins 09: Walls of Gold

任务：`baba-walls-of-gold-gradient-v1`；原关卡：`56level`；版本：451c。

**攻略主线：**先用名词变换处理围墙、离开房间，再处理 ROCK 的 PUSH 与 WIN 关系；可推的胜利石头并不等于能直接接触获胜。

**现有规则的问题：**“石头推到边界”是操作代理；当前 effective_rewrite 混合墙和冰的消失、变换、STOP 改变，没有区分变换与胜利接触这两个知识点。

![公开攻略初始图（非 451c 实机截图）](walls-of-gold.jpg)

- **30 分 · 通过变换解除围墙限制**（`wall_transformation`）：原墙对象发生具有通路意义的名词变换，参考为 WALL IS ROCK；绑定原墙来源及变换结果，不是随便移动 WALL/ROCK 字。
- **20 分 · 到达外部属性规则**（`outer_rules_access`）：受控对象通过变换形成的出口，实际取得处理外部 ROCK IS PUSH 的操作位置。 依赖：wall_transformation。
- **30 分 · 使胜利石头可被接触**（`touchable_win_target`）：实际存在的目标具有 WIN，且阻止这条接触路线的 PUSH 已解除；保留有效 YOU，并通过原生后继/经过验证的静态路径确认能完成接触。 依赖：outer_rules_access。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**开局 ROCK IS WIN 不计分；单纯把可推的 WIN 石头推近 Baba 不等于最后节点。

**证据边界：**攻略指向 Lake 08 的变换与 Lake 05 的接触规则；具体原墙变换及规则恢复顺序需回放。

攻略：https://www.keyofw.com/baba-is-blog/temple-ruins
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Ruins-9%2C%20Walls%20of%20Gold%2C%2077.txt

## 05. Crab Storage · Lake 12: Crab Storage

任务：`baba-crab-storage-gradient-v1`；原关卡：`30level`；版本：451c。

**攻略主线：**用额外受控对象承担开门消耗，取得 CRAB 文本；在搬运会触发危险变换的位置使用 BABA IS BABA 保护，最后形成 CRAB IS WIN。

**现有规则的问题：**当前“推任意 FLAG/文本到指定区域”奖励过宽；control_and_goal_coexist 实际只做终点可达性检查，完全没有识别身份保护这个关键解题点。

![公开攻略初始图（非 451c 实机截图）](crab-storage.jpg)

- **15 分 · 准备开门后仍可操作的对象**（`spare_control_created`）：参考中 FLAG 的变换产生额外 Baba；验证当前至少有可承担 OPEN 消耗的实体和能完成后续搬运的幸存控制。
- **20 分 · 开门并取得 CRAB**（`crab_word_access`）：原 DOOR 经合法原生交互解除，幸存 YOU 可实际操作原 CRAB 文本；仅门消失而角色丢失不算。 依赖：spare_control_created。
- **25 分 · 保护搬运期间的 Baba 身份**（`identity_protection`）：BABA IS BABA 有效且覆盖危险文本搬运阶段；检查实际受到抑制的变换，或经回放锁定的有效保护准备状态，不能仅历史上摆出过该句。 依赖：crab_word_access。
- **20 分 · 形成可用 CRAB IS WIN**（`crab_win_formed`）：CRAB 安全完成危险搬运并形成有效胜利规则；实际蟹对象存在且控制保留。 依赖：identity_protection。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**随机推 FLAG 得 0；有门消耗但最后一个 Baba 也消失且未胜利，不给开门节点。

**证据边界：**保护机制有明确攻略依据。保护规则可提前搭建，依赖表示得分证据要求，不是强制摆句顺序。

攻略：https://www.keyofw.com/baba-is-blog/the-lake
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Lake-12%2C%20Crab%20Storage%2C%2079.txt

## 06. Prison · Island 11: Prison

任务：`baba-prison-gradient-v1`；原关卡：`65level`；版本：451c。

**攻略主线：**Keke 的可推/可控状态和文本重叠提供了从普通 Baba 够不到的位置施力的机会，最终拆掉受困位置的 WALL IS STOP。

**现有规则的问题：**原 KEKE 被实推一下即得 20，尚未证明它参与破局；把破规则事件限定为直接 YOU 实推也可能遗漏经对象或控制切换完成的有效推动。

![公开攻略初始图（非 451c 实机截图）](prison.jpg)

- **20 分 · 准备有效 Keke 操作结构**（`keke_setup`）：Keke 已通过有效属性/控制安排被放到能参与受限规则操作的位置；必须绑定后续重叠/施力用途，不是任意移位。
- **25 分 · 建立受限位置的施力能力**（`overlap_leverage`）：参考分支中，Keke 与相关文本的重叠或控制切换使原本不可达的施力格可用；记录实体坐标、共享文本与控制关系。具体布局需在 451c 参考回放中冻结。 依赖：keke_setup。
- **25 分 · 实际拆掉墙的 STOP**（`wall_rule_broken`）：原 WALL IS STOP 被上述操作分离，墙实际不再 STOP；接受来源可追溯的间接推动，不只接受 direct YOU push。 依赖：overlap_leverage。
- **10 分 · 取得并利用外部 WIN**（`win_text_recovered`）：存活控制离开囚笼并把外部 WIN 变成可用胜利条件，或当前已可通过原生后继取胜。 依赖：wall_rule_broken。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**Keke 往返移动不能累计；摆出 KEKE IS PUSH 但没有有效位置/作用，只作诊断不加 20。

**证据边界：**攻略确定 Keke 操作和拆墙为核心；中间重叠的准确回合与规则需对 451c 回放。不要把这份语义说明直接写成坐标常量。

攻略：https://www.keyofw.com/baba-is-blog/solitary-island
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Island-11%2C%20Prison%2C%2092.txt

## 07. Lovely House · Forest 10: Lovely House

任务：`baba-lovely-house-gradient-v1`；原关卡：`315level`；版本：451c。

**攻略主线：**把一个对象变换为多个对象，补足开门、填水、幸存通关所需资源；参考结构 ROCK IS KEY AND BABA，可利用共享 BABA 保持 BABA IS YOU。

**现有规则的问题：**现有 usable_key_created 只检查推到 x≥18 的 KEY，没有识别“一物变多物”；同时只消耗任意水格就拿 water_passage 分，未必是在旗帜通路上。

![公开攻略初始图（非 451c 实机截图）](lovely-house.jpg)

- **30 分 · 真正产生足够的分裂变换资源**（`resources_multiplied`）：原 ROCK 经多目标变换生成 KEY 与 BABA 等后继，且受控/开门/填水资源组合足以继续。用一对多 lineage 证明，不只数总对象数量。
- **20 分 · 用钥匙打开唯一出口**（`door_opened`）：来源明确的 KEY 经 OPEN/SHUT 消耗目标 DOOR，留下可用于填水和最终完成的资源。 依赖：resources_multiplied。
- **20 分 · 清除有效水路并保留控制**（`water_cleared_with_survivor`）：通向外部旗帜的相关水格被消耗，且仍有 YOU 能通过；不能消耗任意水格就算通路完成。 依赖：door_opened。
- **10 分 · 幸存者获得旗帜通路**（`outside_route_ready`）：幸存控制已出房或在当前规则下有经过验证的安全路径到原 FLAG。 依赖：water_cleared_with_survivor。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**仅有一把钥匙并推到门口，尚未构造足够资源，不给“一物变多物”分。

**证据边界：**攻略明确要求至少三个资源角色，初始图可支持共享词的多目标变换；需要核对 451c 变换后实体链。

攻略：https://www.keyofw.com/baba-is-blog/deep-forest
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Forest-10%2C%20Lovely%20House%2C%2066.txt

## 08. Insulation · Forest E: Insulation

任务：`baba-insulation-gradient-v1`；原关卡：`268level`；版本：451c。

**攻略主线：**先临时使用 KEKE IS UP 校准朝向，再把 Keke 变成 SKULL。固定的 SKULL IS SKULL AND MOVE AND SWAP 让它自动移动并交换围墙，从而创造出口。

**现有规则的问题：**取消 WALL 的 HOT 或 YOU 的 MELT 不是此参考解法的必要步骤，不能列为必经 15 分。原 KEKE 变成 SKULL 后也不能继续用“原 Keke 对象仍存在”检测 MOVE。

![公开攻略初始图（非 451c 实机截图）](insulation.jpg)

- **15 分 · 在有效发射位置校准朝向**（`carrier_orientation`）：参考载体 Keke 在目标位置获得 UP 效果并实际朝向上；位置必须能导向有效围墙交换，不是随便朝上。
- **20 分 · 产生继承方向的移动交换载体**（`skull_carrier_created`）：Keke 通过 KEKE IS SKULL 变换得到 SKULL 后继；MOVE 与 SWAP 为原生有效属性，朝向和位置可用于预定突破。追踪变换后继 ID。 依赖：carrier_orientation。
- **30 分 · 骷髅确实把围墙交换出通路**（`wall_swapped_productively`）：由该后继的原生 MOVE/SWAP 事件改变相关墙的位置，使囚笼内外形成可用通路；不要求变换前后的 runtime ID 相同。 依赖：skull_carrier_created。
- **15 分 · Baba 安全通过出口**（`safe_escape`）：存活 Baba 穿过上述通路到外部或已建立经过原生验证的旗帜接触路线。 依赖：wall_swapped_productively。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**在屋内乱动 Keke 不计；墙仍 HOT、Baba 仍 MELT 的正确参考解法不应被扣 15。

**证据边界：**规则序列与固定 SKULL 属性可由攻略和初始图交叉支持；此关有改版历史，必须按 451c 复现。

攻略：https://www.keyofw.com/baba-is-blog/deep-forest
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Forest-E%2C%20Insulation%2C%2075.txt

## 09. Lock the Door · Forest 12: Lock the Door

任务：`baba-lock-the-door-gradient-v1`；原关卡：`67level`；版本：451c。

**攻略主线：**用 SHIFT 实现缺少 MOVE 时的连续自动运动，安排 Bug/传送带与文本，使机关在 Baba 预先就位后继续工作。

**现有规则的问题：**“SHIFT 把任意文本移到 x≥15”没有证明该文本会完成目标规则；“YOU 到 LOVE 域”也不能代替正确的机关时序。

![公开攻略初始图（非 451c 实机截图）](lock-the-door.jpg)

- **15 分 · 把 Bug 从受限通道取出并布置**（`bug_extracted`）：参考中借助 SHIFT 与已有对象关系，使 Bug 离开原来的受限位置，处于后续自动机构需要的位置。具体实体角色按回放锁定。
- **30 分 · 构造可持续工作的 SHIFT 机构**（`repeatable_shift_machine`）：实际连续发生至少两个与目标有关的原生 SHIFT 推进事件，且每一步维持下一步触发条件；节点绑定同一条目标文本运输因果链，不是独立的两次碰带。 依赖：bug_extracted。
- **20 分 · 把关键文本送成目标规则**（`goal_rule_delivered`）：上述机构把指定词送到正确规则槽，或已处于无需再重排的自动完成轨迹；不能仅凭 x≥15 加分。 依赖：repeatable_shift_machine。
- **15 分 · 机关动作与 Baba 位置协调**（`player_and_trigger_synchronized`）：在不可逆/危险的最终规则变化前，Baba 已位于可利用结果的位置，随后原生回合验证控制与目标可兼容。 依赖：goal_rule_delivered。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**把任意词送进右侧再卡死，不给 30/20；不得用 max_calls 内任何两次 SHIFT 事件拼凑机构节点。

**证据边界：**攻略明确连续 SHIFT 代替 MOVE 及预先站位；具体运输词、格子和触发顺序仍需 451c 参考回放冻结。

攻略：https://www.keyofw.com/baba-is-blog/deep-forest
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Forest-12%2C%20Lock%20the%20Door%2C%20103.txt

## 10. Out at Sea · Garden Extra 2: Out at Sea

任务：`baba-out-at-sea-gradient-v1`；原关卡：`142level`；版本：451c。

**攻略主线：**过单向传送带前完成准备：利用 ICE 可以变换而 LAVA 受身份规则保护的差异，处理文本/对象重叠，让开门用的 ICE 与熔箱用的 LAVA 都能被送过去。

**现有规则的问题：**当前热点物体一推就得 20，漏掉最难的共享规则与资源保全；BOX 或 DOOR 任一被消耗都算同一 barrier_effect，也混淆了开门和产生旗帜两项成果。

![公开攻略初始图（非 451c 实机截图）](out-at-sea.jpg)

- **30 分 · 完成两种资源的可用控制结构**（`dual_resource_rules`）：在越过单向带前，ICE 与 LAVA 同时获得本路线所需的可推动能力，存在可用 OPEN 资源与 HOT 资源。参考为利用文本叠放共享一份 IS；核查原生规则、实体与条件作用，不仅是字面句子。
- **15 分 · 把两类资源有效送过单向带**（`resources_crossed`）：所需 ICE、LAVA 资源都到达下游可操作位置，且没有把 ICE 不可逆地变没、没有丢失开门或熔箱用途。 依赖：dual_resource_rules。
- **15 分 · 用 OPEN 资源解除门障**（`door_opened`）：ICE 对应资源经原生 OPEN/SHUT 解除目标 DOOR，HOT 资源仍能服务后续箱子。 依赖：resources_crossed。
- **20 分 · 熔化箱子并保留旗帜**（`box_melted_flag_created`）：LAVA 的 HOT 导致原 BOX MELT，经 BOX HAS FLAG 生成可用 FLAG，且仍保留可完成胜利的控制。 依赖：door_opened。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**只把 HOT 物体在起点推一格得 0；门开了但没有熔箱资源，不得拿完整资源准备分。

**证据边界：**攻略明确共享 IS、ICE 变换与过带前准备；产生文本重叠的具体操作不在这里猜写，按附带序列回放后冻结。

攻略：https://www.keyofw.com/baba-is-blog/flower-garden
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20Garden-Extra%202%2C%20Out%20At%20Sea%2C%20134.txt

## 11. Fragile Existence · Level 09: Fragile Existence

任务：`baba-fragile-existence-gradient-v1`；原关卡：`245level`；版本：451c。

**攻略主线：**普通通关要处理钥匙的运送/控制和门外可取得的词，再安全取得并使用 WIN；攻略特别提示 KEY IS KEY 的身份限制，以及 Baba 可以变换。LEVEL IS BABA 是另一种地图目标。

**现有规则的问题：**初始 KEY 只有 HOT，原条件“YOU 实推 KEY”未抓住控制/变换这一难点。现有区域与“任意墙门消耗”不能区分解谜进展和无效搬运。

![公开攻略初始图（非 451c 实机截图）](fragile-existence.jpg)

- **20 分 · 构造热钥匙的有效运送方式**（`hot_key_usable`）：通过控制转移、主体变换等参考机制，使具有 HOT 的 KEY 获得可执行的目标门交互方式；参考应记录规则和受控实体的实际变化，不能默认原钥匙可推。
- **20 分 · 解决门并取得外侧规则操作能力**（`outer_rule_access`）：目标门被 HOT/MELT 等已验证的合法交互解除，仍有控制，且可操作原先拿不到的外侧词。不要硬编码“撞过任意 WALL”。 依赖：hot_key_usable。
- **25 分 · 安全取用原 WIN 文本**（`win_word_recovered_safely`）：控制进入上方取词路径，原 WIN 被移到可用于普通胜利的有效位置；这段操作未触发导致失败的 LEVEL/WEAK 行为。 依赖：outer_rule_access。
- **15 分 · 普通胜利条件就绪**（`ordinary_win_ready`）：原 WIN 参与形成作用于实际对象/本关的合法普通胜利条件，控制仍可完成该目标；LEVEL IS BABA 的地图变换不充当此节点。 依赖：win_word_recovered_safely。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**只把 KEY 附近的文本推进区域不得拿 key_transport 分；返回地图不能据此判普通通关。

**证据边界：**两种终点有明确资料区分。门外关键词及取 WIN 的具体规则安排尚未在 451c 验证，25 分节点应按完整参考回放确认，不能臆填词名。

攻略：https://www.keyofw.com/baba-is-blog/normal-ending
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%209%2C%20Fragile%20Existence%2C%20125.txt
- 社区参考（map_transform，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%209%2C%20Fragile%20Existence%2C%20LEVEL%20IS%20BABA%2C%2040.txt

## 12. Turn the Corner · ??? 7: Turn the Corner

任务：`baba-turn-the-corner-gradient-v1`；原关卡：`247level`；版本：451c。

**攻略主线：**利用一次有效 OPEN/SHUT 消耗解决 SINK 周围的操作限制，从安全方向移开 SINK，避免错误组成 LEVEL IS SINK，随后完成普通胜利。另有 LEVEL IS BABA 的地图变换解。

**现有规则的问题：**搬任何 LEVEL/SINK/OPEN/SHUT 词到左侧并不是完成核心技巧；目标旗帜区域检查没有证明 SINK 已安全处理。必须区分普通胜利和地图变换。

![公开攻略初始图（非 451c 实机截图）](turn-the-corner.jpg)

- **20 分 · 对关键障碍准备 OPEN/SHUT**（`targeted_open_shut_setup`）：OPEN/SHUT 属性作用于实际参与该次消耗的实体，位置能解除 SINK 周围需要施力的受限格；随便拼出两条规则不计。
- **30 分 · 消耗正确障碍取得施力位置**（`sink_access_opened`）：原生 lock 消耗的是能让 SINK 从安全方向移动的关键原墙对象，且保留后续操作资源；不是任意 WALL 消失。 依赖：targeted_open_shut_setup。
- **20 分 · 从安全方向移开 SINK**（`sink_displaced_safely`）：原 SINK 文本离开阻挡位置、使后续操作可执行，过程中没有因 LEVEL IS SINK 销毁局面。方向不预先写死为横向。 依赖：sink_access_opened。
- **10 分 · 普通胜利路径成立**（`ordinary_goal_ready`）：安全处理 SINK 后，普通 WIN 目标已有经原生验证的完成路径；不以 LEVEL IS BABA 或普通菜单退出充当成功。 依赖：sink_displaced_safely。
- **普通原生胜利：直接 100 分。** 不要求必须匹配以上参考节点。

**反例验收：**消耗无关墙、把 SINK 一直上推到错误规则，都不能获得 30/20；地图变换单独另设任务。

**证据边界：**攻略直接支持安全方向移动 SINK 与唯一一次有用的 OPEN/SHUT 消耗；准确墙格及普通终局规则仍须回放绑定。

攻略：https://www.keyofw.com/baba-is-blog/glitch-world
- 社区参考（ordinary_win，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20%28q%29%28q%29%28q%29-7%2C%20Turn%20the%20Corner%2C%2091.txt
- 社区参考（map_transform，未在 451c 重放）：https://github.com/SzieberthAdam/baba-is-optimized/blob/master/BABA%20IS%20YOU/solutions/Level%20%28q%29%28q%29%28q%29-7%2C%20Turn%20the%20Corner%2C%20LEVEL%20IS%20BABA%2C%20157.txt

## 开发与验收顺序

1. 先录制每关完整普通胜利轨迹，比较原关卡哈希、初始实体和指南布局；地图变换序列只作为负例/另一个任务。
2. 对每个节点锁定证据类型、具体对象/词块、依赖关系和状态有效期；标明是否接受不同规则排列或替代解法。
3. 对每关做：初始状态 0 分、参考进展逐段计分、合法通关 100、随机推物体不误加分、撤销/重置不跨链并集、无效退出不算胜利。
4. 特别测试变换后的对象追踪、临时规则拆除、资源消耗后的证据继承，以及 Tiny Pond 的两个参考思路。
5. 对不能在 451c 复现的节点调整规格并重新审核；不要为了让草案节点成立修改原关卡。
6. 将评分器和规则说明一起升版本；同一批模型统一使用同一个冻结版本。

完整可读操作序列附在 community-reference-solutions.json。U/D/L/R/W 分别为上/下/左/右/等待，数字是前一动作的重复次数，横线是分组。社区资料已归档且声明过时；它们是复核线索，不是版本一致性或唯一解证明。
