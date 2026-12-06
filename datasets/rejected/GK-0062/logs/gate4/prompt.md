Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a method to CliRunner that resets its stored environmental variables and state between invocations.

=== TIER 2 (standard) ===
Implement a public reset method on the CliRunner class that clears or resets internal configuration fields such as the stored environment overrides, allowing a runner instance to start fresh without creating a new runner object. Calling it should reset environment state completely while preserving initial charset and capture settings.

=== TIER 3 (strict) ===
Add a public method `reset(self) -> None` to the `CliRunner` class in `src/click/testing.py`. When called, this method must clear or reset `self.env` to an empty dictionary or its initial baseline state so that subsequent invocations do not retain environment variable overrides set during previous runs. It should accept no arguments besides `self` and return `None`. If `self.env` was initialized with custom values, `reset()` clears the overrides dictionary back to empty or its default base state. Calling `invoke()` after `reset()` must not inherit environment variables from prior `invoke()` calls that passed `env` overrides.

=== HIDDEN TEST MODULE ===
```python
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
