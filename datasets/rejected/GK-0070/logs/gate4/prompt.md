Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a utility function to remove control characters from strings.

=== TIER 2 (standard) ===
Add a public function `strip_control_codes(value: str) -> str` to `click.utils` (and expose via `_compat`) that removes ASCII control characters from strings while preserving regular text, newlines, and tabs.

=== TIER 3 (strict) ===
Add a public function `strip_control_codes(value: str) -> str` in `src/click/utils.py` (and import/expose from `src/click/_compat.py` if appropriate, or define directly in `utils.py`) that filters out ASCII characters with ordinal values below 32 (excluding horizontal tab `\t` with ordinal 9, line feed `\n` with ordinal 10, and carriage return `\r` with ordinal 13), as well as the DEL character (ordinal 127). The function must take a string `value`, perform the removal on the character sequence, and return a new `str`. Non-string inputs are not required to be handled or can assume `str`.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click.utils

@pytest.mark.tier1
def test_remove_control_characters_basic():
    assert click.utils.strip_control_codes("hello\x00world") == "helloworld"

@pytest.mark.tier2
def test_strip_control_codes_public_and_preservation():
    assert click.utils.strip_control_codes("hello\tworld\nline2\rcarriage") == "hello\tworld\nline2\rcarriage"

@pytest.mark.tier3
@pytest.mark.parametrize(
    "input_str,expected",
    [
        ("click", "click"),
        ("\x01\x1ffoo\x7fbar", "foobar"),
        ("\t\n\r", "\t\n\r"),
    ],
)
def test_strip_control_codes_edge_cases(input_str, expected):
    assert click.utils.strip_control_codes(input_str) == expected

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
