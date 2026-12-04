import pytest
from iniconfig import IniConfig

@pytest.mark.tier1
def test_tier1_iniconfig_retrieval(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec1]\na = 1\n[sec2]\nb = 2\n")
    config = IniConfig(p)
    assert list(config) or config.sections

@pytest.mark.tier1
def test_tier1_section_retrieval(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec1]\nkey1 = val1\n")
    config = IniConfig(p)
    sec = config["sec1"]
    assert list(sec) or sec.items()

@pytest.mark.tier2
def test_tier2_iniconfig_keys_method(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[secB]\nx=1\n[secA]\ny=2\n")
    config = IniConfig(p)
    keys = list(config.keys())
    assert "secB" in keys
    assert "secA" in keys

@pytest.mark.tier2
def test_tier2_sectionwrapper_keys_method(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec]\nbeta = 1\nalpha = 2\n")
    config = IniConfig(p)
    sec = config["sec"]
    keys = list(sec.keys())
    assert "beta" in keys
    assert "alpha" in keys

@pytest.mark.tier3
def test_tier3_iniconfig_keys_order(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec2]\na=1\n[sec1]\nb=2\n")
    config = IniConfig(p)
    assert list(config.keys()) == ["sec2", "sec1"]

@pytest.mark.tier3
def test_tier3_sectionwrapper_keys_order(tmp_path):
    p = tmp_path / "test.ini"
    p.write_text("[sec]\nkey2 = 2\nkey1 = 1\n")
    config = IniConfig(p)
    sec = config["sec"]
    assert list(sec.keys()) == ["key2", "key1"]
