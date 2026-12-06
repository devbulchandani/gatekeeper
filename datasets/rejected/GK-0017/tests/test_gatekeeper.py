"""Independent pytest module for humanize.filesize.naturalsize abbreviated parameter."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.tier1
def test_naturalsize_tier1_default_backwards_compatibility() -> None:
    """Calling naturalsize without arguments returns standard output (Tier 1)."""
    assert humanize.naturalsize(3000000) == "3.0 MB"


@pytest.mark.tier2
def test_naturalsize_tier2_abbreviated_decimal() -> None:
    """Calling naturalsize with abbreviated=True returns abbreviated decimal suffix (Tier 2)."""
    assert humanize.naturalsize(3000000, abbreviated=True) == "3.0 M"


@pytest.mark.tier3
def test_naturalsize_tier3_binary_abbreviated() -> None:
    """Calling naturalsize with binary=True and abbreviated=True returns binary abbreviated suffix (Tier 3)."""
    result = humanize.naturalsize(3000, binary=True, abbreviated=True)
    assert result in ("2.9 Ki", "2.9 K")
