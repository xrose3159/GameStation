"""Bounded transient API recovery at a paused boundary, after transport exits."""
import time
import math
from email.utils import parsedate_to_datetime
from .runner import append,WallBudgetExpired,REQUEST_GRACE_SECONDS


def channel_unavailable(exc):
    """This gateway uses 404 for temporary routing exhaustion, unlike a bad URL/model."""
    if getattr(exc,'status_code',None)!=404:return False
    body=getattr(exc,'body',None)
    if not isinstance(body,dict):return False
    error=body.get('error',body)
    return isinstance(error,dict) and error.get('code')=='channel_not_found'


def retry_delay(exc,count):
    """Respect serving cooldowns; short network backoff is wrong for TPM limits."""
    limited=getattr(exc,'status_code',None)==429 or type(exc).__name__=='RateLimitError' or channel_unavailable(exc)
    fallback=60*2**count if limited else 2**count
    headers=getattr(getattr(exc,'response',None),'headers',{}) or {}
    for key,scale in (('retry-after-ms',.001),('retry-after',1)):
        value=headers.get(key)
        if value is None:continue
        try:delay=float(value)*scale
        except (ValueError,TypeError):
            try:delay=parsedate_to_datetime(value).timestamp()-time.time()
            except (ValueError,TypeError,OverflowError):continue
        if math.isfinite(delay) and delay>0:return max(2**count,delay)
    return fallback


class PausedProviderRecovery:
    def __init__(self,*args,minimum_request_interval=0,provider_wait_budget='included',**kwargs):
        if (type(minimum_request_interval) not in (int,float)
                or not math.isfinite(minimum_request_interval) or minimum_request_interval<0):
            raise ValueError('minimum_request_interval must be finite and nonnegative')
        self.minimum_request_interval=minimum_request_interval
        if provider_wait_budget not in (None,'included','separate'):
            raise ValueError('provider_wait_budget must be included or separate')
        self.provider_wait_budget=provider_wait_budget
        self.provider_wait_seconds=0
        self.excluded_provider_wait_seconds=0
        super().__init__(*args,**kwargs)
        if provider_wait_budget is None:
            provider_wait_budget='separate' if self.controlled else 'included'
            self.provider_wait_budget=provider_wait_budget
        self.maximum_provider_wait_seconds=4*self.wall_seconds
        if (minimum_request_interval or provider_wait_budget=='separate') and not self.controlled:
            raise ValueError('Request pacing and separate waiting budgets require a decision-paused game')

    def _wait_for_provider(self,seconds):
        """Only explicit pacing/backoff sleeps can be excluded, never inference."""
        if self.provider_wait_budget=='separate' and seconds>self.maximum_provider_wait_seconds-self.provider_wait_seconds:
            raise RuntimeError('Separate provider waiting allowance exhausted; infrastructure unavailable')
        started=time.monotonic()
        self.stop.wait(seconds)
        elapsed=max(0,time.monotonic()-started)
        self.provider_wait_seconds+=elapsed
        if self.provider_wait_budget=='separate':
            self.excluded_provider_wait_seconds+=elapsed
            self.deadline+=elapsed
            if self.provider_wait_seconds>self.maximum_provider_wait_seconds:
                raise RuntimeError('Separate provider waiting allowance exhausted; infrastructure unavailable')

    def remaining_budget(self):
        budget=super().remaining_budget()
        separate=self.provider_wait_budget=='separate'
        wait_remaining=max(0,self.maximum_provider_wait_seconds-self.provider_wait_seconds) if separate else 0
        budget.update(provider_wait_budget=self.provider_wait_budget,
                      provider_wait_seconds=self.provider_wait_seconds)
        if separate:
            budget['provider_wait_seconds_remaining']=wait_remaining
            inference={'included':'Model inference, observation and tool execution count.',
                       'excluded':'Observation and tool execution count; model inference does not.',
                       'normalized':'Observation and tool execution count; model inference is charged at a fixed reference token rate.'}[self.inference_budget]
            budget.pop('inference_budget_note',None)
            budget['wall_budget_note']='wall_seconds is remaining active evaluation time. '+inference+' Only explicit API pacing and transient-error backoff use the separate bounded wait allowance. Neither kind of waiting advances the game.'
        if self.minimum_request_interval:
            now=time.monotonic();previous=getattr(self,'last_request_started',None)
            wait=max(0,previous+self.minimum_request_interval-now) if previous is not None else 0
            capacity=math.ceil(max(0,min(budget['wall_seconds'],self.deadline-now)+wait_remaining-wait)/self.minimum_request_interval)
            budget.update(minimum_request_interval_seconds=self.minimum_request_interval,
                          request_capacity_upper_bound=min(budget['calls'],capacity),
                          pacing_note='Includes this upcoming request. This is an upper bound, not guaranteed successful actions: response time, failures and tool execution can reduce it. Explicit pacing uses the registered provider_wait_budget; inference consumes active time as registered by inference_budget. Choose action windows and explicit sequences with this budget in mind.')
        return budget

    def before_model_request(self):
        super().before_model_request()
        previous=getattr(self,'last_request_started',None)
        if not self.minimum_request_interval or previous is None:return
        now=time.monotonic();delay=max(0,previous+self.minimum_request_interval-now)
        if delay:
            wait=delay if self.provider_wait_budget=='separate' else min(delay,max(0,self.deadline-now))
            event={'before_call':self.calls+1,
                'wait_seconds':wait,'minimum_start_interval_seconds':self.minimum_request_interval,
                'simulation_paused':True,'counts_toward_wall_budget':self.provider_wait_budget=='included'}
            append(self.output/'provider-pacing.jsonl',event)
            callback=getattr(self,'provider_pacing_scheduled',None)
            if callback:callback(event)
            self._wait_for_provider(wait)
        if time.monotonic()>=self.deadline:
            raise WallBudgetExpired('Wall budget exhausted while waiting for the registered request interval')
        super().before_model_request()

    def backend_metadata(self):
        return {**super().backend_metadata(),
                'provider_pacing':{'policy':'minimum-request-start-interval-v2','minimum_interval_seconds':self.minimum_request_interval,
                                   'provider_wait_budget':self.provider_wait_budget,
                                   'maximum_separate_wait_multiple_of_wall_budget':4 if self.provider_wait_budget=='separate' else None,
                                   'counts_toward_wall_budget':self.provider_wait_budget=='included','advances_game':False},
                'provider_recovery':{'policy':'paused-task-budget-v2','maximum_retries_per_episode':max(0,self.max_calls-1),'retries_count_toward_request_budget':True,'maximum_consecutive_retries':3,'reset_backoff_after_completed_response':True,'backoff_seconds':[1,2,4],'rate_limit_backoff_seconds':[60,120,240],'retry_404_only_for_code':'channel_not_found','honor_retry_after':True,'retry_while_request_running':False,'request_timeout_retryable':True,'stuck_transport_abandoned_after_seconds':REQUEST_GRACE_SECONDS}}
    def recover_provider_error(self,exc):
        # A request-deadline TimeoutError is a serving fault; the episode deadline is not.
        request_timeout=isinstance(exc,TimeoutError) and not isinstance(exc,WallBudgetExpired)
        transient=request_timeout or type(exc).__name__ in ('APIConnectionError','APITimeoutError','RateLimitError','IncompleteStreamError') or getattr(exc,'status_code',None) in (429,500,502,503,504) or channel_unavailable(exc)
        count=getattr(self,'provider_retries',0)
        completed=getattr(self,'completed_calls',0)
        consecutive=getattr(self,'provider_consecutive_retries',0) if completed==getattr(self,'provider_success_count',0) else 0
        if not transient or count>=max(0,self.max_calls-1) or consecutive>=3 or not self.controlled:return False
        delay=retry_delay(exc,consecutive)
        if self.calls>=self.max_calls:return False
        if self.provider_wait_budget=='included' and time.monotonic()+delay>=self.deadline:return False
        if self.provider_wait_budget=='separate' and delay>self.maximum_provider_wait_seconds-self.provider_wait_seconds:return False
        self.provider_retries=count+1
        self.provider_consecutive_retries=consecutive+1;self.provider_success_count=completed
        event={'call':self.calls,'error_type':type(exc).__name__,'status_code':getattr(exc,'status_code',None),'retry':count+1,'consecutive_retry':consecutive+1,'delay_seconds':delay,'simulation_paused':True,'counts_toward_wall_budget':self.provider_wait_budget=='included'}
        append(self.output/'provider-errors.jsonl',event)
        callback=getattr(self,'provider_retry_scheduled',None)
        if callback:callback(event)
        self._wait_for_provider(delay)
        return True
