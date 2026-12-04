<p align="center">
  <img src="docs/assets/gamestation-logo.png" width="110" alt="GameStation logo">
</p>

<h1 align="center">GameStation: Benchmarking Multimodal Agents<br>on Long-Horizon Modern Games</h1>

<div align="center">
  <strong>
    Xiaoran Shang<sup>1,5*</sup>, Zhenyu Wu<sup>2,3*</sup>, Zonglin Li<sup>3</sup>, Tianyao Cai<sup>4</sup>,<br>
    Qizhi Pei<sup>3</sup>, Jinjie Gu<sup>3</sup>, Feng Zhao<sup>1✉</sup>, Lijun Wu<sup>3,5✉</sup>
  </strong>
  <br><br>
  <sup>1</sup>University of Science and Technology of China<br>
  <sup>2</sup>Shanghai Jiao Tong University &nbsp; <sup>3</sup>Ant Group<br>
  <sup>4</sup>Wuhan University &nbsp; <sup>5</sup>Shanghai Artificial Intelligence Laboratory
  <br><br>
  <sub>* Equal contribution &nbsp;&nbsp; ✉ Corresponding authors</sub><br>
  <a href="mailto:xiaoranshang@mail.ustc.edu.cn">xiaoranshang@mail.ustc.edu.cn</a>
</div>

<br>

<p align="center">
  <a href="https://arxiv.org/abs/2612.05164"><img src="https://img.shields.io/badge/Paper-arXiv%3A2612.05164-b31b1b?logo=arxiv" height="25" alt="Paper on arXiv"></a>
  <a href="https://github.com/xrose3159/GameStation"><img src="https://img.shields.io/badge/Code-GameStation-24292f?logo=github" height="25" alt="GameStation code on GitHub"></a>
  <a href="https://huggingface.co/papers/2612.05164"><img src="https://img.shields.io/badge/Data-Hugging%20Face-ffca28?logo=huggingface" height="25" alt="Data on Hugging Face"></a>
  <a href="https://github.com/xrose3159/GameStation/stargazers"><img src="https://img.shields.io/github/stars/xrose3159/GameStation?style=social" height="25" alt="GitHub stars"></a>
  <a href="https://xrose3159.github.io/GameStation/"><img src="https://img.shields.io/badge/Website-GameStation-007ec6" height="25" alt="GameStation project website"></a>
  <a href="#documentation"><img src="https://img.shields.io/badge/Docs-Getting%20started-6f42c1" height="25" alt="Documentation and getting started"></a>
</p>

<p align="center"><strong>Nine modern games · Four capability dimensions · Long-horizon visual interaction</strong></p>

<table>
  <tr>
    <td align="center" width="33%"><img src="docs/assets/previews/baba.webp" width="280" alt="Recorded agent gameplay in Baba Is You"><br><strong>Baba Is You</strong></td>
    <td align="center" width="33%"><img src="docs/assets/previews/portal.webp" width="280" alt="Recorded agent gameplay in Portal"><br><strong>Portal</strong></td>
    <td align="center" width="33%"><img src="docs/assets/previews/itb.webp" width="280" alt="Recorded agent gameplay in Into the Breach"><br><strong>Into the Breach</strong></td>
  </tr>
  <tr>
    <td align="center" width="33%"><img src="docs/assets/previews/spire.webp" width="280" alt="Recorded agent gameplay in Slay the Spire"><br><strong>Slay the Spire</strong></td>
    <td align="center" width="33%"><img src="docs/assets/previews/krf.webp" width="280" alt="Recorded agent gameplay in Kingdom Rush Frontiers"><br><strong>Kingdom Rush Frontiers</strong></td>
    <td align="center" width="33%"><img src="docs/assets/previews/ter.webp" width="280" alt="Recorded agent gameplay in Terraria"><br><strong>Terraria</strong></td>
  </tr>
  <tr>
    <td align="center" width="33%"><img src="docs/assets/previews/oc.webp" width="280" alt="Recorded agent gameplay in Overcooked! 2"><br><strong>Overcooked! 2</strong></td>
    <td align="center" width="33%"><img src="docs/assets/previews/osu.webp" width="280" alt="Recorded agent gameplay in osu!mania"><br><strong>osu!mania</strong></td>
    <td align="center" width="33%"><img src="docs/assets/previews/rally.webp" width="280" alt="Recorded agent gameplay in art of rally"><br><strong>art of rally</strong></td>
  </tr>
</table>

<p align="center"><sub>Recorded agent gameplay across all nine games. Previews illustrate interactions, not aggregate performance.</sub></p>

## 🔥 News

- **[2026-12-03]** 📄 **Paper release:** GameStation is now available on
  [arXiv](https://arxiv.org/abs/2612.05164).

- **[2026-12-02]** 🚀 **Code release:** The initial GameStation codebase is now
  available, including native game adapters, task definitions, evaluators,
  Docker setup, and English getting-started documentation.

[Project website](https://xrose3159.github.io/GameStation/) ·
[Paper](https://arxiv.org/abs/2612.05164) ·
[Code](https://github.com/xrose3159/GameStation) ·
[Data](https://huggingface.co/papers/2612.05164)

## Introduction

GameStation evaluates whether multimodal agents can sustain a plan, respond to
visual feedback, and complete objectives in real desktop games. Agents observe
screenshots and interact through native keyboard and mouse controls. An
environment-side evaluator measures completion and partial progress from game
states and events that remain private to the agent.

The benchmark in the paper contains **130 tasks**. **GameStationHarness (GSH)**
gives agents control over when to observe, what to remember, and when to hand off
to a fresh context, supporting sustained interaction across long episodes.

[Project website](https://xrose3159.github.io/GameStation/) · [News](#-news) · [Benchmark](#benchmark) · [GameStationHarness](#gamestationharness) ·
[Quick start](#quick-start-docker) · [Evaluation and results](#evaluation-and-results) ·
[Documentation](#documentation) · [Citation](#citation)

## Framework overview

<p align="center">
  <img src="docs/assets/gamestation-overview.webp" width="100%" alt="GameStation benchmark, harness, paused-clock execution, and native-state evaluation">
</p>

The benchmark defines tasks, GSH coordinates observation and memory, isolated
game instances execute actions, and private evaluators measure outcomes and
progress.

## Benchmark

GameStation covers four complementary demands of visual interaction:

| Capability | Games | Tasks in the paper |
| --- | --- | ---: |
| Puzzle & spatial reasoning | Baba Is You, Portal | 26 |
| Strategic planning | Slay the Spire, Into the Breach, Kingdom Rush Frontiers | 46 |
| Compositional execution | Terraria, Overcooked! 2 | 30 |
| Sensorimotor control | osu!mania, art of rally | 28 |
| **Total** | **9 games** | **130** |

Tasks specify an initial state, objective, and separate action, game-time, and
wall-clock budgets. Variants use native game settings such as levels, character
choices, seeds, difficulty, weather, and charts, while reusing each game's
evaluator. Recorded episodes in the paper contain a median of **298 decisions**
and a maximum of **3,541**, with **207 hours of in-game interaction** in total.

<p align="center">
  <img src="docs/assets/interaction-statistics.webp" width="100%" alt="Recorded game time, input vocabulary, episode lengths, and action durations">
</p>

*Interaction statistics from the paper: recorded gameplay, 14 input primitives,
decisions per episode, and game time per action.*

**Task coverage in this checkout.** The default executable catalogue,
[`native-games-gradient-v2.json`](tasks/sets/native-games-gradient-v2.json),
contains **142 registered tasks**: it includes 24 Slay the Spire tasks, whereas
the paper evaluates 12. The other eight game counts agree. Running the default
bank therefore evaluates the 142-task catalogue; reproducing the paper requires
the matching 130-task selection, budgets, scoring rules, and harness setup.

### Paused-clock interaction

During model inference, the game stays paused. It advances when an action is
executed, for the duration specified by that action. The agent can choose how
much to do before observing again without network latency advancing the game.

Game time and wall-clock time are separate budgets. In the current runner,
`--inference-budget included` is the default: successful model-request latency,
including server queueing, consumes the wall-time budget while the game remains
paused. The `excluded` and `normalized` policies change that accounting and are
reported as nonstandard budget settings. They should be reported separately.

## GameStationHarness

GSH supports agent-directed observation and memory throughout long episodes:

- **Active perception.** Agents choose when to sample screenshots during an
  action and how long to observe after the input ends. Frames are returned
  together after execution; an intermediate screenshot does not interrupt the
  action or permit replanning before it finishes.
- **Adaptive memory.** Agents write persistent notes, retrieve earlier evidence,
  and choose when to hand off to a fresh context. Game state and evaluation
  budgets carry over across handoffs.
- **Extensible controls.** Game-specific adapters expose native inputs, while
  shared tools handle observation scheduling, evidence retrieval, and context
  management.

<p align="center">
  <img src="docs/assets/perception-memory.webp" width="100%" alt="Portal intermediate observations and Terraria memory across a context handoff">
</p>

*Active perception and memory in recorded trajectories. In Portal, a mid-action
frame retains evidence that is occluded in the final view. In Terraria,
agent-written notes preserve a completed subtask and a learned interaction
procedure across a context handoff.*

### Performance and decision cost

The paper compares GSH with a **Naive Agent Loop (NAL)** and with VISTA. Across
12 models, the strongest reported configuration reaches **53.7% task completion**
and **57.4 task progress**; GSH improves overall task progress for 11 of the 12
models. Gains vary by model and capability, so harness settings are part of the
evaluation protocol.

<p align="center">
  <img src="docs/assets/performance-cost.webp" width="760" alt="Task progress versus output tokens per action on Slay the Spire, and GSH versus VISTA comparisons by model and game">
</p>

*Top: Slay the Spire task progress versus output tokens per action (filled: NAL;
hollow: GSH). Bottom: task-progress comparisons between VISTA (blue) and GSH
(coral). Higher progress and lower decision cost are separate outcomes; gains
vary across models and games.*

**Runner interfaces in this checkout.** The CLI exposes `pure_gui`,
`gui_harness`, and `vista_gui` evaluation schemes. `pure_gui` provides physical
GUI actions with recent visual history; `gui_harness` adds notes, history, and
adapter-specific tools or public state; `vista_gui` uses a VISTA backend. These
names describe the shipped interfaces, not interchangeable reproductions of the
paper's GSH configuration, which uses the Codex CLI. Record the backend and tool
contract when comparing results.

## Quick start (Docker)

Run commands from the repository root. Evaluation requires a Linux game runtime,
a multimodal model endpoint, and your own legally obtained copies of the
commercial games. The image bundles runtime dependencies and the osu!lazer
client; commercial game binaries, music, and beatmaps are not bundled.

### 1. Build the runtime

```bash
docker build -f docker/Dockerfile -t gamestation:0.2 .
```

The image includes Python, Xvfb, Mesa, Mono, a JDK, native bridge toolchains, and
the 32-bit dependencies used by Portal. Software rendering is the default.
For GPU evaluation, follow the [GPU setup guide](docs/gpu-rendering.md);
art of rally benefits substantially from a GPU, and Portal remains an
experimental GPU-oriented runtime.

### 2. Install game assets

Put your installers in a host directory and mount it read-only. The named volume
keeps installed games across containers.

```bash
docker run --rm \
  -v /path/to/installers:/games:ro \
  -v gamestation-cache:/opt/gamebench/games \
  gamestation:0.2 install
```

The installer checks archives against the pinned SHA-256 values in
[`docker/games.lock.json`](docker/games.lock.json). `--allow-unpinned` permits
other builds, which must be identified separately in reported experiments.

If your installation includes Slay the Spire, use the following install command
instead, mounting its existing game directory alongside your installers:

```bash
docker run --rm \
  -v /path/to/installers:/games:ro \
  -v /path/to/SlayTheSpire:/spire:ro \
  -v gamestation-cache:/opt/gamebench/games \
  gamestation:0.2 install --spire-dir /spire
```

For osu!mania, download and verify the registered charts before checking or
running tasks:

```bash
docker run --rm \
  -v gamestation-cache:/opt/gamebench/games \
  gamestation:0.2 charts
```

### 3. Configure the model

```bash
cp configs/model-profile.example.json profile.json
mkdir -p results
export GAMEBENCH_MODEL_BASE_URL="https://your-provider.example/v1"
export GAMEBENCH_MODEL_API_KEY="your-api-key"
```

Set `model` in `profile.json` to the identifier served by your provider. The
included profile uses the `chat.completions` transport and reads credentials
from the named environment variables. Configure a model and endpoint that
support the required image input and tool calls.

The project is named **GameStation**. Existing `GAMEBENCH_*` environment
variables, `/opt/gamebench` container paths, and `game-bank` CLI names remain
implementation identifiers used by this release; use them as shown below.

### 4. Inspect tasks and check prerequisites

```bash
docker run --rm gamestation:0.2 list

docker run --rm \
  -v gamestation-cache:/opt/gamebench/games \
  gamestation:0.2 doctor --games baba_is_you
```

`list` and `doctor` do not call a model. Start with a game whose assets and
renderer pass `doctor`; omit `--games` to check the full catalogue.

### 5. Run an evaluation

Start with Baba Is You using an explicit GUI-only interface:

```bash
docker run --rm \
  -v gamestation-cache:/opt/gamebench/games \
  -v "$PWD/profile.json:/profile.json:ro" \
  -v "$PWD/results:/results" \
  -e GAMEBENCH_MODEL_BASE_URL \
  -e GAMEBENCH_MODEL_API_KEY \
  gamestation:0.2 run \
  --profile /profile.json \
  --games baba_is_you \
  --eval-scheme pure_gui \
  --output /results/baba-run-01
```

Omit `--games` to run the full registered catalogue. Use `--tasks` for explicit
task IDs, `--repeats` for repeated attempts, and `--jobs` for parallel episodes.
Each run needs a new or empty output directory. Increase parallelism only within
your host's game-rendering capacity and your provider's request limits.

The [Docker reference](docker/README.md) documents installation, charts,
verification, and single-task commands. Its older `gamebench:0.2` image tag can
be replaced with the `gamestation:0.2` tag built above.

## Local installation

A native installation requires Linux, Python 3.10 or newer, Xvfb, Mesa, Mono,
a JDK, and `gcc`/`g++`, plus the game-specific runtime dependencies.

```bash
python -m pip install -e '.[dev]'
python scripts/install_games.py \
  --source /path/to/installers \
  --dest "$HOME/gamestation-games"
source "$HOME/gamestation-games/env.sh"

python -m integrations.run_bank list
python -m integrations.run_bank doctor --games baba_is_you
python -m integrations.run_bank run \
  --profile profile.json \
  --games baba_is_you \
  --eval-scheme pure_gui \
  --output runs/baba-run-01
```

Use the same model profile and environment variables as in the Docker example.
[`setup_harness_runtime.py`](scripts/setup_harness_runtime.py) and
[`setup_portal_runtime.py`](scripts/setup_portal_runtime.py) check the local
runtime. The package also installs `game-harness`, `game-suite`, and `game-bank`
entry points.

## Games and installers

Counts below describe this checkout's default catalogue.

| Game | Environment variable | Installation source | Tasks |
| --- | --- | --- | ---: |
| Baba Is You | `BABA_GAME_DIR` | `.tar.gz` archive | 12 |
| Portal | `PORTAL_GAME_DIR` | `.tar.xz` archive; 32-bit runtime | 14 |
| Slay the Spire | `SPIRE_GAME_DIR` | Installed directory via `--spire-dir` | 24 |
| Into the Breach | `INTO_THE_BREACH_GAME_DIR` | GOG-style `.sh` installer | 18 |
| Kingdom Rush Frontiers | `KINGDOM_FRONTIERS_GAME_DIR` | GOG-style `.sh` installer | 16 |
| Terraria | `TERRARIA_GAME_DIR` | GOG-style `.sh` installer | 12 |
| Overcooked! 2 | `OVERCOOKED2_GAME_DIR` | GOG-style `.sh` installer | 18 |
| osu!mania | `OSU_GAME_ROOT` | Bundled osu!lazer AppImage; fetch charts separately | 12 |
| art of rally | `RALLY_GAME_DIR` | GOG-style `.sh` installer | 16 |
| **Total** | | | **142** |

## Evaluation and results

The paper reports two complementary metrics:

- **Task completion (TC):** whether an episode satisfies the native success
  condition, aggregated as a completion rate.
- **Task progress (TP):** a score from 0 to 100 based on verifiable milestones
  or adapted native scoring rules.

Both are evaluated from game states and events inaccessible to the agent.
Completion and progress are distinct: for example, defeating the Act I boss in
Slay the Spire satisfies the success condition, while its progress score tracks
advancement over four acts. A successful episode need not have TP = 100.

### Outputs from the current runner

A bank run writes `bank-result.json` alongside per-task episode directories:

```text
results/baba-run-01/
├── bank-result.json
└── <task-id>/
    └── run/                 # run-1, run-2, ... when repeating
        └── task-result.json
```

Episode artifacts also record the configuration, observations, actions, and
model interaction needed to inspect a trajectory. Inspect each result's score
unit before aggregating it: this release retains native units for art of rally
(m/s) and osu!mania (native score), and the runner excludes them from
`overall_points_mean`. That field averages per-game means for games scored on a
0–100 scale; it is not the paper's normalized all-game TP metric.

Unscored trials are listed with a reason and excluded from means rather than
assigned zero. `complete` indicates that every selected task has at least one
valid score; for repeated evaluations, also check each task's `valid_trials`
and `failed` entries. The paper uses three attempts per task under matched
initial states and action, game-time, and wall-clock budgets. Preserve the task
selection, attempts, game builds, renderer, scoring version, and harness
configuration when comparing or reproducing results.

## Repository layout

```text
bench/          Timing and rendering policies
harness/        Agent loop, actions, memory, adapters, and gameplay handbooks
integrations/   Native game bridges, evaluators, and task-bank runner
tasks/          Task definitions, scoring rules, and save fixtures
configs/        Model profiles and runtime configuration
scripts/        Asset installation, chart downloads, and runtime checks
docker/         Container runtime and installer fingerprints
docs/           Task design, rendering, timing, and development guides
third_party/    Vendored VISTA harness and third-party components
```

## Documentation

- [Docker runtime and commands](docker/README.md)
- [Model profile example](configs/model-profile.example.json)
- [Registered task catalogue](tasks/sets/native-games-gradient-v2.json)
- [Native task design](docs/native-task-design-details-20261020.md)
- [GPU rendering](docs/gpu-rendering.md)
- [Development and task extensions](docs/development.md)
- [Timing background](docs/model-timing.md): consult the current CLI and
  [`harness/runner.py`](harness/runner.py) for implemented budget accounting;
  this design document includes timing policies beyond the current default.

## Citation

If you use GameStation in your research, please cite:

```bibtex
@misc{shang2026gamestationbenchmarkingmultimodalagents,
      title={GameStation: Benchmarking Multimodal Agents on Long-Horizon Modern Games},
      author={Xiaoran Shang and Zhenyu Wu and Zonglin Li and Tianyao Cai and Qizhi Pei and Jinjie Gu and Feng Zhao and Lijun Wu},
      year={2026},
      eprint={2612.05164},
      archivePrefix={arXiv},
      primaryClass={cs.AI},
      url={https://arxiv.org/abs/2612.05164},
}
```

## License and acknowledgments

GameStation code is licensed under [Apache-2.0](LICENSE). The vendored VISTA
harness is MIT-licensed. osu!lazer is MIT-licensed, with bundled default assets
under CC BY-NC. Commercial games, music, and beatmaps remain the property of
their respective owners; users supply their own game installations. See
[NOTICE](NOTICE) and [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) for details.
