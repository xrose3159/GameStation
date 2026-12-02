"""Run from the repository root: python -m integrations.native_spire --help."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil

from .protocol import validate_seed
from .runner import Gateway, ScriptedProvider, run_episode, validate_config
from .session import DEFAULT_GAME, write_json
from . import PROTOCOL
from .tasks import FULL_RUN_PROTOCOL


def smoke_actions(until_death=False, protocol=PROTOCOL):
    def click(x, y):
        return {'tool': 'mouse_click', 'args': {'x': x, 'y': y}}
    wait = {'tool': 'wait', 'args': {'seconds': 3}}
    if protocol == FULL_RUN_PROTOCOL:
        # Development seed 20261013: Talk, take 100 gold, Leave, first map node.
        # These are smoke-only decisions; normal runs begin before Talk.
        actions = [click(330, 660), wait, click(330, 551), wait, click(330, 661),
                   {'tool': 'wait', 'args': {'seconds': 5}}, click(363, 548),
                   {'tool': 'wait', 'args': {'seconds': 5}},
                   {'tool': 'mouse_move', 'args': {'x': 380, 'y': 660}}]
        for _ in range(20 if until_death else 3):
            actions.extend([click(1095, 580), wait])
        return actions
    actions = [click(363, 470), *[{'tool': 'wait', 'args': {'seconds': 5}} for _ in range(2)],
               *[click(1110, 506) for _ in range(3)], wait,
               {'tool': 'mouse_move', 'args': {'x': 380, 'y': 660}},
               {'tool': 'mouse_drag', 'args': {'x1': 380, 'y1': 660, 'x2': 955, 'y2': 380}}]
    for _ in range(20 if until_death else 2):
        # Fresh profiles show a one-time "No More Cards?" reshuffle tutorial.
        # This coordinate is its visible Got It button; no engine state is used.
        actions.extend([click(1110, 506), click(1095, 580), wait, click(743, 465)])
    return actions


def main():
    parser = argparse.ArgumentParser(description='Original Slay the Spire extension; separate from six-game scores')
    sub = parser.add_subparsers(dest='command', required=True)
    doctor = sub.add_parser('doctor', help='Check local dependencies; no game or API calls')
    doctor.add_argument('--game-dir', default=os.getenv('SPIRE_GAME_DIR', DEFAULT_GAME))
    for name in ('smoke', 'run'):
        child = sub.add_parser(name)
        child.add_argument('--game-dir', default=os.getenv('SPIRE_GAME_DIR', DEFAULT_GAME))
        child.add_argument('--output', required=True, help='New directory; existing output is never overwritten')
        child.add_argument('--config', default='configs/native-spire.yaml')
        if name == 'run':
            child.add_argument('--profile', required=True)
            child.add_argument('--seed')
            child.add_argument('--max-requests', type=int)
        else:
            child.add_argument('--until-death', action='store_true', help='Also exercise the real death/termination path')
            child.add_argument('--setup-only', action='store_true', help='Validate opening and capture it without playing')
    args = parser.parse_args()
    if args.command == 'doctor':
        game = Path(args.game_dir)
        checks = {'game_jar': (game / 'desktop-1.0.jar').is_file(),
                  'bundled_java': os.access(game / 'jre/bin/java', os.X_OK),
                  'javac': bool(os.getenv('JAVAC') or shutil.which('javac')),
                  'Xvfb': bool(shutil.which('Xvfb'))}
        for module in ('Xlib', 'PIL', 'openai', 'yaml'):
            checks[module] = importlib.util.find_spec(module) is not None
        print(json.dumps(checks, indent=2))
        return 0 if all(checks.values()) else 1
    import yaml
    config = yaml.safe_load(Path(args.config).read_text())
    profiles = config.pop('profiles', [])
    config = validate_config(config)
    if args.command == 'smoke':
        if validate_seed(config['seed']) != '20261013':
            parser.error('The scripted smoke is specific to seed 20261013')
        if args.setup_only and args.until_death:
            parser.error('--setup-only and --until-death are mutually exclusive')
        actions = ([{'tool': 'screenshot', 'args': {}}] if args.setup_only else
                   smoke_actions(args.until_death, config['protocol']))
        config.update(max_requests=len(actions), max_actions=len(actions), max_wall_seconds=300)
        provider = ScriptedProvider(actions)
    else:
        from bench.environment import load_environment
        load_environment()
        matches = [p for p in profiles if p['id'] == args.profile]
        if len(matches) != 1:
            parser.error('Choose a unique profile from the supplied config')
        if args.seed is not None:
            config['seed'] = args.seed
        if args.max_requests is not None:
            config['max_requests'] = args.max_requests
        config = validate_config(config)
        provider = Gateway(matches[0], config['request_timeout_seconds'])
    summary = run_episode(args.output, config, provider, args.game_dir, diagnostic=args.command == 'smoke')
    if args.command == 'smoke':
        final = summary.get('final_state', {})
        checks = {'episode_finished': summary['status'] == 'finished',
                  'no_invalid_calls': summary['invalid_responses'] == 0,
                  'no_serving_errors': summary['serving_errors'] == 0}
        if args.setup_only:
            checks.update(at_floor_zero=final.get('floor') == 0,
                          correct_ascension=final.get('ascension') == config['ascension'])
        else:
            checks.update(entered_first_battle=final.get('floor') == 1,
                          physical_end_turn_changed_hp=isinstance(final.get('hp'), int) and
                          final['hp'] < (68 if config['ascension'] == 20 else 80))
        if args.until_death:
            checks['death_detected'] = summary['outcome'] == 'dead'
        write_json(Path(args.output) / 'smoke_checks.json', checks)
        summary['smoke_checks'] = checks
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary['status'] == 'finished' and all(summary.get('smoke_checks', {}).values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
