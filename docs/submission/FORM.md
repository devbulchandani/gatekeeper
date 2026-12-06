# Submission form — ready-to-paste text

## Prototype Brief (≤1024 chars)

Gatekeeper is a self-validating coding task factory. It clones the required repository
at a pinned commit (pallets/click 8.4.2, full SHA recorded) and generates a
feature-development task: three specificity tiers, an independent reference patch, and an independent
pytest suite written without seeing the reference. Four executed gates then try to disprove it —
reference validation (baseline, do-nothing, no regressions), diff-scoped mutation testing (≥85% killed),
a Docker sandbox saboteur (hidden tests/reference absent, network off, read-only root), and
prompt–test alignment (deterministic contradiction and tier-leak checks plus an LLM judge). Only tasks
passing all four are certified; every rejection keeps its logs. Certified tasks export as Harbor 0.25.x
packages (instruction.md, task.toml with base_commit, environment/Dockerfile, solution/solve.sh, tests
with fail_to_pass/pass_to_pass) validated by `harbor run -a nop` (0.0) and `-a oracle` (1.0). A React
dashboard runs the loop from a browser.

## Technology Stack (≤1024 chars)

Python 3.11 · Pydantic v2 · FastAPI/Uvicorn · Docker (hardened sandboxes) · pytest 8 +
pytest-json-report · custom AST mutation engine (Python `ast`) · Harbor 0.25.0 (task packages,
nop/oracle validation) · Google Gemini 2.5 Flash through a unified LLM client with retries, model
fallback and key redaction · React 18 + Vite + TypeScript + Tailwind + Recharts dashboard · filesystem
artifacts as the source of truth (no Postgres/Redis/Celery/ORM) · GitHub Actions CI.
Declared tools: the pipeline itself uses only the model API above; an AI coding agent (DeepSeek) was
used during development under the author's direction, and is not part of the runtime.

## Links

- GitHub public repository: https://github.com/devbulchandani/gatekeeper
- Demo video: https://github.com/devbulchandani/gatekeeper/releases/download/v0.3.0-hackathon/gatekeeper-demo.mp4
- Solution deck: https://github.com/devbulchandani/gatekeeper/releases/download/v0.3.0-hackathon/gatekeeper-deck.pdf

## Deck

`docs/submission/gatekeeper-deck.pdf` (11 slides, follows the organizer template sections).
