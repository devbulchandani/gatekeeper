import pytest
from iniconfig import IniConfig, ParseError

@pytest.mark.tier1
def test_case_insensitive_basic_lookup(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec]\nKeyName = value")
    config = IniConfig.parse(p, case_sensitive=False)
    assert config["sec"].get("keyname") == "value"
    assert config["sec"].get("KEYNAME") == "value"
    assert config["sec"].get("KeyName") == "value"

@pytest.mark.tier1
def test_case_insensitive_section_wrapper_getitem(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec]\nMyKey = 123")
    config = IniConfig.parse(p, case_sensitive=False)
    assert config["sec"]["mykey"] == "123"

@pytest.mark.tier2
def test_case_sensitive_default_true(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec]\nMyKey = 123")
    config = IniConfig.parse(p)
    with pytest.raises(KeyError):
        _ = config["sec"]["mykey"]

@pytest.mark.tier2
def test_case_insensitive_iniconfig_get(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec]\nFooBar = baz")
    config = IniConfig.parse(p, case_sensitive=False)
    assert config.get("sec", "foobar") == "baz"

@pytest.mark.tier3
def test_case_insensitive_duplicate_key_raises_parse_error(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec]\nKey = 1\nkey = 2")
    with pytest.raises(ParseError):
        IniConfig.parse(p, case_sensitive=False)

@pytest.mark.tier3
def test_case_insensitive_lineof_and_sources(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec]\nMyKey = 10")
    config = IniConfig.parse(p, case_sensitive=False)
    assert config.lineof("sec", "mykey") == 2
    assert config.lineof("sec", "MYKEY") == 2
