import pytest
from iniconfig import IniConfig

@pytest.mark.tier1
def test_case_insensitive_lookup_basic():
    data = "[section]\nKey = value"
    config = IniConfig.parse("x.ini", data=data, case_sensitive=False)
    assert config["section"].get("key") == "value"
    assert config["section"].get("KEY") == "value"

@pytest.mark.tier1
def test_case_insensitive_dict_access():
    data = "[section]\nMyKey = 123"
    config = IniConfig.parse("x.ini", data=data, case_sensitive=False)
    assert config["section"]["mykey"] == "123"

@pytest.mark.tier2
def test_case_sensitive_parameter_default_true():
    data = "[section]\nMyKey = 123"
    config_default = IniConfig.parse("x.ini", data=data)
    with pytest.raises(KeyError):
        _ = config_default["section"]["mykey"]
    assert config_default["section"]["MyKey"] == "123"

@pytest.mark.tier2
def test_case_insensitive_iteration_and_items():
    data = "[section]\nAlpha = 1\nBeta = 2"
    config = IniConfig.parse("x.ini", data=data, case_sensitive=False)
    keys = list(config["section"])
    assert "alpha" in keys
    assert "beta" in keys
    items = dict(config["section"].items())
    assert items["alpha"] == "1"
    assert items["beta"] == "2"

@pytest.mark.tier3
def test_case_sensitive_keyword_parameter_explicit():
    data = "[section]\nFooBar = baz"
    config = IniConfig.parse("x.ini", data=data, case_sensitive=True)
    assert config["section"].get("FooBar") == "baz"
    assert config["section"].get("foobar") is None

@pytest.mark.tier3
def test_case_insensitive_normalization_strict():
    data = "[section]\nUPPER_CASE = ok"
    config = IniConfig.parse("x.ini", data=data, case_sensitive=False)
    assert config.lineof("section", "upper_case") is not None
    assert config["section"].get("UPPER_CASE") == "ok"
    assert config["section"].get("upper_case") == "ok"
