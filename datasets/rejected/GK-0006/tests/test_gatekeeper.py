import pytest
from blinker import Namespace

@pytest.mark.tier1
def test_namespace_pop_removes_signal() -> None:
    ns = Namespace()
    sig = ns["my_signal"]
    popped = ns.pop("my_signal")
    assert popped is sig
    with pytest.raises(KeyError):
        _ = ns["my_signal"]

@pytest.mark.tier2
def test_namespace_pop_missing_raises_key_error() -> None:
    ns = Namespace()
    with pytest.raises(KeyError):
        ns.pop("nonexistent")

@pytest.mark.tier3
def test_namespace_pop_with_default() -> None:
    ns = Namespace()
    default_signal = ns.pop("nonexistent", "default_val")
    assert default_signal == "default_val"
