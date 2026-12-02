import pytest
from harness.scheduler import Scheduler

class Clock:
    def __init__(self):self.time=0
    def __call__(self):return self.time

def setup(keys=('s','d','space')):
    clock=Clock();sent=[]
    scheduler=Scheduler(lambda k,d:sent.append((clock(),k,d)),keys,clock=clock,threaded=False)
    return clock,sent,scheduler

def test_chord_hold_release():
    c,s,q=setup();q.submit([{'at_ms':100,'keys':['s','d']},{'at_ms':200,'keys':['d']}],0,300)
    c.time=.1;q.tick();assert set(q.held)=={'s','d'}
    c.time=.2;q.tick();assert q.held=={'d'}
    c.time=.3;q.tick();assert not q.held
    assert len(s)==4

def test_late_notes_never_shift_or_burst():
    c,s,q=setup();c.time=.15
    q.submit([{'at_ms':100,'keys':['s']},{'at_ms':200,'keys':[]},{'at_ms':250,'keys':['d']}],0,400)
    assert not s
    c.time=.2;q.tick();assert not s
    c.time=.25;q.tick();assert q.held=={'d'}
    c.time=.5;q.tick();assert not q.held

def test_resume_drive_and_expired_cannot_replace():
    c,s,q=setup('wasd');c.time=.2
    result=q.submit([{'at_ms':0,'keys':['w']}],0,1000,resume_elapsed=True)
    assert q.held=={'w'}
    assert not q.submit([{'at_ms':0,'keys':['a']}],0,100)['accepted']
    assert q.plan_id==result['plan_id'] and q.held=={'w'}

def test_relative_plan_starts_on_acceptance_and_releases_at_full_duration():
    c,s,q=setup('wasd');c.time=30
    result=q.submit_relative([{'at_ms':0,'keys':['w']},
                              {'at_ms':500,'keys':['w','a']}],1000)
    assert result['accepted'] and result['starts_at']==30 and result['expires_at']==31
    assert result['time_reference']=='scheduler_acceptance_monotonic'
    q.tick();assert q.held=={'w'}
    c.time=30.499;q.tick();assert q.held=={'w'}
    c.time=30.5;q.tick();assert q.held=={'w','a'}
    c.time=31;q.tick();assert not q.held

def test_relative_replacement_drops_old_events_and_cancel_releases():
    c,s,q=setup('wasd')
    q.submit_relative([{'at_ms':0,'keys':['w']},{'at_ms':500,'keys':['a']}],1000);q.tick()
    c.time=.2
    q.submit_relative([{'at_ms':0,'keys':['w']},{'at_ms':800,'keys':['d']}],1000);q.tick()
    assert s==[(0,'w',True)]  # Continuing acceleration is not released/repressed.
    c.time=.5;q.tick();assert q.held=={'w'}  # Old steering event was removed.
    c.time=1;q.tick();assert q.held=={'d'}
    q.cancel();assert not q.held and not q.events

def test_relative_future_first_press_does_not_happen_early():
    c,s,q=setup('wasd');c.time=20
    q.submit_relative([{'at_ms':500,'keys':['w']}],1000)
    q.tick();assert not s
    c.time=20.5;q.tick();assert q.held=={'w'}
    q.close();assert not q.held

def test_explicit_hold_continuation_no_retrigger():
    c,s,q=setup();q.submit([{'at_ms':0,'keys':['s']}],0,1000);q.tick()
    c.time=.2;q.submit([{'at_ms':0,'keys':['s']}],.1,1000)
    assert s==[(0,'s',True)]
    q.cancel();assert s[-1]==(.2,'s',False)

def test_elapsed_release_then_repress_is_not_continued_hold():
    c,s,q=setup();q.submit([{'at_ms':0,'keys':['s']}],0,1000);q.tick()
    c.time=.2;q.submit([{'at_ms':0,'keys':[]},{'at_ms':10,'keys':['s']}],.1,1000)
    assert not q.held

def test_stalled_executor_drops_obsolete_down():
    c,s,q=setup();q.submit([{'at_ms':100,'keys':['s']},{'at_ms':150,'keys':[]}],0,300)
    c.time=.2;q.tick();assert not s
    assert any(r.get('skipped') for r in q.records)

def test_future_replacement_releases_unspecified_hold():
    c,s,q=setup();q.submit([{'at_ms':0,'keys':['s']}],0,1000);q.tick()
    q.submit([{'at_ms':500,'keys':['d']}],0,1000);assert not q.held

@pytest.mark.parametrize('events,valid',[
    ([{'at_ms':0,'keys':['s','s']}],100),([{'at_ms':0,'keys':['x']}],100),
    ([{'at_ms':100,'keys':['s']}],100),([{'at_ms':0,'keys':['s']},{'at_ms':0,'keys':[]}],100),
    ([{'at_ms':0,'keys':[]}],2001),([{'at_ms':True,'keys':[]}],100)])
def test_reject_invalid(events,valid):
    _,_,q=setup()
    with pytest.raises(ValueError):q.submit(events,0,valid)

def test_close_releases():
    c,s,q=setup();q.submit([{'at_ms':0,'keys':['s']}],0,1000);q.tick();q.close()
    assert not q.held and not q.events

def test_failed_release_attempts_remaining_keys():
    c,s,q=setup();q.submit([{'at_ms':0,'keys':['s','d']}],0,1000);q.tick()
    attempts=[]
    def sink(k,down):
        attempts.append((k,down))
        if k=='d':raise OSError('transport failed')
    q.sink=sink
    with pytest.raises(OSError):q.close()
    assert ('s',False) in attempts and q.closed
