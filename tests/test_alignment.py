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


# ---------------------------------------------------------------------------
# Tier-interface leaks: a low-tier test may not require a high-tier keyword
# ---------------------------------------------------------------------------
from core.alignment import detect_tier_interface_leaks

TIERS = {
    "tier1": "Add an option to naturaltime to return the delta without a tense suffix.",
    "tier2": "Add a boolean keyword argument `strip` (default False) to naturaltime.",
    "tier3": "Add `strip: bool = False` to `naturaltime`; when True omit 'ago'/'from now'.",
}

LEAKY_TIER1 = '''\
import pytest
import humanize

@pytest.mark.tier1
def test_strip_basic():
    assert "ago" not in humanize.naturaltime(delta, strip=True)
'''

CLEAN_TIER1 = '''\
import pytest
import humanize

@pytest.mark.tier1
def test_strip_basic():
    assert isinstance(humanize.naturaltime(delta), str)
'''


def test_tier1_keyword_only_documented_later_is_a_leak() -> None:
    leaks = detect_tier_interface_leaks(LEAKY_TIER1, TIERS)
    assert [leak.keyword for leak in leaks] == ["strip"]
    leak = leaks[0]
    assert leak.tier == "tier1"
    assert leak.test_name == "test_strip_basic"
    assert "only a higher tier documents" in leak.describe()


def test_keyword_stated_in_the_same_tier_is_not_a_leak() -> None:
    source = LEAKY_TIER1.replace("@pytest.mark.tier1", "@pytest.mark.tier2")
    assert detect_tier_interface_leaks(source, TIERS) == []


def test_existing_starter_keyword_is_not_a_leak() -> None:
    # `minimum_unit` is an existing public parameter of the starter repository, not a new
    # requirement, so a low-tier test may keep using it.
    tiers = {
        "tier1": "Add a fine-tuning option to precisedelta.",
        "tier2": "Add a `minimum_unit: str` argument to precisedelta.",
        "tier3": "Add `minimum_unit: str = 'seconds'` and `fallback` to precisedelta.",
    }
    source = '''\
import pytest
from humanize import precisedelta

@pytest.mark.tier1
def test_existing():
    assert precisedelta(3, minimum_unit="hours")
'''
    assert detect_tier_interface_leaks(source, tiers, starter_text="def precisedelta(value, minimum_unit='seconds'):") == []


def test_stdlib_and_pytest_keywords_are_ignored() -> None:
    source = '''\
import datetime as dt
import pytest
import humanize

@pytest.mark.tier1
@pytest.mark.parametrize("value", [dt.timedelta(seconds=60)])
def test_plumbing(value):
    assert isinstance(humanize.naturaltime(value), str)
'''
    tiers = {"tier1": "Return a natural string.", "tier2": "Support `seconds: int`.", "tier3": "Support `seconds: int`."}
    assert detect_tier_interface_leaks(source, tiers) == []
