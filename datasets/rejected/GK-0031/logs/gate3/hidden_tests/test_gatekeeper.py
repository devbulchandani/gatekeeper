"""Independent pytest module for testing strip_progress feature in CliRunner.invoke."""

import pytest
import click
from click.testing import CliRunner


@pytest.mark.tier1
def test_cli_runner_invoke_accepts_strip_progress():
    runner = CliRunner()
    @click.command()
    def cli():
        click.echo("hello")
    result = runner.invoke(cli, strip_progress=True)
    assert result.exit_code == 0


@pytest.mark.tier2
def test_cli_runner_invoke_strip_progress_option_cleaning():
    runner = CliRunner()
    @click.command()
    def cli():
        click.echo("progress\rdone")
    result_with = runner.invoke(cli, strip_progress=True)
    result_without = runner.invoke(cli, strip_progress=False)
    assert result_with.stdout != result_without.stdout


@pytest.mark.tier3
@pytest.mark.parametrize(
    "strip_progress,has_carriage_return",
    [
        (False, True),
        (True, False),
    ],
)
def test_cli_runner_invoke_strip_progress_parameter_behavior(strip_progress, has_carriage_return):
    runner = CliRunner()
    @click.command()
    def cli():
        click.echo("step 1\rstep 2", nl=False)

    result = runner.invoke(cli, strip_progress=strip_progress)
    assert result.exit_code == 0
    if has_carriage_return:
        assert "\r" in result.output_bytes.decode("utf-8") or "\r" in result.stdout_bytes.decode("utf-8")
    else:
        assert "\r" not in result.output_bytes.decode("utf-8")
        assert "\r" not in result.stdout_bytes.decode("utf-8")
        assert "\r" not in result.stderr_bytes.decode("utf-8")
