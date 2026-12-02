"""Exercise the actual Lua collectors at native request/commit boundaries."""
import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
import pytest
from harness.adapters.baba import Baba

ROOT = Path(__file__).resolve().parents[2]
LUA = r'''
CURRLEVEL=1;RESTARTED=2;UNITNAME=1;XPOS=1;YPOS=2;ID=3;DIR=4
roomsizex=30;roomsizey=18
generaldata={strings={[CURRLEVEL]='142level'},flags={[RESTARTED]=false}}
mod_hook_functions={}
for _,n in ipairs({'level_start','command_given','turn_end','undoed','undoed_after','level_restart','level_win','always'}) do mod_hook_functions[n]={} end
function hook(name,extra) for _,fn in ipairs(mod_hook_functions[name]) do fn(extra or {}) end end
units={{fixed=11,strings={'ice'},values={10,9,101,0}},{fixed=12,strings={'door'},values={20,10,102,0}}}
mmf={newObject=function(id) for _,u in ipairs(units) do if u.fixed==id then return u end end end}
function getname(u) return u.strings[UNITNAME] end
function hasfeature(name,verb,prop) if name=='ice' and (prop=='open' or prop=='push') then return true end end
function floating() return true end
featureindex={};undobuffer={{}}
dofile(arg[1]..'/integrations/native_baba/progress.lua')
dofile(arg[1]..'/integrations/native_baba/observer.lua')
hook('level_start')
hook('command_given',{'right',1});GamebenchPush(11,10,9,'you',false);units[1].values[XPOS]=11;hook('turn_end')
hook('command_given',{'restart',1});hook('level_restart')
-- Cancel: no native reload, current causal evidence must survive.
hook('turn_end')
-- Confirmation is off or YES was selected: native reload is the commitment.
generaldata.flags[RESTARTED]=true;units[1].values[XPOS]=10;undobuffer={{}};hook('level_start')
hook('command_given',{'right',1});GamebenchPush(11,10,9,'you',false);units[1].values[XPOS]=11;hook('turn_end')
-- Another request followed by cancellation never adds an attempt.
hook('command_given',{'restart',1});hook('level_restart');hook('turn_end')
-- Another committed restart remains distinct, even with the flag already true.
units[1].values[XPOS]=10;undobuffer={{}};hook('level_start')
'''

def test_real_lua_collectors_preserve_cancel_and_split_only_committed_restarts(tmp_path):
    lua=shutil.which('lua')
    if not lua:pytest.skip('Lua 5.1 runtime unavailable')
    script=tmp_path/'scenario.lua';script.write_text(LUA)
    run=subprocess.run([lua,str(script),str(ROOT)],text=True,capture_output=True,check=True)
    states=[json.loads(line.split(' ',1)[1]) for line in run.stdout.splitlines() if line.startswith('GAMEBENCH_STATE ')]
    flags=lambda s:s['progress_attempts'][-1]['snapshots'][-1]['milestones']
    assert [s['restarts'] for s in states]==[0,0,0,0,1,1,1,1,2]
    assert [len(s['progress_attempts']) for s in states]==[1,1,1,1,2,2,2,2,3]
    assert [flags(s) for s in states]==[[],['open_transportable'],['open_transportable'],['open_transportable'],[],['open_transportable'],['open_transportable'],['open_transportable'],[]]
    assert [s['native_puzzle_actions'] for s in states]==[0,1,2,2,2,3,4,4,4]
    assert states[-1]['progress_attempts'][0]['snapshots'][-1]['milestones']==['open_transportable']
    assert states[-1]['progress_attempts'][1]['snapshots'][-1]['milestones']==['open_transportable']


def test_hybrid_confirm_stages_one_physical_space_and_preserves_window():
    adapter=Baba();calls=[]
    adapter.input=SimpleNamespace(apply=lambda e:None,release=lambda:None)
    adapter.session=SimpleNamespace(clock=SimpleNamespace(advance=lambda ms,events,apply:calls.append((ms,events)) or {'paused':True}))
    assert adapter.execute('confirm',{'observation_id':'o'},None)=={'staged_key':'space'}
    adapter.advance_window(150)
    assert calls==[(150,[(0,{'keys':['space']}),(2,{'keys':[]})])]
    assert adapter.staged_input=={}
