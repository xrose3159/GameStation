"""bench.config:YAML 加载、校验、URL 构建。"""

from pathlib import Path

import pytest

from bench.config import (
    InitConfig,
    TaskConfig,
    build_url,
    get_task,
    load_tasks,
)


def test_load_tasks_all_valid():
    tasks = load_tasks()
    assert len(tasks) >= 7
    for task in tasks:
        assert task.task_id
        assert task.game_file.startswith("games/")
        assert task.init_config.mode in {"step", "live", "paused", "decision_pause", "action_time"}


def test_get_task_by_id():
    task = get_task("td-g1-easy-s1.0")
    assert task.game == "tower-defense"
    assert task.seed == 20260928
    assert task.init_config.map == "garden_1"
    assert task.init_config.step_ticks == 180


def test_get_task_missing_raises():
    with pytest.raises(KeyError):
        get_task("no-such-task")


def test_invalid_mode_rejected():
    with pytest.raises(ValueError, match="mode"):
        InitConfig(mode="turbo").validate()


def test_invalid_step_ticks_rejected():
    with pytest.raises(ValueError, match="step_ticks"):
        InitConfig(step_ticks=0).validate()


def test_build_url_params_roundtrip():
    task = get_task("td-g1-easy-s1.0")
    url = build_url("http://127.0.0.1:8000/", task)
    assert url.startswith("http://127.0.0.1:8000/games/tower-defense/index.html?")
    assert "seed=20260928" in url
    assert "map=garden_1" in url
    assert "waves=waves_easy" in url
    assert "mode=step" in url
    assert "step_ticks=180" in url
    # speed 浮点序列化后仍能被 Number() 解析
    assert "speed=1.0" in url


def test_task_missing_field_rejected():
    # task_id/game/game_file 非空 + init_config 数值合法均由 validate 把关
    with pytest.raises(ValueError):
        TaskConfig(task_id="x", game="y", game_file="z", seed=1,
                   init_config=InitConfig(step_ticks=-5)).validate()