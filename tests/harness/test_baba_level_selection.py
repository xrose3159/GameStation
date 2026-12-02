import copy
import pytest
from integrations.suite import task_for,task_start_options
from integrations.native_baba.session import original_level_spec,verify_original_level

@pytest.mark.parametrize('key,level',[('out-at-sea','142level'),('insulation','268level'),('prison','65level')])
def test_registered_level_selects_corresponding_native_entry(key,level):
    task=copy.deepcopy(task_for('baba'));task['entry']['level']=level
    assert task_start_options(task)['baba_level']==key
    assert original_level_spec(key)['level']==level

def test_unknown_level_is_not_silently_the_old_default():
    task=copy.deepcopy(task_for('baba'));task['entry']['level']='missing-level'
    with pytest.raises(ValueError,match='Unknown original'):task_start_options(task)
    with pytest.raises(ValueError):original_level_spec('unknown')

def test_modified_native_level_cannot_pass_identity_check(tmp_path):
    p=tmp_path/'Data/Worlds/baba';p.mkdir(parents=True)
    (p/'65level.l').write_bytes(b'not the original puzzle')
    (p/'65level.ld').write_text('[general]\nname=prison\n')
    with pytest.raises(ValueError,match='bytes differ'):verify_original_level(tmp_path,'prison')
