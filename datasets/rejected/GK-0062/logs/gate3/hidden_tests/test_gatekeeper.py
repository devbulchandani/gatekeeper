import pytest
import click
from click.testing import CliRunner

@pytest.mark.tier1
def test_runner_reset_basic():
    @click.command()
    def cli():
        pass

    runner = CliRunner(env={"FOO": "bar"})
    runner.reset()
    result = runner.invoke(cli)
    assert result.exit_code == 0

@pytest.mark.tier2
def test_runner_reset_preserves_charset_and_capture():
    runner = CliRunner(charset="utf-16", capture="sys")
    assert runner.charset == "utf-16"
    assert runner.capture == "sys"
    runner.reset()
    assert runner.charset == "utf-16"
    assert runner.capture == "sys"

@pytest.mark.tier3
def test_runner_reset_signature_and_behavior():
    @click.command()
    def show_env():
        import os
        click.echo(os.environ.get("MY_TEST_VAR", "NOT_SET"))

    runner = CliRunner(env={"MY_TEST_VAR": "initial"})
    
    # Invoke with override
    result1 = runner.invoke(show_env, env={"MY_TEST_VAR": "override1"})
    assert "override1" in result1.output

    # Reset runner state
    res = runner.reset()
    assert res is None

    # Subsequent invocation should not inherit prior env overrides
    result2 = runner.invoke(show_env)
    assert "NOT_SET" in result2.output
