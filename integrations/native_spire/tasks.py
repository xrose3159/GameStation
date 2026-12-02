"""Versioned tasks and reproducible, pre-launch profile preparation."""
from . import PROTOCOL

FULL_RUN_PROTOCOL = 'native-spire-a20-fullrun-v0.1'
GRADIENT_PROTOCOL = 'native-spire-gradient-fullrun-v2'
TASKS = {
    PROTOCOL: {'character': 'IRONCLAD', 'ascension': 0, 'goal': 'act1_complete',
               'profile': 'fresh-unlocks', 'opening': 'map'},
    FULL_RUN_PROTOCOL: {'character': 'IRONCLAD', 'ascension': 20, 'goal': 'act3_complete',
                        'profile': 'fully-unlocked-a20-v1', 'opening': 'neow'},
}


def task_spec(protocol, character='IRONCLAD', ascension=20):
    if protocol == GRADIENT_PROTOCOL:
        if character not in ('IRONCLAD', 'THE_SILENT', 'DEFECT', 'WATCHER') or type(ascension) is not int or ascension not in (0, 10, 20):
            raise ValueError('Unsupported native gradient character/ascension')
        return {'character':character, 'ascension':ascension, 'goal':'heart_defeated',
                'profile':'fully-unlocked-ending-v2', 'opening':'neow'}
    if protocol not in TASKS:
        raise ValueError('Unsupported native protocol')
    return dict(TASKS[protocol])


def a20_preferences():
    # Ordinary persistent preferences, written only into a new episode before
    # launch. No autosave restoration, gameplay mutations, or copied user profile.
    # UnlockLevel=5 lets the original UnlockTracker restore all earned bundles.
    # NEOW_SKIP means the first-ever run's skipped Neow has already happened.
    tips = ['NEOW_SKIP', 'NEOW_INTRO', 'NO_FTUE', 'COMBAT_TIP', 'BLOCK TIP', 'POWER_TIP',
            'M_POWER_TIP', 'ENERGY_USE_TIP', 'SHUFFLE_TIP', 'POTION_TIP',
            'CARD_REWARD_TIP', 'INTENT_TIP', 'RELIC_TIP']
    return {
        'STSDataVagabond': {'WIN_COUNT': '1', 'ASCENSION_LEVEL': '20', 'LAST_ASCENSION_LEVEL': '20'},
        'STSUnlockProgress': {c + 'UnlockLevel': '5' for c in
                              ('IRONCLAD', 'THE_SILENT', 'DEFECT', 'WATCHER')},
        'STSUnlocks': {'The Silent': '2', 'Defect': '2', 'Watcher': '2'},
        # Avoid the first-time profile's forced boss order, particularly at A20.
        'STSSeenBosses': {name: '1' for name in
                          ('SLIME', 'GUARDIAN', 'GHOST', 'CHAMP', 'AUTOMATON', 'COLLECTOR',
                           'CROW', 'DONUT', 'WIZARD')},
        'STSTips': {name: 'true' for name in tips},
    }


def gradient_preferences(ascension):
    task_spec(GRADIENT_PROTOCOL, ascension=ascension)
    prefs = a20_preferences()
    for name in ('STSDataVagabond', 'STSDataTheSilent', 'STSDataDefect', 'STSDataWatcher'):
        prefs[name] = {'WIN_COUNT':'1', 'ASCENSION_LEVEL':'20', 'LAST_ASCENSION_LEVEL':str(ascension)}
    prefs['STSPlayer'] = {'name':'gamebench', 'alias':'gamebench',
                         **{c+'_WIN':'true' for c in ('IRONCLAD','THE_SILENT','DEFECT')}}
    return prefs
