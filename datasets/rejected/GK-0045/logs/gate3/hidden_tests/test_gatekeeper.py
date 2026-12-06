import pytest
import click
from click.testing import CliRunner

@pytest.mark.tier1
def test_custom_terminal_width_basic():
    @click.command()
    def cli():
        click.echo(click.formatting.FORCED_WIDTH)

    runner = CliRunner(terminal_width=100)
    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert "100" in result.output

@pytest.mark.tier2
def test_terminal_width_default_and_custom():
    @click.command()
    def cli():
        click.echo(click.formatting.FORCED_WIDTH)

    # Default fallback when not provided
    runner_default = CliRunner()
    result_default = runner_default.invoke(cli)
    assert result_default.exit_code == 0
    assert "80" in result_default.output

    # Custom integer provided
    runner_custom = CliRunner(terminal_width=120)
    result_custom = runner_custom.invoke(cli)
    assert result_custom.exit_code == 0
    assert "120" in result_custom.output

@pytest.mark.tier3
@pytest.mark.parametrize("invalid_width", [0, -1, -5, "100"])
def test_invalid_terminal_width_raises_value_error(invalid_width):
    with pytest.raises(ValueError):
        CliRunner(terminal_width=invalid_width)
