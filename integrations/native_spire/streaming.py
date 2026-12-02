"""Assemble an entire provider reply before releasing any tool to the runner."""


class IncompleteStreamError(RuntimeError):
    pass


class ProviderStreamError(RuntimeError):
    """Preserve transient service status even when HTTP streaming began with 200."""
    def __init__(self,error):
        error=error if isinstance(error,dict) else {'message':str(error)}
        self.body={'error':error}
        statuses={
            'rate_limit_exceeded':429,'rate_limit_reached':429,'too_many_requests':429,'rate_limit_error':429,
            'server_error':500,'internal_server_error':500,'api_error':500,
            'overloaded_error':503,'service_unavailable':503,
        }
        self.status_code=(error.get('status_code') or statuses.get(error.get('code'))
                          or statuses.get(error.get('type')))
        super().__init__('Provider response stream failed: '+str(error))


def payload(value):
    return value.model_dump(exclude_none=True) if hasattr(value,'model_dump') else value


def responses_stream(events):
    final=None
    for event in events:
        value=payload(event);kind=value.get('type')
        if kind in ('response.completed','response.incomplete'):final=value['response']
        elif kind in ('error','response.failed'):
            raise ProviderStreamError(value.get('error') or value.get('response',{}).get('error') or value)
    if final is None:raise IncompleteStreamError('Responses stream ended without its terminal response; partial tools discarded')
    return payload(final)


def chat_stream(events, *, compatibility='strict'):
    if compatibility not in ('strict','content-block-choice-indices-v1'):
        raise ValueError('Unknown chat stream compatibility policy')
    content=[];calls={};reason=None;usage=None;identifier=None;model=None
    for event in events:
        chunk=payload(event);identifier=chunk.get('id',identifier);model=chunk.get('model',model)
        if chunk.get('error'):raise ProviderStreamError(chunk['error'])
        if chunk.get('usage'):usage=chunk['usage']
        choices=chunk.get('choices',[])
        if len(choices)>1:raise RuntimeError('Expected one streamed completion choice')
        for choice in choices:
            index=choice.get('index',0)
            delta=choice.get('delta',{})
            if type(index) is not int or index<0:raise RuntimeError('Invalid streamed choice index')
            if index!=0:
                # This opt-in gateway policy is for n=1 requests whose text
                # content-block indices were incorrectly put in choice.index.
                # All tool fragments and the single finish marker must still be
                # in choice 0. Never combine independent tool-bearing choices.
                if (compatibility!='content-block-choice-indices-v1'
                        or choice.get('finish_reason') is not None
                        or not delta or set(delta)-{'content','reasoning_content'}):
                    raise RuntimeError('Expected one streamed completion choice')
            if choice.get('finish_reason') is not None:reason=choice['finish_reason']
            if delta.get('content'):content.append(delta['content'])
            # Provider-private reasoning is not a public decision summary.
            for fragment in delta.get('tool_calls',[]):
                index=fragment['index']
                call=calls.setdefault(index,{'id':'','type':'function','function':{'name':'','arguments':''}})
                if fragment.get('id'):call['id']=fragment['id']
                fn=fragment.get('function',{})
                for key in ('name','arguments'):
                    if fn.get(key):call['function'][key]+=fn[key]
    if reason is None:raise IncompleteStreamError('Chat stream ended without finish_reason; partial tools discarded')
    result={'id':identifier,'model':model,'choices':[{'finish_reason':reason,'message':{
        'role':'assistant','content':''.join(content),'tool_calls':[calls[i] for i in sorted(calls)]}}]}
    if usage is not None:result['usage']=usage
    return result
