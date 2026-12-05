Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a configuration option to IniConfig.parse allowing case-insensitive key lookups within sections, so that keys can be retrieved regardless of their casing.

=== TIER 2 (standard) ===
Extend `IniConfig.parse` with a keyword-only boolean parameter `case_sensitive` (defaulting to `True` for backward compatibility). When `case_sensitive=False`, key names within sections should be stored and queried case-insensitively, allowing users to fetch values using any casing while preserving the original case or normalizing them consistently.

=== TIER 3 (strict) ===
Add a keyword-only parameter `case_sensitive: bool = True` to `IniConfig.parse(path, data=None, encoding='utf-8', *, strip_inline_comments=True, strip_section_whitespace=False, case_sensitive=True)`. When `case_sensitive=False`, pass this flag through `parse_ini_data` and `parse_lines` to store key names in lower case (or a normalized case) inside `sections` and map them correctly in `sources`. Duplicate keys differing only in case when `case_sensitive=False` should raise a `ParseError` on conflict. Ensure `SectionWrapper` and `IniConfig.get` work correctly with case-insensitive key lookups.

=== HIDDEN TEST MODULE ===
```python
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

```

=== CHECKS ===
1. Every assertion must be supported by the tier of the test that makes it (or a lower tier).
   Tests are three-tier cumulative: tier2 tests may use tier1 and tier2 statements; tier3 tests
   may use any tier; tier1 tests may only use tier1 statements.
2. No test may assume an undocumented public signature (name, parameters, defaults, return type).
3. No test may require an exact error *message* unless the specification states one. Error
   *types* are acceptable when the specification states or clearly implies them.
4. No test may assert private attributes, internal helper functions, module layout, or log text.
5. A test must not enforce a requirement that appears only in a higher tier.
6. Tests must not be mutually contradictory.

Report every problematic assertion. Be precise; do not invent problems, but do not ignore
real ones. If the module is fully aligned, pass with an empty issue list.

Return JSON with keys: passed (bool), flagged_assertions (list of short strings),
issues (list of objects with test_name, tier, assertion, issue), summary (one paragraph).
