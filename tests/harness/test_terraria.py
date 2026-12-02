"""Contracts and privacy boundaries of the original Terraria adapter."""
import pytest
from harness.adapters.terraria import Terraria


def controls(**changes):
    return dict(observation_id='o',move=1,jump=False,down=False,use=True,heal=False,slot=1,aim_x=900,aim_y=300,**changes)


def test_terraria_rejects_implicit_and_out_of_screen_controls():
    adapter=Terraria()
    valid=controls();adapter.execute('control',valid,None)
    assert adapter.staged_input['move']==1
    for key,value in [('move',True),('move',.5),('use',1),('slot',11),('aim_x',1280),('aim_y',-1)]:
        with pytest.raises(ValueError):adapter.execute('control',{**valid,key:value},None)
    with pytest.raises(ValueError):adapter.execute('control',{**valid,'auto_aim':True},None)
    with pytest.raises(ValueError):adapter.execute('control',{'observation_id':'o'},None)


def test_terraria_never_exposes_judge_positions_or_boss_state():
    adapter=Terraria()
    evidence={'hp':300,'dead':False,'elapsed_game_seconds':1,'paused':True,'selected_slot':1,'hotbar':[],
              'ammo':2999,'buffs':[],'terminal':False,'bosses':[{'x':123,'hp':40000}],
              'projectile_states':[[1,2,3]],'x':7,'y':8,'bosses_defeated':[]}
    class Session:
        def state(self):return evidence
    adapter.session=Session()
    state,_,_,_=adapter.state()
    assert set(state)=={'hp','dead','elapsed_game_seconds','paused','selected_slot','hotbar','ammo','buffs'}
    assert adapter.judge()==evidence
