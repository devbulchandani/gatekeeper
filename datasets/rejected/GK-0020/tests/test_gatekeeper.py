"""Independent pytest module for testing intword comma formatting feature."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_intword_tier1_basic_option() -> None:
    """Tier 1: Add an option to intword to format the numeric portion using thousands separators."""
    result = humanize.intword(1_234_567, comma=True)
    assert isinstance(result, str)
    assert len(result) > 0


@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, expected_default, expected_comma",
    [
        (1_234_567, "1.2 million", "1.2 million"),
        (1_234_567_890, "1.2 billion", "1.23 billion"),
    ],
)
def test_intword_tier2_optional_argument_behavior(
    value: int, expected_default: str, expected_comma: str
) -> None:
    """Tier 2: Enhance intword with optional argument; disabled/omitted preserves existing output."""
    assert humanize.intword(value) == expected_default
    assert humanize.intword(value, comma=False) == expected_default
    assert humanize.intword(value, comma=True) == expected_comma


@pytest.mark.tier3
@pytest.mark.parametrize(
    "value, expected",
    [
        (1_234_567, "1.2 million"),
        (1_234_567_890, "1.23 billion"),
    ],
)
def test_intword_tier3_comma_true_exact(value: int, expected: str) -> None:
    """Tier 3: comma=True uses thousands separator formatting on the numeric part."""
    assert humanize.intword(value, comma=True) == expected


@pytest.mark.tier3
def test_intword_tier3_comma_false_default() -> None:
    """Tier 3: comma=False or omitted matches default behavior."""
    val = 1_234_567
    assert humanize.intword(val) == humanize.intword(val, comma=False)


@pytest.mark.tier3
@pytest.mark.parametrize(
    "bad_input, expected_fallback",
    [
        (float("nan"), "NaN"),
        (float("inf"), "+Inf"),
        (float("-inf"), "-Inf"),
        ("not-a-number", "not-a-number"),
    ],
)
def test_intword_tier3_non_finite_and_invalid(bad_input: float | str, expected_fallback: str) -> None:
    """Tier 3: Non-finite and invalid string inputs are handled correctly with comma=True."""
    assert humanize.intword(bad_input, comma=True) == expected_fallback
