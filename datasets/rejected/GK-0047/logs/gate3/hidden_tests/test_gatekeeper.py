import io
import pytest
import click


@pytest.mark.tier1
def test_progressbar_clear_rendered_line():
    stream = io.StringIO()
    with click.progressbar(range(3), label="Loading", file=stream) as bar:
        bar.update(1)
        bar.strip()
        assert stream.getvalue() != ""


@pytest.mark.tier2
def test_progressbar_strip_method_public():
    stream = io.StringIO()
    bar = click.progressbar(range(3), label="Loading", file=stream)
    assert hasattr(bar, "strip")
    assert callable(bar.strip)


@pytest.mark.tier3
@pytest.mark.parametrize(
    "hidden, is_atty, expect_written",
    [
        (True, True, False),
        (False, False, False),
        (False, True, True),
    ],
)
def test_progressbar_strip_behavior_matrix(hidden, is_atty, expect_written):
    stream = io.StringIO()
    bar = click.progressbar(
        range(3), label="Loading", file=stream, hidden=hidden
    )
    bar._is_atty = is_atty
    bar.entered = True
    bar._last_line = "some previous line"
    
    stream.seek(0)
    stream.truncate(0)
    
    bar.strip()
    
    if expect_written:
        assert stream.getvalue() != ""
        assert bar._last_line is None
    else:
        assert stream.getvalue() == ""
        assert bar._last_line is None
