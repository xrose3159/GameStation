"""Project provider preferences, applied before API work and automatic dispatch."""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

POLICY = Path(os.environ.get('GAMEBENCH_PROVIDER_POLICY',
                             Path(__file__).resolve().parents[1]/'configs/provider-policy.json'))


def disabled_provider(profile=None, row=None, base_url=None):
    policy = json.loads(POLICY.read_text()) if POLICY.exists() else {}
    profile, row = profile or {}, row or {}
    for provider in policy.get('disabled_providers', []):
        name = provider['name'].lower()
        if (str(row.get('gateway', '')).lower() == name
                or str(row.get('agent', '')).lower().endswith('-'+name)):
            return name
        if any(profile.get(key) in provider.get('environment_variables', [])
               for key in ('base_url_env', 'api_key_env')):
            return name
        url = base_url or profile.get('base_url')
        if url and urlsplit(url).hostname in provider.get('hosts', []):
            return name
    return None


def require_provider_enabled(profile=None, row=None, base_url=None):
    provider = disabled_provider(profile, row, base_url)
    if provider:
        raise ValueError('Provider disabled by project policy: '+provider)
