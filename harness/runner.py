"""One inference in flight. Native simulation, capture and input never wait for it."""
import base64
import copy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import queue
import threading
import time
from . import VERSION
from .handbooks import agent_instructions
from .contracts import encode, fields, tool, number
from .memory import Memory
from .observation_timing import CONTRACT, INSTRUCTION, with_timing, split_timing
from . import public_plan
from . import eval_schemes
from . import action_binding
from .request_diagnostics import safe_snapshot
from .storage import ensure_free_space, write_json_atomic, START_RESERVE_BYTES, REQUEST_RESERVE_BYTES

DEFAULT_TOKENS={'spire':2048,'osu':256}
REQUEST_GRACE_SECONDS=30
INFERENCE_BUDGETS=('included','excluded','normalized')


class WallBudgetExpired(TimeoutError):
    """The episode deadline interrupted a backend operation, not a serving fault."""


class EvaluationStopped(Exception):
    """The operator stopped an active or provider-paused episode."""


class ProviderUnavailable(Exception):
    """The API kept failing past the recovery policy; the episode is left resumable."""


class ProviderReplyError(RuntimeError):
    """A transport returned an invalid completion envelope, before any action."""
    def __init__(self,message,body=None):
        self.body=body
        detail=body.get('error',body) if isinstance(body,dict) else {}
        self.status_code=detail.get('status_code') if isinstance(detail,dict) else None
        super().__init__(message)


def validate_provider_reply(reply):
    """Validate the wire envelope; model action mistakes remain tool rejections."""
    if not isinstance(reply, dict):
        raise ProviderReplyError('Provider reply must be an object')
    if reply.get('error'):
        raise ProviderReplyError('Provider reply contains a service error',{'error':reply['error']})
    choices = reply.get('choices')
    if (not isinstance(choices, list) or len(choices) != 1
            or not isinstance(choices[0], dict) or not isinstance(choices[0].get('message'), dict)):
        raise ProviderReplyError('Provider reply must contain one completion message')
    if choices[0].get('finish_reason') not in (None,'stop','tool_calls','function_call','length','content_filter','incomplete'):
        raise ProviderReplyError('Provider reply has an unknown completion status')
    native=reply.get('native_response',{})
    if not isinstance(native,dict) or not isinstance(native.get('incomplete_details') or {},dict):
        raise ProviderReplyError('Provider reply has invalid native response metadata')
    usage = reply.get('usage', {})
    if not isinstance(usage, dict):
        raise ProviderReplyError('Provider usage must be an object')
    for field in ('prompt_tokens', 'completion_tokens'):
        if usage.get(field) is not None and (type(usage[field]) is not int or usage[field] < 0):
            raise ProviderReplyError('Provider token counts must be nonnegative integers')
    return choices[0]


VARIANTS={
    'baseline':{'memory':False,'structured':False,'async_input':False},
    'vista_memory':{'memory':True,'structured':False,'async_input':False},
    'full':{'memory':True,'structured':True,'async_input':True},
    'no_memory':{'memory':False,'structured':True,'async_input':True},
    'no_structured':{'memory':True,'structured':False,'async_input':True},
    'no_async':{'memory':True,'structured':True,'async_input':False},
}


RECENT_ROUNDS=10            # rounds shown with text and the screenshot seen at that round
OLDER_TEXT_ROUNDS=100       # earlier rounds shown as text only
ROUND_TEXT_LIMIT=2000
OLDER_TEXT_LIMIT=500
HISTORY_JPEG_QUALITY=85     # earlier screenshots are re-encoded to keep requests under gateway body limits
KEPT_ROUNDS=RECENT_ROUNDS+OLDER_TEXT_ROUNDS+64


def common_tools(memory=True, inspection=True, scheme='legacy'):
    result=[tool('observe','Choose when to receive a fresh observation; sends no input.',{}),
            tool('cancel','Immediately release all keys and cancel the current input plan, then observe at the chosen time.',{})]
    if memory:result += [
        tool('history','Read up to 64 previously delivered observation records.',{'limit':{'type':'integer','minimum':1,'maximum':64}}),
        tool('inspect_frame','Crop only a frame already delivered in this episode.',{'frame_id':{'type':'string'},'region':{'type':'array','items':{'type':'integer'},'minItems':4,'maxItems':4}}),
        tool('write_note','Replace bounded per-episode guide or working memory.',{'section':{'type':'string','enum':['guide','working']},'text':{'type':'string'}})]
    if not inspection:
        result=[item for item in result if item['function']['name']!='inspect_frame']
    if scheme!='legacy':
        for item in result:
            fn=item['function']
            if fn['name']=='history':
                fn['description']=(f'Read up to 64 older text-only round records (your text, tool call, result), '
                                   f'oldest first, from before the {RECENT_ROUNDS+OLDER_TEXT_ROUNDS} rounds already included. No images.')
            if fn['name']=='write_note':
                fn['description']=('Replace the whole guide note (durable learned facts, max 65536 characters) or working note '
                                   '(current progress and plan, max 16384 characters). Notes are shown in every later request.')
    return result


def assistant_text(message, limit=ROUND_TEXT_LIMIT):
    """Visible assistant prose only; never provider reasoning fields."""
    content=message.get('content') if isinstance(message,dict) else None
    if isinstance(content,list):
        content=''.join(part.get('text') or '' for part in content if isinstance(part,dict))
    text=(content if isinstance(content,str) else '').strip()
    return text if len(text)<=limit else text[:limit]+' ...[truncated]'


def compact_history_result(record):
    if record.get('tool')=='history' and 'result' in record:
        record['result']={'omitted':'history output is shown only in the request right after the call; call history again if needed'}
    return record


def hashes():
    root=Path(__file__).resolve().parents[1]
    # GUI input, the native adapters and the model-facing prompts are runtime
    # dependencies too. Omitting them can label changed runs as one source.
    folders=('harness','integrations','bench')
    for folder in folders:
        if not (root/folder).is_dir():raise FileNotFoundError('Missing runtime source directory: '+folder)
    files=[p for folder in folders for p in (root/folder).rglob('*')
           if p.is_file() and p.suffix in ('.py','.java','.cs','.js','.json','.c','.cpp','.lua','.yaml','.yml')
           and '__pycache__' not in p.parts and not p.name.startswith('.env')]
    # Include the authored engines and locked task/scoring definitions. External
    # binaries and save assets have separate hashes in each native fixture manifest.
    for folder in ('tasks/scoring','tasks/portal','tasks/sets','tasks/kingdom-frontiers','tasks/baba','tasks/terraria','tasks/rally','tasks/saves/rally-germany-mini-afternoon','tasks/saves/rally-norway-grunnfor-mini-afternoon','tasks/saves/rally-finland-lassila-mini-afternoon'):
        files.extend(p for p in (root/folder).rglob('*') if p.is_file() and p.suffix in ('.json','.yaml'))
    files.extend((root/'tasks/overcooked2').glob('*.json'))
    files.extend((root/'tasks/into-the-breach').glob('*.json'))
    files.extend((root/'tasks/spire').glob('*.json'))
    files.extend((root/'tasks/osu').glob('*.json'))
    for folder in ('baba-gradient','portal-gradient','osu-gradient','terraria-gradient'):
        files.extend((root/'tasks/saves'/folder).rglob('*.json'))
    files.extend((root/'tasks/saves/rally-gradient').rglob('*.json'))
    files.extend((root/'tasks/saves').rglob('manifest.json'))
    files.extend(root/p for p in ('tasks/active-suite.json','tasks/legacy-active-suite-v2.json','tasks/task_list.yaml'))
    files.extend((root/'harness/handbooks').rglob('*.md'))
    files.extend(root/p for p in ('pyproject.toml','scripts/setup_harness_runtime.py',
                                 'scripts/setup_vista_runtime.py'))
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def append(path,item):
    with path.open('a') as stream:stream.write(json.dumps(item,ensure_ascii=False)+'\n')


class Runner:
    def __init__(self,adapter,provider,output,*,wall_seconds=120,max_calls=100,timeout=30,
                 variant='full',latency_ms=0,public_note_channel='assistant_text',observation_binding='explicit',
                 output_limit_policy=None,eval_scheme='legacy',resume_from=None,
                 inference_budget='included',timing_config=None):
        self.adapter,self.provider,self.output=adapter,provider,Path(output)
        self.wall_seconds,self.max_calls,self.timeout=wall_seconds,max_calls,timeout
        self.configure_inference_budget(inference_budget,timing_config)
        self.eval_scheme=eval_scheme
        from .gui_actions import PROFILES
        self.simple_actions=eval_scheme!='legacy' and adapter.game in PROFILES
        if self.simple_actions:
            adapter.simple_actions=True
            observation_binding='request'
        expected_mode=eval_schemes.resolve_tool_mode(eval_scheme,getattr(adapter,'tool_mode',None))
        if eval_scheme!='legacy' and getattr(adapter,'tool_mode',None)!=expected_mode:
            raise ValueError(f'{eval_scheme} requires an adapter with tool_mode={expected_mode}')
        if eval_scheme!='legacy' and variant!='full':
            raise ValueError('GUI evaluation schemes fix assistance flags; variants require legacy')
        self.flags=dict(VARIANTS[variant]);self.variant=variant;self.latency_ms=latency_ms
        if eval_scheme!='legacy':self.flags['memory']=eval_scheme in ('gui_harness','vista_gui')
        self.plan_memory=self.flags['memory'] and eval_scheme=='legacy'
        if eval_scheme!='legacy' and public_note_channel!='assistant_text':
            raise ValueError('GUI evaluation schemes disable automatic public plan memory')
        if public_note_channel not in ('assistant_text','tool_argument'):
            raise ValueError('Unknown public note channel')
        if public_note_channel=='tool_argument' and not self.flags['memory']:
            raise ValueError('Tool argument notes require memory enabled')
        self.public_note_channel=public_note_channel
        if observation_binding not in ('explicit','request'):
            raise ValueError('Unknown observation binding mode')
        if observation_binding=='request' and not getattr(adapter,'native_decision_clock',False):
            raise ValueError('Request binding requires a native paused simulation clock')
        self.observation_binding=observation_binding
        if output_limit_policy is None:
            output_limit_policy=('reject' if eval_scheme!='legacy'
                                 and getattr(adapter,'native_decision_clock',False) else 'abort')
        if output_limit_policy not in ('abort','reject'):
            raise ValueError('Unknown output limit policy')
        if output_limit_policy=='reject' and not getattr(adapter,'native_decision_clock',False):
            raise ValueError('Reject-and-continue output policy requires a native paused simulation clock')
        self.output_limit_policy=output_limit_policy;self.output_limit_rejections=0
        self.memory=Memory();self.receipts=[];self.pending_frames=[];self.calls=0
        self.input_tokens=self.output_tokens=0;self.usage_missing=0
        self.usage_known=0;self.completed_calls=0
        self.images=self.image_bytes=0;self.stop=threading.Event()
        self.next_observation_at=None;self.observation_timing=None;self.observation_wait_seconds=0
        self.public_plan=None;self.public_plan_history=[]
        self.rounds=[];self.presented=None;self.assistant_text=None
        # Checkpoint/resume state; see episode_checkpoint.
        self.resume_from=Path(resume_from) if resume_from else None
        self.tool_receipt_count=0;self.request_timeout_rejections=0
        self.checkpoint_native=None;self.checkpoint_clock=None;self.resume_segments=[];self.checkpoint_seconds=0
        self.episode_started=None;self.provider_unavailable=None
        # New schemes deliver one current full screenshot; adapters drop paired-frame wording.
        if eval_scheme!='legacy':self.adapter.current_frame_only=True

    def tools(self):
        game=self.adapter.tools()
        if not self.flags['structured'] and self.adapter.game=='spire':
            game=[t for t in game if t['function']['name'].startswith('mouse_')]
        common=common_tools(self.flags['memory'],inspection=self.eval_scheme=='legacy',scheme=self.eval_scheme)
        if self.simple_actions:common=[t for t in common if t['function']['name'] not in ('observe','cancel')]
        return self.public_tools(with_timing(common+game))

    def public_tools(self,definitions):
        definitions=public_plan.with_tool_note(definitions) if self.public_note_channel=='tool_argument' else definitions
        return action_binding.public_tools(definitions) if self.observation_binding=='request' else definitions

    def public_note_instruction(self):
        return public_plan.TOOL_INSTRUCTION if self.public_note_channel=='tool_argument' else ''

    def binding_instruction(self):
        return action_binding.INSTRUCTION if self.observation_binding=='request' else 'Bind action observation_id to the current observation. '

    def backend_metadata(self):
        return {'backend':'native'}

    def configure_inference_budget(self,policy,timing_config=None):
        """How a completed model request is charged to the active wall budget.

        included: measured request latency (historical default; includes shared-server queueing).
        excluded: none; only observation, tool execution and game advance consume active time.
        normalized: declared token-rate reference compute (bench/model_timing.py), independent of serving load.
        """
        if policy not in INFERENCE_BUDGETS:raise ValueError('inference_budget must be one of '+', '.join(INFERENCE_BUDGETS))
        if policy!='included' and not getattr(self.adapter,'native_decision_clock',False):
            raise ValueError('Excluding inference from active time requires a native paused simulation clock')
        self.inference_budget=policy;self.timing_policy=None
        self.excluded_inference_seconds=0;self.charged_inference_seconds=0;self.inference_timing_invalid_calls=0
        if policy=='normalized':
            from bench.model_timing import ModelTimingPolicy
            self.timing_policy=ModelTimingPolicy(self.provider.metadata.get('model'),mode='normalized',config_path=timing_config)
            self.timing_policy.preflight()
        elif timing_config is not None:raise ValueError('timing_config applies only to inference_budget=normalized')

    def inference_charge(self,reply,elapsed):
        """Active seconds charged for one completed request; the rest moves the deadline."""
        if self.inference_budget=='included':return elapsed
        if self.inference_budget=='excluded':return 0
        timing=self.timing_policy.evaluate(body=reply or {},headers={},usage=(reply or {}).get('usage') or {})
        if timing.get('timing_valid'):return timing['model_time_s']
        # Without usage there is no reference cost; charge the measured latency rather than nothing.
        self.inference_timing_invalid_calls+=1
        return elapsed

    def charge_inference(self,reply,elapsed):
        charged=self.inference_charge(reply,elapsed)
        self.charged_inference_seconds+=charged
        if self.inference_budget!='included':
            # The game stays paused for the whole request; only the charged share is active time.
            self.excluded_inference_seconds+=elapsed-charged
            self.deadline+=elapsed-charged
        return charged

    def inference_budget_metadata(self):
        value={'policy':self.inference_budget,
               'charged':{'included':'measured successful request latency, including server queueing',
                          'excluded':'nothing; failed requests follow the provider recovery policy',
                          'normalized':'prefill/decode token counts at declared reference rates; may exceed or undercut measured latency'}[self.inference_budget],
               'ledger':'charged_inference_seconds, excluded_inference_seconds (latency minus charge; negative when the reference is slower)'}
        if self.timing_policy is not None:value['timing']=self.timing_policy.metadata()
        return value

    def inference_budget_note(self):
        return {'excluded':'Model inference does not count toward active time.',
                'normalized':'Model inference is charged at a fixed reference token rate (prompt and completion tokens), not measured latency.'}.get(self.inference_budget)

    def remaining_budget(self):
        value={'calls':max(0,self.max_calls-self.budget_calls_used()),
               'wall_seconds':max(0,self.deadline-time.monotonic())}
        if self.inference_budget_note():value['inference_budget_note']=self.inference_budget_note()
        return value

    def budget_calls_used(self):
        """Request IDs remain monotonic even when a policy excludes API failures."""
        return self.calls

    def presented_observation(self,observation):
        """New schemes: exactly one current full screenshot, public clock, held inputs and (gui_harness) adapter public state."""
        current=observation.frames[-1]
        clock=getattr(self.adapter,'last_game_clock',None) or observation.state.get('game_clock') or {}
        state={'game_clock':{k:v for k,v in clock.items() if k!='frame_game_interval_ms'}}
        if 'gui_held' in observation.state:state['gui_held']=copy.deepcopy(observation.state['gui_held'])
        public=getattr(self.adapter,'harness_state',None)
        if self.eval_scheme=='gui_harness' and public:state['game']=public(observation.state)
        label={'frame_id':current.id,'kind':'current_screenshot',
               'width':current.image.width,'height':current.image.height}
        return (current,),{'observation_id':observation.id,'game':observation.game,'state':state,
                           'frames':[label],'terminal':observation.terminal}

    def recent_rounds(self):
        rounds=copy.deepcopy(self.rounds[-RECENT_ROUNDS:])
        for record in rounds[:-1]:compact_history_result(record)
        return rounds

    def text_rounds(self):
        """Rounds before the recent ones: text only, shorter visible text."""
        older=copy.deepcopy(self.rounds[:-RECENT_ROUNDS][-OLDER_TEXT_ROUNDS:]) if len(self.rounds)>RECENT_ROUNDS else []
        for record in older:
            compact_history_result(record)
            record.pop('observation_id',None)
            text=record.get('assistant_text') or ''
            if len(text)>OLDER_TEXT_LIMIT:record['assistant_text']=text[:OLDER_TEXT_LIMIT]+' ...[truncated]'
        return older

    def older_rounds(self,limit):
        if type(limit) is not int or not 1<=limit<=64:raise ValueError('limit must be 1-64')
        shown=RECENT_ROUNDS+OLDER_TEXT_ROUNDS
        older=self.rounds[:-shown] if len(self.rounds)>shown else []
        return [compact_history_result(record) for record in copy.deepcopy(older[-limit:])]

    def round_screenshot(self,call):
        """Screenshot shown in request `call`, re-read from this episode's evidence (survives resume)."""
        cache=self.__dict__.setdefault('_round_screenshots',{})
        if call not in cache:
            path=self.output/'frames'/f'{call-1:05d}-0.png'
            if not path.is_file():return None
            from PIL import Image
            import io
            buffer=io.BytesIO();source=path.read_bytes()
            with Image.open(io.BytesIO(source)) as image:image.convert('RGB').save(buffer,'JPEG',quality=HISTORY_JPEG_QUALITY)
            cache[call]=(buffer.getvalue(),str(path.relative_to(self.output)),hashlib.sha256(source).hexdigest())
            for old in sorted(cache)[:-(RECENT_ROUNDS+1)]:del cache[old]
        return cache[call]

    def round_record(self,receipt):
        presented=self.presented or {}
        record={'call':receipt.get('call'),'observation_id':presented.get('observation_id'),
                'game_clock_at_observation':presented.get('state',{}).get('game_clock'),
                'assistant_text':self.assistant_text or ''}
        for key in ('tool','arguments','result','error'):
            if key in receipt:record[key]=copy.deepcopy(receipt[key])
        return record

    def messages(self,observation):
        history_images=[]
        if self.eval_scheme!='legacy':
            frames,self.presented=self.presented_observation(observation)
            recent=self.recent_rounds()
            payload={'observation':self.presented,
                     **({'notes':self.memory.notes} if self.flags['memory'] else {}),
                     'earlier_rounds_text_only':self.text_rounds(),
                     'recent_rounds':recent,'remaining':self.remaining_budget()}
            labels=self.presented['frames']
            for record in recent:
                shot=self.round_screenshot(record.get('call')) if isinstance(record.get('call'),int) else None
                if shot:history_images.append((record['call'],*shot))
        else:
            observation=replace(observation,state=observation.state if self.flags['structured'] else {'input':observation.state.get('input',{})})
            self.memory.deliver(observation)
            frames=(*observation.frames,*self.pending_frames)
            payload={'observation':observation.public(),
                'notes':self.memory.notes if self.flags['memory'] else {},
                **({'public_plan':self.public_plan,'public_plan_history':self.public_plan_history} if self.plan_memory else {}),
                'recent_receipts':self.receipts[-8:] if self.flags['memory'] else self.receipts[-1:],
                'remaining':self.remaining_budget()}
            labels=[frame.metadata() for frame in frames]
        content=[{'type':'text','text':json.dumps(payload,ensure_ascii=False)}]
        references=[]
        for call,raw,path,digest in history_images:
            # Audit points at the original PNG (sha256 of that file); the model received a JPEG of it.
            references.append({'path':path,'sha256':digest,'kind':'recent_round_screenshot','call':call,
                               'sent_encoding':'jpeg','sent_quality':HISTORY_JPEG_QUALITY})
            content.append({'type':'text','text':'Image evidence: '+json.dumps(
                {'kind':'recent_round_screenshot','call':call,'note':'screenshot you saw when choosing that round\'s action'})})
            content.append({'type':'image_url','image_url':{'url':'data:image/jpeg;base64,'+base64.b64encode(raw).decode()}})
        for frame,label in zip(frames,labels):
            self.memory.frames[frame.id]=frame
            while len(self.memory.frames)>self.memory.max_frames:self.memory.frames.popitem(last=False)
            raw=encode(frame.image)
            file=self.output/'frames'/f'{self.calls:05d}-{len(references)-len(history_images)}.png';file.write_bytes(raw)
            self.images+=1;self.image_bytes+=len(raw)
            references.append({'path':str(file.relative_to(self.output)),**frame.metadata(),'sha256':hashlib.sha256(raw).hexdigest()})
            content.append({'type':'text','text':'Image evidence: '+json.dumps(label)})
            content.append({'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(raw).decode()}})
        self.pending_frames=[]
        system=agent_instructions(self.adapter,observation_binding=self.observation_binding)+'\nIssue exactly ONE tool call per response. '+self.binding_instruction()
        system+=('Physics remains paused during inference. ' if getattr(self.adapter,'decision_paused',False)
                 else 'Simulation runs in real time during inference. ')
        system+='Never assume an input succeeded: check the next observation. '
        system+=getattr(self.adapter,'timing_instruction',INSTRUCTION)
        system+='Tools are the entire capability surface; no filesystem, hidden judge, or chart access. '
        if self.plan_memory:system+=public_plan.INSTRUCTION
        system+=eval_schemes.instruction(self.eval_scheme)
        system+=self.public_note_instruction()
        if not self.flags['structured']:system+='Structured state is disabled in this experimental variant; use screenshots. '
        messages=[{'role':'system','content':system},{'role':'user','content':content}]
        audit=copy.deepcopy(messages);index=0
        for part in audit[1]['content']:
            if part['type']=='image_url':part['image_url']={'artifact':references[index]};index+=1
        append(self.output/'requests.jsonl',{'call':self.calls+1,'messages':audit,'tools':self.tools(),
               'scheduled_observation_at':self.next_observation_at,'at':time.monotonic()})
        return messages

    def dispatch(self,name,args,observation):
        if name not in {t['function']['name'] for t in self.tools()}:raise ValueError('Tool not available in this variant')
        clean, delay = split_timing(args)
        result = self._dispatch(name,clean,observation)
        completed_at = time.monotonic()
        self.next_observation_at = completed_at + delay / 1000
        self.observation_timing = {'observe_after_ms':delay,'tool_completed_at':completed_at,
                                   'scheduled_observation_at':self.next_observation_at}
        return result

    def _dispatch(self,name,args,observation):
        if name=='observe':fields(args,());return {'observing':True}
        if name=='cancel':
            fields(args,())
            if hasattr(self.adapter,'cancel_input'):return self.adapter.cancel_input()
            return self.adapter.scheduler.cancel() if self.adapter.scheduler else {'cancelled':True}
        if name=='history':
            fields(args,('limit',))
            if self.eval_scheme!='legacy':
                older=self.older_rounds(args['limit'])
                return {'rounds':older,'returned':len(older)}
            return {'observations':self.memory.history(args['limit'])}
        if name=='write_note':fields(args,('section','text'));return self.memory.write(args['section'],args['text'])
        if name=='inspect_frame':
            fields(args,('frame_id','region'));frame=self.memory.inspect(args['frame_id'],args['region'])
            self.pending_frames.append(frame);return frame.metadata()
        if args.get('observation_id')!=observation.id:raise ValueError('Unknown or stale observation_id')
        return self.adapter.execute(name,args,observation)

    def _await_observation(self):
        """Wait without inference; keep terminal/error/budget checks active."""
        started = time.monotonic()
        try:
            while True:
                if self.stop.is_set(): return 'stopped_by_user'
                if time.monotonic() >= self.deadline: return 'wall_budget'
                if self.adapter.terminal(): return 'game_terminal'
                if self.budget_calls_used() >= self.max_calls: return 'call_budget'
                if self.adapter.scheduler:
                    state = self.adapter.scheduler.snapshot()
                    if state.get('error'): raise RuntimeError(state['error'])
                    if self.adapter.scheduler.error: raise RuntimeError(self.adapter.scheduler.error)
                ready = self.next_observation_at is None or time.monotonic() >= self.next_observation_at
                if self.adapter.capture:
                    # Do not block past a budget or deliver a pre-wait cached frame.
                    try: self.adapter.capture.latest(timeout=0,after=self.next_observation_at)
                    except TimeoutError: ready = False
                if ready:
                    # Decision-paused games keep this frame until the next action;
                    # capture idles through admission, inference and recovery waits.
                    if getattr(self.adapter, 'decision_paused', False) and hasattr(self.adapter.capture, 'pause'):
                        self.adapter.capture.pause()
                    return None
                remaining = self.deadline-time.monotonic()
                if self.next_observation_at and self.next_observation_at > time.monotonic():
                    remaining = min(remaining,self.next_observation_at-time.monotonic())
                self.stop.wait(max(0,min(.02,remaining)))
        finally:
            self.observation_wait_seconds += time.monotonic()-started

    def before_model_request(self):
        """Check evidence capacity at a decision boundary, before building the request."""
        ensure_free_space(self.output, REQUEST_RESERVE_BYTES)

    def model_request_started(self):
        """Owning-thread observer hook; never called by a transport worker."""

    def model_response_received(self, reply, elapsed):
        """Owning-thread hook for a reply accepted from the current request queue."""

    def _request(self,messages,timeout,result):
        try:
            if self.stop.wait(self.latency_ms/1000):return
            result.put((self.provider.complete(messages,self.tools(),timeout),None))
        except BaseException as exc:result.put((None,exc))

    def record_request_boundary(self, event, worker, started, timeout, exception=None):
        from .request_diagnostics import safe_snapshot
        now=time.monotonic()
        append(self.output/'request-events.jsonl', {
            'schema':'provider-request-boundary-v1', 'call':self.calls, 'event':event,
            'at':now, 'request_started_at':started, 'elapsed_seconds':now-started,
            'effective_timeout_seconds':timeout, 'episode_wall_budget_exhausted':now>=self.deadline,
            'transport_worker_alive':worker.is_alive(),
            'exception_type':type(exception).__name__ if exception else None,
            'provider':safe_snapshot(self.provider, request_started_at=started),
            'scope':'Transport phase and SDK event counts only; no body, images, credentials or private reasoning. '
                    'SDK events do not include all network bytes or keepalives. This record does not advance the game.'})

    def recover_provider_error(self, exc):
        """Default evaluations stop on provider errors; live modes may explicitly recover."""
        return False

    def provider_request_failed(self, exc, started):
        """Policy accounting hook, called only for faults before action execution."""

    def handle_provider_error(self, exc, started):
        if not isinstance(exc, Exception):
            raise exc
        self.assistant_text=None
        self.provider_request_failed(exc, started)
        if self.recover_provider_error(exc):
            self.next_observation_at=time.monotonic()
            return True
        if self.stop.is_set():
            raise EvaluationStopped()
        if self.provider_unavailable:
            raise ProviderUnavailable(self.provider_unavailable) from exc
        return False

    def validate_resume(self, previous_manifest):
        """Subclasses check task identity of the episode being continued."""

    def write_checkpoint(self, status=None, error=None, refresh=True):
        from . import episode_checkpoint
        begun=time.monotonic()
        if refresh:
            self.checkpoint_native=episode_checkpoint.native_fingerprint(self.adapter)
            self.checkpoint_clock=copy.deepcopy(getattr(self.adapter,'last_game_clock',None))
        episode_checkpoint.write(self,status,error)
        if status is None and getattr(self,'deadline',None) is not None:
            # The game is paused while the checkpoint is saved; slow storage
            # must not consume the agent's active time.
            spent=time.monotonic()-begun
            self.checkpoint_seconds+=spent;self.deadline+=spent

    def after_episode_start(self):
        """Private recording hook; never part of model observations or tools."""

    def after_tool_receipt(self, receipt):
        """Runs outside tool validation: recording failures are infrastructure errors."""

    def before_episode_close(self, judge, status, error):
        """Record the last native evidence before cleanup, including aborted runs."""

    def record_tool_receipt(self, receipt):
        self.receipts.append(receipt);self.receipts=self.receipts[-64:]
        if self.eval_scheme!='legacy':
            self.rounds.append(self.round_record(receipt));self.rounds=self.rounds[-KEPT_ROUNDS:]
        append(self.output/'tools.jsonl',receipt)
        self.tool_receipt_count+=1
        self.after_tool_receipt(receipt)
        self.write_checkpoint()

    def configuration_metadata(self):
        """Effective configuration shared by execution and preflight; no game or API work."""
        manifest={'version':VERSION,'game':self.adapter.game,'variant':self.variant,'flags':self.flags,
            'budgets':{'wall_seconds':self.wall_seconds,'max_calls':self.max_calls,'request_timeout':self.timeout},
            'speed':1,'latency_injection_ms':self.latency_ms,
            'observation_timing':CONTRACT,
            'public_plan_memory':{'policy':public_plan.VERSION,'enabled':self.plan_memory,
                                  'maximum_characters':public_plan.MAX_CHARACTERS,
                                  'history_maximum_notes':public_plan.MAX_HISTORY_NOTES,
                                  'history_maximum_text_characters':public_plan.MAX_HISTORY_CHARACTERS,
                                  'source':'normalized public assistant text only'},
            'memory_contract':'vista-inspired-guide-working-history-inspect-v1 (not an official VISTA reproduction)'}
        manifest.update(self.backend_metadata())
        manifest['evaluation_scheme']=eval_schemes.metadata(self.eval_scheme)
        if self.eval_scheme!='legacy':
            contract=f'recent-{RECENT_ROUNDS}-rounds-with-screenshots+{OLDER_TEXT_ROUNDS}-text-rounds'
            manifest['memory_contract']=(contract+'+notes+history-v2' if self.flags['memory'] else contract+'-v2')
            manifest['public_plan_memory']={'enabled':False}

        if self.simple_actions:
            from .gui_actions import VERSION as action_version
            manifest['physical_actions']={'version':action_version,'game':self.adapter.game,
                'replay':'tools.jsonl physical_input (native-frame events)',
                'automatic_release':True,'explicit_hold_continuation':'osu key_sequence.keep_held'}
        if self.inference_budget!='included':
            # Absent key keeps historical manifests and registered campaign contracts unchanged.
            manifest['inference_budget']=self.inference_budget_metadata()
        manifest['model_response_policy']={'output_limit':self.output_limit_policy,
            'partial_tools':'never executed','rejected_output_counts_toward_calls_and_tokens':True}
        if self.public_note_channel=='tool_argument':
            manifest['public_plan_memory'].update(channel='tool_argument',source='validated public_note tool argument only',
                                                   schema='required-public-note-v1')
        if self.observation_binding=='request':
            manifest['action_binding']={'mode':'request','version':'captured-request-v1',
                                        'supplied_observation_ids':'rejected, never rebased'}
        return manifest

    def run(self,**start_options):
        from . import episode_checkpoint
        checkpoint=None
        if self.resume_from is not None:
            # Refuse before creating any output or starting a game.
            checkpoint=episode_checkpoint.load(self.resume_from,self.wall_seconds)
            episode_checkpoint.validate(self,checkpoint)
            self.validate_resume(json.loads((self.resume_from/'manifest.json').read_text()))
        self.output.mkdir(parents=True,exist_ok=False);(self.output/'frames').mkdir();(self.output/'private').mkdir(mode=0o700)
        status='error';error=None;started=time.monotonic();judge={};latencies=[]
        manifest={**self.configuration_metadata(),'provider':self.provider.metadata,'source_hashes':hashes()}
        manifest['checkpoint']={'version':episode_checkpoint.VERSION,'path':'checkpoint.json',
            'replay':'fresh native start + recorded executed_events; native fingerprint verified before continuing'}
        try:
            write_json_atomic(self.output/'manifest.json', manifest)
            ensure_free_space(self.output, START_RESERVE_BYTES)
            self.adapter.start(self.output/'game',wall_seconds=self.wall_seconds,**start_options)
            manifest['native']=self.adapter.metadata
            if checkpoint is not None:
                manifest['resume']=episode_checkpoint.resume(self,self.resume_from,checkpoint)
            write_json_atomic(self.output/'manifest.json', manifest)
            started=time.monotonic();self.deadline=started+self.wall_seconds
            if checkpoint is not None:
                started-=checkpoint['elapsed_wall_seconds'];self.deadline=time.monotonic()+checkpoint['remaining_active_seconds']
            self.episode_started=started
            self.after_episode_start()
            if checkpoint is None:self.write_checkpoint()
            else:episode_checkpoint.write(self)
            status='wall_budget'
            while time.monotonic()<self.deadline:
                boundary=self._await_observation()
                if boundary:status=boundary;break
                if not self.flags['async_input'] and self.adapter.scheduler:self.adapter.scheduler.cancel()
                self.before_model_request()
                if self.stop.is_set():status='stopped_by_user';break
                obs=self.adapter.observation(after=self.next_observation_at)
                messages=self.messages(obs)
                if time.monotonic()>=self.deadline:status='wall_budget';break
                self.calls+=1;request_start=time.monotonic();self.assistant_text=None
                self.last_request_started=request_start
                results=queue.Queue(maxsize=1)
                # Under excluded/normalized charging the request itself does not spend active
                # time while it runs, so only the request timeout bounds it.
                limit=self.deadline if self.inference_budget=='included' else float('inf')
                timeout=min(self.timeout,max(.01,limit-request_start))
                self.model_request_started()
                worker=threading.Thread(target=self._request,args=(messages,timeout,results),daemon=True,name='harness-model')
                worker.start()
                reply=None;exc=None;received=False
                while time.monotonic()<min(limit,request_start+timeout):
                    try:reply,exc=results.get(timeout=.02);received=True;break
                    except queue.Empty:pass
                    if self.stop.is_set():status='stopped_by_user';break
                    if self.adapter.terminal():status='game_terminal';break
                    if self.adapter.scheduler and self.adapter.scheduler.error:raise RuntimeError(self.adapter.scheduler.error)
                if status in ('game_terminal','stopped_by_user'):
                    self.record_request_boundary(status,worker,request_start,timeout)
                    break
                if not received or exc is not None:
                    if exc is not None:
                        self.record_request_boundary('provider_exception',worker,request_start,timeout,exc)
                        if self.handle_provider_error(exc,request_start):continue
                        raise exc
                    if timeout == self.timeout:
                        diagnostics=safe_snapshot(self.provider,request_started_at=request_start)
                        last_event=diagnostics.get('last_sdk_event_at')
                        # The model was still producing output when the deadline hit:
                        # a long generation, not an unavailable service.
                        streaming=bool(diagnostics.get('sdk_events_received')) and type(last_event) in (int,float) \
                            and last_event>=request_start+timeout-60
                        abort=getattr(self.provider,'abort_inflight',None)
                        def abort_worker():
                            if callable(abort) and worker.is_alive():
                                try:abort()
                                except Exception:pass
                        # A rejected live stream is closed at once; its grace time would be active time.
                        if streaming and self.output_limit_policy=='reject':abort_worker()
                        # Give the transport a bounded grace period to exit. Streaming read
                        # timeouts are per chunk, so a stuck worker is abandoned (its late
                        # reply goes to a discarded queue) rather than ending the episode.
                        worker.join(timeout=min(REQUEST_GRACE_SECONDS,max(0,self.deadline-time.monotonic())))
                        abort_worker()
                        # Same contract as an output-limit rejection: the call and its
                        # inference charge count, nothing executes, game time is unchanged.
                        if streaming and self.output_limit_policy=='reject':
                            self.charge_inference(None,time.monotonic()-request_start)
                        self.record_request_boundary('request_deadline',worker,request_start,timeout)
                        if streaming and self.output_limit_policy=='reject':
                            self.request_timeout_rejections+=1
                            self.next_observation_at=time.monotonic()
                            self.record_tool_receipt({'call':self.calls,'error_kind':'request_timeout_streaming',
                                'error':f'The response was still streaming when the {self.timeout:g}s request time limit '
                                        'expired. The entire response was rejected; no action executed and game time is unchanged. '
                                        'Respond with one tool call sooner.',
                                'action_executed':False})
                            continue
                        if self.handle_provider_error(
                                TimeoutError('Model request exceeded the configured timeout'),request_start):
                            continue
                    else:
                        self.record_request_boundary('episode_deadline',worker,request_start,timeout)
                    status='wall_budget' if time.monotonic()>=self.deadline else 'request_timeout';break
                try:choice=validate_provider_reply(reply)
                except ProviderReplyError as exc:
                    self.record_request_boundary('invalid_provider_reply',worker,request_start,timeout,exc)
                    if self.handle_provider_error(exc,request_start):continue
                    raise
                elapsed=time.monotonic()-request_start;latencies.append(elapsed*1000)
                row={'call':self.calls,'latency_ms':elapsed*1000,'response':reply}
                # Filtered/incomplete replies are provider failures; recovery accounts for their time.
                if choice.get('finish_reason') not in ('content_filter','incomplete'):
                    charged=self.charge_inference(reply,elapsed)
                    if self.inference_budget!='included':row['charged_inference_seconds']=charged
                self.record_request_boundary('reply_received',worker,request_start,timeout)
                append(self.output/'responses.jsonl',row)
                usage=reply.get('usage',{})
                if usage.get('prompt_tokens') is None or usage.get('completion_tokens') is None:self.usage_missing+=1
                else:self.usage_known+=1
                self.input_tokens+=usage.get('prompt_tokens') or 0;self.output_tokens+=usage.get('completion_tokens') or 0
                self.assistant_text=assistant_text(choice.get('message',{})) if choice.get('finish_reason')!='length' else ''
                if choice.get('finish_reason')=='length':
                    if self.output_limit_policy=='reject':
                        self.output_limit_rejections+=1
                        self.next_observation_at=time.monotonic()
                        self.record_tool_receipt({'call':self.calls,'error_kind':'output_token_limit',
                            'error':'The response exhausted its configured output token limit before completion. '
                                    'The entire response was rejected; no action executed and game time is unchanged. '
                                    'Return one complete tool call within the output limit.',
                            'action_executed':False})
                        continue
                    raise RuntimeError('Provider output token budget exhausted before a complete response; tool calls discarded. Increase the model profile output limit. This is an invalid evaluation configuration, not a zero-performance result.')
                if choice.get('finish_reason') in ('content_filter','incomplete'):
                    detail=(reply.get('native_response',{}).get('incomplete_details') or {}).get('reason')
                    exc=RuntimeError('Provider response incomplete ('+str(detail or choice['finish_reason'])+'); tool calls discarded. This episode has no valid evaluation score.')
                    if self.handle_provider_error(exc,request_start):continue
                    raise exc
                self.model_response_received(reply,elapsed)
                self.completed_calls+=1
                attempted={}
                if self.simple_actions:self.adapter.last_action_trace=None
                try:
                    calls=reply['choices'][0]['message'].get('tool_calls',[])
                    if len(calls)!=1:
                        raise ValueError('Exactly one tool call required; this response had '+str(len(calls))+
                                         (' (text only)' if not calls else '')+'. No action executed.')
                    function=calls[0]['function'];attempted['tool']=function['name']
                    args=json.loads(function['arguments']);attempted['arguments']=args
                    executable=public_plan.split_tool_note(args) if self.public_note_channel=='tool_argument' else args
                    binding=None
                    if self.observation_binding=='request':
                        executable,binding=action_binding.bind(function['name'],executable,obs,self.adapter.tools())
                    result=self.dispatch(function['name'],executable,obs)
                    receipt={'call':self.calls,'tool':function['name'],'arguments':args,'result':result,
                             'observation_timing':dict(self.observation_timing)}
                    if binding is not None:receipt['observation_binding']=binding
                    if self.simple_actions and getattr(self.adapter,'last_action_trace',None) is not None:
                        receipt['physical_input']=copy.deepcopy(self.adapter.last_action_trace)
                except (ValueError,KeyError,TypeError,IndexError) as exc:
                    if self.adapter.scheduler:self.adapter.scheduler.cancel()
                    self.next_observation_at=time.monotonic()
                    receipt={'call':self.calls,**attempted,'error':str(exc)}
                    if self.simple_actions and getattr(self.adapter,'last_action_trace',None) is not None:
                        receipt['physical_input']=copy.deepcopy(self.adapter.last_action_trace)
                if self.plan_memory:
                    note=public_plan.extract(choice.get('message',{}),receipt,tool_note=self.public_note_channel=='tool_argument')
                    if note is not None:
                        self.public_plan=note
                        self.public_plan_history=public_plan.remember(self.public_plan_history,note)
                        append(self.output/'public-plans.jsonl',note)
                self.record_tool_receipt(receipt)
            judge=self.adapter.judge()
        except (EvaluationStopped,KeyboardInterrupt):
            status='stopped_by_user'
            try:judge=self.adapter.judge()
            except Exception:pass
        except ProviderUnavailable as exc:
            status='provider_unavailable';error=f'ProviderUnavailable: {exc}'
            try:judge=self.adapter.judge()
            except Exception:pass
        except WallBudgetExpired:
            status='wall_budget'
            try:judge=self.adapter.judge()
            except Exception as exc:error=f'{type(exc).__name__}: {exc}';status='error'
        except Exception as exc:
            error=f'{type(exc).__name__}: {exc}'
            status='error'
            # Preserve the last native evidence for debugging, while the error
            # status prevents an infrastructure-aborted episode being scored.
            try:judge=self.adapter.judge()
            except Exception:pass
        finally:
            self.stop.set()
            try:self.before_episode_close(judge,status,error)
            except Exception as exc:error=error or f'private recording: {type(exc).__name__}: {exc}';status='error'
            # Native state of the last receipt; replay never includes a half-executed action.
            try:self.write_checkpoint(status,error,refresh=False)
            except Exception as exc:error=error or f'checkpoint: {type(exc).__name__}: {exc}';status='error'
            try:self.adapter.close()
            except Exception as exc:error=error or f'cleanup: {exc}';status='error'
            try:self.provider.close()
            except Exception:pass
            records=self.adapter.scheduler.records if self.adapter.scheduler else []
            for record in records:append(self.output/'input.jsonl',record)
            write_json_atomic(self.output/'private/outcome.json', judge)
            import numpy as np
            lateness=[max(0,r['sent_at']-r['scheduled_at'])*1000 for r in records if 'lateness_ms' in r and r.get('reason')=='scheduled']
            summary={'status':status,'error':error,'game':self.adapter.game,'model_calls':self.calls,
                'wall_seconds':time.monotonic()-started,
                'budget_wall_seconds_used':max(0,time.monotonic()-started-self.checkpoint_seconds-getattr(self,'excluded_recording_seconds',0)-getattr(self,'excluded_provider_wait_seconds',0)-getattr(self,'excluded_provider_failure_seconds',0)-getattr(self,'provider_suspended_seconds',0)-self.excluded_inference_seconds),
                'active_wall_seconds':max(0,time.monotonic()-started-self.checkpoint_seconds-getattr(self,'excluded_recording_seconds',0)-getattr(self,'provider_wait_seconds',0)-getattr(self,'admission_wait_seconds',0)-getattr(self,'excluded_provider_failure_seconds',0)-getattr(self,'provider_suspended_seconds',0)-self.excluded_inference_seconds),
                'evaluation_calls_used':self.budget_calls_used(),
                'checkpoint_seconds':self.checkpoint_seconds,
                'excluded_recording_seconds':getattr(self,'excluded_recording_seconds',0),
                'inference_budget':self.inference_budget,
                'charged_inference_seconds':self.charged_inference_seconds,
                'excluded_inference_seconds':self.excluded_inference_seconds,
                'inference_timing_invalid_calls':self.inference_timing_invalid_calls,
                'provider_failed_calls':getattr(self,'provider_failed_calls',0),
                'provider_failed_request_seconds':getattr(self,'provider_failed_request_seconds',0),
                'provider_suspended_seconds':getattr(self,'provider_suspended_seconds',0),
                'provider_wait_seconds':getattr(self,'provider_wait_seconds',0),
                'admission_wait_seconds':getattr(self,'admission_wait_seconds',0),
                'excluded_provider_wait_seconds':getattr(self,'excluded_provider_wait_seconds',0),
                'request_timeout_rejections':self.request_timeout_rejections,
                'resumable':status not in ('game_terminal','wall_budget','call_budget') and self.checkpoint_native is not None and self.simple_actions and getattr(self,'replayable',True),
                'resume_segments':self.resume_segments,
                'prompt_tokens':self.input_tokens,'completion_tokens':self.output_tokens,
                'usage_missing_calls':self.calls-self.usage_known,'completed_calls':self.completed_calls,
                'output_limit_rejections':self.output_limit_rejections,
                'delivered_images':self.images,'image_bytes':self.image_bytes,
                'request_latency_ms':latencies,'input_dispatch_p95_ms':float(np.percentile(lateness,95)) if lateness else None,
                'observation_wait_seconds':self.observation_wait_seconds,
                'skipped_input_events':sum(bool(r.get('skipped')) for r in records),
                'input_metric':'scheduled deadline to transport send completion; not game consumption',
                'input_transition_count':len(lateness),'private_outcome':'private/outcome.json'}
            if hasattr(self,'private_progress'):
                summary['private_progress_recording_seconds']=self.private_progress.recording_seconds
            if getattr(self.adapter.scheduler,'acks',None):
                acks=self.adapter.scheduler.acks
                for ack in acks:append(self.output/'input-ack.jsonl',ack)
                summary['browser_ack_p95_ms']=float(np.percentile([(a['ack_at']-a['sent_at'])*1000 for a in acks],95))
            summary['paid_model_calls']=0 if self.provider.metadata.get('transport')=='offline' else self.calls
            write_json_atomic(self.output/'summary.json', summary)
        return summary
