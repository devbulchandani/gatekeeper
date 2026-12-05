"""Unit tests for the deterministic prompt/test contradiction detector."""

from __future__ import annotations

from core.alignment import detect_contradictions

SPEC = """
Implement `subscriber_count(self, sender: t.Any = ANY) -> int` on the `Signal` class.
"""

CONTRADICTORY = '''\
import pytest

@pytest.mark.tier3
def test_counts():
    sig = Signal()
    assert sig.subscriber_count() == 3
    assert sig.subscriber_count(ANY) == 1
'''

STATE_CHANGE = '''\
import pytest

@pytest.mark.tier3
def test_counts():
    sig = Signal()
    sig.connect(receiver, sender="s1")
    assert sig.subscriber_count(sender="s1") == 2
    del receiver
    gc.collect()
    assert sig.subscriber_count(sender="s1") == 1
'''

KWARG_VS_POSITIONAL = '''\
import pytest

def test_counts():
    sig = Signal()
    assert sig.subscriber_count(ANY) == 2
    assert sig.subscriber_count(sender=ANY) == 3
'''


def test_detects_contradiction_through_default_argument() -> None:
    found = detect_contradictions(CONTRADICTORY, SPEC)
    assert len(found) == 1
    assert found[0].function == "subscriber_count"
    assert "ANY" in found[0].arguments
    assert set(found[0].expectations) == {"1", "3"}


def test_state_changes_are_not_contradictions() -> None:
    assert detect_contradictions(STATE_CHANGE, SPEC) == []


def test_keyword_and_positional_calls_normalise_together() -> None:
    found = detect_contradictions(KWARG_VS_POSITIONAL, SPEC)
    assert len(found) == 1
    assert set(found[0].expectations) == {"2", "3"}


def test_no_signature_means_no_findings() -> None:
    assert detect_contradictions(CONTRADICTORY, "no signature here") == []


def test_syntax_error_returns_empty() -> None:
    assert detect_contradictions("def broken(:\n", SPEC) == []


def test_consistent_assertions_pass() -> None:
    consistent = CONTRADICTORY.replace("== 1", "== 3")
    assert detect_contradictions(consistent, SPEC) == []
