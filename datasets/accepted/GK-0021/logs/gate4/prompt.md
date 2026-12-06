Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Allow natural_list to use a custom separator instead of 'and' for joining the last two items.

=== TIER 2 (standard) ===
Add an optional keyword argument `and_word` (or similar) to `natural_list` in `src/humanize/lists.py` to customize the conjunction word used before the final item. When not provided, it should default to 'and'.

=== TIER 3 (strict) ===
Modify the public function `natural_list` in `src/humanize/lists.py` to accept an optional keyword argument `and_word: str = 'and'`. The signature becomes `natural_list(items: Iterable[Any], and_word: str = 'and') -> str`. When the iterable contains two items, they should be joined as f"{item_list[0]} {and_word} {item_list[1]}". When the iterable contains three or more items, the last two items should be joined using f"{and_word} {item_list[-1]}" (preceded by commas). If the iterable is empty, return an empty string. If it contains a single item, return that item as a string without using `and_word`.

=== HIDDEN TEST MODULE ===
```python
import pytest
import humanize

@pytest.mark.tier1
def test_natural_list_basic():
    assert humanize.natural_list(['one', 'two', 'three']) == 'one, two and three'

@pytest.mark.tier2
@pytest.mark.parametrize(
    "items, and_word, expected",
    [
        (['one', 'two', 'three'], 'or', 'one, two or three'),
        (['one', 'two'], '&', 'one & two'),
    ],
)
def test_natural_list_custom_and_word(items, and_word, expected):
    assert humanize.natural_list(items, and_word=and_word) == expected

@pytest.mark.tier3
@pytest.mark.parametrize(
    "items, and_word, expected",
    [
        ([], 'and', ''),
        (['one'], 'and', 'one'),
        (['one', 'two'], 'and', 'one and two'),
        (['one', 'two', 'three'], 'and', 'one, two and three'),
        (['one', 'two', 'three'], 'or', 'one, two or three'),
    ],
)
def test_natural_list_strict_behaviour(items, and_word, expected):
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
