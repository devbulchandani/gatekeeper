"""Test module for intcomma padding feature."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_intcomma_basic() -> None:
    assert humanize.intcomma(1000) == "1,000"


@pytest.mark.tier2
def test_intcomma_pad_length_standard() -> None:
    assert humanize.intcomma(1000, pad_length=10) == "     1,000"


@pytest.mark.tier2
def test_intcomma_pad_length_shorter() -> None:
    assert humanize.intcomma(1000, pad_length=2) == "1,000"


@pytest.mark.tier3
def test_intcomma_ndigits_and_pad_length() -> None:
    assert humanize.intcomma(1000, ndigits=2, pad_length=12) == "    1,000.00"


@pytest.mark.tier3
def test_intcomma_negative_pad_length() -> None:
    assert humanize.intcomma(1000, pad_length=-5) == "1,000"


@pytest.mark.tier3
def test_intcomma_non_convertible_input_ignores_pad() -> None:
    assert humanize.intcomma("something else", pad_length=10) == "something else"
