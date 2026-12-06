"""
Independent pytest suite for testing the progress bar freezing functionality.
"""

import io
import pytest

import click


@pytest.mark.tier1
def test_freeze_progress_bar_basic():
    stream = io.StringIO()
    with click.progressbar([1, 2, 3], label="Task", file=stream) as bar:
        bar.frozen = True
        bar.update(1)
        output_while_frozen = stream.getvalue()
        bar.frozen = False
        bar.update(1)
        output_after_unfreeze = stream.getvalue()
    assert output_while_frozen == output_after_unfreeze or len(output_after_unfreeze) > len(output_while_frozen)


@pytest.mark.tier2
def test_progressbar_frozen_property_and_rendering():
    stream = io.StringIO()
    bar = click.progressbar([1, 2, 3], label="Task", file=stream)
    assert bar.frozen is False
    with bar:
        bar.frozen = True
        stream.seek(0)
        stream.truncate(0)
        bar.update(1)
        assert stream.getvalue() == ""
        bar.frozen = False
        bar.update(1)
        assert stream.getvalue() != ""


@pytest.mark.tier3
@pytest.mark.parametrize("initial_frozen", [True, False])
def test_progressbar_init_frozen_and_default(initial_frozen):
    stream = io.StringIO()
    with click.progressbar([1, 2, 3], label="Task", file=stream, frozen=initial_frozen) as bar:
        assert bar.frozen is initial_frozen
        bar.update(1)
        if initial_frozen:
            assert stream.getvalue() == ""
            bar.frozen = False
            bar.update(1)
            assert stream.getvalue() != ""
        else:
            assert stream.getvalue() != ""


@pytest.mark.tier3
def test_iterating_frozen_progressbar():
    stream = io.StringIO()
    with click.progressbar([1, 2], label="Task", file=stream, frozen=True) as bar:
        for item in bar:
            pass
        assert stream.getvalue() == ""


@pytest.mark.tier3
def test_progressbar_default_behavior_without_frozen_arg():
    stream = io.StringIO()
    with click.progressbar([1, 2], label="Task", file=stream) as bar:
        assert bar.frozen is False
        bar.update(1)
        assert stream.getvalue() != ""
