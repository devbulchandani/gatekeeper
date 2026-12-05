"""Central configuration for Gatekeeper.

Everything is derived from environment variables (optionally loaded from ``.env``)
so that tests and the CLI can construct a :class:`Settings` instance explicitly
instead of relying on hidden module state.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

def _default_root() -> Path:
    """Where Gatekeeper keeps its data: ``GATEKEEPER_HOME``, else the current checkout."""
    env = os.environ.get("GATEKEEPER_HOME", "").strip()
    if env:
        return Path(env).expanduser().resolve()
    cwd = Path.cwd()
    if (cwd / "pyproject.toml").exists() or (cwd / "AGENTS.md").exists():
        return cwd
    return Path(__file__).resolve().parent.parent


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _env_int(name: str, default: int) -> int:
    raw = _env(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _env_float(name: str, default: float) -> float:
    raw = _env(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    """Immutable runtime configuration."""

    root: Path
    datasets_dir: Path
    work_dir: Path
    cache_dir: Path
    sandbox_image: str
    sandbox_timeout: int
    build_timeout: int
    sandbox_cpus: str
    sandbox_memory: str
    mutation_threshold: float
    mutation_max_mutants: int
    seed: int
    llm_provider: str
    llm_model: str
    llm_ref_model: str
    llm_judge_model: str
    eval_model: str
    gemini_api_key: str = field(repr=False, default="")
    openrouter_api_key: str = field(repr=False, default="")
    auth_file: Path = field(default_factory=lambda: Path.cwd() / "var" / "auth.json")
    users_root: Path = field(default_factory=lambda: Path.cwd() / "datasets" / "users")
    admin_key: str = field(repr=False, default="")
    allow_anonymous: bool = False
    cookie_secure: bool = False

    # -- convenience paths ---------------------------------------------------
    @property
    def staging_dir(self) -> Path:
        return self.datasets_dir / "staging"

    @property
    def accepted_dir(self) -> Path:
        return self.datasets_dir / "accepted"

    @property
    def rejected_dir(self) -> Path:
        return self.datasets_dir / "rejected"

    @property
    def evaluations_dir(self) -> Path:
        return self.datasets_dir / "evaluations"

    @property
    def campaigns_dir(self) -> Path:
        return self.datasets_dir / "campaigns"

    def ensure_dirs(self) -> None:
        for path in (
            self.datasets_dir,
            self.staging_dir,
            self.accepted_dir,
            self.rejected_dir,
            self.evaluations_dir,
            self.campaigns_dir,
            self.users_root,
            self.auth_file.parent,
            self.work_dir,
            self.cache_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls, root: Path | None = None) -> "Settings":
        root = (root or _default_root()).resolve()
        load_dotenv(root / ".env", override=False)
        datasets_dir = Path(_env("GATEKEEPER_DATASETS_DIR") or root / "datasets")
        return cls(
            root=root,
            datasets_dir=datasets_dir,
            work_dir=Path(_env("GATEKEEPER_WORK_DIR") or root / ".work"),
            cache_dir=Path(_env("GATEKEEPER_CACHE_DIR") or root / ".cache"),
            sandbox_image=_env("SANDBOX_IMAGE", "gatekeeper-python-base"),
            sandbox_timeout=_env_int("SANDBOX_TIMEOUT_SECONDS", 900),
            build_timeout=_env_int("SANDBOX_BUILD_TIMEOUT_SECONDS", 1800),
            sandbox_cpus=_env("SANDBOX_CPUS", "1.0"),
            sandbox_memory=_env("SANDBOX_MEMORY", "1g"),
            mutation_threshold=_env_float("MUTATION_THRESHOLD", 85.0),
            mutation_max_mutants=_env_int("MUTATION_MAX_MUTANTS", 12),
            seed=_env_int("GATEKEEPER_SEED", 42),
            llm_provider=_env("LLM_PROVIDER", "gemini").lower(),
            llm_model=_env("LLM_MODEL"),
            llm_ref_model=_env("LLM_REF_MODEL"),
            llm_judge_model=_env("LLM_JUDGE_MODEL"),
            eval_model=_env("EVAL_MODEL"),
            gemini_api_key=_env("GEMINI_API_KEY"),
            openrouter_api_key=_env("OPENROUTER_API_KEY"),
            auth_file=Path(_env("GATEKEEPER_AUTH_FILE") or root / "var" / "auth.json"),
            users_root=Path(_env("GATEKEEPER_USERS_ROOT") or datasets_dir / "users"),
            admin_key=_env("GATEKEEPER_ADMIN_KEY"),
            allow_anonymous=_env("GATEKEEPER_ALLOW_ANONYMOUS").lower() in {"1", "true", "yes"},
            cookie_secure=_env("GATEKEEPER_COOKIE_SECURE").lower() in {"1", "true", "yes"},
        )


_CACHED: Settings | None = None


def get_settings(refresh: bool = False) -> Settings:
    """Return process-wide settings (immutable, cached for convenience)."""
    global _CACHED
    if _CACHED is None or refresh:
        _CACHED = Settings.from_env()
    return _CACHED
