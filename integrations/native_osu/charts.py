"""Pinned original resources and native identity; private to launch and scoring."""
import json
from pathlib import Path
from integrations.scoring_cache import read_text

REGISTRY = Path(__file__).with_name('charts.json')
DEFAULT_CHART = 'renatus-normal-7k'


def select(chart_id=DEFAULT_CHART):
    matches=[c for c in json.loads(read_text(REGISTRY))['charts'] if c['id']==chart_id]
    if len(matches)!=1:raise ValueError('Unknown pinned original osu! chart')
    return matches[0]


def verify_identity(config, raw):
    native=raw.get('native_chart')
    if not isinstance(native,dict):raise ValueError('Missing native osu! chart identity')
    expected={'beatmap_id':config['beatmap_id'],'sha256':config['chart_sha256'],
        'md5':config['chart_md5'],'difficulty_name':config['version'],
        'keys':config['keys'],'original_ruleset_id':3,
        'live_ruleset_type':'osu.Game.Rulesets.Mania.ManiaRuleset',
        'note_heads':config['note_heads'],'mods':[],'rate':1}
    for key,value in expected.items():
        observed=native.get(key)
        if isinstance(observed,bool) or observed!=value:
            raise ValueError('Native osu! chart identity mismatch: '+key)
    return native
