Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a padding or width formatting option to naturalsize to control minimum string width or alignment.

=== TIER 2 (standard) ===
Extend the `naturalsize` function in `src/humanize/filesize.py` to support an optional `width` parameter. When provided, the formatted numeric and suffix portion (or the entire resulting size string) can be padded or formatted accordingly to ensure consistent column alignment.

=== TIER 3 (strict) ===
Modify the `naturalsize` function signature in `src/humanize/filesize.py` to accept an optional keyword-only argument `width: int | None = None`. If `width` is specified as an integer, the final returned filesize string should be left- or right-padded with spaces to reach at least `width` characters. Specifically, right-align the string within the specified width (or pad on the left side) so that values align nicely when displayed in tables. If `width` is `None` or smaller than the natural string length, return the string unpadded.

=== HIDDEN TEST MODULE ===
```python
import pytest
import humanize

@pytest.mark.tier1
def test_naturalsize_without_width():
    assert humanize.naturalsize(100) == "100 Bytes"

@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, width, expected_suffix",
    [
        (100, 10, "100 Bytes"),
        (1000, 12, "1.0 kB"),
    ],
)
def test_naturalsize_width_alignment(value, width, expected_suffix):
    res = humanize.naturalsize(value, width=width)
    assert len(res) >= width
    assert res.endswith(expected_suffix)

@pytest.mark.tier3
@pytest.mark.parametrize(
    "value, width, expected",
    [
        (100, None, "100 Bytes"),
        (100, 5, "100 Bytes"),
        (100, 12, "   100 Bytes"),
        (-100, 12, "  -100 Bytes"),
    ],
)
def test_naturalsize_width_strict_behaviors(value, width, expected):
    assert humanize.naturalsize(value, width=width) == expected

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
