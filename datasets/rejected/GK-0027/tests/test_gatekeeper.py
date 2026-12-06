import pytest
import humanize

@pytest.mark.tier1
def test_naturalsize_without_width():
    assert humanize.naturalsize(100) == "100 Bytes"

@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, width, expected_suffix",
    [
        (100, 10, "100 Bytes"),
        (1000, 12, "1.0 kB"),
    ],
)
def test_naturalsize_width_alignment(value, width, expected_suffix):
    res = humanize.naturalsize(value, width=width)
    assert len(res) >= width
    assert res.endswith(expected_suffix)

@pytest.mark.tier3
@pytest.mark.parametrize(
    "value, width, expected",
    [
        (100, None, "100 Bytes"),
        (100, 5, "100 Bytes"),
        (100, 12, "   100 Bytes"),
        (-100, 12, "  -100 Bytes"),
    ],
)
def test_naturalsize_width_strict_behaviors(value, width, expected):
    assert humanize.naturalsize(value, width=width) == expected
