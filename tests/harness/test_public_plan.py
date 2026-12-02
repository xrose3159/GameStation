import json

import pytest

from harness.public_plan import extract, MAX_CHARACTERS
from harness.task_clock import TaskRunner, TaskVistaRunner
from harness.vista_backend import python_path
from test_runner import Fake, Provider


class ClockFake(Fake):
    native_decision_clock = True

    def __init__(self):
        super().__init__()
        self.windows = []

    def advance_window(self, ms):
        self.windows.append(ms)
        return {'paused': True, 'elapsed_game_seconds': sum(self.windows) / 1000}


@pytest.mark.parametrize('runner_type', [TaskRunner, TaskVistaRunner])
@pytest.mark.parametrize('variant', ['full', 'no_memory'])
def test_public_plan_survives_fresh_context_without_extra_action(tmp_path, runner_type, variant):
    if runner_type is TaskVistaRunner and not python_path().is_file():
        pytest.skip('VISTA runtime is not installed')
    requests = []
    plan = 'The left passage is open. Next check the exit before moving.'
    updated = 'Exit checked. Keep the current position while inspecting the door.'

    def choose(messages):
        payload = json.loads(messages[-1]['content'][0]['text'])
        requests.append(payload)
        n = len(requests)
        if variant == 'no_memory':
            assert 'public_plan' not in payload
            assert 'as public_plan' not in messages[0]['content']
        elif n > 1:
            assert payload['public_plan']['text'] == (updated if n == 11 else plan)
            assert payload['public_plan']['call'] == (10 if n == 11 else 1)
        text = plan if n == 1 else updated if n == 10 else ''
        return {'choices': [{'message': {'content': text,
            'reasoning_content': 'PRIVATE_REASONING_SENTINEL',
            'tool_calls': [{'id': f'call-{n}', 'function': {'name': 'observe',
                'arguments': json.dumps({'advance_ms': 100})}}]}}],
            'native_response': {'secret': 'PRIVATE_NATIVE_SENTINEL'}}

    adapter = ClockFake()
    output = tmp_path/'episode'
    result = runner_type(adapter, Provider(choose), output, wall_seconds=15,
                         max_calls=11, variant=variant).run()
    assert result['status'] == 'call_budget', result
    assert adapter.windows == [100] * 11
    assert 'PRIVATE_REASONING_SENTINEL' not in json.dumps(requests)
    assert 'PRIVATE_NATIVE_SENTINEL' not in json.dumps(requests)
    assert 'PRIVATE_SENTINEL' not in json.dumps(requests)
    manifest = json.loads((output/'manifest.json').read_text())
    assert manifest['public_plan_memory']['enabled'] == (variant == 'full')
    if variant == 'full':
        assert len((output/'public-plans.jsonl').read_text().splitlines()) == 2
    else:
        assert not (output/'public-plans.jsonl').exists()


def test_bounded_public_text_and_failed_tools():
    receipt = {'call': 3, 'tool': 'observe'}
    text = extract({'content': [{'type': 'reasoning', 'text': 'SECRET'},
        {'type': 'text', 'text': 'Plan'}, {'type': 'output_text', 'text': 'Check'}]}, receipt)
    assert text['text'] == 'Plan\nCheck'
    bounded = extract({'content': 'x' * (MAX_CHARACTERS + 5)}, receipt)
    assert len(bounded['text']) == MAX_CHARACTERS and bounded['truncated']
    assert extract({'content': 'bad plan'}, {'call': 4, 'error': 'stale input'}) is None
    assert extract({'content': '', 'reasoning_content': 'SECRET'}, receipt) is None


def test_truncation_cannot_replace_public_plan(tmp_path):
    adapter = ClockFake()
    reply = {'choices': [{'finish_reason': 'length', 'message': {'content': 'Incomplete plan',
        'tool_calls': [{'function': {'name': 'observe', 'arguments': '{"advance_ms":100}'}}]}}]}
    runner = TaskRunner(adapter, Provider(lambda _: reply), tmp_path/'run',
                        wall_seconds=5, max_calls=2)
    result = runner.run()
    assert result['status'] == 'error' and runner.public_plan is None
    assert not adapter.windows
    assert not (tmp_path/'run/public-plans.jsonl').exists()


def test_history_preserves_distinct_experiments_with_bounded_copy():
    from harness.public_plan import remember, MAX_HISTORY_NOTES, MAX_HISTORY_CHARACTERS
    history=[]
    for call in range(1,20):
        note=extract({'content':f'Experiment {call}: '+ 'x'*1100},{'call':call,'tool':'observe'})
        history=remember(history,note)
        note['text']='MUTATED'
    assert len(history)<=MAX_HISTORY_NOTES
    assert sum(len(n['text']) for n in history)<=MAX_HISTORY_CHARACTERS
    assert history[-1]['call']==19 and history[0]['call']>1
    assert all('MUTATED' not in n['text'] for n in history)
    assert [n['call'] for n in history]==sorted(n['call'] for n in history)


@pytest.mark.parametrize('runner_type',[TaskRunner,TaskVistaRunner])
@pytest.mark.parametrize('variant',['full','no_memory'])
def test_new_intention_does_not_erase_prior_experiment(runner_type,variant,tmp_path):
    if runner_type is TaskVistaRunner and not python_path().is_file():pytest.skip('VISTA absent')
    seen=[]
    texts=['The upper metal panel did not accept a portal.','Next inspect the white wall.','']
    def choose(messages):
        payload=json.loads(messages[-1]['content'][0]['text']);seen.append(payload);n=len(seen)
        if variant=='no_memory':assert 'public_plan_history' not in payload
        else:
            assert [r['text'] for r in payload['public_plan_history']]==texts[:n-1]
            if n==3:assert payload['public_plan']['text']==texts[1]
        return {'choices':[{'message':{'content':texts[n-1],'reasoning_content':'PRIVATE_REASONING',
                'tool_calls':[{'id':f'c{n}','function':{'name':'observe','arguments':'{"advance_ms":100}'}}]}}]}
    adapter=ClockFake()
    result=runner_type(adapter,Provider(choose),tmp_path/'run',wall_seconds=15,max_calls=3,variant=variant).run()
    assert result['status']=='call_budget',result
    assert adapter.windows==[100]*3
    assert 'PRIVATE_REASONING' not in json.dumps(seen)


@pytest.mark.parametrize('runner_type',[TaskRunner,TaskVistaRunner])
def test_public_tool_note_survives_empty_assistant_text_without_extra_window(runner_type,tmp_path):
    if runner_type is TaskVistaRunner and not python_path().is_file():pytest.skip('VISTA absent')
    seen=[]
    texts=['The blue portal did not move; its placement remains unconfirmed.', '',
           'The new screenshot confirms a linked portal pair.']
    def choose(messages):
        data=json.loads(messages[-1]['content'][0]['text']);seen.append(data);n=len(seen)
        assert 'EVERY tool call must include public_note' in messages[0]['content']
        if n>1:assert data['public_plan']['text']==texts[0]
        for item in runner.tools():
            schema=item['function']['parameters']
            assert schema['required'].count('public_note')==1
            assert schema['properties']['public_note']['maxLength']==MAX_CHARACTERS
        return {'choices':[{'message':{'content':'IGNORED_ALTERNATE_PROSE',
            'reasoning_content':'PRIVATE_REASONING_SENTINEL',
            'tool_calls':[{'id':f'c{n}','function':{'name':'observe',
                'arguments':json.dumps({'advance_ms':100,'public_note':texts[n-1]})}}]}}]}
    adapter=ClockFake()
    runner=runner_type(adapter,Provider(choose),tmp_path/'run',wall_seconds=15,max_calls=3,
                       public_note_channel='tool_argument')
    result=runner.run()
    assert result['status']=='call_budget',result
    assert adapter.windows==[100]*3
    notes=[json.loads(l) for l in (tmp_path/'run/public-plans.jsonl').read_text().splitlines()]
    assert [r['text'] for r in notes]==[texts[0],texts[2]]
    assert all(r['source'].startswith('model_public_tool_note') for r in notes)
    assert 'PRIVATE_REASONING_SENTINEL' not in json.dumps(seen)
    assert 'IGNORED_ALTERNATE_PROSE' not in json.dumps(seen)
    manifest=json.loads((tmp_path/'run/manifest.json').read_text())
    assert manifest['public_plan_memory']['channel']=='tool_argument'


@pytest.mark.parametrize('arguments',[{'advance_ms':100}, {'advance_ms':100,'public_note':None},
                                    {'advance_ms':100,'public_note':'x'*(MAX_CHARACTERS+1)}])
def test_invalid_tool_note_rejected_before_any_game_time_or_note_write(tmp_path,arguments):
    adapter=ClockFake()
    reply={'choices':[{'message':{'content':'Do not preserve this',
        'tool_calls':[{'function':{'name':'observe','arguments':json.dumps(arguments)}}]}}]}
    result=TaskRunner(adapter,Provider(lambda _:reply),tmp_path/'run',wall_seconds=5,max_calls=1,
                      public_note_channel='tool_argument').run()
    assert result['status']=='call_budget'
    assert adapter.windows==[]
    assert not (tmp_path/'run/public-plans.jsonl').exists()
    assert 'public_note' in json.loads((tmp_path/'run/tools.jsonl').read_text())['error']


def test_public_tool_note_cannot_be_enabled_in_no_memory_ablation(tmp_path):
    with pytest.raises(ValueError,match='memory enabled'):
        TaskRunner(ClockFake(),Provider(lambda _:None),tmp_path/'run',variant='no_memory',
                   public_note_channel='tool_argument')
