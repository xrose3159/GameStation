"""Player-side tool plugins for the VISTA-Codex worker (Python 3.12).

A plugin is one decorated function that returns a ToolBinding for a
PlayerContext; the worker adds every enabled plugin to the context's tools and
to the agent profile, after the game tools and the upstream VISTA tools, so
adding a tool needs no other edit. Each plugin declares its capability and
state effect, which TaskRuntime checks (an action must change the
environment, a memory writer must declare a memory effect, and so on).

Game actions are not plugins: they come from the parent's physical-action
profile (harness/gui_actions.py) and run on the native game.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class PlayerTool:
    name: str
    build: Callable  # (PlayerContext) -> ToolBinding
    # Games for which the tool is offered; None offers it everywhere.
    games: frozenset | None = None


REGISTRY: dict[str, PlayerTool] = {}


def player_tool(name, *, games=None):
    def register(build):
        if name in REGISTRY:
            raise ValueError(f'Duplicate player tool: {name}')
        REGISTRY[name] = PlayerTool(name, build, frozenset(games) if games else None)
        return build
    return register


def enabled(game, select=()):
    """Plugin names for a game; select entries '-name' drop and '+name' add a plugin."""
    names = [t.name for t in REGISTRY.values() if t.games is None or game in t.games]
    for entry in select:
        sign, name = entry[:1], entry[1:]
        if name not in REGISTRY or sign not in '+-':
            raise ValueError(f'Unknown player tool selection: {entry}')
        if sign == '-' and name in names:
            names.remove(name)
        elif sign == '+' and name not in names:
            names.append(name)
    return tuple(names)


def bindings(context, names):
    out = []
    for name in names:
        binding = REGISTRY[name].build(context)
        if binding.spec.name != name:
            raise ValueError(f'Player tool {name} built a binding named {binding.spec.name}')
        out.append(binding)
    return tuple(out)
