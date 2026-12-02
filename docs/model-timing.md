# 模型时间与游戏及时性

本 benchmark 的 paused 主指标使用模型完成决策的计算成本：

`Δt = 图像/上下文处理（prefill） + 推理及工具输出生成（decode）`

隐藏 reasoning 属于 decode，不能漏计，也不能再加一遍。单独的 reasoning 时长
作为辅助指标；只给隐藏思考计费、让读图和生成动作免费，会低估做出可执行决策的成本。
游戏先前进 `Δt × speed` 秒，再执行工具。截图、网络、排队、限流等待和客户端解析
不进入这个时间预算。

## 1. 首选：服务端测量（server）

可信的来源是本次请求在 serving 层记录的实际推理计时，或分阶段 prefill/decode
计时。服务端 timer 必须排除排队，并包括未向客户端流式公开的隐藏推理。

配置 `configs/model_timing.json` 中对应 model ID 的 `server` 条目：

- `reference`：计时字段文档或 serving 埋点说明，用于核查口径。
- `excludes_queue: true`、`includes_reasoning: true`：核实上述语义后再开启。
- `inference_ms`：整个模型处理时长；或者同时配置 `prefill_ms` 与 `decode_ms`。
- 可选 `reasoning_ms`：decode 内的 reasoning 部分，不重复加入总时间。
- 可选 `queue_ms`：只作诊断，不影响 Δt。

字段位置可写成 `headers.<header-name>` 或 `body.<nested.path>`。所有配置的时间单位
都是毫秒，不自动猜单位。响应头名称忽略大小写，响应体路径区分大小写。

例如网关实际返回 `{"timings":{"prefill_ms":200,"decode_ms":1300}}`，且文档确认它们
只包含模型计算，就映射 `body.timings.prefill_ms` / `body.timings.decode_ms`，得出
`Δt=1.5s`。即使客户端等待了 21.5 秒，游戏也只前进 1.5 秒（1 倍速）。

**模板中的头和响应字段仅为示例，不是 OpenAI 或 DashScope 标准字段的承诺。**
普通 `openai-processing-ms`、响应创建/完成时间、TTFT，都不能在未核实语义时认定为
排除了排队的模型处理时间。没有这类 serving 数据时，客户端无法恢复精确的模型秒数。

## 2. 可复现的替代：标准化 token 成本（normalized）

此模式是显式的参考预算模型，**不是该次请求的真实推理时长**。它完全不使用网络计时，
适合研究模型用多少上下文和推理 token 换取游戏效果，以及做不同速度预算的敏感性实验。

令输入 token 数为 I，缓存命中数为 C，包含隐藏推理的总生成 token 数为 O：

`prefill_est = (I − C) / R_prefill + C / R_cached`

`decode_est = O / R_decode`

`Δt_est = prefill_est + decode_est`

速率单位均为 token/s，需要在配置中明确提供 `prefill_tokens_per_second` 和
`decode_tokens_per_second`。缓存可另设 `cached_prefill_tokens_per_second`，省略时
使用普通 prefill 速率（不因缓存而免计成本）。没有缓存用量时按 0 命中计算。
图像输入使用服务端 usage 的输入 token 口径，不能用客户端字符数代替。

`output_tokens_include_reasoning` 必须按网关 usage 的实际语义设置：

- `true`：`completion_tokens` / `output_tokens` 已含 reasoning，直接使用，禁止重复相加。
- `false`：输出数只含可见生成，还必须拿到 `reasoning_tokens`，二者相加。

速率的选择与论文结论应保持一致：

- 研究推理用量效率：为模型预先声明同一套参考速率，并扫描多个预算档位。
  不同 tokenizer 和图像 token 定义仍存在差异，token 成本并不等于 FLOPs。
- 研究某个固定部署的运行效率：在相同硬件、服务配置、代表性上下文长度和缓存条件下，
  用不含排队的 serving traces 标定各模型速率；保存设备、版本、样本范围、日期等来源。
  固定速率只是近似，不能把结果描述为每个请求的实测耗时。

不要从当前网关的“请求总耗时 / token 数”直接标定速率，那会把排队重新写进预算。
也不要用可见输出的 token 间隔估计隐藏推理速度，两者可能使用不同执行路径。
本项目不内置猜测的 Qwen/GPT tokens/s；模板中的速率故意留空。

## 3. 为什么不使用客户端探测扣排队

- `TTFT = 网络/上传 + 排队 + prefill + 首个可见事件前的隐藏推理`，组成在客户端不可分。
- `末事件 − 首事件` 会遗漏首次事件前的模型工作，可能还含流缓冲和网络抖动。
- `TTFT_main − TTFT_probe` 比较的是两个独立请求；路由、批处理、缓存、限流和排队均可能不同。
- `reasoning_tokens` 是用量，不是秒数。没有经过声明或标定的速率，不能换算实测思考时间。

旧版 Qwen 的 probe 差分函数仅保留给历史数据/测试使用，不再启动探测器或进入评分路径。
三个 LLM 适配器共用新的模型时间策略；step/live 可以继续记录无效/缺失计时诊断，
paused 则要求有效的模型时间。

## 4. 失败、复现与统计

- 缺少配置时，在发送付费 API 请求前报错。缺少响应计时/usage 时记录失败回合并终止该局，
  不执行工具、不推进世界、不输出输赢评分；批量任务保留 `timing_unavailable` 记录。
- 不回退到请求墙钟、0 秒或固定 1 秒。纯脚本基线的固定步长单独标记为 `baseline_fixed`。
- API 异常没有可信模型计时时同样终止，避免把服务故障记成模型输了游戏。
- 有效模型时间不截断为 60 秒，否则慢模型受到的惩罚会被人为减小。
- 不足一个游戏 tick 的预算跨回合累积；长序列总舍入误差不超过半个 tick。
- 轨迹 schema 3 在每一步保存 `timing`，包括模型时间、诊断墙钟、计时来源、质量、
  配置文件 SHA256、引用说明和参与计算的数值。paused 的 `pacing` 另存实际推进 ticks。
- 配置文件应与实验结果一起归档。分析入口拒绝混合模式、计时来源或配置摘要的成绩，
  并拒绝将计时失败的局当作正常输赢进行聚合。

新旧版本成绩不能直接混用。server 测量和 normalized 估算也应独立报告。
即使两者都排除了排队，实测推理速度仍依赖硬件、批处理和服务实现，不能声称是
模型权重本身的绝对速度。`live − normalized` 没有可解释的“基础设施耗时”含义。

## 5. 网关计时字段核查

计时字段因部署而异，不能假定网关一定暴露推理耗时。发送两个最小请求，检查
响应头与 usage 字段中是否包含排队、prefill、decode 时长；只有文档明确说明含义的
字段才能写入 `configs/model_timing.example.json` 的 `server.reference`。没有可核对
的字段时，按 `normalized`（本地估算）报告。接口文档路径（`/docs`、`/openapi.json`）
是否需要授权也因部署而异。
