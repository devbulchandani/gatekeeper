Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to the ordinal function to allow custom suffix sets beyond male and female genders.

=== TIER 2 (standard) ===
Enhance the ordinal function in the number module to support custom plural or gender-like suffix sets passed via the gender parameter or a new keyword argument, enabling users to supply custom 10-element suffix tuples.

=== TIER 3 (strict) ===
Modify the `ordinal` function in `src/humanize/number.py` so that the `gender` parameter (or a new keyword argument) can accept either a string ('male', 'female') or an iterable/tuple of 10 translation context/string pairs (or objects that work with `P_()`) corresponding to digits 0-9. If an iterable of length 10 is passed, use those suffixes directly instead of looking up in `_ORDINAL_SUFFIXES`. If an invalid type or wrong length is provided, fall back or raise appropriate exceptions.

=== HIDDEN TEST MODULE ===
```python
import pytest
import humanize


@pytest.mark.tier1
def test_ordinal_default_behaviour():
    assert humanize.ordinal(1) == "1st"
    assert humanize.ordinal(2) == "2nd"
    assert humanize.ordinal(3) == "3rd"
    assert humanize.ordinal(4) == "4th"
    assert humanize.ordinal(11) == "11th"
    assert humanize.ordinal(12) == "12th"
    assert humanize.ordinal(13) == "13th"
    assert humanize.ordinal(21) == "21st"


@pytest.mark.tier2
def test_ordinal_custom_suffix_sets():
    custom_suffixes = (
        ("0 (custom)", "-th"),
        ("1 (custom)", "-st"),
        ("2 (custom)", "-nd"),
        ("3 (custom)", "-rd"),
        ("4 (custom)", "-th"),
        ("5 (custom)", "-th"),
        ("6 (custom)", "-th"),
        ("7 (custom)", "-th"),
        ("8 (custom)", "-th"),
        ("9 (custom)", "-th"),
    )
    assert humanize.ordinal(1, gender=custom_suffixes) == "1-st"
    assert humanize.ordinal(2, gender=custom_suffixes) == "2-nd"
    assert humanize.ordinal(3, gender=custom_suffixes) == "3-rd"
    assert humanize.ordinal(4, gender=custom_suffixes) == "4-th"


@pytest.mark.tier3
def test_ordinal_custom_suffixes_edge_cases_and_exceptions():
    custom_suffixes = (
        ("0 (custom)", "th"),
        ("1 (custom)", "st"),
        ("2 (custom)", "nd"),
        ("3 (custom)", "rd"),
        ("4 (custom)", "th"),
        ("5 (custom)", "th"),
        ("6 (custom)", "th"),
        ("7 (custom)", "-th"),
        ("9 (custom)", "th"),
        ("8 (custom)", "th"),
    )
    # Numbers ending in 11, 12, 13 map to index 0
    assert humanize.ordinal(11, gender=custom_suffixes) == "11th"
    assert humanize.ordinal(12, gender=custom_suffixes) == "12th"
    assert humanize.ordinal(13, gender=custom_suffixes) == "13th"

    # Non-integer inputs and non-finite numbers return correctly without error
    assert humanize.ordinal("something else", gender=custom_suffixes) == "something else"
    assert humanize.ordinal(float("nan"), gender=custom_suffixes) == "NaN"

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
