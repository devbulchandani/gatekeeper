import io
import pytest
import click


@pytest.mark.tier1
def test_progressbar_strip_ansi_basic():
    stream = io.StringIO()
    with click.progressbar([1, 2], label="\033[31mError\033[0m", file=stream, strip_ansi=True, length=2) as bar:
        for _ in bar:
            pass
    output = stream.getvalue()
    assert "\033" not in output


@pytest.mark.tier2
@pytest.mark.parametrize(
    "strip_ansi_val,expected_has_ansi",
    [
        (True, False),
        (False, True),
    ],
)
def test_progressbar_strip_ansi_parameter_options(strip_ansi_val, expected_has_ansi):
    stream = io.StringIO()
    with click.progressbar([1], label="\033[32mOK\033[0m", file=stream, strip_ansi=strip_ansi_val, length=1) as bar:
        for _ in bar:
            pass
    output = stream.getvalue()
    has_ansi = "\033" in output
    assert has_ansi == expected_has_ansi


@pytest.mark.tier3
def test_progressbar_strip_ansi_default_none():
    stream = io.StringIO()
    with click.progressbar([1], label="\033[33mWarn\033[0m", file=stream, strip_ansi=None, length=1) as bar:
        for _ in bar:
            pass
    # By default (None) on StringIO (non-tty), ANSI codes in labels are stripped by standard click behavior or handled, but let's check instantiation and attribute storage.
    assert hasattr(bar, "strip_ansi")
    assert bar.strip_ansi is None


@pytest.mark.tier3
def test_progressbar_strip_ansi_attribute_stored():
    bar = click.progressbar([1], strip_ansi=True, length=1)
    assert bar.strip_ansi is True

    bar_false = click.progressbar([1], strip_ansi=False, length=1)
    assert bar_false.strip_ansi is False

    bar_default = click.progressbar([1], length=1)
    assert bar_default.strip_ansi is None
