# Contributing to Gatekeeper

Gatekeeper generates coding benchmark tasks and then tries to disprove their quality. The auditor is
the product: a change that makes the pipeline certify more tasks by weakening a gate is a regression,
not an improvement.

## Ground rules

1. **Evidence over claims.** Never fabricate a validation result, mutation score, model score, audit
   report or sandbox check. If a gate cannot execute, it reports `inconclusive` — which is not a pass.
   Every decision must leave stored evidence under `datasets/`.
2. **Clean-room test generation.** `core/generator/test_gen.py` must never receive the reference
   patch or reference source. The function signature is the structural guarantee; do not add a
   parameter that breaks it.
3. **The filesystem is the source of truth.** No Postgres, Redis, Celery or ORM. Tasks, audits,
   evaluations and campaigns are JSON artifacts in `datasets/` (or `datasets/users/<owner>/`).
4. **Every subprocess needs a timeout, captured stdout/stderr and an exit code.** Docker calls go
   through `sandbox/docker_runner.py`; do not shell out around it.
5. **Never commit** `.env`, `var/` or `datasets/users/`.
6. **Do not regress the extensions in `AGENTS.md` §19.** When you add a capability, add it there and
   cover it with a test.

## Setup

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env            # then fill GEMINI_API_KEY — do not copy this over an existing .env
cd frontend && pnpm install && pnpm run build && cd ..
```

Docker must be running for ingestion and auditing. Image builds use the legacy builder
(`DOCKER_BUILDKIT=0`), which `sandbox/docker_runner.py` sets for you.

## Running the checks

```bash
python -m pytest tests -m "not docker"   # unit tests: no Docker, no network, no LLM
python -m pytest tests -m docker         # real containers; needs the Docker daemon
(cd frontend && pnpm exec tsc --noEmit && pnpm run build)
```

The unit suite must stay fast and hermetic. Tests that need a container, a provider or a repository
clone are marked `docker` or monkeypatched at the boundary; do not let the default suite call the
network.

## Testing conventions

- New behaviour needs a test that fails without the change. Gate logic is tested at the unit level
  (`tests/test_mutator.py`, `tests/test_alignment.py`, `tests/test_models.py`) and through the API
  (`tests/test_api.py`).
- Long-running API work is submitted as a job (`core/jobs.py`). Test job success **and** the failure
  path: a job that fails must expose its real exception, not a spinner.
- Docker integration tests are marked `@pytest.mark.docker` and may assert the actual container
  uid/network/read-only state.
- If you change the dashboard, rebuild `frontend/dist` before claiming it works. Hooks must run
  before the early returns in `App.tsx`.

## Style

- Python 3.11+, type hints, Pydantic v2 for anything serialised. `ruff` with the repository config
  (line length 110).
- Keep modules focused: generation, auditing and evaluation stay separate responsibilities.
- Prefer a small, working change with evidence over a broad refactor.

## Finishing a change

1. Run the two pytest commands and the frontend build.
2. Append the commands and their **real output** to `docs/VERIFICATION.md` — no claims without
   output, and state plainly when a result is flat, inconclusive or a failure.
3. Update `AGENTS.md` §19 with any new capability and its tests.
4. Add a `CHANGELOG.md` entry.
5. Commit with a message that states what was verified, then confirm CI is green.

## Reporting a defect

Include the task id, the gate, and the stored evidence path (`datasets/rejected/GK-XXXX/audit.json`,
`logs/`). A rejection is a first-class result: it is evidence, not a bug to be deleted. If a gate
produced the wrong decision, say which check misfired and why the evidence contradicts it.
