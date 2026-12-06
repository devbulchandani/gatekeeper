Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add support for filtering completion items in shell completion classes by supplying a custom predicate function.

=== TIER 2 (standard) ===
Extend the ShellComplete base class and its subclasses to optionally accept a filter predicate function when instantiating or invoking completion retrieval. This predicate takes a CompletionItem and returns a boolean indicating whether the item should be kept in the generated completion list.

=== TIER 3 (strict) ===
Modify the ShellComplete class constructor in src/click/shell_completion.py to accept an optional keyword argument `item_filter: t.Callable[[CompletionItem[t.Any]], bool] | None = None`. Store this callable on the instance as `self.item_filter`. In `ShellComplete.get_completions(self, args: list[str], incomplete: str) -> list[CompletionItem[str]]`, after obtaining the list of completion items from `obj.shell_complete(ctx, incomplete)`, if `self.item_filter` is not None, filter the list of items using `[item for item in completions if self.item_filter(item)]` before returning. When `item_filter` is None or not provided, preserve the exact existing behaviour.

=== HIDDEN TEST MODULE ===
```python
import pytest
import click
from click.shell_completion import ShellComplete, BashComplete, ZshComplete, FishComplete, CompletionItem


@pytest.mark.tier1
def test_filter_completion_items_basic():
    @click.command()
    @click.option("--foo")
    @click.option("--bar")
    def cli(foo, bar):
        pass

    # Filtering completion items using a custom predicate function
    comp = BashComplete(cli, {}, "cli", "CLI_COMPLETE", item_filter=lambda item: "foo" in item.value)
    items = comp.get_completions([], "--")
    assert all("foo" in item.value for item in items)


@pytest.mark.tier2
@pytest.mark.parametrize(
    "shell_cls",
    [
        BashComplete,
        ZshComplete,
        FishComplete,
    ],
)
def test_shell_complete_subclasses_accept_filter(shell_cls):
    @click.command()
    @click.option("--alpha")
    @click.option("--beta")
    def cli(alpha, beta):
        pass

    comp = shell_cls(cli, {}, "cli", "CLI_COMPLETE", item_filter=lambda item: item.value == "--alpha")
    items = comp.get_completions([], "--")
    values = [item.value for item in items]
    assert "--alpha" in values
    assert "--beta" not in values


@pytest.mark.tier3
def test_shell_complete_constructor_and_default_behavior():
    @click.command()
    @click.option("--one")
    @click.option("--two")
    def cli(one, two):
        pass

    # Verify default parameter value (item_filter is None or not provided) preserves exact existing behaviour
    comp_default = ShellComplete(cli, {}, "cli", "CLI_COMPLETE")
    assert comp_default.item_filter is None

    # Verify explicit item_filter stored as self.item_filter
    filt = lambda item: True
    comp_custom = ShellComplete(cli, {}, "cli", "CLI_COMPLETE", item_filter=filt)
    assert comp_custom.item_filter is filt

    items = comp_default.get_completions([], "--")
    assert len(items) > 0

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
