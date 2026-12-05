Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to the Signal class to easily get the count of currently connected receivers.

=== TIER 2 (standard) ===
Add a `subscriber_count()` method to the `Signal` class that returns the number of active, non-garbage-collected receivers currently connected to the signal. It should take an optional `sender` argument to count only receivers connected to a specific sender or `ANY`.

=== TIER 3 (strict) ===
Implement `subscriber_count(self, sender: t.Any = ANY) -> int` on the `Signal` class in `src/blinker/base.py`. This method should iterate over the relevant receivers for the given `sender` (taking into account weakly referenced receivers that may have been garbage collected, similar to `receivers_for`) and return the exact count of active connected receivers. When `sender` is `ANY`, it should count all active receivers across all senders (accounting for uniqueness). If no receivers are connected or all weak receivers are dead, it must return 0.

=== HIDDEN TEST MODULE ===
```python
from __future__ import annotations

import gc
import sys
import typing as t
import pytest

from blinker import Signal, ANY


def collect_acyclic_refs() -> None:
    if sys.implementation.name == "pypy":
        gc.collect()


@pytest.mark.tier1
def test_signal_has_receiver_count_method() -> None:
    sig = Signal()
    assert hasattr(sig, "subscriber_count")
    assert callable(sig.subscriber_count)


@pytest.mark.tier2
def test_subscriber_count_with_specific_sender() -> None:
    sig = Signal()

    def receiver_a(sender: t.Any) -> None:
        pass

    def receiver_b(sender: t.Any) -> None:
        pass

    sig.connect(receiver_a, sender="sender1")
    sig.connect(receiver_b, sender="sender2")

    assert sig.subscriber_count(sender="sender1") == 1
    assert sig.subscriber_count(sender="sender2") == 1
    assert sig.subscriber_count(sender="nonexistent") == 0


@pytest.mark.tier3
def test_subscriber_count_exact_behavior() -> None:
    sig = Signal()

    def receiver_any(sender: t.Any) -> None:
        pass

    def receiver_strong(sender: t.Any) -> None:
        pass

    def receiver_weak(sender: t.Any) -> None:
        pass

    assert sig.subscriber_count() == 0

    sig.connect(receiver_any, sender=ANY, weak=False)
    sig.connect(receiver_strong, sender="s1", weak=False)
    sig.connect(receiver_weak, sender="s1", weak=True)

    assert sig.subscriber_count() == 3
    assert sig.subscriber_count(ANY) == 1
    assert sig.subscriber_count(sender="s1") == 2

    del receiver_weak
    collect_acyclic_refs()

    assert sig.subscriber_count(sender="s1") == 1
    assert sig.subscriber_count() == 2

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
