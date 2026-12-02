"""Budgeted screenshot-only baseline, with a separate private evidence stream."""
from __future__ import annotations

import base64
import copy
import json
import math
import os
from pathlib import Path
import time

from . import PROTOCOL
from .protocol import OBJECTIVE, objective, bootstrap, outcome, tool_definitions, validate_seed
from .session import NativeSession, sha256, validate_action, write_json
from .tasks import FULL_RUN_PROTOCOL, task_spec
from ..entry import ready_record

DEFAULTS = {'protocol': PROTOCOL, 'seed': '20261013', 'settle_seconds': .8,
            'max_requests': 600, 'max_actions': 600, 'max_wall_seconds': 7200,
            'request_timeout_seconds': 90, 'history_images': 3, 'serving_error_retries': 0}

PROGRESS_FIELDS = ('max_act_reached', 'max_floor_reached', 'max_floor_completed',
                   'act1_complete', 'act2_complete', 'act3_complete', 'act3_bosses_defeated')


def validate_config(config):
    result = {**DEFAULTS, **config}
    task = task_spec(result['protocol'])
    for key in ('ascension', 'character', 'goal', 'profile', 'opening'):
        if key in result and (type(result[key]) is not type(task[key]) or result[key] != task[key]):
            raise ValueError(f'{key} does not match the versioned native task')
    result.update(task)
    result['seed'] = validate_seed(result['seed'])
    for key in ('max_requests', 'max_actions', 'history_images'):
        if type(result[key]) is not int or result[key] < 1:
            raise ValueError(f'{key} must be a positive integer')
    if type(result['serving_error_retries']) is not int or not 0 <= result['serving_error_retries'] <= 3:
        raise ValueError('serving_error_retries must be an integer from 0 to 3')
    for key in ('max_wall_seconds', 'request_timeout_seconds', 'settle_seconds'):
        if type(result[key]) not in (int, float) or not math.isfinite(result[key]) or result[key] <= 0:
            raise ValueError(f'{key} must be finite and positive')
    if result['settle_seconds'] > 5:
        raise ValueError('settle_seconds cannot exceed 5')
    return result


def public_messages(turns, current_frame, remaining, history_images, protocol=PROTOCOL):
    """Construct solely from approved screenshots, model output and tool receipts."""
    messages = [{'role': 'system', 'content': objective(protocol)}]
    for turn in turns[-(history_images - 1):] if history_images > 1 else []:
        messages.extend(copy.deepcopy(turn))
    messages.append({'role': 'user', 'content': [
        {'type': 'text', 'text': f'Current screenshot. Remaining budgets: {json.dumps(remaining)}'},
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' +
         base64.b64encode(Path(current_frame).read_bytes()).decode('ascii')}}]})
    return messages


class Gateway:
    """Explicit native Chat function calls. Zero SDK retries; failures stay visible."""
    def __init__(self, profile, timeout):
        from harness.provider_policy import require_provider_enabled
        url = os.environ.get(profile['base_url_env'])
        require_provider_enabled(profile, base_url=url)
        from openai import OpenAI
        key = os.environ.get(profile['api_key_env'])
        if not url or not key:
            raise ValueError('Missing model URL or API key environment variable')
        if '://' not in url or '@' in url or '?' in url or '#' in url:
            raise ValueError('Use a base URL without embedded credentials or query parameters')
        self.options = dict(profile.get('request_options', {}))
        self.transport = profile.get('transport', 'chat.completions')
        if self.transport not in ('chat.completions', 'responses'):
            raise ValueError('Unsupported native model transport')
        allowed = {'temperature', 'top_p', 'max_output_tokens' if self.transport == 'responses' else 'max_tokens'}
        allowed.add('reasoning' if self.transport=='responses' else 'reasoning_effort')
        if self.transport=='chat.completions':allowed.add('extra_body')
        if set(self.options) - allowed:
            raise ValueError('Unsupported request option for the selected transport')
        efforts=('none','minimal','low','medium','high','xhigh','max')
        if 'reasoning_effort' in self.options and self.options['reasoning_effort'] not in efforts:
            raise ValueError('Unsupported reasoning effort')
        if 'reasoning' in self.options:
            reasoning=self.options['reasoning']
            if not isinstance(reasoning,dict) or set(reasoning)!={'effort'} or reasoning['effort'] not in efforts:
                raise ValueError('reasoning must specify only a supported effort')
        if 'extra_body' in self.options:
            extra=self.options['extra_body']
            # Explicit compatibility extension for gateways forwarding adaptive
            # thinking. Never let extra_body override model, messages or tools.
            if (not isinstance(extra,dict) or set(extra)!={'thinking','output_config'}
                    or extra['thinking']!={'type':'adaptive'}
                    or not isinstance(extra['output_config'],dict)
                    or set(extra['output_config'])!={'effort'}
                    or extra['output_config']['effort'] not in ('low','medium','high','max')
                    or 'reasoning_effort' in self.options):
                raise ValueError('extra_body supports only adaptive thinking plus output_config.effort; do not combine with reasoning_effort')
        self.model = profile['model']
        self.streaming=profile.get('stream',False)
        if type(self.streaming) is not bool:raise ValueError('stream must be boolean')
        self.stream_compatibility=profile.get('stream_compatibility','strict')
        if self.stream_compatibility not in ('strict','content-block-choice-indices-v1'):
            raise ValueError('Unsupported stream_compatibility policy')
        if self.stream_compatibility!='strict' and (self.transport!='chat.completions' or not self.streaming):
            raise ValueError('Stream compatibility requires streaming chat.completions')
        self.client = OpenAI(base_url=url, api_key=key, timeout=timeout, max_retries=0)
        from harness.request_diagnostics import RequestDiagnostics
        self._request_diagnostics = RequestDiagnostics()
        self.metadata = {'model': self.model, 'base_url': url, 'transport': self.transport + '/native-tools',
                         'request_options': self.options, 'stream':self.streaming, 'sdk_retries': 0,
                         'stream_compatibility':self.stream_compatibility,
                         'parallel_tool_calls':False}
        if self.transport == 'responses':
            self.metadata['history_encoding'] = 'screenshots-and-text-action-receipts-v1'

    def complete(self, messages, tools, timeout):
        self._request_diagnostics.start(timeout, self.streaming)
        try:
            reply = self._complete(messages, tools, timeout)
        except BaseException as exc:
            self._request_diagnostics.finish(exc)
            raise
        self._request_diagnostics.finish()
        return reply

    def request_diagnostics(self):
        return self._request_diagnostics.snapshot()

    def _complete(self, messages, tools, timeout):
        if self.streaming:
            from .streaming import responses_stream,chat_stream
            from harness.request_diagnostics import observed_events
            client=self.client.with_options(timeout=timeout)
            if self.transport=='responses':
                with client.responses.create(model=self.model,input=responses_input(messages),
                    tools=[{'type':'function',**tool['function'],'strict':False} for tool in tools],
                    tool_choice='auto',parallel_tool_calls=False,store=False,stream=True,**self.options) as events:
                    self._request_diagnostics.headers_received()
                    return normalize_response(responses_stream(observed_events(events, self._request_diagnostics, self.transport)))
            with client.chat.completions.create(model=self.model,messages=messages,tools=tools,
                tool_choice='auto',parallel_tool_calls=False,stream=True,stream_options={'include_usage':True},
                **({'n':1} if self.stream_compatibility!='strict' else {}),**self.options) as events:
                self._request_diagnostics.headers_received()
                return chat_stream(observed_events(events, self._request_diagnostics, self.transport),compatibility=self.stream_compatibility)
        if self.transport == 'responses':
            raw = self.client.with_options(timeout=timeout).responses.create(
                model=self.model, input=responses_input(messages),
                tools=[{'type': 'function', **tool['function'], 'strict': False} for tool in tools],
                tool_choice='auto', parallel_tool_calls=False, store=False, **self.options).model_dump(exclude_none=True)
            return normalize_response(raw)
        return self.client.with_options(timeout=timeout).chat.completions.create(
            model=self.model, messages=messages, tools=tools, tool_choice='auto', parallel_tool_calls=False,
            **self.options).model_dump(exclude_none=True)

    def close(self):
        self.client.close()


def responses_input(messages):
    """Stateless public history; prior actions/receipts are text, current tools native.

    Avoid replaying tool calls without their associated encrypted reasoning items.
    This is the same screenshot/action-history approach used by the legacy adapter.
    """
    result = []
    for message in messages:
        role = message['role']
        content = message.get('content')
        if role == 'tool':
            result.append({'role': 'user', 'content': 'Previous tool result: ' + str(content)})
        elif role == 'assistant':
            text = content or ''
            if message.get('tool_calls'):
                text += '\nPrevious action: ' + json.dumps(message['tool_calls'], ensure_ascii=False)
            result.append({'role': role, 'content': text})
        elif isinstance(content, list):
            parts = []
            for item in content:
                if item['type'] == 'text':
                    parts.append({'type': 'input_text', 'text': item['text']})
                elif item['type'] == 'image_url':
                    parts.append({'type': 'input_image', 'image_url': item['image_url']['url']})
                else:
                    raise ValueError('Unsupported public observation content')
            result.append({'role': role, 'content': parts})
        else:
            result.append({'role': role, 'content': content or ''})
    return result


def normalize_response(raw):
    if raw.get('status') not in ('completed', 'incomplete'):
        raise RuntimeError('Responses API did not complete the request')
    calls = [{'id': item['call_id'], 'type': 'function', 'function': {
        'name': item['name'], 'arguments': item['arguments']}}
        for item in raw.get('output', []) if item.get('type') == 'function_call']
    content = '\n'.join(part['text'] for item in raw.get('output', [])
                        if item.get('type') == 'message' for part in item.get('content', [])
                        if part.get('type') == 'output_text')
    reason = 'tool_calls' if calls else 'stop'
    if raw.get('status') == 'incomplete':
        detail = (raw.get('incomplete_details') or {}).get('reason')
        reason = {'max_output_tokens': 'length', 'content_filter': 'content_filter'}.get(detail, 'incomplete')
        # Preserve the raw response for audit, but never release partial actions.
        calls = []
    result = {'id': raw.get('id'), 'model': raw.get('model'), 'native_response': raw,
              'choices': [{'finish_reason': reason, 'message': {
                  'role': 'assistant', 'content': content, 'tool_calls': calls}}]}
    if raw.get('usage'):
        usage = raw['usage']
        result['usage'] = {'prompt_tokens': usage.get('input_tokens'),
                           'completion_tokens': usage.get('output_tokens'),
                           'total_tokens': usage.get('total_tokens')}
    return result


class ScriptedProvider:
    """No-network provider used for smoke/replay. It receives the same public inputs."""
    def __init__(self, actions):
        self.actions = iter(actions)
        self.index = 0
        self.metadata = {'model': 'scripted-gui-smoke', 'transport': 'offline', 'sdk_retries': 0}

    def complete(self, messages, tools, timeout):
        action = next(self.actions)
        self.index += 1
        return {'choices': [{'finish_reason': 'tool_calls', 'message': {'role': 'assistant',
                'tool_calls': [{'id': f'smoke-{self.index}', 'type': 'function', 'function':
                {'name': action['tool'], 'arguments': json.dumps(action['args'])}}]}}]}

    def close(self):
        pass


def _append(path, record):
    with Path(path).open('a') as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + '\n')


def request_manifest(messages, image_files):
    """Lossless request description with local screenshot references instead of base64."""
    result = copy.deepcopy(messages)
    refs = iter(image_files)
    for message in result:
        if isinstance(message.get('content'), list):
            for item in message['content']:
                if item.get('type') == 'image_url':
                    path = next(refs)
                    item['image_url'] = {'local_file': str(path), 'sha256': sha256(path)}
    return result


def run_episode(output, config, provider, game_dir=None, session_factory=NativeSession,
                setup=bootstrap, diagnostic=False):
    config = validate_config(config)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    frames = output / 'screenshots'
    frames.mkdir()
    (output / 'requests').mkdir()
    source_root = Path(__file__).parent
    manifest = {'protocol': config['protocol'], 'config': config, 'provider': provider.metadata,
                'diagnostic_only': diagnostic, 'harness': 'native-baseline-v0.1',
                'integration_source_hashes': {str(p.relative_to(source_root)): sha256(p)
                 for p in sorted(source_root.rglob('*')) if p.suffix in ('.py', '.java', '.txt')},
                'tool_definitions': tool_definitions(), 'started_at_unix': time.time()}
    write_json(output / 'manifest.json', manifest)
    (output / 'prompt.txt').write_text(objective(config['protocol']))
    summary = {'protocol': config['protocol'], 'task': task_spec(config['protocol']),
               'status': 'starting', 'outcome': None, 'valid': False,
               'success': None, 'requests': 0, 'actions': 0, 'invalid_responses': 0,
               'serving_errors': 0, 'input_tokens': 0, 'output_tokens': 0,
               'usage_missing_requests': 0, 'images_sent': 0, 'diagnostic_only': diagnostic}
    turns, seen_frames = [], []
    started = None
    state = None
    consecutive_serving_errors = 0
    session = session_factory(output, game_dir=game_dir, settle_seconds=config['settle_seconds'],
                              protocol=config['protocol'])
    try:
        session.start()
        write_json(output / 'runtime.json', session.metadata)
        state = setup(session, config['seed'])
        ready_record(output,config['protocol'],task_spec(config['protocol'])['opening'],
                     seed=config['seed'],ascension=config['ascension'])
        summary['initial_state'] = {k: state.get(k) for k in ('act', 'floor', 'hp', 'max_hp', 'ascension')}
        started = time.monotonic()
        summary['status'] = 'running'
        write_json(output / 'status.json', summary)
        while True:
            state = session.judge()
            terminal = outcome(state, config['protocol'])
            elapsed = time.monotonic() - started
            if terminal:
                summary['outcome'] = terminal
                break
            if not state.get('in_run'):
                summary['outcome'] = 'left_run'
                break
            if (summary['requests'] >= config['max_requests'] or
                    summary['actions'] >= config['max_actions'] or elapsed >= config['max_wall_seconds']):
                summary['outcome'] = 'budget_exhausted'
                break
            index = summary['requests']
            frame = session.capture(frames / f'{index:05d}.png')
            remaining = {'requests': config['max_requests'] - index,
                         'actions': config['max_actions'] - summary['actions'],
                         'wall_seconds': config['max_wall_seconds'] - elapsed}
            messages = public_messages(turns, frame, remaining, config['history_images'], config['protocol'])
            refs = (seen_frames[-(config['history_images'] - 1):] if config['history_images'] > 1 else []) + [frame]
            request = request_manifest(messages, refs)
            write_json(output / 'requests' / f'{index:05d}.json', {'messages': request})
            summary['requests'] += 1
            summary['images_sent'] += len(refs)
            before = time.monotonic()
            timeout = min(config['request_timeout_seconds'], config['max_wall_seconds'] - (before - started))
            if timeout <= 0:
                summary['requests'] -= 1
                summary['images_sent'] -= len(refs)
                summary['outcome'] = 'budget_exhausted'
                break
            # An attempted request can incur cost even if it times out. Mark
            # usage unknown until an actual usage record is received.
            summary['usage_missing_requests'] += 1
            summary.pop('error_type', None)
            write_json(output / 'status.json', {**summary, 'phase': 'waiting_for_model',
                       'current_request': index, 'elapsed_seconds': time.monotonic() - started})
            try:
                raw = provider.complete(messages, tool_definitions(), timeout)
            except Exception as error:
                if time.monotonic() - started >= config['max_wall_seconds']:
                    summary['outcome'] = 'budget_exhausted'
                    _append(output / 'trajectory.jsonl', {'request': index, 'type': 'wall_deadline',
                            'executed': False, 'error_type': type(error).__name__})
                    break
                summary['serving_errors'] += 1
                consecutive_serving_errors += 1
                # Do not persist exception text: gateway errors can echo credentials.
                summary.update(status='infrastructure_error', outcome='serving_error',
                               error_type=type(error).__name__)
                _append(output / 'trajectory.jsonl', {'request': index, 'type': 'serving_error',
                        'error_type': type(error).__name__, 'latency_seconds': time.monotonic() - before,
                        'retry_scheduled': consecutive_serving_errors <= config['serving_error_retries']})
                if consecutive_serving_errors <= config['serving_error_retries']:
                    summary.update(status='running', outcome=None)
                    write_json(output / 'status.json', {**summary, 'phase': 'retry_wait',
                               'elapsed_seconds': time.monotonic() - started})
                    time.sleep(min(2, max(0, config['max_wall_seconds'] - (time.monotonic() - started))))
                    continue
                break
            consecutive_serving_errors = 0
            latency = time.monotonic() - before
            write_json(output / 'requests' / f'{index:05d}.response.json', raw)
            usage = raw.get('usage') or {}
            summary['input_tokens'] += usage.get('prompt_tokens') or 0
            summary['output_tokens'] += usage.get('completion_tokens') or 0
            if usage:
                summary['usage_missing_requests'] -= 1
            record = {'request': index, 'type': 'step', 'screenshot': str(frame.relative_to(output)),
                      'latency_seconds': latency, 'usage': usage}
            # A late response never gets to execute an action beyond the wall budget.
            if time.monotonic() - started >= config['max_wall_seconds']:
                summary['outcome'] = 'budget_exhausted'
                _append(output / 'trajectory.jsonl', {**record, 'executed': False, 'reason': 'wall_budget'})
                break
            receipts = []
            try:
                choice = raw['choices'][0]
                original = choice['message']
                assistant = {k: original[k] for k in ('role', 'content', 'tool_calls') if k in original}
                assistant['role'] = 'assistant'
                calls = assistant.get('tool_calls') or []
                if choice.get('finish_reason') == 'length':
                    raise ValueError('Response truncated by output token budget; no input executed')
                if choice.get('finish_reason') in ('content_filter', 'incomplete'):
                    raise ValueError('Provider response incomplete: ' + choice['finish_reason'] + '; no input executed')
                if len(calls) != 1:
                    raise ValueError('Exactly one tool call is required; no input executed')
                call = calls[0]
                if not isinstance(call.get('id'), str) or not call['id'] or call.get('type') != 'function':
                    raise ValueError('Invalid function call envelope')
                name = call['function']['name']
                arguments = validate_action(name, json.loads(call['function']['arguments']))
            except (KeyError, IndexError, TypeError, ValueError) as error:
                summary['invalid_responses'] += 1
                record.update(executed=False, reason=str(error))
                # Keep malformed assistant envelopes out of subsequent API requests.
                turn = [messages[-1], {'role': 'assistant', 'content':
                        'No valid action was executed.'}, {'role': 'user', 'content':
                        'The previous response was rejected. Return exactly one valid tool call.'}]
            else:
                receipt = session.execute(name, arguments)
                summary['actions'] += 1  # Includes explicit wait/screenshot: all consume budget.
                receipts = [{'role': 'tool', 'tool_call_id': call['id'], 'content': json.dumps(receipt)}]
                turn = [messages[-1], assistant, *receipts]
                record.update(executed=True, tool=name, arguments=arguments, receipt=receipt)
            turns.append(turn)
            seen_frames.append(frame)
            # Bound RAM as well as the model's visual context.
            turns = turns[-config['history_images']:]
            seen_frames = seen_frames[-config['history_images']:]
            _append(output / 'trajectory.jsonl', record)
            state = session.judge()
            _append(output / 'private' / 'judge.jsonl', {'request': index, 'state': state})
            summary['progress'] = {k: state.get(k) for k in PROGRESS_FIELDS}
            write_json(output / 'status.json', {**summary, 'elapsed_seconds': time.monotonic() - started})
        if summary['status'] == 'running':
            summary.update(status='finished', valid=not diagnostic,
                           success=(summary['outcome'] == config['goal']) if not diagnostic else None)
    except KeyboardInterrupt:
        summary.update(status='interrupted', outcome='interrupted')
    except Exception as error:
        summary.update(status='infrastructure_error', outcome='environment_error', error_type=type(error).__name__)
        # Local environment/setup diagnostics; model-service exceptions are handled
        # separately above and deliberately never expose their message text.
        private = output / 'private'
        private.mkdir(exist_ok=True, mode=0o700)
        (private / 'environment_error.txt').write_text(f'{type(error).__name__}: {error}\n')
    finally:
        summary['elapsed_seconds'] = time.monotonic() - started if started is not None else 0
        try:
            session.capture(frames / 'final.png')
            state = session.judge()
        except Exception:
            pass
        if state:
            summary['final_state'] = {k: state.get(k) for k in
                                     ('act', 'floor', 'hp', 'max_hp', 'dead', 'room', 'room_phase', 'encounter', 'ascension',
                                      'act1_complete', 'act2_complete', 'act3_complete', 'act3_bosses_defeated',
                                      'max_act_reached', 'max_floor_reached', 'max_floor_completed')}
            summary['progress'] = {k: state.get(k) for k in PROGRESS_FIELDS}
        summary['censored'] = summary['outcome'] == 'budget_exhausted'
        if summary['censored']:
            # A budget stop is an observed lower bound on progress, not a death
            # or proof that the model could not finish with additional resources.
            summary['success'] = None
        try:
            session.close()
        finally:
            provider.close()
            write_json(output / 'summary.json', summary)
            write_json(output / 'status.json', summary)
    return summary
