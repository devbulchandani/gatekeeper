import pytest
import click
from click.testing import CliRunner

@pytest.mark.tier1
def test_runner_mix_stderr_isolation_basic():
    @click.command()
    def cli():
        click.echo("out message")
        click.echo("err message", err=True)

    runner = CliRunner()
    result = runner.invoke(cli)
    assert "out message" in result.output
    assert "err message" in result.output

@pytest.mark.tier2
def test_runner_invoke_mix_stderr_option():
    @click.command()
    def cli():
        click.echo("out message")
        click.echo("err message", err=True)

    runner = CliRunner()
    result_mixed = runner.invoke(cli, mix_stderr=True)
    assert "out message" in result_mixed.output
    assert "err message" in result_mixed.output

    result_unmixed = runner.invoke(cli, mix_stderr=False)
    assert "out message" in result_unmixed.output
    assert "err message" not in result_unmixed.output
    assert "err message" in result_unmixed.stderr

@pytest.mark.tier3
@pytest.mark.parametrize("init_mix,invoke_mix,expected_in_output", [
    (True, True, True),
    (True, False, False),
    (False, True, True),
    (False, False, False),
    (True, None, True),
    (False, None, False),
])
def test_cli_runner_mix_stderr_strict_combination(init_mix, invoke_mix, expected_in_output):
    @click.command()
    def cli():
        click.echo("stdout_text")
        click.echo("stderr_text", err=True)

    runner = CliRunner(mix_stderr=init_mix)
    kwargs = {} if invoke_mix is None else {"mix_stderr": invoke_mix}
    result = runner.invoke(cli, **kwargs)

    assert "stdout_text" in result.output
    if expected_in_output:
        assert "stderr_text" in result.output
    else:
        assert "stderr_text" not in result.output
    assert "stderr_text" in result.stderr
    assert isinstance(result.output_bytes, bytes)
    assert isinstance(result.stderr_bytes, bytes)
