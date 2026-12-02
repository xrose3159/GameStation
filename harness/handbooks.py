"""Versioned public rules; no hidden task solution or live-state policy."""
from pathlib import Path
import re

VERSION = 'public-game-handbooks-v4-task-aware'
GAMES = ('into_the_breach','overcooked2','kingdom_rush_frontiers','baba_is_you','art_of_rally','spire','osu','terraria','portal')


def render_binding(instructions, observation_binding):
    if observation_binding not in ('explicit', 'request'):
        raise ValueError('Unknown handbook observation binding')
    return re.sub(r'\{\{explicit:([^{}]*)\}\}',
                  lambda match: match[1] if observation_binding == 'explicit' else '',
                  instructions)


def agent_instructions(adapter, *, observation_binding='explicit'):
    frozen=getattr(adapter,'_frozen_agent_instructions',None)
    if frozen is not None:return render_binding(frozen, observation_binding)
    if adapter.game not in GAMES:
        return render_binding(adapter.objective, observation_binding)
    directory=Path(__file__).with_suffix('')
    if getattr(adapter,'simple_actions',False):
        # The current protocol has its own concise physical guide. Legacy guides describe the raw
        # timeline and must not leak unavailable tools into the new GUI prompt.
        shared=directory/'common'/(adapter.game+'.md')
        from .gui_actions import VERSION as action_version
        instructions=adapter.objective+'\n\n'+action_version+'\n'+(shared.read_text(encoding='utf-8') if shared.is_file() else '')
        if adapter.tool_mode=='hybrid':
            from .gui_actions import names
            extras=[t['function']['name'] for t in adapter.tools() if t['function']['name'] not in names(adapter.game)]
            if extras:
                instructions+='\nAdditional game tools: '+', '.join(extras)+'. Use each listed schema; these tools keep their advance_ms timing.'
            else:
                instructions+='\nThis game has no additional harness game-control tools; its physical controls match pure_gui.'
        adapter._frozen_agent_instructions=instructions
        return render_binding(instructions, observation_binding)
    common=directory/'common'/(adapter.game+'.md')
    shared=common.read_text(encoding='utf-8') if common.is_file() else ''
    if getattr(adapter,'tool_mode',None)=='gui':directory=directory/'gui'
    guide = (directory / (adapter.game + '.md')).read_text(encoding='utf-8')
    instructions=adapter.objective + '\n\n' + VERSION + '\n' + shared + '\n' + guide
    # Freeze on the first post-start request, after the native fixture has set
    # its task objective. Files edited during a long run cannot alter its rules.
    adapter._frozen_agent_instructions=instructions
    return render_binding(instructions, observation_binding)
