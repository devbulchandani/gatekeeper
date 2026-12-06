import pytest
import click
from click.testing import CliRunner

@pytest.mark.tier1
def test_runner_has_peek_input():
    runner = CliRunner()
    assert hasattr(runner, "peek_input")
    assert callable(runner.peek_input)

@pytest.mark.tier2
def test_peek_input_returns_remaining_without_consuming():
    @click.command()
    def cmd():
        pass

    runner = CliRunner()
    with runner.isolation(input="hello"):
        assert runner.peek_input() == b"hello"
        # Verify it doesn't consume by reading a part and peeking again
        import sys
        sys.stdin.read(2)
        assert runner.peek_input() == b"llo"

@pytest.mark.tier3
def test_peek_input_behaviour_variants():
    @click.command()
    def cmd():
        pass

    runner = CliRunner()
    
    # No input provided returns b''
    with runner.isolation(input=None):
        assert runner.peek_input() == b""

    # Input provided as string, before any read
    with runner.isolation(input="test-input"):
        assert runner.peek_input() == b"test-input"
        import sys
        chunk = sys.stdin.read(4)
        assert chunk == "test"
        assert runner.peek_input() == b"-input"
        # Subsequent reads still work normally
        rest = sys.stdin.read()
        assert rest == "-input"
        assert runner.peek_input() == b""
