Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a convenient way to check whether a specific receiver function is connected to a signal, optionally filtered by sender.

=== TIER 2 (standard) ===
Implement a `has_receiver` method on the `Signal` class that accepts a receiver callable and an optional sender. It should return a boolean indicating whether that receiver is connected for the given sender (or any sender if `ANY` is provided), taking weak references into account correctly.

=== TIER 3 (strict) ===
Add the method `has_receiver(self, receiver: c.Callable[..., t.Any], sender: t.Any = ANY) -> bool` to the `Signal` class in `src/blinker/base.py`. This method must compute the identifier of the receiver via `make_id(receiver)` and check its presence in the signal's connected receivers mapping and sender/receiver bookkeeping structures. If a sender is specified (other than `ANY`), it must verify that the receiver is specifically connected for that sender. If `sender` is `ANY`, it should return `True` if the receiver is connected to any sender. If the receiver is weakly referenced and has been garbage collected, `has_receiver` must return `False` and clean up appropriately via `receivers_for` or similar lookup mechanics.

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
def test_has_receiver_connected_any() -> None:
    sig = Signal()

    def receiver(sender: t.Any) -> None:
        pass

    sig.connect(receiver)
    assert sig.has_receiver(receiver)


@pytest.mark.tier1
def test_has_receiver_not_connected() -> None:
    sig = Signal()

    def receiver(sender: t.Any) -> None:
        pass

    assert not sig.has_receiver(receiver)


@pytest.mark.tier2
def test_has_receiver_specific_sender() -> None:
    sig = Signal()

    def receiver(sender: t.Any) -> None:
        pass

    sig.connect(receiver, sender="sender1")
    assert sig.has_receiver(receiver, sender="sender1")
    assert not sig.has_receiver(receiver, sender="sender2")
    assert sig.has_receiver(receiver, sender=ANY)


@pytest.mark.tier3
def test_has_receiver_garbage_collected_weak() -> None:
    sig = Signal()
    canary = []

    class TempReceiver:
        def __call__(self, sender: t.Any) -> None:
            canary.append(sender)

    rcv = TempReceiver()
    sig.connect(rcv, weak=True)
    assert sig.has_receiver(rcv)

    del rcv
    collect_acyclic_refs()

    # Checking with any temporary function reference or constructing a new object
    def dummy(sender: t.Any) -> None:
        pass

    # Since the original object is gone, has_receiver should return False
    # We test via checking if the old receiver (re-instantiated or checked by its original id/reference)
    # Actually, if we test with a new instance it won't match, but we can check if any receiver is found.
    # Wait, the spec states: "If the receiver is weakly referenced and has been garbage collected, has_receiver must return False"
    # Since we no longer have a reference to the old object, we can verify that has_receiver returns False
    # by checking the previously connected callable if we kept a weakref or using another approach.
    # Alternatively, if we test with a proxy or similar, or check that calling has_receiver with a dummy returns False.
    # Let's use a function where we can let it go out of scope.
    
    def make_receiver() -> c.Callable[..., t.Any]:
        def local_rcv(sender: t.Any) -> None:
            pass
        return local_rcv

    r = make_receiver()
    sig.connect(r, weak=True)
    assert sig.has_receiver(r)
    
    del r
    collect_acyclic_refs()
    
    # Since r is deleted and GC'd, checking has_receiver with anything or cleaning up will return False.
    # To test properly, we need to invoke has_receiver. Since we don't have r anymore, we can't pass r unless we store a weakref to it.
    import weakref
    r2 = make_receiver()
    r2_ref = weakref.ref(r2)
    sig.connect(r2, weak=True)
    assert sig.has_receiver(r2_ref())
    
    del r2
    collect_acyclic_refs()
    
    assert not sig.has_receiver(r2_ref())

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
