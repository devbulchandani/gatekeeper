Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to customize the conjunction used in humanized lists.

=== TIER 2 (standard) ===
Enhance `natural_list` in `src/humanize/lists.py` to accept an optional keyword argument `and_word` (defaulting to `'and'`) that replaces the default conjunction string used before the final item of the list.

=== TIER 3 (strict) ===
Modify the public function `natural_list` in `src/humanize/lists.py` to accept a new keyword-only or optional parameter `and_word: str = 'and'`. The updated signature must be `natural_list(items: Iterable[Any], and_word: str = 'and') -> str`. When `items` contains an iterable, the conjunction connecting the last two elements when there are two or more items must be `f" {and_word} "` instead of hardcoded `' and '`. If `items` has 1 item, it returns the item string as before. If `items` is empty, it returns `''`. If `and_word` is passed as a custom string (e.g. `'or'` or `'&'`), it must be correctly interpolated into the resulting string separating the final two elements.

=== HIDDEN TEST MODULE ===
```python
"""Independent acceptance test suite for natural_list conjunction customization."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_natural_list_basic_conjunction() -> None:
    """Tier 1: Add an option to customize the conjunction used in humanized lists."""
    result = humanize.natural_list(["one", "two", "three"])
    assert result == "one, two and three"


@pytest.mark.tier2
def test_natural_list_and_word_option() -> None:
    """Tier 2: Accept optional keyword argument and_word (defaulting to 'and')."""
    # Default behavior
    assert humanize.natural_list(["one", "two", "three"]) == "one, two and three"
    # Custom and_word
    assert humanize.natural_list(["one", "two", "three"], and_word="or") == "one, two or three"


@pytest.mark.tier3
@pytest.mark.parametrize(
    "items, and_word, expected",
    [
        (["one", "two", "three"], "and", "one, two and three"),
        (["one", "two", "three"], "or", "one, two or three"),
        (["one", "two"], "&", "one & two"),
        (["one"], "and", "one"),
        (["one"], "or", "one"),
        ([], "and", ""),
        ([], "or", ""),
    ],
)
def test_natural_list_strict_behavior(items: list[str], and_word: str, expected: str) -> None:
    """Tier 3: Exact signature, boundary conditions, and enumerated values."""
    assert humanize.natural_list(items, and_word=and_word) == expected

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
