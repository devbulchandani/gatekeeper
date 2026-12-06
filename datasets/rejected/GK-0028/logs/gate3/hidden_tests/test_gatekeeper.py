import pytest
import humanize


@pytest.mark.tier1
def test_tier1_naturalsize_uppercase_option():
    assert humanize.naturalsize(3000000, uppercase=True) == '3.0 MB'


@pytest.mark.tier2
@pytest.mark.parametrize(
    "value, kwargs, expected",
    [
        (3000000, {"uppercase": True}, "3.0 MB"),
        (3000, {"binary": True, "uppercase": True}, "2.9 KIB"),
        (300, {"gnu": True, "uppercase": True}, "300B"),
        (3000, {"gnu": True, "uppercase": True}, "2.9K"),
        (3000000, {}, "3.0 MB"),
    ],
)
def test_tier2_naturalsize_variations(value, kwargs, expected):
    assert humanize.naturalsize(value, **kwargs) == expected


@pytest.mark.tier3
@pytest.mark.parametrize(
    "value, binary, gnu, fmt, uppercase, expected",
    [
        (3000000, False, False, "%.1f", False, "3.0 MB"),
        (3000000, False, False, "%.1f", True, "3.0 MB"),
        (3000, True, False, "%.1f", True, "2.9 KIB"),
        (300, False, True, "%.1f", True, "300B"),
        (3000, False, True, "%.1f", True, "2.9K"),
        (1, False, False, "%.1f", True, "1 BYTE"),
        ("invalid", False, False, "%.1f", True, "invalid"),
    ],
)
def test_tier3_naturalsize_strict_behavior(value, binary, gnu, fmt, uppercase, expected):
    assert humanize.naturalsize(value, binary=binary, gnu=gnu, format=fmt, uppercase=uppercase) == expected
