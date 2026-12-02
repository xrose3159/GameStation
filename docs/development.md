# 开发与发布

## 环境

- Python ≥ 3.10。`python -m pip install -e '.[dev]'`；`requirements.txt` 只作兼容转发。
- 运行原生游戏还需要 Xvfb、Mesa（软件渲染即可跑通大部分任务）、Mono（Terraria/osu 观测器）、
  JDK（尖塔判定器）和 `gcc`/`g++`（原生桥接）。Docker 镜像已包含这些依赖；
  `scripts/setup_harness_runtime.py` 和 `scripts/setup_portal_runtime.py` 用于检查本机环境。

## 测试

- `make test-unit`：`pytest -m 'not slow and not games'`，不需要游戏二进制、GPU 或模型。
- `make test-all`：包含需要本机已安装游戏的完整回归。
- 不调用模型、不启动游戏的检查：`python -m integrations.run_bank list/doctor`、
  `python scripts/install_games.py --list/--verify`。
- 单任务：`python -m integrations.suite doctor|smoke|run ...`；批量入口
  `python -m integrations.run_bank ...` 为每个任务启动独立的 suite 进程。

fake/离线 provider 和固定动作 smoke 只用于工程验证，不能作为模型成绩登记。

## 任务与目录

- 任务 bank：`tasks/sets/native-games-gradient-v2.json`（`integrations/task_sets.py` 校验）。
- 每个任务的入口、预算和评分定义在 `tasks/<game>/*.json`；评分规则变更必须新建版本，
  不能原地修改已发布的分数含义。
- 运行会记录源码指纹（`harness/runner.py: hashes()`），涵盖任务、评分、提示词和
  原生桥接源码；改动这些文件会使旧 episode 无法续跑，这是有意设计。

## 新增游戏或任务

1. 在 `integrations/native_<game>/` 实现确定性输入/时钟、状态读取和截图隔离。
2. 在 `integrations/suite.py`、`harness/adapters` 注册，并在 `scripts/install_games.py`
   与 `docker/games.lock.json` 增加安装入口和指纹。
3. 在 `tasks/<game>/` 写任务定义，验证无动作基线、正常胜负和合法参考回放。
4. 扩大主套件或改变主分含义时新建预算/评分政策，不自动改变既有游戏的计分口径。

## 发布镜像

`docker build -t gamebench:0.2 .`（见 `docker/README.md`）。镜像不含商业游戏二进制；
`docker/entrypoint.sh` 只提供安装、检查、批量评测和图表下载入口，不启动桌面或输入服务。
osu!lazer 是唯一随镜像发布的游戏客户端（MIT）；谱面不在镜像中，需先运行 `gamebench charts`（或 `python scripts/fetch_osu_charts.py`）下载并按 SHA-256 校验。

## 许可证

代码为 Apache-2.0。VISTA 为 MIT（`third_party/vista`）。商业游戏名称、安装包、音乐和谱面
归各自权利人所有，本项目不分发；`docker/games.lock.json` 中的哈希只标识用于发表结果的构建，
不授予再分发权利。第三方清单见 `THIRD_PARTY_LICENSES.md`。
