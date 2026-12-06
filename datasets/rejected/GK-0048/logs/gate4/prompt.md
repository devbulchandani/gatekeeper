Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to CliRunner to inspect the unread contents of the test input stream without consuming it during command invocation or isolation.

=== TIER 2 (standard) ===
Implement a public method named `peek_input` on the `CliRunner` class (or available inside its isolation context/runner instance) that returns the remaining bytes or string of standard input that has not yet been read by the command under test. This allows tests or debugging tools to inspect remaining input without altering the stream position.

=== TIER 3 (strict) ===
Add a public method `peek_input(self) -> bytes` to the `CliRunner` class. When called, if an isolation context is active or input stream is established, it returns the unread `bytes` content of the input stream (`bytes_input` or underlying binary stream) from the current stream position to the end, without advancing the stream position or affecting subsequent `.read()` or iteration calls. If no input was provided or if the input stream is fully consumed, it returns an empty `bytes` object `b""`.

=== HIDDEN TEST MODULE ===
```python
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

```

=== CHECKS ===
1. Every assertion must be supported by the tier of the test that makes it (or a lower tier).
   Tests are three-tier cumulative: tier2 tests may use tier1 and tier2 statements; tier3 tests
   may use any tier; tier1 tests may only use tier1 statements.
2. No test may assume an undocumented public signature (name, parameters, defaults, return type).
3. No test may require an exact error *message* unless the specification states one. Error
   *types* are acceptable when the specification states or clearly implies them.
4. No test may assert private attributes, internal helper functions, module layout, or log text.
5. A test must not enforce a requirement that appears only in a higher tier.
6. Tests must not be mutually contradictory.

Report every problematic assertion. Be precise; do not invent problems, but do not ignore
real ones. If the module is fully aligned, pass with an empty issue list.

Return JSON with keys: passed (bool), flagged_assertions (list of short strings),
issues (list of objects with test_name, tier, assertion, issue), summary (one paragraph).
