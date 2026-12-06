import pytest
import click
from io import StringIO

@pytest.mark.tier1
def test_progress_bar_strip_option_basic():
    stream = StringIO()
    with click.progressbar([1, 2], label="Loading", file=stream, strip_progress=True) as bar:
        for _ in bar:
            pass
    assert "\r" not in stream.getvalue()

@pytest.mark.tier2
@pytest.mark.parametrize("strip_val,expect_cr", [
    (False, True),
    (True, False),
])
def test_progress_bar_strip_behavior(strip_val, expect_cr):
    stream = StringIO()
    with click.progressbar([1, 2], label="Loading", file=stream, strip_progress=strip_val) as bar:
        for _ in bar:
            pass
    has_cr = "\r" in stream.getvalue()
    assert has_cr == expect_cr

@pytest.mark.tier3
@pytest.mark.parametrize("strip_val", [False, True])
def test_progress_bar_strict_init_and_output(strip_val):
    stream = StringIO()
    bar = click.progressbar([1], label="Test", file=stream, strip_progress=strip_val)
    assert bar.strip_progress == strip_val
    with bar as b:
        for _ in b:
            pass
    output = stream.getvalue()
    if strip_val:
        assert "\r" not in output
    else:
        assert "\r" in output
