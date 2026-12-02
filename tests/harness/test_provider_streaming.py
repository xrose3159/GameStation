import pytest
from integrations.native_spire.streaming import chat_stream,responses_stream,IncompleteStreamError,ProviderStreamError
from integrations.native_spire.runner import normalize_response


def test_fragmented_tools_and_usage_require_a_finished_reply():
    chunks=[{'id':'request','model':'test','choices':[{'index':0,'delta':{'content':'Act.',
        'reasoning_content':'PRIVATE_REASONING','tool_calls':[{'index':0,'id':'c1','function':{'name':'obs','arguments':'{"advance_'}}]}}]},
        {'choices':[{'index':0,'delta':{'tool_calls':[{'index':0,'function':{'name':'erve','arguments':'ms":0}'}}]},'finish_reason':'tool_calls'}]},
        {'choices':[],'usage':{'prompt_tokens':10,'completion_tokens':20,'total_tokens':30}}]
    with pytest.raises(IncompleteStreamError):chat_stream(chunks[:1])
    reply=chat_stream(chunks);message=reply['choices'][0]['message']
    assert message['content']=='Act.' and 'PRIVATE_REASONING' not in str(reply)
    assert message['tool_calls']==[{'id':'c1','type':'function','function':{'name':'observe','arguments':'{"advance_ms":0}'}}]
    assert reply['usage']['total_tokens']==30


def test_responses_stream_discards_partial_function_call_without_terminal_event():
    partial={'type':'response.function_call_arguments.delta','delta':'{"advance_ms":0}'}
    with pytest.raises(IncompleteStreamError):responses_stream([partial])
    raw={'status':'completed','output':[{'type':'function_call','call_id':'c1','name':'observe','arguments':'{"advance_ms":0}'}]}
    reply=normalize_response(responses_stream([partial,{'type':'response.completed','response':raw}]))
    assert reply['choices'][0]['finish_reason']=='tool_calls'
    with pytest.raises(RuntimeError,match='stream failed'):
        responses_stream([{'type':'response.failed','response':{'error':{'message':'serving failed'}}}])


def test_truncated_stream_preserves_length_for_runner_rejection():
    reply=chat_stream([{'choices':[{'delta':{},'finish_reason':'length'}]}])
    assert reply['choices'][0]['finish_reason']=='length'
    assert reply['choices'][0]['message']['tool_calls']==[]


@pytest.mark.parametrize('assemble,events',[
    (responses_stream,[{'type':'response.failed','response':{'error':{'code':'rate_limit_exceeded','type':'too_many_requests'}}}]),
    (chat_stream,[{'error':{'code':'rate_limit_exceeded','type':'too_many_requests'}}]),
])
def test_streamed_rate_limit_keeps_status_for_paused_recovery(assemble,events):
    from harness.provider_recovery import retry_delay
    with pytest.raises(ProviderStreamError) as caught:assemble(events)
    assert caught.value.status_code==429
    assert retry_delay(caught.value,0)==60


@pytest.mark.parametrize('assemble', [responses_stream, chat_stream])
@pytest.mark.parametrize('error', [
    {'code': 'rate_limit_reached', 'type': 'too_many_requests'},
    {'code': 'gateway_specific_code', 'type': 'too_many_requests'},
])
def test_gateway_limit_aliases_use_bounded_rate_limit_recovery(assemble, error):
    from harness.provider_recovery import retry_delay
    events = ([{'type': 'response.failed', 'response': {'error': error}}]
              if assemble is responses_stream else [{'error': error}])
    with pytest.raises(ProviderStreamError) as caught:
        assemble(events)
    assert caught.value.status_code == 429
    assert retry_delay(caught.value, 0) == 60


@pytest.mark.parametrize('detail,expected', [
    ({'reason': 'max_output_tokens'}, 'length'),
    ({'reason': 'content_filter'}, 'content_filter'),
    ({'reason': 'unknown_provider_reason'}, 'incomplete'),
    (None, 'incomplete'),
])
def test_incomplete_response_retains_cause_and_never_releases_actions(detail, expected):
    raw = {'status': 'incomplete', 'incomplete_details': detail,
           'usage': {'input_tokens': 10811, 'output_tokens': 128, 'total_tokens': 10939},
           'output': [{'type': 'function_call', 'call_id': 'c1', 'name': 'observe',
                       'arguments': '{"advance_ms":100}'}]}
    reply = normalize_response(raw)
    assert reply['choices'][0]['finish_reason'] == expected
    assert reply['choices'][0]['message']['tool_calls'] == []
    assert reply['native_response'] is raw
    assert reply['usage']['completion_tokens'] == 128


def test_explicit_content_block_gateway_assembles_public_text_and_one_action():
    chunks=[{'choices':[{'index':0,'delta':{'role':'assistant'}}]},
            {'choices':[{'index':1,'delta':{'reasoning_content':'PRIVATE_ANALYSIS'}}]},
            {'choices':[{'index':1,'delta':{'content':'Move forward.'}}]},
            {'choices':[{'index':0,'delta':{'tool_calls':[{'index':2,'id':'one','function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]},
            {'choices':[{'index':0,'delta':{},'finish_reason':'tool_calls'}]},
            {'choices':[],'usage':{'prompt_tokens':10,'completion_tokens':20}}]
    with pytest.raises(RuntimeError,match='one streamed completion'):chat_stream(chunks)
    result=chat_stream(chunks,compatibility='content-block-choice-indices-v1')
    assert 'PRIVATE_ANALYSIS' not in str(result)
    message=result['choices'][0]['message']
    assert message['content']=='Move forward.' and len(message['tool_calls'])==1
    assert message['tool_calls'][0]['function']=={'name':'observe','arguments':'{"advance_ms":100}'}
    assert result['usage']=={'prompt_tokens':10,'completion_tokens':20}
    with pytest.raises(IncompleteStreamError):chat_stream(chunks[:4],compatibility='content-block-choice-indices-v1')


@pytest.mark.parametrize('choice',[
    {'index':1,'delta':{'tool_calls':[{'index':0,'function':{'name':'observe','arguments':'{}'}}]}},
    {'index':1,'delta':{'role':'assistant'}},
    {'index':1,'delta':{'content':'Different answer'},'finish_reason':'stop'},
    {'index':-1,'delta':{'content':'bad index'}},
    {'index':True,'delta':{'content':'bad index'}},
])
def test_compatibility_never_combines_alternative_tool_choices(choice):
    with pytest.raises(RuntimeError):
        chat_stream([{'choices':[choice]}],compatibility='content-block-choice-indices-v1')


def test_multiple_choices_in_one_chunk_still_rejected():
    with pytest.raises(RuntimeError,match='one streamed completion'):
        chat_stream([{'choices':[{'index':0,'delta':{'content':'first'}},{'index':1,'delta':{'content':'second'}}]}],compatibility='content-block-choice-indices-v1')
