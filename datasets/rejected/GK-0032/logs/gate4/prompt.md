Audit the hidden test suite below against the task specification it was generated from.

=== TIER 1 (vague) ===
Add an option to control whether ANSI escape sequences are stripped from captured test results.

=== TIER 2 (standard) ===
Extend the Result class in click.testing so that properties like output, stdout, and stderr can optionally return strings with ANSI escape sequences stripped out, while preserving existing behavior by default.

=== TIER 3 (strict) ===
Add a boolean parameter `strip_ansi: bool = False` to `Result.output`, `Result.stdout`, and `Result.stderr` properties or helper methods, or alternatively support filtering. Specifically, update `Result.output`, `Result.stdout`, and `Result.stderr` to accept an optional boolean keyword argument `strip_ansi` (defaulting to `False`), which when set to `True` applies `_compat.strip_ansi()` to the decoded string before returning it. If `strip_ansi=False`, the existing decoded and newline-normalized string must be returned unchanged.

=== HIDDEN TEST MODULE ===
```python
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
