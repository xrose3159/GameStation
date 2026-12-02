import copy
import pytest
from integrations.native_kingdom.scoring import native_budget, EvidenceError


def short_original_contract():
    return {'mode':1,'difficulty':3,'level':1,
            'groups':{str(i):{'waves':{'1':{'path_index':1,'spawns':{'1':{'creep':'enemy','max':1}}}}} for i in range(1,7)},
            'templates':{'enemy':{'health':{'hp_max':100}}}}


def test_known_short_campaign_is_supported_without_accepting_truncated_denominator():
    original=short_original_contract()
    assert native_budget(original)[1]==600
    shortened=copy.deepcopy(original);shortened['groups'].pop('6')
    with pytest.raises(EvidenceError,match='wave count'):native_budget(shortened)
    renumbered=copy.deepcopy(original);renumbered['groups']['7']=renumbered['groups'].pop('6')
    with pytest.raises(EvidenceError,match='group identity'):native_budget(renumbered)
    unknown=copy.deepcopy(original);unknown['level']=99
    with pytest.raises(EvidenceError,match='Unregistered'):native_budget(unknown)
