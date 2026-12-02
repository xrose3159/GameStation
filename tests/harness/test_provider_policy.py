import json
import pytest

from harness import provider_policy
from harness.provider_policy import disabled_provider, require_provider_enabled
from harness.recovery_registry import discover_jobs
from integrations.native_spire.runner import Gateway


@pytest.fixture(autouse=True)
def policy_file(tmp_path, monkeypatch):
    path = tmp_path / 'provider-policy.json'
    path.write_text(json.dumps({'disabled_providers': [{
        'name': 'theta', 'environment_variables': ['GAMEBENCH_THETA_BASE_URL', 'GAMEBENCH_THETA_API_KEY'],
        'hosts': ['theta.example.com']}]}))
    monkeypatch.setattr(provider_policy, 'POLICY', path)
    monkeypatch.setattr('harness.recovery_registry.disabled_provider', provider_policy.disabled_provider)
    return path


@pytest.mark.parametrize('kwargs', [
    {'row': {'gateway': 'theta'}}, {'row': {'agent': 'kimik3-theta'}},
    {'profile': {'base_url_env': 'GAMEBENCH_THETA_BASE_URL'}},
    {'profile': {'api_key_env': 'GAMEBENCH_THETA_API_KEY'}},
    {'base_url': 'https://theta.example.com/v1'}])
def test_theta_is_disabled_by_label_credentials_or_endpoint(kwargs):
    assert disabled_provider(**kwargs) == 'theta'
    with pytest.raises(ValueError, match='disabled by project policy'):
        require_provider_enabled(**kwargs)


def test_other_providers_remain_enabled():
    assert disabled_provider(profile={'base_url_env': 'GLM_BASE_URL', 'api_key_env': 'GLM_API_KEY'},
                             row={'gateway': 'glink', 'agent': 'kimik3-glink'},
                             base_url='https://api.example.com/v1') is None


def test_gateway_rejects_theta_before_loading_sdk_or_sending_request():
    with pytest.raises(ValueError, match='disabled by project policy: theta'):
        Gateway({'model': 'Kimi-K3', 'base_url_env': 'GAMEBENCH_THETA_BASE_URL',
                 'api_key_env': 'GAMEBENCH_THETA_API_KEY'}, timeout=10)


def test_discovery_removes_existing_theta_jobs_and_never_enrolls_profile_alias(tmp_path):
    path = tmp_path/'run';path.mkdir()
    (path/'run_local.py').write_text('pass')
    (path/'launch.json').write_text(json.dumps({'command': ['python', 'run_local.py']}))
    (path/'model-profile.json').write_text(json.dumps({'model': 'unlisted-model',
        'base_url_env': 'GAMEBENCH_THETA_BASE_URL'}))
    jobs = [{'id': 'theta', 'agent': 'kimik3-theta', 'directory': str(path), 'state': 'scheduled'}]
    assert discover_jobs([{'id': 'alias', 'agent': 'alias', 'run_directory': str(path)}], jobs) == []
    assert jobs == []


