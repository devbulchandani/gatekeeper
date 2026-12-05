"""Unified LLM client (Gemini + OpenRouter).

All model calls in Gatekeeper go through this module so that providers can be swapped
without touching generator code. Responsibilities:

* provider selection and API configuration
* structured JSON generation with Pydantic validation
* bounded retries with exponential backoff
* explicit timeouts (a hung model call can never block the pipeline)
* usage / latency metadata
* deterministic seed forwarding where the provider supports it
* on-disk response cache

Nothing here fabricates output: malformed responses raise :class:`LLMError`.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from core.config import Settings

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "openrouter": "google/gemini-2.5-flash",
}

GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
OPENROUTER_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"

HTTP_TIMEOUT = 180.0
MAX_ATTEMPTS = 4
RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    """Raised when a model call fails or returns unusable output."""


def redact(text: str, *secrets: str) -> str:
    """Strip API keys from anything that may be logged or stored."""
    for secret in secrets:
        if secret:
            text = text.replace(secret, "***REDACTED***")
    return text


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    usage: dict[str, int] = field(default_factory=dict)
    latency_s: float = 0.0
    cached: bool = False

    def as_metadata(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "usage": self.usage,
            "latency_s": self.latency_s,
            "cached": self.cached,
        }


def parse_model_id(model: str) -> tuple[str, str]:
    """Resolve ``model`` into ``(provider, model_id)``.

    Accepts ``gpt-4o-mini`` (OpenRouter), ``google/gemini-2.5-flash`` (OpenRouter),
    ``gemini-2.5-flash`` (Gemini) and explicit ``provider:model`` forms.
    """
    model = model.strip()
    if ":" in model:
        provider, _, name = model.partition(":")
        provider = provider.lower()
        if provider in DEFAULT_MODELS and name:
            return provider, name
    if model.startswith("gemini") or model.startswith("models/gemini"):
        return "gemini", model.removeprefix("models/")
    return "openrouter", model


def _extract_json(text: str) -> Any:
    """Best-effort extraction of a single JSON object from model output."""
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = candidate.split("```", 2)[1] if candidate.count("```") >= 2 else candidate
        candidate = candidate.removeprefix("json").strip()
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass
    start = candidate.find("{")
    if start == -1:
        raise LLMError(f"no JSON object found in model output: {text[:300]!r}")
    depth = 0
    in_string = False
    escape = False
    for index in range(start, len(candidate)):
        char = candidate[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(candidate[start : index + 1])
                except json.JSONDecodeError as exc:
                    raise LLMError(f"model output contained invalid JSON: {exc}") from exc
    raise LLMError(f"unterminated JSON object in model output: {text[:300]!r}")


class LLMClient:
    def __init__(
        self,
        settings: Settings,
        *,
        provider: str | None = None,
        model: str | None = None,
        use_cache: bool | None = None,
    ) -> None:
        self.settings = settings
        chosen = model or settings.llm_model or DEFAULT_MODELS.get(
            provider or settings.llm_provider, DEFAULT_MODELS["gemini"]
        )
        self.provider, self.model = parse_model_id(chosen)
        if provider and ":" not in chosen:
            self.provider = provider.lower()
        self.use_cache = True if use_cache is None else use_cache
        self.cache_dir = settings.cache_dir / "llm"
        self.usage_totals: dict[str, int] = {"prompt_tokens": 0, "completion_tokens": 0}
        self.calls: list[dict[str, Any]] = []

    # -- public API ----------------------------------------------------------
    @property
    def api_key(self) -> str:
        if self.provider == "gemini":
            return self.settings.gemini_api_key
        if self.provider == "openrouter":
            return self.settings.openrouter_api_key
        raise LLMError(f"unsupported provider {self.provider!r}")

    def available(self) -> bool:
        return bool(self.api_key)

    def complete(
        self,
        prompt: str,
        *,
        system: str = "",
        temperature: float = 0.2,
        max_tokens: int = 8192,
        seed: int | None = None,
        json_mode: bool = False,
    ) -> LLMResult:
        if not self.available():
            raise LLMError(
                f"no API key configured for provider {self.provider!r}; "
                f"set {'GEMINI_API_KEY' if self.provider == 'gemini' else 'OPENROUTER_API_KEY'} in .env"
            )
        cache_key = self._cache_key(prompt, system, temperature, json_mode, seed, max_tokens)
        if self.use_cache:
            cached = self._read_cache(cache_key)
            if cached is not None:
                return cached

        last_error: Exception | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            started = time.monotonic()
            try:
                text, usage = self._call(prompt, system, temperature, max_tokens, seed, json_mode)
                result = LLMResult(
                    text=text,
                    provider=self.provider,
                    model=self.model,
                    usage=usage,
                    latency_s=round(time.monotonic() - started, 3),
                )
                self._record(result)
                if self.use_cache:
                    self._write_cache(cache_key, result)
                return result
            except (httpx.HTTPStatusError, httpx.TransportError, LLMError) as exc:
                last_error = LLMError(redact(str(exc), self.api_key))
                status = getattr(getattr(exc, "response", None), "status_code", None)
                retryable = not isinstance(exc, httpx.HTTPStatusError) or status in RETRY_STATUS
                if not retryable or attempt == MAX_ATTEMPTS:
                    break
                time.sleep(min(2 ** attempt * 2, 20))
        raise LLMError(f"{self.provider}:{self.model} call failed after {MAX_ATTEMPTS} attempts: {last_error}")

    def complete_json(
        self,
        prompt: str,
        schema: type[T],
        *,
        system: str = "",
        temperature: float = 0.1,
        max_tokens: int = 8192,
        seed: int | None = None,
        repair_attempts: int = 1,
    ) -> tuple[T, LLMResult]:
        schema_hint = json.dumps(schema.model_json_schema(), indent=2)
        instruction = (
            f"{prompt}\n\nRespond with a single JSON object conforming to this JSON Schema "
            f"(no prose, no markdown fences):\n{schema_hint}"
        )
        last_error: Exception | None = None
        current_prompt = instruction
        for attempt in range(repair_attempts + 1):
            result = self.complete(
                current_prompt,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens,
                seed=seed,
                json_mode=True,
            )
            try:
                payload = _extract_json(result.text)
                return schema.model_validate(payload), result
            except (LLMError, ValidationError) as exc:
                last_error = exc
                current_prompt = (
                    f"{instruction}\n\nYour previous response was rejected: {exc}.\n"
                    "Return corrected JSON only."
                )
        raise LLMError(f"structured output failed validation: {last_error}")

    # -- provider calls ------------------------------------------------------
    def _call(
        self,
        prompt: str,
        system: str,
        temperature: float,
        max_tokens: int,
        seed: int | None,
        json_mode: bool,
    ) -> tuple[str, dict[str, int]]:
        if self.provider == "gemini":
            return self._call_gemini(prompt, system, temperature, max_tokens, seed, json_mode)
        return self._call_openrouter(prompt, system, temperature, max_tokens, seed, json_mode)

    def _call_gemini(
        self, prompt: str, system: str, temperature: float, max_tokens: int, seed: int | None, json_mode: bool
    ) -> tuple[str, dict[str, int]]:
        generation_config: dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        }
        if json_mode:
            generation_config["responseMimeType"] = "application/json"
        if seed is not None:
            generation_config["seed"] = seed
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generation_config,
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        url = GEMINI_ENDPOINT.format(model=self.model)
        with httpx.Client(timeout=HTTP_TIMEOUT) as client:
            response = client.post(url, params={"key": self.api_key}, json=body)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise LLMError(
                    redact(
                        f"Gemini HTTP {exc.response.status_code}: {exc.response.text[:300]}",
                        self.api_key,
                    )
                ) from None
            data = response.json()
        try:
            candidate = data["candidates"][0]
            finish_reason = candidate.get("finishReason", "")
            parts = candidate["content"]["parts"]
            text = "".join(part.get("text", "") for part in parts)
        except (KeyError, IndexError) as exc:
            raise LLMError(f"unexpected Gemini response shape: {json.dumps(data)[:400]}") from exc
        if finish_reason == "MAX_TOKENS":
            raise LLMError(
                "model output was truncated (finishReason=MAX_TOKENS); "
                "increase max_tokens or request a smaller change"
            )
        usage_meta = data.get("usageMetadata", {}) or {}
        usage = {
            "prompt_tokens": int(usage_meta.get("promptTokenCount", 0) or 0),
            "completion_tokens": int(usage_meta.get("candidatesTokenCount", 0) or 0),
        }
        return text, usage

    def _call_openrouter(
        self, prompt: str, system: str, temperature: float, max_tokens: int, seed: int | None, json_mode: bool
    ) -> tuple[str, dict[str, int]]:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if seed is not None:
            body["seed"] = seed
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/devbulchandani/gatekeeper",
            "X-Title": "Gatekeeper",
        }
        with httpx.Client(timeout=HTTP_TIMEOUT) as client:
            response = client.post(OPENROUTER_ENDPOINT, headers=headers, json=body)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise LLMError(
                    redact(
                        f"OpenRouter HTTP {exc.response.status_code}: {exc.response.text[:300]}",
                        self.api_key,
                    )
                ) from None
            data = response.json()
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise LLMError(f"unexpected OpenRouter response shape: {json.dumps(data)[:400]}") from exc
        usage_raw = data.get("usage", {}) or {}
        usage = {
            "prompt_tokens": int(usage_raw.get("prompt_tokens", 0) or 0),
            "completion_tokens": int(usage_raw.get("completion_tokens", 0) or 0),
        }
        return text or "", usage

    # -- bookkeeping ---------------------------------------------------------
    def _record(self, result: LLMResult) -> None:
        self.usage_totals["prompt_tokens"] += result.usage.get("prompt_tokens", 0)
        self.usage_totals["completion_tokens"] += result.usage.get("completion_tokens", 0)
        self.calls.append(result.as_metadata())

    def _cache_key(
        self, prompt: str, system: str, temperature: float, json_mode: bool, seed: int | None, max_tokens: int
    ) -> str:
        blob = json.dumps(
            {
                "provider": self.provider,
                "model": self.model,
                "prompt": prompt,
                "system": system,
                "temperature": temperature,
                "json": json_mode,
                "seed": seed,
                "max_tokens": max_tokens,
            },
            sort_keys=True,
        )
        return hashlib.sha256(blob.encode()).hexdigest()

    def _cache_path(self, key: str):
        return self.cache_dir / f"{key}.json"

    def _read_cache(self, key: str) -> LLMResult | None:
        path = self._cache_path(key)
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text())
            return LLMResult(
                text=payload["text"],
                provider=self.provider,
                model=self.model,
                usage=payload.get("usage", {}),
                latency_s=payload.get("latency_s", 0.0),
                cached=True,
            )
        except (json.JSONDecodeError, KeyError):
            return None

    def _write_cache(self, key: str, result: LLMResult) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._cache_path(key).write_text(
            json.dumps(
                {
                    "text": result.text,
                    "usage": result.usage,
                    "latency_s": result.latency_s,
                    "provider": result.provider,
                    "model": result.model,
                }
            )
        )


def client_for(settings: Settings, model: str | None = None, **kwargs: Any) -> LLMClient:
    """Build a client for ``model`` (provider inferred from the id)."""
    if model:
        provider, _ = parse_model_id(model)
        return LLMClient(settings, provider=provider, model=model, **kwargs)
    return LLMClient(settings, **kwargs)


class LLMRouter:
    """Ordered provider/model chain used inside one generation stage.

    A provider outage (503) or quota spike (429) must not silently abort the factory, and
    it must not be reported as a generation result either: the router only returns output
    that a model actually produced, and records which model produced it.
    """

    def __init__(self, clients: list[LLMClient]) -> None:
        self.clients = [client for client in clients if client.available()]
        if not self.clients:
            raise LLMError(
                "no usable LLM client: GEMINI_API_KEY and OPENROUTER_API_KEY are both unset or empty. "
                "Put a key in .env (the file is gitignored). If you recently copied .env.example over "
                ".env, re-enter the key — copying the template blanks it."
            )

    @property
    def model(self) -> str:
        return self.clients[0].model

    @property
    def provider(self) -> str:
        return self.clients[0].provider

    def available(self) -> bool:
        return bool(self.clients)

    def complete(self, *args: Any, **kwargs: Any) -> LLMResult:
        errors: list[str] = []
        for client in self.clients:
            try:
                return client.complete(*args, **kwargs)
            except LLMError as exc:
                errors.append(f"{client.provider}:{client.model}: {exc}")
        raise LLMError("all models in the fallback chain failed: " + " | ".join(errors))

    def complete_json(self, *args: Any, **kwargs: Any):
        errors: list[str] = []
        for client in self.clients:
            try:
                return client.complete_json(*args, **kwargs)
            except LLMError as exc:
                errors.append(f"{client.provider}:{client.model}: {exc}")
        raise LLMError("all models in the fallback chain failed: " + " | ".join(errors))


GEMINI_FALLBACK_CHAIN = (
    "gemini-2.5-flash",
    "gemini-3.1-flash-lite-preview",
    "gemini-3-flash-preview",
)


def build_client(
    settings: Settings,
    model: str | None = None,
    *,
    fallbacks: tuple[str, ...] | list[str] = (),
    use_cache: bool = True,
) -> LLMRouter:
    """Primary client plus same-provider fallbacks, deduplicated by model id."""
    primary = client_for(settings, model, use_cache=use_cache)
    chain: list[LLMClient] = [primary]
    seen = {primary.model}
    candidates = list(fallbacks)
    if primary.provider == "gemini" and not fallbacks:
        candidates = list(GEMINI_FALLBACK_CHAIN)
    for name in candidates:
        provider, resolved = parse_model_id(name)
        if resolved in seen:
            continue
        candidate = LLMClient(settings, provider=provider, model=name, use_cache=use_cache)
        if candidate.available():
            chain.append(candidate)
            seen.add(resolved)
    return LLMRouter(chain)
