"""Model-independent, budgeted recovery for paused evaluation attempts."""
import fcntl
import hashlib
import json
import os
import time
import math
import uuid

from .provider_recovery import PausedProviderRecovery, channel_unavailable, retry_delay
from .runner import append, WallBudgetExpired, EvaluationStopped, ProviderUnavailable
from .storage import write_json_atomic
from .shared_api_gate import Gate, SharedPacedRecovery

VERSION = 'unattended-paused-recovery-v5'
# Consecutive failures of one kind without a completed response. Reaching a
# cap ends the episode as provider_unavailable with a resumable checkpoint
# instead of waiting indefinitely; a later resume continues the same game.
CONSECUTIVE_LIMITS = {'rate_limit': 16, 'transient': 24, 'content_filter': 5,
                      'configuration': 3, 'provider_error': 8}


def error_kind(exc):
    if isinstance(exc, (WallBudgetExpired, EvaluationStopped)):
        return None
    status = getattr(exc, 'status_code', None)
    body = getattr(exc, 'body', None)
    detail = body.get('error', body) if isinstance(body, dict) else {}
    if status == 429 or type(exc).__name__ == 'RateLimitError':
        return 'rate_limit'
    if (isinstance(detail, dict) and detail.get('type') == 'content_filter') or (
            isinstance(exc, RuntimeError) and str(exc).startswith(
                'Provider response incomplete (content_filter)')):
        return 'content_filter'
    if (isinstance(exc, TimeoutError)
            or type(exc).__name__ in ('APIConnectionError', 'APITimeoutError', 'IncompleteStreamError')
            or isinstance(exc, RuntimeError) and str(exc).startswith('Provider response incomplete (incomplete)')
            or status in (500, 502, 503, 504) or channel_unavailable(exc)):
        return 'transient'
    if status in (401, 403, 400, 404, 405, 422):
        return 'configuration'
    # This function is called only at the provider boundary, never for native
    # game, action, storage or recording exceptions.
    return 'provider_error' if isinstance(exc, Exception) else None


POLICY_V2 = 'per-model-cooldown-v2'
# Spacing written by pre-v2 processes sharing the gate root (next_admission = admitted + 30).
LEGACY_TENANT_INTERVAL = 30


def tenant_interval():
    return float(os.environ.get('GAMEBENCH_API_GATE_TENANT_INTERVAL', 10))


class TenantGate(Gate):
    """FIFO admission among eligible requests; busy or rate-limited models cannot block others."""
    def __init__(self,*args,tenant_interval=10,**kwargs):
        super().__init__(*args,**kwargs)
        self.tenant_interval=tenant_interval
        self.token=uuid.uuid4().hex
        self.waiter=None

    def _live(self,entry):
        if entry['token']==self.token and self.waiter is not None:return True
        path=self.root/('waiter-'+entry['token']+'.lock')
        try:
            with path.open('r+') as handle:
                try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:return True
        except FileNotFoundError:pass
        return False

    def cancel(self):
        # The next transaction removes this unlocked entry, even after SIGKILL.
        if self.waiter is not None:self.waiter.close();self.waiter=None

    def transact(self, cooldown=None):
        with (self.root/'tenant-recovery.lock').open('a+') as lock:
            try:fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                if cooldown is None:return None
                # A cooldown must be persisted before the failing runner retries.
                fcntl.flock(lock,fcntl.LOCK_EX)
            path = self.root/'tenant-recovery.json'
            state = json.loads(path.read_text()) if path.exists() else {}
            now = time.monotonic()
            cooldowns = state.setdefault('model_cooldowns', {})
            if cooldown is not None:
                # A 429 pauses only the model that received it.
                cooldowns[self.model] = max(cooldowns.get(self.model, 0), now + cooldown)
                path.write_text(json.dumps(state))
                return None
            queue_path=self.root/'admission-queue.json'
            original=json.loads(queue_path.read_text()) if queue_path.exists() else []
            queue=[entry for entry in original if self._live(entry)]
            if self.waiter is None:
                self.waiter=(self.root/('waiter-'+self.token+'.lock')).open('a+')
                fcntl.flock(self.waiter,fcntl.LOCK_EX|fcntl.LOCK_NB)
            if not any(entry['token']==self.token for entry in queue):
                entry={'token':self.token,'model':self.model,'pid':os.getpid(),'policy':POLICY_V2}
                if len(getattr(self,'key_envs',())) > 1:entry['keys']=list(self.key_envs)
                queue.append(entry)
            self.queue_position=next(i+1 for i,entry in enumerate(queue) if entry['token']==self.token)
            self.queue_length=len(queue)
            if queue!=original:queue_path.write_text(json.dumps(queue))
            # Spacing from the latest admission of either policy.
            latest = max(state.get('last_admission', -1e30),
                         state.get('next_admission', -1e30)-LEGACY_TENANT_INTERVAL)
            if now < latest+self.tenant_interval:
                return None
            # FIFO, skipping only models whose in-flight slots, spacing or
            # cooldown make them ineligible now. A new waiter cannot overtake
            # an eligible one.
            for entry in queue:
                if entry.get('keys'):
                    # Several keys: a model-wide cooldown (also written by episodes
                    # with older code) is ignored while one of its keys is usable.
                    keys = state.get('key_cooldowns', {})
                    if all(now < keys.get(key, 0) for key in entry['keys']):continue
                elif entry.get('policy') == POLICY_V2:
                    if now < cooldowns.get(entry['model'], 0):continue
                elif now < max(state.get('cooldown_until', 0), state.get('next_admission', 0)):
                    continue  # a pre-v2 waiter cannot be admitted now by its own rule
                previous_path=self.root/(entry['model']+'.json')
                previous=json.loads(previous_path.read_text())['at'] if previous_path.exists() else -1e30
                if now<previous+self.interval:continue
                model_slot=self.slot(entry['model'],self.per_model)
                if model_slot is None:continue
                model_slot.close()
                if entry['token']!=self.token:return None
                break
            else:return None
            lease = super().try_acquire()
            if lease is not None:
                state['last_admission'] = now
                state['next_admission'] = now + self.tenant_interval
                path.write_text(json.dumps(state))
                queue_path.write_text(json.dumps([entry for entry in queue if entry['token']!=self.token]))
                self.cancel()
            return lease

    def try_acquire(self):
        return self.transact()

    def cool_key(self, key, seconds):
        """A 429 pauses only the API key (environment variable name) that received it."""
        with (self.root/'tenant-recovery.lock').open('a+') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            path = self.root/'tenant-recovery.json'
            state = json.loads(path.read_text()) if path.exists() else {}
            keys = state.setdefault('key_cooldowns', {})
            keys[key] = max(keys.get(key, 0), time.monotonic()+seconds)
            path.write_text(json.dumps(state))

    def cooling_keys(self):
        """Key name -> monotonic end of its cooldown, for keys still cooling down."""
        try:state = json.loads((self.root/'tenant-recovery.json').read_text())
        except (OSError, ValueError):return {}
        now = time.monotonic()
        return {key: until for key, until in state.get('key_cooldowns', {}).items() if until > now}


class AutomaticProviderRecovery(PausedProviderRecovery):
    """Default retry policy; works without shared-gate environment setup."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('provider_wait_budget', None)
        super().__init__(*args, **kwargs)
        self.provider_failed_calls = 0
        self.provider_failed_request_seconds = 0
        self.excluded_provider_failure_seconds = 0
        self.provider_suspended_seconds = 0
        self.provider_pause_sequence = 0

    def budget_calls_used(self):
        used = super().budget_calls_used()
        return max(0, used-self.provider_failed_calls) if self.controlled else used

    def provider_request_failed(self, exc, started):
        super().provider_request_failed(exc, started)
        if not self.controlled or error_kind(exc) is None:
            return
        elapsed = max(0, time.monotonic()-started)
        self.provider_failed_calls += 1
        self.provider_failed_request_seconds += elapsed
        # A failed request produced no usable decision. Keep its cost visible
        # without consuming the game's active evaluation allowance.
        self.excluded_provider_failure_seconds += elapsed
        self.deadline += elapsed

    def remaining_budget(self):
        value = super().remaining_budget()
        if self.controlled:
            recovery_remaining=max(0,self.maximum_provider_wait_seconds
                -self.provider_wait_seconds-self.provider_failed_request_seconds)
            if 'provider_wait_seconds_remaining' in value:
                value['provider_wait_seconds_remaining']=recovery_remaining
            value.pop('inference_budget_note',None)
            value.update(api_attempts=self.calls, provider_failed_calls=self.provider_failed_calls,
                provider_failed_request_seconds=self.provider_failed_request_seconds,
                provider_recovery_seconds_remaining=recovery_remaining,
                wall_budget_note={'included':'Successful inference, observation and tool execution count toward active time. ',
                    'excluded':'Observation and tool execution count toward active time; model inference does not. ',
                    'normalized':'Observation and tool execution count toward active time; successful inference is charged at a '
                                 'fixed reference token rate, not measured latency. '}[self.inference_budget]+
                    'API failures and explicit API waits have a separate bounded recovery allowance; neither advances the game. '
                    'API failures do not consume evaluation rounds. Exhausted recovery allowance suspends the original game.')
        return value

    def _provider_suspended(self, required_seconds):
        """Retain the adapter and memory after recovery funding runs out.

        A matching operator control can explicitly fund more recovery time.
        No budget is silently reset and no request is sent while suspended.
        """
        self.provider_pause_sequence += 1
        pause_id = self.provider_pause_sequence
        event = {'state':'suspended', 'pause_id':pause_id, 'call':self.calls,
            'reason':'provider_recovery_allowance_exhausted', 'simulation_paused':True,
            'automatic_retry':False, 'required_seconds':required_seconds,
            'recovery_seconds_used':self.provider_wait_seconds+self.provider_failed_request_seconds,
            'recovery_seconds_limit':self.maximum_provider_wait_seconds,
            'evaluation_calls_used':self.budget_calls_used(),
            'remaining_active_seconds':max(0,self.deadline-time.monotonic()),
            'control_file':'provider-control.json', 'policy':VERSION}
        write_json_atomic(self.output/'provider-pause.json', event)
        append(self.output/'provider-pauses.jsonl', event)
        callback = getattr(self, 'provider_suspended', None)
        if callback:callback(event)
        started = time.monotonic()
        try:
            while not self.stop.is_set():
                try:control=json.loads((self.output/'provider-control.json').read_text())
                except (OSError, ValueError):control={}
                if isinstance(control,dict) and control.get('pause_id') == pause_id:
                    if control.get('action') == 'stop':
                        if control.get('reason') == 'provider_unavailable':
                            # Leave the episode resumable; the operator did not stop the evaluation.
                            event.update(state='provider_unavailable', automatic_retry=False)
                            write_json_atomic(self.output/'provider-pause.json', event)
                            self.provider_unavailable='recovery allowance exhausted; stopped by scheduler for later resume'
                            raise ProviderUnavailable(self.provider_unavailable)
                        self.stop.set()
                        break
                    extension=control.get('recovery_budget_extension_seconds')
                    if (control.get('action') == 'resume' and type(extension) in (int,float)
                            and math.isfinite(extension) and extension>0
                            and math.isfinite(self.maximum_provider_wait_seconds+extension)
                            and extension >= required_seconds+self.provider_wait_seconds
                                +self.provider_failed_request_seconds-self.maximum_provider_wait_seconds):
                        self.maximum_provider_wait_seconds += extension
                        append(self.output/'provider-pauses.jsonl', {
                            'state':'resumed','pause_id':pause_id,'call':self.calls,
                            'recovery_budget_extension_seconds':extension,'policy':VERSION})
                        event.update(state='resumed', automatic_retry=True,
                            recovery_seconds_limit=self.maximum_provider_wait_seconds)
                        write_json_atomic(self.output/'provider-pause.json', event)
                        return
                self.stop.wait(.25)
            event.update(state='stopped_by_user', automatic_retry=False)
            write_json_atomic(self.output/'provider-pause.json', event)
            raise EvaluationStopped()
        finally:
            elapsed=max(0,time.monotonic()-started)
            self.provider_suspended_seconds += elapsed
            self.deadline += elapsed

    def _wait_for_provider(self, seconds):
        if not self.controlled:
            return super()._wait_for_provider(seconds)
        while seconds > (self.maximum_provider_wait_seconds-self.provider_wait_seconds
                         -self.provider_failed_request_seconds):
            self._provider_suspended(seconds)
        started=time.monotonic()
        self.stop.wait(seconds)
        elapsed=max(0,time.monotonic()-started)
        self.provider_wait_seconds += elapsed
        if self.provider_wait_budget=='separate' or getattr(self,'_recovering_provider',False):
            self.excluded_provider_wait_seconds += elapsed
            self.deadline += elapsed
        if self.stop.is_set():raise EvaluationStopped()

    def backend_metadata(self):
        value = super().backend_metadata()
        policy = {
            'version': VERSION, 'rate_limit_minimum_wait_seconds': 1800,
            'rate_limit_scope': 'with several API keys only the key that received 429 cools down; '
                                'another usable key retries at once; the episode waits only when all its keys cool down',
            'content_filter_wait_seconds': 15, 'network_backoff_seconds': [30, 60, 120, 240, 300],
            'maximum_consecutive_retries': dict(CONSECUTIVE_LIMITS),
            'consecutive_limit_reached': 'end as provider_unavailable with a resumable checkpoint',
            'bounded_by': 'original evaluation rounds and active time; separate bounded API recovery allowance',
            'provider_failures_consume_evaluation_rounds':False,
            'failed_request_time_counts_as_active':False,
            'recovery_allowance_exhausted':'suspend original game, no automatic requests; explicit budget extension required',
            'configuration_error_wait_seconds':1800, 'other_provider_error_backoff_seconds':[30,60,120,240,300],
            'recovery_allowance_includes':'failed request durations and explicit API waits',
            'partial_tools': 'discarded', 'rewrite_filtered_content': False,
            'requires_paused_game': True,
            'enabled': bool(getattr(self, 'controlled', False))}
        value['provider_recovery'] = {
            **policy, 'policy': VERSION, 'maximum_retries_per_episode': None,
            'retries_count_toward_request_budget': False, 'reset_backoff_after_completed_response': True,
            'retry_404_only_for_code': None, 'honor_retry_after': True,
            'retry_while_request_running': False, 'request_timeout_retryable': True,
            'stuck_transport_abandoned_after_seconds': value['provider_recovery']['stuck_transport_abandoned_after_seconds']}
        value['automatic_recovery'] = policy
        return value

    def recover_provider_error(self, exc):
        kind = error_kind(exc)
        if kind is None or not self.controlled:
            return False
        completed = getattr(self, 'completed_calls', 0)
        consecutive = (getattr(self, 'provider_consecutive_retries', 0)
                       if completed == getattr(self, 'provider_success_count', 0) else 0)
        limit = CONSECUTIVE_LIMITS.get(kind)
        if limit is not None and consecutive >= limit:
            self.provider_unavailable = (f'{consecutive} consecutive {kind} failures without a completed response '
                                         f'({type(exc).__name__}: {str(exc)[:300]})')
            event = {'state':'provider_unavailable', 'call':self.calls, 'kind':kind,
                     'consecutive_failures':consecutive, 'limit':limit, 'error_type':type(exc).__name__,
                     'status_code':getattr(exc, 'status_code', None), 'simulation_paused':True,
                     'automatic_retry':False, 'resumable':True, 'policy':VERSION}
            append(self.output/'provider-errors.jsonl', event)
            write_json_atomic(self.output/'provider-pause.json', event)
            return False
        delay = (max(1800, retry_delay(exc, 0)) if kind == 'rate_limit'
                 else 15 if kind == 'content_filter'
                 else max(1800,retry_delay(exc,0)) if kind=='configuration'
                 else max(retry_delay(exc,0),min(300, 30 * 2**min(consecutive, 4))))
        now = time.monotonic()
        if now >= self.deadline:
            return False
        gate = getattr(self, '_gate', None)
        gateway = self._key_gateway()
        switch = False
        if kind == 'rate_limit' and gateway is not None:
            # Only the key that received the 429 cools down. Another usable key
            # retries at once; a switch is bounded by the number of keys and
            # does not count as a consecutive failure.
            key = gateway.current_key
            delay = self._cool_key(key, delay)
            switch = delay == 0
            if not switch and gate is not None:
                # All keys cool down: other episodes of this model wait at admission.
                gate.transact(cooldown=delay)
        elif kind == 'rate_limit' and gate is not None:
            gate.transact(cooldown=delay)
        self.provider_retries = getattr(self, 'provider_retries', 0) + 1
        self.provider_consecutive_retries = consecutive + (0 if switch else 1)
        self.provider_success_count = completed
        event = {'call': self.calls, 'error_type': type(exc).__name__, 'status_code': getattr(exc, 'status_code', None),
                 'retry': self.provider_retries, 'consecutive_retry': self.provider_consecutive_retries,
                 'delay_seconds': delay, 'kind': kind, 'policy': VERSION,
                 'simulation_paused': True, 'counts_toward_wall_budget': False}
        if kind == 'rate_limit' and gateway is not None:
            event.update(rate_limited_key=key, api_key_switch=switch)
        append(self.output/'provider-errors.jsonl', event)
        write_json_atomic(self.output/'provider-pause.json', {
            **event,'state':'retry_wait','automatic_retry':True,'retry_at_epoch':time.time()+delay})
        callback = getattr(self, 'provider_retry_scheduled', None)
        if callback:
            callback(event)
        self._recovering_provider=True
        try:self._wait_for_provider(delay)
        finally:self._recovering_provider=False
        if not self.stop.is_set():
            write_json_atomic(self.output/'provider-pause.json', {
                'state':'retry_ready','call':self.calls,'policy':VERSION})
        return not self.stop.is_set()

    def _key_gateway(self):
        """The provider rotating over several API keys (inside any wrapper), else None."""
        provider = self.provider
        while provider is not None and not hasattr(provider, 'key_envs'):
            provider = getattr(provider, 'delegate', None)
        return provider if provider is not None and len(provider.key_envs) > 1 else None

    def _key_cooldowns(self):
        """Key name -> monotonic cooldown end, from this episode and (if shared) the API gate."""
        cooling = dict(getattr(self, '_local_key_cooldowns', {}))
        gate = getattr(self, '_gate', None)
        for key, until in (gate.cooling_keys() if hasattr(gate, 'cooling_keys') else {}).items():
            cooling[key] = max(cooling.get(key, 0), until)
        now = time.monotonic()
        return {key: until for key, until in cooling.items() if until > now}

    def _cool_key(self, key, seconds):
        """Cool one key; returns seconds until another key of this episode is usable."""
        local = getattr(self, '_local_key_cooldowns', {})
        local[key] = max(local.get(key, 0), time.monotonic()+seconds)
        self._local_key_cooldowns = local
        gate = getattr(self, '_gate', None)
        if hasattr(gate, 'cool_key'):
            gate.cool_key(key, seconds)
        gateway = self._key_gateway()
        cooling = self._key_cooldowns()
        gateway.cooling_keys = set(cooling)
        if any(name not in cooling for name in gateway.key_envs):
            return 0
        return max(0, min(cooling[name] for name in gateway.key_envs)-time.monotonic())

    def before_model_request(self):
        super().before_model_request()
        gateway = self._key_gateway()
        if gateway is not None:
            # Keys cooled by other episodes of the batch are skipped too.
            gateway.cooling_keys = set(self._key_cooldowns())


class AutomaticRecovery(AutomaticProviderRecovery, SharedPacedRecovery):
    """Optional cross-process API admission, with the same default recovery."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        metadata = self.provider.metadata
        root = self._gate.root
        # Gateways serving different providers must not share RPM cooldowns.
        if metadata.get('base_url'):
            scope = hashlib.sha256(metadata['base_url'].rstrip('/').encode()).hexdigest()[:16]
            root = root / scope
        from .shared_api_gate import limits
        self._gate = TenantGate(root, metadata['model'], tenant_interval=tenant_interval(), **limits())
        gateway = self._key_gateway()
        if gateway is not None:
            self._gate.key_envs = gateway.key_envs

    def backend_metadata(self):
        value = super().backend_metadata()
        value['automatic_recovery'] = {**value['automatic_recovery'],
            'tenant_admission_interval_seconds': self._gate.tenant_interval, 'gate_policy': POLICY_V2,
            'admission_order':'FIFO among eligible requests; busy model slots are skipped',
            'admission_wait_accounting':'entire boundary including contention and queue I/O; counted once',
            'tenant_cooldown_scope': 'rate-limit cooldown applies only to the API key that received 429 '
                                     '(to the model when it has a single key); admission spacing is shared per API base URL'}
        return value


def recovery_class():
    """All model names share one policy; admission is a launcher option."""
    return AutomaticRecovery if os.environ.get('GAMEBENCH_API_GATE_ROOT') else AutomaticProviderRecovery
