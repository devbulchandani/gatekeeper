Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Allow users to specify a custom conjunction word instead of 'and' when formatting a natural list.

=== TIER 2 (standard) ===
Add an optional keyword argument `conjunction` to `natural_list` so that callers can replace the default 'and' connector with another string (such as 'or'). When not provided or set to 'and', the function must retain its original behavior.

=== TIER 3 (strict) ===
Modify the public function `natural_list(items: Iterable[Any], conjunction: str = "and") -> str` in `src/humanize/lists.py` (and re-export/import appropriately if needed, though `__init__.py` imports functions rather than defining them, ensure public exposure remains correct). If `items` has 1 item, return the item as a string. If 2 items, join them using `f"{item_list[0]} {conjunction} {item_list[1]}"`. If 3 or more items, join all items except the last with commas, and join the last item using `f"{conjunction} {item_list[-1]}"`. If `conjunction` is not provided, it must default to `'and'` exactly preserving previous output.

=== HIDDEN TEST MODULE ===
```python
import pytest
import humanize

@pytest.mark.tier1
def test_natural_list_default_conjunction_preservation():
    assert humanize.natural_list(['a', 'b', 'c']) == 'a, b and c'

@pytest.mark.tier2
def test_natural_list_custom_conjunction():
    assert humanize.natural_list(['a', 'b', 'c'], conjunction='or') == 'a, b or c'

@pytest.mark.tier3
def test_natural_list_two_items_custom_conjunction():
    assert humanize.natural_list(['a', 'b'], conjunction='or') == 'a or b'

@pytest.mark.tier3
def test_natural_list_single_item_custom_conjunction():
    assert humanize.natural_list(['a'], conjunction='or') == 'a'

@pytest.mark.tier3
def test_natural_list_empty_iterable_custom_conjunction():
    assert humanize.natural_list([], conjunction='or') == ''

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
