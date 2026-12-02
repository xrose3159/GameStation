from types import SimpleNamespace
import pytest
from harness.adapters.baba import Baba


def test_explicit_sequence_has_distinct_presses_and_fits_requested_time():
    adapter=Baba();calls=[];released=[]
    adapter.input=SimpleNamespace(apply=lambda e:None,release=lambda:released.append(True))
    adapter.session=SimpleNamespace(clock=SimpleNamespace(advance=lambda ms,events,apply,terminal:calls.append((ms,events)) or {'paused':True}))
    adapter.execute('move_sequence',{'observation_id':'o','directions':['right','right','down'],'step_ms':150},None)
    with pytest.raises(ValueError,match='cover'):adapter.advance_window(433)
    assert calls==[]
    adapter.advance_window(450)
    assert calls==[(450,[(0,{'keys':['Right']}),(2,{'keys':[]}),(9,{'keys':['Right']}),(11,{'keys':[]}),(18,{'keys':['Down']}),(20,{'keys':[]})])]
    assert released and adapter.staged_input=={}


@pytest.mark.parametrize('directions,ms',[([],150),(['teleport'],150),(['right']*51,100),(['right']*6,1000),(['right'],True),(['right'],99)])
def test_invalid_sequence_cannot_stage_input(directions,ms):
    adapter=Baba();adapter.staged_input={}
    with pytest.raises(ValueError):adapter.execute('move_sequence',{'observation_id':'o','directions':directions,'step_ms':ms},None)
    assert adapter.staged_input=={}
