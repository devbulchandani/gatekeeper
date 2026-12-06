import pytest
import click
from click.shell_completion import ShellComplete, BashComplete, ZshComplete, FishComplete, CompletionItem


@pytest.mark.tier1
def test_filter_completion_items_basic():
    @click.command()
    @click.option("--foo")
    @click.option("--bar")
    def cli(foo, bar):
        pass

    # Filtering completion items using a custom predicate function
    comp = BashComplete(cli, {}, "cli", "CLI_COMPLETE", item_filter=lambda item: "foo" in item.value)
    items = comp.get_completions([], "--")
    assert all("foo" in item.value for item in items)


@pytest.mark.tier2
@pytest.mark.parametrize(
    "shell_cls",
    [
        BashComplete,
        ZshComplete,
        FishComplete,
    ],
)
def test_shell_complete_subclasses_accept_filter(shell_cls):
    @click.command()
    @click.option("--alpha")
    @click.option("--beta")
    def cli(alpha, beta):
        pass

    comp = shell_cls(cli, {}, "cli", "CLI_COMPLETE", item_filter=lambda item: item.value == "--alpha")
    items = comp.get_completions([], "--")
    values = [item.value for item in items]
    assert "--alpha" in values
    assert "--beta" not in values


@pytest.mark.tier3
def test_shell_complete_constructor_and_default_behavior():
    @click.command()
    @click.option("--one")
    @click.option("--two")
    def cli(one, two):
        pass

    # Verify default parameter value (item_filter is None or not provided) preserves exact existing behaviour
    comp_default = ShellComplete(cli, {}, "cli", "CLI_COMPLETE")
    assert comp_default.item_filter is None

    # Verify explicit item_filter stored as self.item_filter
    filt = lambda item: True
    comp_custom = ShellComplete(cli, {}, "cli", "CLI_COMPLETE", item_filter=filt)
    assert comp_custom.item_filter is filt

    items = comp_default.get_completions([], "--")
    assert len(items) > 0
