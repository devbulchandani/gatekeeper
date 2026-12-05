Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to Signal that lets users retrieve receivers matching a specific sender.

=== TIER 2 (standard) ===
Implement a public method `receivers_for_sender` on the `Signal` class that returns a collection or list of all active receivers connected specifically to the given sender (excluding `ANY` receivers), performing proper liveness checks on weak references.

=== TIER 3 (strict) ===
Add a public method `receivers_for_sender(self, sender: t.Any) -> list[c.Callable[..., t.Any]]` to the `Signal` class in `src/blinker/base.py`. This method must return a list of connected receiver callables that are registered specifically for the provided `sender` (i.e., present in `self._by_sender` for the given sender's identifier, excluding receivers connected to `ANY`). Weakly referenced receivers that have been garbage collected must be skipped and cleaned up, matching the liveness check semantics of `receivers_for`. If `sender` is `ANY`, it should return an empty list or handle it gracefully.

=== HIDDEN TEST MODULE ===
```python
from __future__ import annotations

import gc
import sys
import typing as t
import pytest

from blinker import Signal


def collect_acyclic_refs() -> None:
    if sys.implementation.name == "pypy":
        gc.collect()


@pytest.mark.tier1
def test_signal_can_retrieve_receivers_for_specific_sender() -> None:
    sig = Signal()

    def receiver_a(sender: t.Any) -> None:
        pass

    def receiver_any(sender: t.Any) -> None:
        pass

    sig.connect(receiver_a, sender="foo")
    sig.connect(receiver_any, sender=Signal.ANY)

    receivers = sig.receivers_for_sender("foo")
    assert receiver_a in receivers
    assert receiver_any not in receivers


@pytest.mark.tier2
def test_receivers_for_sender_excludes_any_and_checks_weakref() -> None:
    sig = Signal()

    def receiver_strong(sender: t.Any) -> None:
        pass

    def make_weak_receiver() -> t.Callable[..., t.Any]:
        def weak_receiver(sender: t.Any) -> None:
            pass
        return weak_receiver

    sig.connect(receiver_strong, sender="bar", weak=False)
    
    wr = make_weak_receiver()
    sig.connect(wr, sender="bar", weak=True)

    # Before collection, both should be present
    active = sig.receivers_for_sender("bar")
    assert receiver_strong in active
    assert wr in active

    # Drop strong reference to weak receiver and collect
    del wr
    collect_acyclic_refs()

    # After collection, dead weak ref is omitted
    active_after = sig.receivers_for_sender(
        "bar"
    )  # call method without extra args tested or with matching signature
    assert receiver_strong in active_after
    assert len(active_after) == 1


@pytest.mark.tier3
def test_receivers_for_sender_signature_and_any_handling() -> None:
    sig = Signal()

    def receiver_one(sender: t.Any) -> None:
        pass

    sig.connect(receiver_one, sender="baz", weak=False)

    # Test explicit type signature and return type
    res: list[t.Callable[..., t.Any]] = sig.receivers_for_sender("baz")
    assert isinstance(res, list)
    assert res == [receiver_one]

    # Test passing ANY returns an empty list or handles gracefully
    res_any = sig.receivers_for_sender(Signal.ANY)
    assert isinstance(res_any, list)
    assert res_any == []

    # Test non-existent sender returns empty list
    res_missing = sig.receivers_for_sender("nonexistent")
    assert isinstance(res_missing, list)
    assert res_missing == []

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
