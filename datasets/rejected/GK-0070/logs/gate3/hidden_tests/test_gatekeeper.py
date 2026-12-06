import pytest
import click.utils

@pytest.mark.tier1
def test_remove_control_characters_basic():
    assert click.utils.strip_control_codes("hello\x00world") == "helloworld"

@pytest.mark.tier2
def test_strip_control_codes_public_and_preservation():
    assert click.utils.strip_control_codes("hello\tworld\nline2\rcarriage") == "hello\tworld\nline2\rcarriage"

@pytest.mark.tier3
@pytest.mark.parametrize(
    "input_str,expected",
    [
        ("click", "click"),
        ("\x01\x1ffoo\x7fbar", "foobar"),
        ("\t\n\r", "\t\n\r"),
    ],
)
def test_strip_control_codes_edge_cases(input_str, expected):
    assert click.utils.strip_control_codes(input_str) == expected
