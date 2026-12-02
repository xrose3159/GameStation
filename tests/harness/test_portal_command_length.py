import pytest
from integrations.native_portal.runtime import validate_native_command

def test_native_separator_overflow_is_rejected():
    # Native sum(strlen(argv)) accepts this, but the serialized line cannot fit.
    args=['x'*100]*5+['a']*12
    assert sum(map(len,args))==512
    with pytest.raises(ValueError):validate_native_command(args)

def test_native_limit_reserves_optional_steam_suffix_and_nul():
    assert validate_native_command(['x'*511])==511
    with pytest.raises(ValueError):validate_native_command(['x'*512])

def test_native_limit_counts_bytes_not_characters():
    assert validate_native_command(['界'*170])==510
    with pytest.raises(ValueError):validate_native_command(['界'*171])
