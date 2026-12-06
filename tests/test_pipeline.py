"""Pipeline-level unit tests: tier filtering, test-module validation, clean-room boundary."""

from __future__ import annotations

import inspect

from core.generator.test_gen import generate_tests
from core.testing import (
    install_test_file,
    install_tier_plugin,
    marker_expression,
    parse_test_module,
    validate_test_module,
)

VALID_MODULE = '''\
import pytest

@pytest.mark.tier1
def test_happy_path():
    assert 1 + 1 == 2

@pytest.mark.tier2
def test_invalid_input():
    assert True

@pytest.mark.tier3
def test_boundary():
    assert True
'''


def test_marker_expression_is_cumulative() -> None:
    assert marker_expression("tier1") == "tier1"
    assert marker_expression("tier2") == "tier1 or tier2"
    assert marker_expression("tier3") == "tier1 or tier2 or tier3"


def test_validate_test_module_accepts_aligned_module() -> None:
    assert validate_test_module(VALID_MODULE) == []
    info = parse_test_module(VALID_MODULE)
    assert info.tier_counts() == {"tier1": 1, "tier2": 1, "tier3": 1}


def test_validate_test_module_requires_every_tier() -> None:
    module = VALID_MODULE.replace("@pytest.mark.tier3\n", "")
    problems = validate_test_module(module)
    assert any("tier3" in problem for problem in problems)


def test_validate_test_module_rejects_unmarked_tests() -> None:
    module = VALID_MODULE + "\n\ndef test_unmarked():\n    assert True\n"
    assert any("no tier marker" in problem for problem in validate_test_module(module))


def test_validate_test_module_rejects_multiple_tier_markers() -> None:
    module = VALID_MODULE + (
        "\n\n@pytest.mark.tier1\n@pytest.mark.tier2\ndef test_two_markers():\n    assert True\n"
    )
    assert any("more than one tier marker" in problem for problem in validate_test_module(module))


def test_validate_test_module_rejects_syntax_errors() -> None:
    assert any("does not parse" in problem for problem in validate_test_module("def broken(:\n"))


def test_validate_test_module_rejects_network_imports() -> None:
    module = "import requests\n" + VALID_MODULE
    assert any("forbidden module" in problem for problem in validate_test_module(module))


def test_validate_test_module_rejects_reference_artifacts() -> None:
    module = VALID_MODULE + "\nPATCH = open('reference/solution.patch').read()\n"
    assert any("reference artifacts" in problem for problem in validate_test_module(module))


def test_clean_room_signature_has_no_patch_parameter() -> None:
    params = set(inspect.signature(generate_tests).parameters)
    assert params == {"client", "workspace", "task", "seed", "acceptance_criteria"}
    assert not any("patch" in name or "solution" in name or "reference" in name for name in params)


def test_install_helpers_write_into_workspace(tmp_path) -> None:
    test_path = install_test_file(tmp_path, VALID_MODULE)
    assert test_path.read_text().endswith("\n")
    assert test_path.relative_to(tmp_path).as_posix() == "tests/test_gatekeeper.py"
    plugin = install_tier_plugin(tmp_path)
    assert (tmp_path / f"{plugin}.py").exists()


def test_covered_modules_are_filtered_but_never_starve_the_generator() -> None:
    from core.generator.task_gen import filter_covered_candidates

    candidates = ["src/a.py", "src/b.py", "src/c.py"]
    assert filter_covered_candidates(candidates, None) == candidates
    assert filter_covered_candidates(candidates, ["src/a.py"]) == ["src/b.py", "src/c.py"]
    # Two different tasks already live in two modules: keep offering the third.
    assert filter_covered_candidates(candidates, ["src/a.py", "src/b.py"]) == ["src/c.py"]
    # Filtering must never leave zero choices; fall back to the full list.
    assert filter_covered_candidates(candidates, ["src/a.py", "src/b.py", "src/c.py"]) == candidates
