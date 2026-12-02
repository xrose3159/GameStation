"""Versioned evaluation schemes defining game controls and assistance."""
SCHEMES = ('pure_gui', 'gui_harness', 'vista_gui', 'legacy')
VERSION = 'gui-eval-schemes-v12'


def resolve_tool_mode(scheme, mode=None):
    if scheme not in SCHEMES:
        raise ValueError('Unknown evaluation scheme')
    if scheme != 'legacy':
        expected = 'gui' if scheme in ('pure_gui', 'vista_gui') else 'hybrid'
        if mode not in (None, expected):
            raise ValueError(f'{scheme} requires --tool-mode {expected}')
        return expected
    return mode or 'hybrid'


def instruction(scheme):
    if scheme in ('legacy', 'vista_gui'):
        # vista_gui: the VISTA worker supplies its own context/memory instructions.
        return ''
    common = ('Each request is rebuilt from scratch. It contains the current full screenshot, '
              'the public game clock, held GUI inputs, the last 10 rounds (your visible text, the tool call and its '
              'result or error) each with the screenshot you saw when choosing that action, and up to 100 earlier '
              'rounds as text only (earlier_rounds_text_only, oldest first). Act on the current screenshot; '
              'use the earlier rounds and screenshots to notice whether your recent actions changed the game. '
              'Write brief reasoning text before the tool call if it will help your next decisions; '
              'it is shown back in later rounds. Image labels are not filesystem paths. ')
    if scheme == 'pure_gui':
        return common + 'No structured game state is supplied. Only the listed game-specific physical GUI actions are available. No persistent notes or history tools. '
    return common + ('Where a game supplies it, observation.state.game is public structured game state '
                     '(what a player can see or open on screen); otherwise read the screenshot. '
                     'GUI inputs and the listed game-specific tools are available. '
                     'Notes: write_note replaces the whole guide (learned facts) or working (current progress/plan) note; '
                     'both are shown in every later request. Notes are your own unverified text, not game hints. '
                     'history returns older text-only rounds from before the 110 already included. '
                     'No image retrieval, crop or pixel-reading tools are available. ')


def metadata(scheme):
    if scheme == 'vista_gui':
        return {'name': scheme, 'contract': VERSION + '+vista', 'game_controls': 'physical-gui',
                'state_policy': 'pixels-and-clock-only',
                'context': 'vista-fresh-context: current screenshot, guide/working notes, last 8 receipts',
                'history_and_notes': True, 'note_limits_chars': {'guide': 65536, 'working': 16384},
                'automatic_public_plan': False,
                'image_policy': 'current full screenshot (PNG); older delivered screenshots via VISTA inspect/read_pixels',
                'image_inspection_tools': True}
    new = scheme != 'legacy'
    return {'name': scheme, 'contract': VERSION if new else 'legacy',
            'game_controls': {'pure_gui':'physical-gui','gui_harness':'gui-plus-game-specific','legacy':'adapter-defined'}[scheme],
            'state_policy': {'pure_gui':'pixels-and-clock-only','gui_harness':'pixels-clock-and-game-public-state',
                             'legacy':'adapter-defined'}[scheme],
            'context': 'rebuilt-recent-10-rounds-with-screenshots-plus-100-text-rounds' if new else 'fresh',
            'history_and_notes': scheme == 'gui_harness' if new else 'variant-defined',
            'note_limits_chars': {'guide': 65536, 'working': 16384} if scheme == 'gui_harness' else None,
            'automatic_public_plan': False if new else 'variant-defined',
            'image_policy': ('current full screenshot (PNG) plus the screenshots of the last 10 rounds (JPEG q85); '
                             'no crops or image retrieval tools') if new
                            else 'adapter-supplied frames with labels; no automatic historical image listing',
            'image_inspection_tools': False if new else 'backend-and-variant-defined'}
