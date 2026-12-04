# Gatekeeper

**A self-validating coding task factory.** Gatekeeper ingests a real Python repository, generates a
repository-level coding task with three specificity tiers, generates a reference solution and an
independently authored test suite, and then tries to disprove the quality of its own task through a
four-gate audit. Only tasks that survive are certified.

> Evidence over claims. Every validation result in this repository comes from real execution.

## Why

Most generated coding benchmarks are trusted because the generator says so. Gatekeeper inverts the
burden of proof:

1. **Clean-room test generation** — the test generator never sees the reference implementation.
2. **Diff-scoped mutation testing** — tests are judged by whether they kill faults injected *only*
   into the code the task asks for.
3. **Sandbox isolation checks** — a deterministic saboteur proves hidden tests and the reference
   patch are unreachable from the agent workspace.
4. **Prompt/test alignment audit** — an LLM judge verifies every assertion is backed by the tier
   specification it is graded under.

A task that fails any gate is stored as a first-class rejection artifact with its evidence intact.

## The 3-tier specificity dial

| Tier | Prompt style | Tests executed |
|---|---|---|
| 1 | Vague feature request | `pytest -m tier1` |
| 2 | Standard engineering spec | `pytest -m "tier1 or tier2"` |
| 3 | Strict spec (signatures, edge cases, errors) | `pytest -m "tier1 or tier2 or tier3"` |

The evaluator runs coding models against all three tiers from clean checkouts and reports a
specificity-sensitivity curve (pass rate vs. requirement clarity, per model).

## Architecture

```
cli.py                     ingest | generate | audit | evaluate | inspect
core/llm.py                unified Gemini / OpenRouter client, JSON + Pydantic validation
core/models.py             Pydantic v2 schemas for tasks, audits, evaluations
core/repo/ingest.py        clone, pin commit, detect deps, baseline test run
core/repo/analyzer.py      AST summary (modules, classes, functions, entry points)
core/generator/            task_gen, ref_gen, test_gen (clean-room), fixture mode
core/auditor/              gate1 reference, gate2 mutation, gate3 saboteur, gate4 alignment
core/evaluator/            per-tier model runs + grading + diagnostics
sandbox/                   Dockerfile.base, hardened docker_runner, AST mutator, saboteur
datasets/                  staging / accepted / rejected bundles + evaluations
backend/main.py            FastAPI read API
frontend/                  React + Vite + Tailwind evidence dashboard
```

## Quick start

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add GEMINI_API_KEY or OPENROUTER_API_KEY

python cli.py ingest   --repo https://github.com/pytest-dev/iniconfig
python cli.py generate --repo https://github.com/pytest-dev/iniconfig --seed 42
python cli.py audit    --task GK-0001
python cli.py evaluate --task GK-0001 --models gemini-2.5-flash
python cli.py inspect  --task GK-0001
```

Every command writes logs and JSON artifacts under `datasets/`. Nothing is simulated: if Docker is
unavailable the pipeline fails loudly instead of inventing a result.

## Status

See [`docs/VERIFICATION.md`](docs/VERIFICATION.md) for the commands that were run and their real
output, and `datasets/accepted` / `datasets/rejected` for certified and rejected bundles.
