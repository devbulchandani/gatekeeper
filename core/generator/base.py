"""Shared generation helpers: bounded structured generation with validation."""

from __future__ import annotations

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
                    "\n\nYour previous response (fix the problem it contains):\n"
                    f"{previous_text[:12000]}"
                )
            previous_text = result.text
            current = (
                f"{instruction}{excerpt}\n\nYour previous response was rejected for this reason: {exc}\n"
                "Return corrected JSON only."
            )
    raise GenerationError("; ".join(problems) or "generation failed")
