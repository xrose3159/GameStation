"""任务配置:TaskConfig / YAML 注册表加载 / URL 构建 / 环境变量。"""

from __future__ import annotations

import os
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import yaml

from bench import GAME_HEIGHT, GAME_WIDTH, TPS

REPO_ROOT = Path(__file__).resolve().parent.parent
TASKS_FILE = REPO_ROOT / "tasks" / "task_list.yaml"

VALID_MODES = {"step", "live", "paused", "decision_pause", "action_time"}


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    return int(raw) if raw else default


def bench_headless() -> bool:
    """是否无头运行浏览器(默认无头)。"""
    return _env_bool("BENCH_HEADLESS", True)


def bench_outdir() -> Path:
    """结果输出根目录。"""
    return Path(os.environ.get("BENCH_OUTDIR", str(REPO_ROOT / "results")))


def bench_animate_advance() -> bool:
    """paused 大快进是否分帧动画播放(观摩用)。默认关闭:
    同步瞬移是正式路径;开启后动画等待会污染 decision_wall_s 等墙钟类指标。"""
    return _env_bool("BENCH_ANIMATE_ADVANCE", False)


@dataclass
class InitConfig:
    """传给游戏 URL 的初始化参数。"""

    map: str = "garden_1"
    waves: str = "waves_easy"
    speed: float = 1.0
    mode: str = "step"
    step_ticks: int = 180  # step 模式每 agent 步推进的游戏 tick 数(180 = 3 游戏秒)
    max_steps: int = 200
    max_game_seconds: int = 300
    no_progress_requests: int = 0  # 0 disables; requires an adapter progress key.

    # Configured motor costs, not measured human or model thinking time.
    action_seconds: dict[str, float] = field(default_factory=lambda: {
        "mouse_click": .2, "key_press": .1, "mouse_move": .15,
        "mouse_drag": .5, "screenshot": .05,
    })
    max_actions_per_decision: int = 10
    end_turn_seconds: float = 2.0  # game seconds; automatic release at the cap

    def validate(self) -> None:
        if type(self.no_progress_requests) is not int or self.no_progress_requests < 0:
            raise ValueError('no_progress_requests must be a nonnegative integer')
        if self.mode not in VALID_MODES:
            raise ValueError(f"mode 必须是 {VALID_MODES},got {self.mode}")
        if self.step_ticks <= 0:
            raise ValueError(f"step_ticks 必须为正,got {self.step_ticks}")
        if not math.isfinite(self.speed) or self.speed <= 0:
            raise ValueError(f"speed 必须为正,got {self.speed}")
        expected = {"mouse_click", "key_press", "mouse_move", "mouse_drag", "screenshot"}
        if not isinstance(self.action_seconds, dict) or set(self.action_seconds) != expected:
            raise ValueError(f"action_seconds must specify exactly {sorted(expected)}")
        for key, value in {**self.action_seconds, "end_turn_seconds": self.end_turn_seconds}.items():
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{key} must be finite and positive")
        if not 0 < self.end_turn_seconds <= 5:
            raise ValueError("end_turn_seconds must be in (0, 5]")
        if type(self.max_actions_per_decision) is not int or self.max_actions_per_decision <= 0:
            raise ValueError("max_actions_per_decision must be a positive integer")
        if self.max_steps <= 0:
            raise ValueError(f"max_steps 必须为正,got {self.max_steps}")


@dataclass
class TaskConfig:
    """一条评测任务 = 游戏 + 地图 + 波次表 + 速度 + 模式 + seed。"""

    task_id: str
    game: str
    game_file: str
    seed: int
    init_config: InitConfig = field(default_factory=InitConfig)
    difficulty: str = "unknown"
    win_condition: dict[str, Any] = field(default_factory=dict)
    description: str = ""

    def validate(self) -> None:
        self.init_config.validate()
        if not self.task_id or not self.game or not self.game_file:
            raise ValueError(f"task 缺少必填字段: {self.task_id!r}")


def _parse_init(raw: dict[str, Any] | None) -> InitConfig:
    return InitConfig(**{k: v for k, v in (raw or {}).items()})


def load_tasks(path: Path = TASKS_FILE) -> list[TaskConfig]:
    """从 YAML 加载全部任务定义。"""
    with open(path, encoding="utf-8") as f:
        rows = yaml.safe_load(f) or []
    tasks = []
    for row in rows:
        task = TaskConfig(
            task_id=row["task_id"],
            game=row["game"],
            game_file=row["game_file"],
            seed=int(row["seed"]),
            init_config=_parse_init(row.get("init_config")),
            difficulty=row.get("difficulty", "unknown"),
            win_condition=row.get("win_condition") or {},
            description=row.get("description", ""),
        )
        task.validate()
        tasks.append(task)
    return tasks


def get_task(task_id: str, path: Path = TASKS_FILE) -> TaskConfig:
    for task in load_tasks(path):
        if task.task_id == task_id:
            return task
    raise KeyError(f"task_id 不存在: {task_id}")


def build_url(server_base: str, task: TaskConfig) -> str:
    """构建游戏页 URL:?seed=&map=&waves=&speed=&mode=&step_ticks=。"""
    ic = task.init_config
    params = {
        "seed": task.seed,
        "map": ic.map,
        "waves": ic.waves,
        "speed": ic.speed,
        "mode": ic.mode,
        "step_ticks": ic.step_ticks,
    }
    return f"{server_base.rstrip('/')}/{task.game_file.lstrip('/')}?{urlencode(params)}"
