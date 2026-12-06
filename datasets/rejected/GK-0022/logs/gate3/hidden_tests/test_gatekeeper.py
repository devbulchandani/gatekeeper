"""Independent pytest suite for humanize ordinal padding feature."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_ordinal_zero_pad_basic() -> None:
    assert humanize.number.ordinal(5, pad=3) == "005th"


@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, pad, expected",
    [
        (5, 3, "005th"),
        (11, 3, "011th"),
    ],
)
def test_ordinal_pad_argument(value: int, pad: int, expected: str) -> None:
    assert humanize.number.ordinal(value, pad=pad) == expected


@pytest.mark.tier3
def test_ordinal_pad_smaller_than_length() -> None:
    assert humanize.number.ordinal(1, pad=1) == "1st"


@pytest.mark.tier3
def test_ordinal_pad_larger_width() -> None:
    assert humanize.number.ordinal(21, pad=4) == "0021st"


@pytest.mark.tier3
def test_ordinal_default_without_pad() -> None:
    assert humanize.number.ordinal(5) == "5th"


@pytest.mark.tier3
def test_ordinal_non_integer_input_with_pad() -> None:
    assert humanize.number.ordinal("abc", pad=3) == "abc"
