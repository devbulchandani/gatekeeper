"""Independent pytest module for ProgressBar reset feature acceptance testing."""

import pytest
import click


@pytest.mark.tier1
def test_progressbar_reset_basic():
    with click.progressbar(range(3)) as bar:
        for _ in bar:
            pass
        assert bar.finished is True
        bar.reset()
        assert bar.pos == 0
        assert bar.finished is False


@pytest.mark.tier2
def test_progressbar_reiteration():
    with click.progressbar([1, 2]) as bar:
        items1 = list(bar)
        assert items1 == [1, 2]
        bar.reset()
        items2 = list(bar)
        assert items2 == [1, 2]


@pytest.mark.tier3
@pytest.mark.parametrize(
    "initial_iterable,reset_iterable,expected_first,expected_second",
    [
        ([1, 2], [3, 4, 5], [1, 2], [3, 4, 5]),
        (("a", "b"), None, ("a", "b"), ("a", "b")),
    ],
)
def test_progressbar_reset_with_iterable(initial_iterable, reset_iterable, expected_first, expected_second):
    with click.progressbar(initial_iterable) as bar:
        assert list(bar) == list(expected_first)
        bar.reset(iterable=reset_iterable)
        assert bar.pos == 0
        assert bar.finished is False
        assert bar.eta_known is False
        assert list(bar) == list(expected_second)


@pytest.mark.tier3
def test_progressbar_default_behavior_unchanged():
    @click.command()
    def cli():
        with click.progressbar(range(5), label="Processing") as bar:
            for x in bar:
                pass

    runner = click.testing.CliRunner()
    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert "Processing" in result.output
