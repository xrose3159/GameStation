from types import SimpleNamespace
import pytest
from harness.provider_gateway import Gateway


@pytest.mark.parametrize('transport,options',[
    ('chat.completions',{'max_tokens':16384,'reasoning_effort':'low'}),
    ('responses',{'max_output_tokens':16384,'reasoning':{'effort':'high'}}),
    ('chat.completions',{'max_tokens':16384,'extra_body':{'thinking':{'type':'adaptive'},'output_config':{'effort':'low'}}}),
])
def test_explicit_effort_is_forwarded_and_recorded(monkeypatch,transport,options):
    sent=[]
    class Client:
        def __init__(self,**kwargs):
            self.chat=SimpleNamespace(completions=self);self.responses=self
        def with_options(self,**kwargs):return self
        def create(self,**kwargs):
            sent.append(kwargs)
            raw={'status':'completed','output':[]} if transport=='responses' else {'choices':[]}
            return SimpleNamespace(model_dump=lambda **kwargs:raw)
    monkeypatch.setattr('openai.OpenAI',Client)
    monkeypatch.setenv('TEST_MODEL_URL','https://example.invalid/v1')
    monkeypatch.setenv('TEST_MODEL_KEY','test-only')
    profile={'model':'test','transport':transport,'base_url_env':'TEST_MODEL_URL','api_key_env':'TEST_MODEL_KEY','request_options':options}
    gateway=Gateway(profile,20);gateway.complete([],[],20)
    assert gateway.metadata['request_options']==options
    assert gateway.metadata['parallel_tool_calls'] is False
    assert sent[0]['parallel_tool_calls'] is False
    assert all(sent[0][key]==value for key,value in options.items())


@pytest.mark.parametrize('transport,options',[
    ('chat.completions',{'reasoning_effort':'unbounded'}),
    ('chat.completions',{'reasoning':{'effort':'low'}}),
    ('responses',{'reasoning_effort':'low'}),
    ('responses',{'reasoning':{'effort':'low','summary':'detailed'}}),
    ('responses',{'reasoning':'low'}),
    ('chat.completions',{'extra_body':{'model':'override'}}),
    ('chat.completions',{'extra_body':{'thinking':{'type':'enabled'},'output_config':{'effort':'low'}}}),
    ('chat.completions',{'reasoning_effort':'low','extra_body':{'thinking':{'type':'adaptive'},'output_config':{'effort':'low'}}}),
])
def test_invalid_or_wrong_transport_effort_fails_before_request(monkeypatch,transport,options):
    monkeypatch.setenv('TEST_MODEL_URL','https://example.invalid/v1')
    monkeypatch.setenv('TEST_MODEL_KEY','test-only')
    with pytest.raises(ValueError):
        Gateway({'model':'test','transport':transport,'base_url_env':'TEST_MODEL_URL','api_key_env':'TEST_MODEL_KEY','request_options':options},20)


def test_gateway_compatibility_is_explicit_and_requests_one_choice(monkeypatch):
    sent=[]
    class Stream:
        def __enter__(self):return iter([{'choices':[{'index':1,'delta':{'content':'public'}}]},{'choices':[{'index':0,'delta':{},'finish_reason':'stop'}]}])
        def __exit__(self,*args):pass
    class Client:
        def __init__(self,**kwargs):self.chat=SimpleNamespace(completions=self)
        def with_options(self,**kwargs):return self
        def create(self,**kwargs):sent.append(kwargs);return Stream()
    monkeypatch.setattr('openai.OpenAI',Client)
    monkeypatch.setenv('TEST_MODEL_URL','https://example.invalid/v1');monkeypatch.setenv('TEST_MODEL_KEY','test-only')
    profile={'model':'test','transport':'chat.completions','base_url_env':'TEST_MODEL_URL','api_key_env':'TEST_MODEL_KEY','stream':True,'stream_compatibility':'content-block-choice-indices-v1'}
    gateway=Gateway(profile,20)
    assert gateway.complete([],[],20)['choices'][0]['message']['content']=='public'
    assert sent[0]['n']==1 and gateway.metadata['stream_compatibility']==profile['stream_compatibility']
    assert sent[0]['parallel_tool_calls'] is False
    with pytest.raises(ValueError):Gateway({**profile,'transport':'responses'},20)
    with pytest.raises(ValueError):Gateway({**profile,'stream':False},20)


def test_responses_stream_requests_a_single_action(monkeypatch):
    sent=[]
    class Stream:
        def __enter__(self):
            return iter([{'type':'response.completed','response':{
                'status':'completed','output':[{'type':'function_call','call_id':'one',
                    'name':'observe','arguments':'{"advance_ms":0}'}]}}])
        def __exit__(self,*args):pass
    class Client:
        def __init__(self,**kwargs):self.responses=self
        def with_options(self,**kwargs):return self
        def create(self,**kwargs):sent.append(kwargs);return Stream()
    monkeypatch.setattr('openai.OpenAI',Client)
    monkeypatch.setenv('TEST_MODEL_URL','https://example.invalid/v1')
    monkeypatch.setenv('TEST_MODEL_KEY','test-only')
    gateway=Gateway({'model':'test','transport':'responses','base_url_env':'TEST_MODEL_URL',
                     'api_key_env':'TEST_MODEL_KEY','stream':True},20)
    result=gateway.complete([],[],20)
    assert sent[0]['parallel_tool_calls'] is False
    assert len(result['choices'][0]['message']['tool_calls'])==1


def test_extra_api_keys_alternate_per_request(monkeypatch):
    monkeypatch.setenv('TEST_MODEL_URL','https://example.invalid/v1')
    monkeypatch.setenv('TEST_MODEL_KEY','key-a');monkeypatch.setenv('TEST_MODEL_KEY_2','key-b')
    profile={'model':'test','base_url_env':'TEST_MODEL_URL','api_key_env':'TEST_MODEL_KEY',
             'extra_api_key_envs':['TEST_MODEL_KEY_2']}
    gateway=Gateway(profile,20);used=[]
    gateway._complete=lambda messages,tools,timeout:used.append(gateway.client.api_key) or {}
    for _ in range(4):gateway.complete([],[],20)
    assert used==['key-a','key-b','key-a','key-b']
    assert gateway.metadata['api_key_rotation']['key_envs']==['TEST_MODEL_KEY','TEST_MODEL_KEY_2']
    gateway.abort_inflight()
    assert gateway.client.api_key=='key-b' and gateway.client is gateway._clients[1]
    # A key cooling down after a 429 is skipped; with every key cooling, rotation continues.
    gateway.cooling_keys={'TEST_MODEL_KEY'};used.clear()
    for _ in range(2):gateway.complete([],[],20)
    assert used==['key-b','key-b'] and gateway.current_key=='TEST_MODEL_KEY_2'
    gateway.cooling_keys={'TEST_MODEL_KEY','TEST_MODEL_KEY_2'};gateway.complete([],[],20)
    assert used[-1]=='key-a'
    assert 'api_key_rotation' not in Gateway({**profile,'extra_api_key_envs':[]},20).metadata
    monkeypatch.delenv('TEST_MODEL_KEY_2')
    with pytest.raises(ValueError,match='extra API key'):Gateway(profile,20)
