import pytest
from iniconfig import IniConfig, ParseError

@pytest.mark.tier1
def test_tier1_case_insensitive_sections_and_keys():
    data = """
    [MySection]
    MyKey = value
    """
    config = IniConfig.parse("test.ini", data=data, case_insensitive=True)
    assert "mysection" in config
    assert "MYSECTION" in config
    assert config["mysection"]["mykey"] == "value"
    assert config["MYSECTION"]["MYKEY"] == "value"

@pytest.mark.tier1
def test_tier1_case_insensitive_get():
    data = """
    [Section]
    Key = 123
    """
    config = IniConfig.parse("test.ini", data=data, case_insensitive=True)
    sec = config["SECTION"]
    assert sec.get("KEY") == "123"
    assert config.get("section", "key") == "123"

@pytest.mark.tier2
def test_tier2_case_insensitive_preserves_original_iteration():
    data = """
    [MySection]
    MyKey = hello
    """
    config = IniConfig.parse("test.ini", data=data, case_insensitive=True)
    sections = list(config)
    assert len(sections) == 1
    assert sections[0].name == "MySection"
    items = list(sections[0].items())
    assert items == [("MyKey", "hello")]

@pytest.mark.tier2
def test_tier2_case_insensitive_section_wrapper_lookup():
    data = """
    [Config]
    SettingName = 42
    """
    config = IniConfig.parse("test.ini", data=data, case_insensitive=True)
    sec = config["config"]
    assert sec["settingname"] == "42"
    assert sec.lineof("SETTINGNAME") is not None

@pytest.mark.tier3
def test_tier3_duplicate_detection_case_insensitive_sections():
    data = """
    [Section]
    a = 1
    [SECTION]
    b = 2
    """
    with pytest.raises(ParseError):
        IniConfig.parse("test.ini", data=data, case_insensitive=True)

@pytest.mark.tier3
def test_tier3_duplicate_detection_case_insensitive_keys():
    data = """
    [Section]
    Key = 1
    KEY = 2
    """
    with pytest.raises(ParseError):
        IniConfig.parse("test.ini", data=data, case_insensitive=True)
