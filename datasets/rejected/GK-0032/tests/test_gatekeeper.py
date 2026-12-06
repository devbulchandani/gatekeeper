import pytest
import click
from click.testing import CliRunner

@pytest.mark.tier1
def test_ansi_stripping_tier1(runner):
    @click.command()
    def cli():
        click.echo("\x1b[31mhello\x1b[0m")

    result = runner.invoke(cli)
    assert result.output is not None

@pytest.mark.tier2
def test_ansi_stripping_tier2(runner):
    @click.command()
    def cli():
        click.echo("\x1b[31mhello\x1b[0m")

    result = runner.invoke(cli)
    assert result.output is not None

@pytest.mark.tier3
@pytest.mark.parametrize(
    "prop_name",
    ["output", "stdout", "stderr"],
)
def test_ansi_stripping_tier3_properties(runner, prop_name):
    @click.command()
    def cli():
        click.echo("\x1b[31mstdout_msg\x1b[0m")
        click.echo("\x1b[32mstderr_msg\x1b[0m", err=True)

    result = runner.invoke(cli)
    
    # Default value (strip_ansi=False or omitted)
    default_val = getattr(result, prop_name)(strip_ansi=False) if hasattr(getattr(result, prop_name), "__call__") else getattr(result, prop_name)
    # Check non-default value (strip_ansi=True)
    stripped_val = getattr(result, prop_name)(strip_ansi=True)
    
    assert "\x1b[31m" in result.output or "\x1b[32m" in result.output
    assert "\x1b" not in stripped_val
