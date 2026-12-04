import pytest
from iniconfig import IniConfig

@pytest.mark.tier1
def test_section_wrapper_has_values_basic():
    data = """
    [section]
    key1 = val1
    key2 = val2
    """
    config = IniConfig("dummy.ini", data=data)
    sec = config["section"]
    assert hasattr(sec, "values")
    vals = list(sec.values())
    assert "val1" in vals
    assert "val2" in vals

@pytest.mark.tier1
def test_section_wrapper_values_empty():
    data = "[empty]"
    config = IniConfig("dummy.ini", data=data)
    sec = config["empty"]
    assert list(sec.values()) == []

@pytest.mark.tier2
def test_section_wrapper_values_iterator_and_order():
    data = """
    [section]
    b = second
    a = first
    c = third
    """
    config = IniConfig("dummy.ini", data=data)
    sec = config["section"]
    iterator = sec.values()
    assert list(iterator) == ["second", "first", "third"]

@pytest.mark.tier2
def test_section_wrapper_values_match_items():
    data = """
    [section]
    x = 10
    y = 20
    """
    config = IniConfig("dummy.ini", data=data)
    sec = config["section"]
    expected_values = [v for k, v in sec.items()]
    assert list(sec.values()) == expected_values

@pytest.mark.tier3
def test_section_wrapper_values_signature_and_types():
    data = """
    [section]
    foo = bar
    """
    config = IniConfig("dummy.ini", data=data)
    sec = config["section"]
    res = sec.values()
    assert isinstance(res, iter)
    assert list(res) == ["bar"]

@pytest.mark.tier3
def test_section_wrapper_values_respects_parsing_options():
    data = """
    [section]
    key = value # inline comment
    """
    config_striped = IniConfig.parse("dummy.ini", data=data, strip_inline_comments=True)
    assert list(config_striped["section"].values()) == ["value"]

    config_unstriped = IniConfig.parse("dummy.ini", data=data, strip_inline_comments=False)
    assert list(config_unstriped["section"].values()) == ["value # inline comment"]
