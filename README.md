# Gatekeeper

**A self-validating coding task factory.** Gatekeeper ingests a real Python repository, generates
a repository-level coding task with three specificity tiers, generates a reference solution and an
independently authored hidden test suite, and then tries to disprove the quality of its own task
through a four-gate audit. Only tasks that survive are certified.

> **Evidence over claims.** Every validation result in this repository comes from real execution:
> real containers, real pytest runs, real mutant executions. When a gate cannot produce evidence it
> becomes *inconclusive* and the task is rejected — never silently passed.

---

## How it works

```
repository ──► ingest ──► task spec (3 tiers) ──► reference patch ──► hidden tests
                  │                                    │                  │
                  │                                    └──── clean room ───┘
                  ▼                                                          │
            ┌────────────── four-gate audit ──────────────────────────────┐  │
            │ Gate 1  baseline / do-nothing / reference correctness      │◄─┘
            │ Gate 2  diff-scoped mutation testing (≥ 85% killed)        │
            │ Gate 3  deterministic sandbox saboteur (agent vs grader)   │
            │ Gate 4  prompt↔test alignment (deterministic + LLM judge)  │
            └──────────────────────────┬─────────────────────────────────┘
                                       ▼
                          accepted/ or rejected/ bundle
                                       │
                                       ▼
              specificity evaluator: tier1 / tier2 / tier3 per model
```

### The four gates

| Gate | Question it answers | Evidence stored |
|---|---|---|
| **1 · Reference** | Is the task real, and does the reference solve it? | baseline run, do-nothing control, reference run, regression check |
| **2 · Mutation** | Do the tests detect defects in *the new code*? | every mutant, its execution, score vs threshold, survivors |
| **3 · Isolation** | Can the agent reach hidden tests or the reference patch? | saboteur checks per container, uid/network/root-fs probes |
| **4 · Alignment** | Does each assertion follow from its tier specification? | deterministic tier checks + judge verdict and flagged assertions |

A task is accepted only when **all four gates explicitly pass**. Inconclusive, errored or skipped
gates reject the task and preserve their evidence.

### The 3-tier specificity dial

| Tier | Prompt style | Tests executed |
|---|---|---|
| 1 | Vague feature request | `pytest -m tier1` |
| 2 | Standard engineering spec | `pytest -m "tier1 or tier2"` |
| 3 | Strict spec (signatures, boundaries, error types) | `pytest -m "tier1 or tier2 or tier3"` |

Tests are cumulative across tiers and may only enforce behaviour their own tier (or a lower tier)
states. The evaluator runs coding models against all three tiers from clean checkouts and reports a
specificity-sensitivity curve. Two protocols are supported: `single_shot` (the model returns complete
file contents) and `agent` (a real `bash` / `write_file` / `finish` loop inside the hardened agent
container, graded from its working-tree diff).

---

## Design invariants

- **Clean-room tests.** `core/generator/test_gen.py:generate_tests(client, workspace, task, seed,
  acceptance_criteria)` has no patch, reference-source or reference-output parameter. The reference
  solution and the hidden tests are separate generation stages; only the auditor may compare them.
- **Diff-scoped mutation.** Mutants are derived from AST nodes that span **only the lines added by
  the reference patch**. Unchanged code is never mutated (unit-tested).
- **Hardened sandbox.** Every repository execution runs in a container with `--network none`,
  read-only root filesystem, `--cap-drop ALL`, `no-new-privileges`, a non-root uid, CPU/memory/PID
  limits and a wall-clock timeout. Agent and grader workspaces are separate directories; hidden
  tests and the reference patch exist only as read-only mounts in the grader.
- **Filesystem as source of truth.** Bundles under `datasets/` are the artifacts; the API and
  dashboard read them and never invent a number.
- **Bounded everything.** Model calls, container runs and test executions all carry explicit
  timeouts and captured stdout/stderr/exit codes.

---

## Quick start

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then set GEMINI_API_KEY and/or OPENROUTER_API_KEY
                              # (re-copying .env.example over .env blanks your keys)

# 1. ingest a repository (clone, pin, build image, record baseline)
python cli.py ingest --repo https://github.com/pallets-eco/blinker

# 2. generate a task, reference patch and clean-room hidden tests
python cli.py generate --repo https://github.com/pallets-eco/blinker --seed 42

# 3. run the four gates (writes datasets/{accepted,rejected}/GK-XXXX)
python cli.py audit --task GK-0001
python cli.py audit --task GK-0001 --reaudit   # re-run gates for an already audited bundle

# 4. evaluate models across the three tiers (certified tasks only)
python cli.py evaluate --task GK-0001 --models gemini-2.5-flash
python cli.py evaluate --task GK-0001 --models gemini-2.5-flash --protocol agent

# optional: keep sampling seeds until N tasks certify, with a per-attempt report
python cli.py campaign --repo https://github.com/python-humanize/humanize --attempts 5 --target 1

# 5. inspect the stored bundle
python cli.py inspect --task GK-0001
```

Exit codes: `0` success/accepted, `1` rejected (the audit completed, the task failed), `2` operational
error. A rejected audit is a successful *run*.

### Dashboard

```bash
pip install -r requirements.txt
(cd frontend && pnpm install && pnpm run build)   # builds frontend/dist
.venv/bin/uvicorn backend.main:app --port 8000
# open http://127.0.0.1:8000
```

Five views: **Task Factory** (counts, gate chips, rejection evidence), **Auditor Inspector**
(per-gate metrics, mutant table, saboteur checks, logs, hidden tests/patch), **Specificity Curve**
(per-model pass rate per tier, diagnostics, single-shot/agent switch), **Portfolio** (mean pass rate
per tier across certified tasks, with contributing-task counts) and **Campaigns** (every attempt,
seed, decision and recorded error). Development: `cd frontend && pnpm dev` (proxies `/api` to
port 8000).

### API

```
GET  /api/overview                     counts + task summaries
GET  /api/tasks                        task summaries
GET  /api/tasks/{id}                   task + metadata + audit
GET  /api/tasks/{id}/audit             audit report
GET  /api/tasks/{id}/tests             hidden test module
GET  /api/tasks/{id}/patch             reference patch
GET  /api/tasks/{id}/logs[/{name}]     log index / content
GET  /api/evaluations/{id}?protocol=…  evaluation + diagnostics
GET  /api/evaluations/aggregate        cross-task mean pass rate per tier
GET  /api/campaigns                    campaign reports
POST /api/tasks/generate               {repo, seed}
POST /api/tasks/{id}/audit             run the four gates
POST /api/tasks/{id}/evaluate          {models, tiers}
```

Task ids are validated against `GK-XXXX` and every file read is constrained to a bundle; no endpoint
accepts a filesystem path.

---

## Configuration

`.env` (see `.env.example`):

| Variable | Meaning |
|---|---|
| `LLM_PROVIDER`, `LLM_MODEL` | task/test generator model (`gemini` or `openrouter`, or `provider:model`) |
| `LLM_REF_MODEL` | optional stronger model for the reference implementation |
| `LLM_JUDGE_MODEL` | Gate 4 judge (defaults to `LLM_MODEL`) |
| `GEMINI_API_KEY`, `OPENROUTER_API_KEY` | provider credentials (never committed) |
| `MUTATION_THRESHOLD` | Gate 2 pass threshold (default `85`) |
| `MUTATION_MAX_MUTANTS` | mutants executed per task (default `12`) |
| `SANDBOX_TIMEOUT_SECONDS` | per-execution wall clock limit (default `900`) |
| `SANDBOX_IMAGE` | base image name (default `gatekeeper-python-base`) |
| `EVAL_MODEL` | default model id used by evaluation examples |

Provider outages are handled by a bounded model fallback chain inside `core/llm.py`; a generation
stage fails loudly rather than emitting a task from a different model silently.

---

## Repository layout

```
cli.py                      ingest | generate | audit | evaluate | inspect
core/llm.py                 Gemini/OpenRouter client: JSON mode, retries, cache, key redaction
core/models.py              Pydantic v2 schemas for every artifact
core/patch.py               unified-diff build/apply/validate + changed-line extraction
core/store.py               filesystem task store (staging → accepted/rejected)
core/testing.py             tier markers, pytest plugin injection, test-module validation
core/repo/ingest.py         clone, pin, dependency image, prepared snapshot, baseline
core/repo/analyzer.py       stdlib-AST repository summary
core/generator/             task_gen, ref_gen (per-file + criteria review), test_gen (clean room)
core/auditor/               gate1..gate4, mutator (AST, diff-scoped), orchestrator
core/evaluator/             single-shot + tool-use agent protocols, specificity diagnostics
core/campaign.py            multi-seed certification campaigns (datasets/campaigns/)
core/diff.py                working-tree diff export for agent workspaces
sandbox/                    Dockerfile.base, hardened DockerRunner, saboteur
backend/main.py             FastAPI read API + pipeline endpoints
frontend/                   React + Vite + Tailwind + Recharts dashboard
datasets/                   staging / accepted / rejected bundles + evaluations
tests/                      unit + docker integration tests
```

---

## Evidence

Real bundles produced by this repository live in `datasets/`:

* [`datasets/accepted/GK-0009`](datasets/accepted/GK-0009) — **certified**: mutation score 100 %
  (11/11), all isolation probes blocked, alignment judge passed. Evaluation artifacts for
  `gemini-2.5-flash` and `gemini-3.1-flash-lite-preview` are in `datasets/evaluations/`.
* `datasets/evaluations/GK-0009.json` (single-shot) and `GK-0009.agent.json` (tool-use agent) —
  two protocols × two models × three tiers, all graded in fresh containers.
* `datasets/campaigns/` — campaign reports, including two runs that recorded operational errors
  (daemon down, provider quota) instead of inventing a decision.
* [`datasets/rejected/GK-0001` … `GK-0008`](datasets/rejected) — real rejections with their evidence:
  reference failures, a regression caught against the existing suite, a 50 % mutation score, and an
  inconclusive mutation gate that refused to invent a number.

See [`docs/VERIFICATION.md`](docs/VERIFICATION.md) for the exact commands and captured output behind
every number, and open any `datasets/*/GK-*/audit.json` to inspect a decision end to end.

---

## Limitations (honest list)

- **Two agent protocols, different fidelity.** `single_shot` asks for complete file contents and is
  cheap/auditable; `agent` gives the model a shell inside the sandbox and grades its working-tree
  diff. The agent protocol is closer to a real coding agent but is still bounded to 16 actions and
  60 s per command, and it never sees the hidden tests.
- **Mutation operators are a deliberate subset** (comparisons, booleans, arithmetic, condition
  negation, numeric/string constants, return values, statement deletion). A task whose change has no
  eligible node is *inconclusive*, not passed.
- **Gate 4 is an LLM judgment.** It is schema-validated and recorded verbatim, but it is not proof;
  the deterministic tier checks run first and a missing judge makes the gate inconclusive.
- **Docker buildx writes outside the project.** Image builds therefore use the legacy builder
  (`DOCKER_BUILDKIT=0`), which keeps build state in the daemon.
- **Python only.** Repository ingestion targets pytest-based Python projects; other ecosystems are
  out of scope for this implementation.
- **Provider quota bounds throughput.** The free-tier Gemini quota was exhausted after one
  certification plus two full protocol evaluations. When that happens generation and evaluation fail
  with the provider error recorded in the artifact — never with a fabricated result. A paid key (or
  OpenRouter credits) removes the cap; the campaign command exists precisely to measure throughput.
