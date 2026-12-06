Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add a new parameter to CliRunner to allow isolating or controlling how stdout and stderr are mixed during test invocation.

=== TIER 2 (standard) ===
Extend the `CliRunner.invoke` method (and optionally `CliRunner.__init__`) with an option (e.g. `mix_stderr`) to control whether stdout and stderr are mixed into a single output stream or kept distinct in their respective attributes while preserving backward compatibility.

=== TIER 3 (strict) ===
Add an optional boolean parameter `mix_stderr: bool = True` to `CliRunner.__init__` and/or `CliRunner.invoke`. When `mix_stderr=False`, `Result.output` should contain only `stdout` bytes/string (or otherwise behave according to unmixed behavior where stderr does not bleed into the combined output stream), whereas the default `mix_stderr=True` preserves the current combined stream behavior.

=== HIDDEN TEST MODULE ===
```python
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
