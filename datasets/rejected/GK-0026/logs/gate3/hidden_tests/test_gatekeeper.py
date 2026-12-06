"""Independent pytest module for testing ordinal capitalization feature."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_ordinal_capitalization_basic() -> None:
    # Tier 1: Add an option to capitalize the ordinal suffix or return value in the ordinal function.
    assert humanize.ordinal(1, capitalize=True) == "1st"


@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, capitalize, expected",
    [
        (1, False, "1st"),
        (1, True, "1st"),
        (22, True, "22nd"),
        ("something else", True, "Something else"),
    ],
)
def test_ordinal_capitalize_keyword_argument(value, capitalize, expected) -> None:
    # Tier 2: Add a `capitalize` keyword argument to the `ordinal` function to optionally capitalize the resulting ordinal string.
    assert humanize.ordinal(value, capitalize=capitalize) == expected


@pytest.mark.tier3
def test_ordinal_default_argument_preservation() -> None:
    # Tier 3: Calling ordinal(1) without the capitalize keyword argument behaves identically to ordinal(1, capitalize=False).
    assert humanize.ordinal(1) == humanize.ordinal(1, capitalize=False)
    assert humanize.ordinal(1002) == humanize.ordinal(1002, capitalize=False)
    assert humanize.ordinal("something else") == humanize.ordinal("something else", capitalize=False)


@pytest.mark.tier3
@pytest.mark.parametrize(
    "value, gender, expected_false, expected_true",
    [
        (1, "male", "1st", "1st"),
        (2, "male", "2nd", "2nd"),
        (3, "male", "3rd", "3rd"),
        (4, "male", "4th", "4th"),
        (float("nan"), "male", "NaN", "NaN"),
        (float("inf"), "male", "+Inf", "+Inf"),
        (float("-inf"), "male", "-Inf", "-Inf"),
        ([1, 2, 3], "male", "[1, 2, 3]", "[1, 2, 3]"),
    ],
)
def test_ordinal_strict_behavior_and_boundaries(
    value, gender, expected_false, expected_true
) -> None:
    # Tier 3: Exact signature, default value=False, non-default behaviour, boundary conditions and non-finite / invalid types across genders.
    assert humanize.ordinal(value, gender=gender, capitalize=False) == expected_false
    assert humanize.ordinal(value, gender=gender, capitalize=True) == expected_true
