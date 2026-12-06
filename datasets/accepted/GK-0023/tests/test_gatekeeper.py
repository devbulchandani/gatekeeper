"""Independent acceptance test suite for natural_list conjunction customization."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_natural_list_basic_conjunction() -> None:
    """Tier 1: Add an option to customize the conjunction used in humanized lists."""
    result = humanize.natural_list(["one", "two", "three"])
    assert result == "one, two and three"


@pytest.mark.tier2
def test_natural_list_and_word_option() -> None:
    """Tier 2: Accept optional keyword argument and_word (defaulting to 'and')."""
    # Default behavior
    assert humanize.natural_list(["one", "two", "three"]) == "one, two and three"
    # Custom and_word
    assert humanize.natural_list(["one", "two", "three"], and_word="or") == "one, two or three"


@pytest.mark.tier3
@pytest.mark.parametrize(
    "items, and_word, expected",
    [
        (["one", "two", "three"], "and", "one, two and three"),
        (["one", "two", "three"], "or", "one, two or three"),
        (["one", "two"], "&", "one & two"),
        (["one"], "and", "one"),
        (["one"], "or", "one"),
        ([], "and", ""),
        ([], "or", ""),
    ],
)
def test_natural_list_strict_behavior(items: list[str], and_word: str, expected: str) -> None:
    """Tier 3: Exact signature, boundary conditions, and enumerated values."""
    assert humanize.natural_list(items, and_word=and_word) == expected
