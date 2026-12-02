import json

import pytest

from harness.contracts import fields,tool
from harness.task_clock import TaskRunner,TaskVistaRunner
from harness.vista_backend import python_path
from test_public_plan import ClockFake
from test_runner import Fake,Provider


class BoundFake(ClockFake):
    def __init__(self):super().__init__();self.executed=[]
    def tools(self):
        return [tool('step','Move an explicit test amount.',{'observation_id':{'type':'string'},'amount':{'type':'integer'}})]
    def execute(self,name,args,observation):
        fields(args,('observation_id','amount'))
        assert name=='step' and args['observation_id']==observation.id
        self.executed.append(dict(args));return {'moved':args['amount']}


@pytest.mark.parametrize('runner_type',[TaskRunner,TaskVistaRunner])
@pytest.mark.parametrize('note_channel',['assistant_text','tool_argument'])
def test_action_binds_to_its_request_without_model_copying_an_id(tmp_path,runner_type,note_channel):
    if runner_type is TaskVistaRunner and not python_path().is_file():pytest.skip('VISTA absent')
    observations=[]
    def choose(messages):
        observation=json.loads(messages[-1]['content'][0]['text'])['observation'];observations.append(observation['observation_id'])
        for t in runner.tools():
            schema=t['function']['parameters']
            assert 'observation_id' not in schema['properties'] and 'observation_id' not in schema['required']
        assert 'REQUEST-BOUND ACTIONS' in messages[0]['content']
        assert 'Bind action observation_id to the current observation.' not in messages[0]['content']
        assert 'gui_input 必须给 observation_id' not in messages[0]['content']
        assert 'gui_input 必须给 advance_ms 和 events' in messages[0]['content']
        args={'amount':len(observations),'advance_ms':100}
        if note_channel=='tool_argument':args['public_note']='Moving one step.'
        return {'choices':[{'message':{'tool_calls':[{'id':f'call-{len(observations)}','function':{'name':'step','arguments':json.dumps(args)}}]}}]}
    adapter=BoundFake();adapter.tool_mode='gui'
    runner=runner_type(adapter,Provider(choose),tmp_path/'run',max_calls=2,wall_seconds=15,
                       observation_binding='request',public_note_channel=note_channel)
    assert runner.run()['status']=='call_budget'
    assert adapter.windows==[100,100]
    assert [a['observation_id'] for a in adapter.executed]==observations
    receipts=[json.loads(l) for l in (tmp_path/'run/tools.jsonl').read_text().splitlines()]
    assert all('observation_id' not in r['arguments'] for r in receipts)
    assert [r['observation_binding']['observation_id'] for r in receipts]==observations


@pytest.mark.parametrize('runner_type',[TaskRunner,TaskVistaRunner])
def test_explicit_stale_id_is_rejected_instead_of_silently_rebased(tmp_path,runner_type):
    if runner_type is TaskVistaRunner and not python_path().is_file():pytest.skip('VISTA absent')
    reply={'choices':[{'message':{'tool_calls':[{'function':{'name':'step',
        'arguments':json.dumps({'amount':1,'advance_ms':100,'observation_id':'old'})}}]}}]}
    adapter=BoundFake()
    result=runner_type(adapter,Provider(lambda _:reply),tmp_path/'run',max_calls=1,wall_seconds=15,
                       observation_binding='request').run()
    assert result['status']=='call_budget' and not adapter.executed and not adapter.windows
    assert 'no supplied identifier was rewritten' in (tmp_path/'run/tools.jsonl').read_text()


def test_request_binding_rejects_unpaused_adapters(tmp_path):
    with pytest.raises(ValueError,match='paused simulation'):
        TaskRunner(Fake(),Provider(lambda _:None),tmp_path/'run',observation_binding='request')
