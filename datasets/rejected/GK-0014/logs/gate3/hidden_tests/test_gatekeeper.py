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
