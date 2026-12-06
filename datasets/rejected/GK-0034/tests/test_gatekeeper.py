import pytest
import click

@pytest.mark.tier1
def test_progressbar_reset_existence():
    with click.progressbar(range(5)) as bar:
        assert hasattr(bar, "reset")
        bar.reset()

@pytest.mark.tier2
def test_progressbar_reuse_after_reset(runner):
    @click.command()
    def cli():
        with click.progressbar(range(3)) as bar:
            for _ in bar:
                pass
            bar.reset()
            for _ in bar:
                pass
    result = runner.invoke(cli)
    assert result.exit_code == 0

@pytest.mark.tier3
def test_progressbar_reset_attributes_and_signature():
    bar = click.progressbar(range(5))
    assert callable(bar.reset)
    bar.pos = 3
    bar.finished = True
    bar.eta_known = True
    bar.current_item = 2
    bar._completed_intervals = 2
    bar.avg = [1.0, 2.0]
    
    bar.reset()
    
    assert bar.pos == 0
    assert bar.finished is False
    assert bar.eta_known is False
    assert bar.current_item is None
    assert bar._completed_intervals == 0
    assert bar.avg == []
