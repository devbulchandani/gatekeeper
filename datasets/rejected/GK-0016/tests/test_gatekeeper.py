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
