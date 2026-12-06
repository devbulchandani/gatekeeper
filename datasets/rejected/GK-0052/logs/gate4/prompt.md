Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to ProgressBar that resets its internal position, completion state, and iterator back to the beginning so it can be reused.

=== TIER 2 (standard) ===
Extend the ProgressBar class in `src/click/_termui_impl.py` with a public `reset()` method. When called, it should reset the internal position `pos` to 0, `finished` to False, `eta_known` to False, and reinitialize or reset the underlying iterator if possible or recreate it from the original iterable provided during construction.

=== TIER 3 (strict) ===
Add a method `reset(self, iterable: cabc.Iterable[V] | None = None) -> None` to the `ProgressBar` class in `src/click/_termui_impl.py`. If `iterable` is provided, update `self.iter = iter(iterable)` and recalculate `self.length` if the iterable has a length hint. If `iterable` is `None`, reset the iterator back to the original iterable or range specified at initialization if available, or keep the existing iterator reset logic. Reset `self.pos = 0`, `self.finished = False`, `self.eta_known = False`, `self._completed_intervals = 0`, `self.avg = []`, `self.start = self.last_eta = time.time()`, and `self.current_item = None`. Calling `reset()` must allow running the progress bar context manager or loop again from zero.

=== HIDDEN TEST MODULE ===
```python
"""Independent pytest module for ProgressBar reset feature acceptance testing."""

import pytest
import click


@pytest.mark.tier1
def test_progressbar_reset_basic():
    with click.progressbar(range(3)) as bar:
        for _ in bar:
            pass
        assert bar.finished is True
        bar.reset()
        assert bar.pos == 0
        assert bar.finished is False


@pytest.mark.tier2
def test_progressbar_reiteration():
    with click.progressbar([1, 2]) as bar:
        items1 = list(bar)
        assert items1 == [1, 2]
        bar.reset()
        items2 = list(bar)
        assert items2 == [1, 2]


@pytest.mark.tier3
@pytest.mark.parametrize(
    "initial_iterable,reset_iterable,expected_first,expected_second",
    [
        ([1, 2], [3, 4, 5], [1, 2], [3, 4, 5]),
        (("a", "b"), None, ("a", "b"), ("a", "b")),
    ],
)
def test_progressbar_reset_with_iterable(initial_iterable, reset_iterable, expected_first, expected_second):
    with click.progressbar(initial_iterable) as bar:
        assert list(bar) == list(expected_first)
        bar.reset(iterable=reset_iterable)
        assert bar.pos == 0
        assert bar.finished is False
        assert bar.eta_known is False
        assert list(bar) == list(expected_second)


@pytest.mark.tier3
def test_progressbar_default_behavior_unchanged():
    @click.command()
    def cli():
        with click.progressbar(range(5), label="Processing") as bar:
            for x in bar:
                pass

    runner = click.testing.CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert "Processing" in result.output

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
