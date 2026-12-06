import pytest
import click
from click.termui import progressbar
from click._termui_impl import ProgressBar

@pytest.mark.tier1
def test_progress_bar_remaining_steps_support():
    with progressbar(range(5), show_remaining=True) as bar:
        for _ in bar:
            pass

@pytest.mark.tier2
def test_progress_bar_show_remaining_parameter():
    import io
    buf = io.StringIO()
    with progressbar(range(3), show_remaining=True, file=buf, color=False) as bar:
        for _ in bar:
            bar.update(1)
    output = buf.getvalue()
    assert "2" in output or "1" in output or "0" in output

@pytest.mark.tier3
@pytest.mark.parametrize(
    "show_remaining,length,finished,expected_empty",
    [
        (False, 5, False, True),
        (True, None, False, True),
        (True, 5, True, True),
    ],
)
def test_format_remaining_empty_conditions(show_remaining, length, finished, expected_empty):
    bar = ProgressBar(range(5) if length is not None else None, length=length, show_remaining=show_remaining)
    bar.finished = finished
    assert bar.format_remaining() == ""

@pytest.mark.tier3
def test_format_remaining_active():
    bar = ProgressBar(range(10), length=10, show_remaining=True)
    bar.pos = 3
    assert bar.format_remaining() == "7"

@pytest.mark.tier3
def test_progressbar_default_show_remaining():
    bar = ProgressBar(range(5))
    assert bar.show_remaining is False
