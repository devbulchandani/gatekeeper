Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to naturalsize to make the output suffix uppercase.

=== TIER 2 (standard) ===
Update the `naturalsize` function in `src/humanize/filesize.py` to accept an optional boolean argument `uppercase` (defaulting to `False`). When `uppercase` is true, any alphabetical suffix (such as 'kB', 'KiB', or 'B') should be converted to uppercase (e.g., 'KB', 'KIB', or 'KB').

=== TIER 3 (strict) ===
Modify the signature and behavior of `naturalsize` in `src/humanize/filesize.py` to add `uppercase: bool = False`. Specifically, `def naturalsize(value: float | str, binary: bool = False, gnu: bool = False, format: str = '%.1f', uppercase: bool = False) -> str:`. When `uppercase=True`, the resulting suffix string (including any trailing 'B' or size prefix like 'KB', 'KiB', or GNU single-letter suffixes like 'K') must be converted entirely to uppercase via `.upper()`. When `uppercase=False`, the existing casing behavior is preserved exactly. If `value` cannot be converted to float, it returns the string representation as before.

=== HIDDEN TEST MODULE ===
```python
import pytest
import humanize


@pytest.mark.tier1
def test_tier1_naturalsize_uppercase_option():
    assert humanize.naturalsize(3000000, uppercase=True) == '3.0 MB'


@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, kwargs, expected",
    [
        (3000000, {"uppercase": True}, "3.0 MB"),
        (3000, {"binary": True, "uppercase": True}, "2.9 KIB"),
        (300, {"gnu": True, "uppercase": True}, "300B"),
        (3000, {"gnu": True, "uppercase": True}, "2.9K"),
        (3000000, {}, "3.0 MB"),
    ],
)
def test_tier2_naturalsize_variations(value, kwargs, expected):
    assert humanize.naturalsize(value, **kwargs) == expected


@pytest.mark.tier3
@pytest.mark.parametrize(
    "value, binary, gnu, fmt, uppercase, expected",
    [
        (3000000, False, False, "%.1f", False, "3.0 MB"),
        (3000000, False, False, "%.1f", True, "3.0 MB"),
        (3000, True, False, "%.1f", True, "2.9 KIB"),
        (300, False, True, "%.1f", True, "300B"),
        (3000, False, True, "%.1f", True, "2.9K"),
        (1, False, False, "%.1f", True, "1 BYTE"),
        ("invalid", False, False, "%.1f", True, "invalid"),
    ],
)
def test_tier3_naturalsize_strict_behavior(value, binary, gnu, fmt, uppercase, expected):
    assert humanize.naturalsize(value, binary=binary, gnu=gnu, format=fmt, uppercase=uppercase) == expected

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
