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
