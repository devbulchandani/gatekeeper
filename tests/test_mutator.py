"""Unit tests for the diff-scoped AST mutation engine."""

from __future__ import annotations

import ast

import pytest

from core.auditor.mutator import (
    generate_mutations,
    is_valid_program,
    render_mutant,
    select_mutations,
)

SOURCE = '''\
def first_page(items, size):
    if items and size > 10:
        size = size - 1
    limit = 25
    return items[:size] if items else None
'''


def test_mutations_are_restricted_to_changed_lines() -> None:
    mutations = generate_mutations(SOURCE, changed_lines={2}, file="m.py")
    assert mutations, "line 2 contains a boolop, a comparison and a constant"
    assert all(m.lineno == 2 for m in mutations)
    rendered = render_mutant(SOURCE, mutations[0])
    untouched = SOURCE.splitlines()
    for index, line in enumerate(rendered.splitlines(), start=1):
        if index != mutations[0].lineno:
            assert line == untouched[index - 1]


def test_unchanged_lines_are_never_mutated() -> None:
    mutations = generate_mutations(SOURCE, changed_lines={1, 4, 5}, file="m.py")
    assert all(m.lineno in {1, 4, 5} for m in mutations)
    for mutation in mutations:
        assert mutation.start >= 0
        assert mutation.end > mutation.start


def test_no_mutations_inside_imports() -> None:
    source = "import os\nfrom collections import OrderedDict\n"
    assert generate_mutations(source, changed_lines={1, 2}, file="m.py") == []


def test_every_operator_family_is_generated() -> None:
    source = "FLAG = True\nLIMIT = 5\n\ndef ok(a, b):\n    if FLAG and a > b:\n        return a + 1\n    return False\n"
    mutations = generate_mutations(source, changed_lines={1, 2, 5, 6, 7}, file="m.py")
    operators = {mutation.operator for mutation in mutations}
    assert {"bool_constant", "numeric", "boolop", "comparison", "condition_negation", "arithmetic"} <= operators


def test_comparison_mutations_swap_operator_only() -> None:
    source = "def f(x):\n    return x >= 3\n"
    mutations = [m for m in generate_mutations(source, changed_lines={2}, file="m.py") if m.operator == "comparison"]
    assert len(mutations) == 1
    mutation = mutations[0]
    assert (mutation.original, mutation.mutated) == (">=", ">")
    mutated = render_mutant(source, mutation)
    assert "x > 3" in mutated
    assert "x >= 3" not in mutated


def test_numeric_constant_mutation_increments() -> None:
    source = "value = 41\n"
    mutations = [m for m in generate_mutations(source, changed_lines={1}, file="m.py") if m.operator == "numeric"]
    assert mutations and mutations[0].mutated == "42"


def test_condition_negation_wraps_the_test_expression() -> None:
    source = "def f(x):\n    if x > 0:\n        return 1\n    return 0\n"
    negations = [
        m for m in generate_mutations(source, changed_lines={2}, file="m.py") if m.operator == "condition_negation"
    ]
    assert len(negations) == 1
    mutated = render_mutant(source, negations[0])
    assert "if not (x > 0):" in mutated


def test_all_mutants_remain_valid_python() -> None:
    for changed in ({2}, {3}, {4}):
        for mutation in generate_mutations(SOURCE, changed_lines=changed, file="m.py"):
            mutant = render_mutant(SOURCE, mutation)
            assert is_valid_program(mutant), (mutation, mutant)


def test_utf8_multibyte_lines_keep_offsets_correct() -> None:
    source = 'label = "héllo wörld"\nif label and 1 < 2:\n    pass\n'
    mutations = generate_mutations(source, changed_lines={2}, file="m.py")
    assert mutations
    for mutation in mutations:
        mutant = render_mutant(source, mutation)
        ast.parse(mutant)  # must stay parseable


def test_selection_is_deterministic_and_bounded() -> None:
    source = "\n".join(f"x{i} = {i}" for i in range(50)) + "\n"
    mutations = generate_mutations(source, changed_lines=set(range(1, 51)), file="m.py")
    first = select_mutations(mutations, limit=5, seed=7)
    second = select_mutations(mutations, limit=5, seed=7)
    assert [m.key for m in first] == [m.key for m in second]
    assert len(first) == 5


def test_invalid_program_detection() -> None:
    assert not is_valid_program("def broken(:\n    pass\n")
    assert is_valid_program("x = 1\n")


def test_statement_deletion_forwards_to_pass() -> None:
    source = "def keys(self):\n    yield from self\n"
    mutations = [
        m for m in generate_mutations(source, changed_lines={2}, file="m.py") if m.operator == "statement_deletion"
    ]
    assert len(mutations) == 1
    mutant = render_mutant(source, mutations[0])
    assert mutant == "def keys(self):\n    pass\n"
    assert is_valid_program(mutant)


def test_return_value_mutation() -> None:
    source = "def answer():\n    return 41 + 1\n"
    returns = [m for m in generate_mutations(source, changed_lines={2}, file="m.py") if m.operator == "return_value"]
    assert len(returns) == 1
    assert "return None" in render_mutant(source, returns[0])


def test_string_constant_mutation() -> None:
    source = 'def tag():\n    return "prod"\n'
    mutations = [
        m for m in generate_mutations(source, changed_lines={2}, file="m.py") if m.operator == "string_constant"
    ]
    assert mutations and mutations[0].mutated == '""'


def test_docstrings_are_not_deleted() -> None:
    source = 'def f():\n    """Doc."""\n    return 1\n'
    mutations = generate_mutations(source, changed_lines={2}, file="m.py")
    assert all(m.operator != "statement_deletion" for m in mutations)
