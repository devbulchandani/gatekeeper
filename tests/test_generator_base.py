"""The generation retry path must never crash the pipeline while explaining a failure.

A campaign found this the hard way: ``_repair_excerpt`` used ``re.findall`` without importing
``re``, so any structured-generation retry died with ``NameError: name 're' is not defined``
instead of re-prompting the model. Four of six campaign attempts were lost to it.
"""

from __future__ import annotations

import json

from core.generator.base import _repair_excerpt


def test_repair_excerpt_finds_the_reported_line_in_json_payload() -> None:
    payload = json.dumps({"files": [{"path": "a.py", "content": "x = 1\ny = 2\nz = 3"}]})
    excerpt = _repair_excerpt(payload, "file a.py does not parse at line 2: boom")
    assert "around line 2" in excerpt
    assert "2| y = 2" in excerpt
    assert "1| x = 1" in excerpt


def test_repair_excerpt_falls_back_to_prefix_for_malformed_payloads() -> None:
    excerpt = _repair_excerpt("not json at all", "unexpected token")
    assert excerpt == "not json at all"


def test_repair_excerpt_handles_edit_payloads() -> None:
    payload = json.dumps({"edits": [{"path": "b.py", "find": "a", "replace": "one\ntwo\nthree"}]})
    excerpt = _repair_excerpt(payload, "b.py: invalid replacement at line 3")
    assert "b.py around line 3" in excerpt
    assert "3| three" in excerpt
