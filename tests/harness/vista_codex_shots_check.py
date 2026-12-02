"""Parent-side VISTA-Codex checks: screenshot arguments and per-game handbooks.

Run with the runtime Python: python tests/harness/vista_codex_shots_check.py
Uses no native game and no model.
"""
from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from harness import gui_actions
from harness.vista_codex_backend import VistaCodexRunner as R

GAMES = ('baba_is_you', 'overcooked2', 'art_of_rally', 'spire', 'into_the_breach', 'kingdom_rush_frontiers',
         'terraria', 'portal', 'osu')
# Phrases of the pure_gui protocol that must not reach a VISTA-Codex player.
# spire's common handbook mentions observation.state only to say pure_gui has none; pure_gui gets the same text.
STALE = ('gui_input', '只有一张截图', '每轮只有当前完整截图', 'advance_ms', '至少 200 ms', '至少相隔 200',
         '不能中途截图')


def runner(game, hz=60):
    image = Image.new('RGB', (1280, 720))
    return SimpleNamespace(adapter=SimpleNamespace(game=game, clock_hz=hz),
                           current=SimpleNamespace(id='o1', frames=[SimpleNamespace(image=image)]))


def raises(call):
    try:
        call()
    except ValueError:
        return True
    return False


def main():
    osu, spire = runner('osu'), runner('spire', 20)
    shot = lambda r, name, args: R._shot_frames(r, name, args)
    checks = {
        'no screenshot args': shot(osu, 'wait', {'duration_ms': 600}) == ((), 0),
        'shots to frames': shot(osu, 'wait', {'duration_ms': 600, 'screenshots_at_ms': [200, 400]}) == ((12, 24), 0),
        '50 ms interval accepted': shot(osu, 'wait', {'duration_ms': 200, 'screenshots_at_ms': [50, 100, 150]})[0]
                                   == (3, 6, 9),
        'too close refused': raises(lambda: shot(osu, 'wait', {'duration_ms': 200, 'screenshots_at_ms': [20]})),
        'shot at end is the current one': shot(osu, 'wait', {'duration_ms': 600, 'screenshots_at_ms': [300, 600]})
                                           == ((18,), 0),
        'shot after end refused': raises(lambda: shot(osu, 'wait', {'duration_ms': 200, 'screenshots_at_ms': [300]})),
        # click is 100 ms = 2 frames at 20 Hz; 500 ms after it = 10 frames; the input end is sampled.
        'observe_after on click': shot(spire, 'click', {'x': 5, 'y': 5, 'observe_after_ms': 500}) == ((2,), 10),
        'shots inside observe_after': shot(spire, 'click', {'x': 5, 'y': 5, 'observe_after_ms': 500,
                                                            'screenshots_at_ms': [300]}) == ((2, 6), 10),
        'too many with observe_after': raises(lambda: shot(osu, 'wait', {
            'duration_ms': 5000, 'observe_after_ms': 500, 'screenshots_at_ms': list(range(400, 4000, 400))})),
        'bad observe_after': raises(lambda: shot(osu, 'wait', {'duration_ms': 200, 'observe_after_ms': -1})),
        'region accepted': R._region(osu, {'screenshot_region': {'x': 0, 'y': 600, 'width': 1280, 'height': 120}})
                           == {'x': 0, 'y': 600, 'width': 1280, 'height': 120},
        'region outside refused': raises(lambda: R._region(osu, {'screenshot_region': {
            'x': 1200, 'y': 0, 'width': 200, 'height': 100}})),
        'region too small refused': raises(lambda: R._region(osu, {'screenshot_region': {
            'x': 0, 'y': 0, 'width': 8, 'height': 100}})),
    }
    for game in GAMES:
        text, select = R.handbook(runner(game))
        stale = [p for p in STALE if p in text]
        checks[f'{game} handbook'] = not stale and text.startswith('VISTA-Codex 通用协议') and select == ()
        if stale:
            print(game, 'stale:', stale)
        tools = R.game_tools(SimpleNamespace(adapter=SimpleNamespace(tools=lambda g=game: gui_actions.tools(g, 60))))
        checks[f'{game} tool schemas'] = all({'screenshots_at_ms', 'observe_after_ms', 'screenshot_region'}
                                             <= set(t['function']['parameters']['properties']) for t in tools)
    for name, passed in checks.items():
        print('PASS' if passed else 'FAIL', name)
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
