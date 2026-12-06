"""Shared generation helpers: bounded structured generation with validation."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Generic, TypeVar

from pydantic import BaseModel

from core.llm import LLMClient, LLMError, LLMResult

T = TypeVar("T", bound=BaseModel)


class GenerationError(RuntimeError):
    """Raised when a generator cannot produce valid output after bounded retries."""


@dataclass
class GenResult(Generic[T]):
    value: T
    llm: LLMResult
    prompt: str
    attempts: int = 1

    def metadata(self) -> dict:
        return {
            "model": self.llm.model,
            "provider": self.llm.provider,
            "usage": self.llm.usage,
            "latency_s": self.llm.latency_s,
            "attempts": self.attempts,
            "cached": self.llm.cached,
        }


def _repair_excerpt(previous_text: str, message: str, *, radius: int = 14) -> str:
    """Show the model the region of its own output that failed validation.

    For whole-file responses the payload is JSON with escaped newlines, so the reported line number
    refers to the decoded file content. Decode when possible, otherwise fall back to a plain prefix.
    """
    numbers = sorted({int(match) for match in re.findall(r"line (\d+)", message)})[:2]
    excerpt_parts: list[str] = []
    try:
        from core.llm import _extract_json

        payload = _extract_json(previous_text)
    except Exception:  # noqa: BLE001 - malformed payloads are expected here
        payload = None

    if isinstance(payload, dict) and numbers:
        contents: list[tuple[str, str]] = []
        for entry in payload.get("files", []) or []:
            contents.append((str(entry.get("path", "?")), str(entry.get("content", ""))))
        for entry in payload.get("edits", []) or []:
            contents.append((str(entry.get("path", "?")), str(entry.get("replace", ""))))
        for label, content in contents:
            lines = content.splitlines()
            for number in numbers:
                if not 1 <= number <= len(lines):
                    continue
                lo, hi = max(1, number - radius), min(len(lines), number + radius)
                block = "\n".join(f"{i:5d}| {lines[i - 1]}" for i in range(lo, hi + 1))
                excerpt_parts.append(f"--- {label} around line {number} ---\n{block}")
    if not excerpt_parts:
        excerpt_parts.append(previous_text[:8000])
    return "\n\n".join(excerpt_parts)


def generate_structured(
    client: LLMClient,
    prompt: str,
    schema: type[T],
    *,
    validate: Callable[[T], None] | None = None,
    system: str = "",
    attempts: int = 2,
    seed: int | None = None,
    max_tokens: int = 16384,
    temperature: float = 0.2,
) -> GenResult[T]:
    """Ask for a schema-valid object and re-prompt with the concrete error on failure."""
    current = prompt
    problems: list[str] = []
    import json

    instruction = (
        f"{prompt}\n\nRespond with a single JSON object conforming to this JSON Schema "
        f"(no prose, no markdown fences):\n{json.dumps(schema.model_json_schema(), indent=2)}"
    )
    previous_text = ""
    for attempt in range(1, attempts + 1):
        result = client.complete(
            instruction if attempt == 1 else current,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            seed=seed,
            json_mode=True,
        )
        try:
            from core.llm import _extract_json  # single shared JSON extraction implementation

            value = schema.model_validate(_extract_json(result.text))
            if validate is not None:
                validate(value)
            return GenResult(value=value, llm=result, prompt=instruction if attempt == 1 else current, attempts=attempt)
        except (LLMError, ValueError) as exc:
            problems.append(f"attempt {attempt}: {exc}")
            excerpt = ""
            if previous_text:
                excerpt = (
                    "\n\nYour previous response (fix the problem it contains). "
                    "Line numbers below are 1-based and refer to the file content:\n"
                    f"{_repair_excerpt(previous_text, str(exc))}"
                )
            previous_text = result.text
            current = (
                f"{instruction}{excerpt}\n\nYour previous response was rejected for this reason: {exc}\n"
                "Return corrected JSON only."
            )
    raise GenerationError("; ".join(problems) or "generation failed")
