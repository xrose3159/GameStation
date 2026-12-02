def _create(game):
    if game=='into_the_breach':
        from .itb import IntoTheBreach
        return IntoTheBreach()
    if game=='overcooked2':
        from .overcooked2 import Overcooked2
        return Overcooked2()
    if game=='kingdom_rush_frontiers':
        from .kingdom import Kingdom
        return Kingdom()
    if game=='portal':
        from .portal import Portal
        return Portal()
    if game=='terraria':
        from .terraria import Terraria
        return Terraria()
    if game=='baba_is_you':
        from .baba import Baba
        return Baba()
    if game=='art_of_rally':
        from .rally import Rally
        return Rally()
    if game=='spire':
        from .spire import Spire
        return Spire()
    if game=='osu':
        from .osu import Osu
        return Osu()
    raise ValueError('Unknown original game')


def create(game, *, tool_mode=None):
    adapter=_create(game)
    if tool_mode is None:return adapter
    from harness.tool_modes import ToolModeAdapter
    return ToolModeAdapter(adapter,tool_mode)
