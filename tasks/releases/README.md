# 运行发布

- ../scoring_v1.lock.json：最初评分落地时的源码锁，保留原样。
- six-games-v1-r2.lock.json：统一CLI、profile、研究台账与报告后的运行发布。
- six-games-v1-r3.lock.json：GPU 支持的首个诊断候选，回归发现 Canvas 2D 读回差异，保留记录，不用于新研究。
- six-games-v1-r4.lock.json：GPU/SwiftShader 配置、实际设备校验与轨迹记录；固定 Canvas 2D 读回路径，评分和游戏画质不变。

- six-games-v1-r5.lock.json：默认 GPU、自动发现本机图形环境，启用 GPU Canvas/HUD 与光栅化，保留显式软件选项。

分数公式均为six-games-v1，源码指纹不同，不能混入同一研究。manifest保存完整release；维护流程见docs/development.md。

- six-games-v1-r6.lock.json：增加独立原版三游戏 harness 的 Python 打包依赖和入口；旧六游戏评分公式不变。实时原版结果单独记录，不混入 six-games-v1。
