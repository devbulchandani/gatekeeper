# Gatekeeper

**A self-hosted, multi-tenant factory for AI coding benchmark tasks.** Gatekeeper ingests a real
Python repository, generates a coding task with three specificity tiers, writes an independent hidden
test suite, and then tries to disprove its own work through four automated gates. Only tasks that
survive are certified.

> **Evidence over claims.** Every result comes from real execution — containers, pytest runs, mutant
> runs. A gate that cannot produce evidence is *inconclusive*, and inconclusive rejects.

**Public landing page · per-account workspaces · API-key auth · sidebar dashboard**

| Landing | Task Factory |
|---|---|
| ![Landing page](docs/assets/landing.png) | ![Task Factory](docs/assets/factory.png) |

| Auditor Inspector | Specificity Curve |
|---|---|
| ![Auditor Inspector](docs/assets/inspector.png) | ![Specificity curve](docs/assets/specificity.png) |

| Portfolio | Campaigns |
|---|---|
| ![Portfolio](docs/assets/portfolio.png) | ![Campaigns](docs/assets/campaigns.png) |

| Sign in | Account & security |
|---|---|
| ![Sign in](docs/assets/login.png) | ![Settings](docs/assets/account.png) |

Full documentation ships with the app at **`#/docs`** (and is linked from the landing page, the
account screen and the sidebar):

![Documentation page](docs/assets/docs.png)

---

## What it does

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
                                       │
                                       ▼
              Harbor 0.25 package: harbor run -a nop (0.0) / -a oracle (1.0)
```

**Innodata AI Hackathon submission (Track 1).** Gatekeeper was submitted on a pinned
`pallets/click` commit (`8.4.2` = `b2e30a175449cfda909ee4fbf4a29a6a071cad53`). Five certified,
substantively different click tasks are exported as Harbor 0.25.x packages under
[`datasets/harbor/`](datasets/harbor/); each was validated with `harbor run -a nop` (reward `0.0`) and
`-a oracle` (reward `1.0`), with the run artifacts committed under
[`datasets/harbor-runs/`](datasets/harbor-runs/). The technical explanation is
[docs/TECHNICAL.md](docs/TECHNICAL.md), the evidence log is [docs/VERIFICATION.md](docs/VERIFICATION.md),
and the submission deck and walkthrough video live in [docs/submission/](docs/submission/).

| Gate | Question it answers | Evidence stored |
|---|---|---|
| **1 · Reference** | Is the task real, and does the reference solve it? | baseline run, do-nothing control, reference run, regression check |
| **2 · Mutation** | Do the tests detect defects in *the new code*? | every mutant, its execution, score vs threshold, survivors |
| **3 · Isolation** | Can the agent reach hidden tests or the reference patch? | saboteur checks per container, uid/network/root-fs probes |
| **4 · Alignment** | Does each assertion follow from its tier specification? | deterministic contradiction checks + judge verdict |

### The 3-tier specificity dial

| Tier | Prompt style | Tests executed |
|---|---|---|
| 1 | Vague feature request | `pytest -m tier1` |
| 2 | Standard engineering spec | `pytest -m "tier1 or tier2"` |
| 3 | Strict spec (signatures, boundaries, error types) | `pytest -m "tier1 or tier2 or tier3"` |

Tests are cumulative and may only enforce behaviour their own tier (or a lower tier) states. The
evaluator runs coding models against all three tiers from clean checkouts and reports a
specificity-sensitivity curve. Two protocols: `single_shot` (complete file contents) and `agent`
(a real `bash` / `write_file` / `finish` loop inside the hardened sandbox).

## Design invariants

- **Clean-room tests.** `core/generator/test_gen.py:generate_tests(client, workspace, task, seed,
  acceptance_criteria)` has no patch or reference parameter; the reference patch never enters that
  call.
- **Diff-scoped mutation.** Mutants come only from AST nodes spanning lines the reference patch adds.
  Unchanged code is never mutated (unit-tested).
- **Hardened sandbox.** Every repository execution runs with `--network none`, read-only root,
  `--cap-drop ALL`, `no-new-privileges`, non-root uid, CPU/memory/PID limits and a wall-clock timeout.
  Agent and grader workspaces are separate; hidden tests exist only as read-only grader mounts.
- **Filesystem as source of truth.** Bundles under `datasets/` (or `datasets/users/<owner>/`) are the
  artifacts; the API and dashboard read them and never invent a number.
- **Per-owner data.** One account = one namespace = one directory tree. Keys are stored as SHA-256
  hashes; rotation invalidates the previous key immediately.

---

## Run it

### Docker (full dashboard, one command)

```bash
git clone https://github.com/devbulchandani/gatekeeper && cd gatekeeper
cp .env.example .env              # add GEMINI_API_KEY and/or OPENROUTER_API_KEY
docker compose up --build         # http://127.0.0.1:8000
```

The factory executes repository code in sibling containers, so compose mounts the host Docker socket.
That is host-level Docker control: run it on a machine you own, keep the port on localhost, and never
expose it to untrusted users.

### pip / pipx (CLI + API)

```bash
pipx install .                    # provides the `gatekeeper` command
export GATEKEEPER_HOME=$HOME/.gatekeeper

gatekeeper ingest   --repo https://github.com/pytest-dev/iniconfig
gatekeeper generate --repo https://github.com/pytest-dev/iniconfig --seed 42
gatekeeper audit    --task GK-0001
gatekeeper evaluate --task GK-0001 --models gemini-2.5-flash
gatekeeper campaign --repo https://github.com/python-humanize/humanize --attempts 3 --target 1
gatekeeper dashboard              # API on :8000
```

The wheel ships the CLI and API. The dashboard is a static build: use the Docker image, or build it
once with `cd frontend && pnpm install && pnpm run build` (the backend serves `frontend/dist`, or the
directory named by `GATEKEEPER_WEB_DIST`).

### Accounts, sessions and API keys

Every account has a password, an HttpOnly session cookie and any number of API keys. Data is scoped
per account under `datasets/users/<owner>/`; the shared example bundles stay at the top of
`datasets/` under the owner name `demo`.

1. **Sign up** with an email and a password (10+ characters). You are signed in immediately.
2. **Sessions** are opaque tokens stored hashed with a 30-day expiry, delivered in an
   `HttpOnly, SameSite=Lax` cookie — no token is readable from JavaScript. Logout deletes the
   server-side session; changing the password revokes every other session.
3. **API keys** are created in **Settings → API keys**, shown once, labelled and revocable
   individually. Use them as `Authorization: Bearer <key>` for the CLI and scripts.
4. **Login throttle**: 10 failed attempts per IP+email per 15 minutes → `429`.
5. `GATEKEEPER_ADMIN_KEY` authenticates as the operator (owner `demo`; lists accounts).
6. `GATEKEEPER_ALLOW_ANONYMOUS=1` resolves a *missing* credential to the shared demo data (local
   demo only, off by default). A presented-but-invalid key is always rejected.

Passwords are hashed with `hashlib.scrypt` (per-account salt); keys with SHA-256. Accounts created
before password login can be upgraded on the server:

```bash
gatekeeper account set-password --email you@example.com
gatekeeper account list
```

```console
$ curl -s -c jar.txt -X POST localhost:8000/api/auth/signup \
       -H 'Content-Type: application/json' \
       -d '{"email":"ada@example.com","password":"a strong password","name":"Ada"}'
{"account":{"owner":"ada", ...}}
$ curl -s -b jar.txt localhost:8000/api/auth/me
{"account":{"email":"ada@example.com", ...}, "counts":{...}, "method":"session"}
```

### CLI reference

| Command | Purpose |
|---|---|
| `ingest --repo URL` | clone, pin commit, build image, record baseline |
| `generate --repo URL --seed N [--owner O]` | task + three tiers + reference patch + hidden suite |
| `audit --task GK-XXXX [--reaudit] [--owner O]` | run the four gates; `--reaudit` moves an audited bundle back to staging |
| `evaluate --task GK-XXXX --models a,b [--protocol agent]` | tier1/2/3 model runs |
| `campaign --repo URL --attempts N --target K` | repeated generate+audit with a per-attempt report |
| `export --task GK-XXXX --format json\|jsonl` | portable record of a certified bundle |
| `dashboard [--port 8000]` | serve API + built dashboard |
| `account list\|create\|set-password\|create-key\|delete` | operator-side account management |
| `inspect --task GK-XXXX` | print stored artifacts |

Exit codes: `0` success/accepted, `1` rejected (the run itself succeeded), `2` operational error.

### Dashboard views

| View | What it shows |
|---|---|
| **Task Factory** | certified/rejected/staging counts, gate chips, mutation score, rejection reasons — and the controls that start work: **New task**, **Audit** on staged bundles, **Evaluate** on certified ones, with live job progress and the real error |
| **Auditor Inspector** | four gate panels with executions, mutant table (`killed_by`), saboteur checks, logs, privileged artifacts behind a warning |
| **Specificity Curve** | per-model pass rate per tier, per-test pass rate, diagnostics, single-shot/agent switch |
| **Portfolio** | mean pass rate per tier across certified tasks, with contributing-task counts |
| **Campaigns** | every attempt, seed, decision, gate chips and recorded operational errors |

The landing page and the docs page are public; the app views require a signed-in account (or the
anonymous demo mode when `GATEKEEPER_ALLOW_ANONYMOUS=1`). Long-running POSTs return `202 {job_id}`
and the UI polls `GET /api/jobs/{id}`; `?sync=true` keeps the blocking form. Development:
`cd frontend && pnpm dev` (proxies `/api` to 8000).

### API

```
GET  /api/health
POST /api/auth/signup                      {email, password, name} → account + HttpOnly session
POST /api/auth/login                       {email, password}
POST /api/auth/logout                      delete the server-side session
GET  /api/auth/me                          account + counts
POST /api/auth/password                    change password (revokes other sessions)
GET  /api/auth/keys                        list API keys
POST /api/auth/keys                        create a key (shown once)
DELETE /api/auth/keys/{id}                 revoke a key
GET  /api/admin/accounts                   operator key only
GET  /api/overview                         counts + task summaries
GET  /api/tasks                            task summaries
GET  /api/tasks/{id}                       task + metadata + audit
GET  /api/tasks/{id}/audit                 audit report
GET  /api/tasks/{id}/tests                 hidden test module
GET  /api/tasks/{id}/patch                 reference patch
GET  /api/tasks/{id}/logs[/{name}]         log index / content
GET  /api/jobs                             recent jobs for the owner
GET  /api/jobs/{job_id}                    status, stage, log tail, result, real error
GET  /api/evaluations/{id}?protocol=…      evaluation + diagnostics
GET  /api/evaluations/aggregate?protocol=… cross-task curve (certified tasks only)
GET  /api/campaigns                        campaign reports
POST /api/tasks/generate                   {repo, seed} → 202 {job_id}
POST /api/tasks/{id}/audit                 run the four gates → 202 {job_id}
POST /api/tasks/{id}/evaluate              {models, tiers, protocol} → 202 {job_id}
```

Task ids are validated against `GK-XXXX` and every file read is constrained to a bundle; no endpoint
accepts a filesystem path.

---

## Configuration

`.env` (see `.env.example`):

| Variable | Meaning |
|---|---|
| `LLM_PROVIDER`, `LLM_MODEL` | task/test generator model (`gemini` or `openrouter`, or `provider:model`) |
| `LLM_REF_MODEL` | optional model for the reference implementation |
| `LLM_JUDGE_MODEL` | Gate 4 judge (defaults to `LLM_MODEL`) |
| `GEMINI_API_KEY`, `OPENROUTER_API_KEY` | provider credentials (never committed) |
| `GATEKEEPER_ADMIN_KEY` | operator key; authenticates as owner `demo` |
| `GATEKEEPER_ALLOW_ANONYMOUS` | `1` lets a missing credential see the shared demo data |
| `GATEKEEPER_COOKIE_SECURE` | `1` adds the `Secure` flag to the session cookie (HTTPS deployments) |
| `GATEKEEPER_HOME` | data root for a pip install (datasets, var, `.work`) |
| `GATEKEEPER_WEB_DIST` | where the built dashboard lives |
| `MUTATION_THRESHOLD` | Gate 2 pass threshold (default `85`) |
| `MUTATION_MAX_MUTANTS` | mutants executed per task (default `12`) |
| `SANDBOX_TIMEOUT_SECONDS` | per-execution wall clock limit (default `900`) |

Provider outages are handled by a bounded model fallback chain; a generation stage fails loudly
rather than emitting a task from a different model silently.

---

## Repository layout

```
cli.py                      ingest | generate | audit | evaluate | campaign | dashboard | inspect
core/llm.py                 Gemini/OpenRouter client: JSON mode, retries, cache, key redaction
core/auth.py                accounts, API keys, per-owner namespaces
core/models.py              Pydantic v2 schemas for every artifact
core/patch.py               unified-diff build/apply/validate + changed-line extraction
core/edit.py                exact find/replace edit protocol
core/alignment.py           deterministic contradiction detector
core/store.py               owner-scoped filesystem task store
core/testing.py             tier markers, pytest plugin injection, module validation
core/repo/                  clone, pin, dependency image, snapshot, baseline, AST summary
core/generator/             task_gen, ref_gen (edits + review), test_gen (clean room)
core/auditor/               gate1..gate4, AST mutator, orchestrator
core/evaluator/             single-shot + agent protocols, diagnostics, aggregate curve
core/campaign.py            multi-seed certification campaigns
sandbox/                    Dockerfile.base, hardened DockerRunner, saboteur
backend/main.py             FastAPI: auth, read API, pipeline endpoints, static dashboard
frontend/                   React + Vite + Tailwind + Recharts (landing, auth, five views)
datasets/                   staging / accepted / rejected / evaluations / campaigns (+ users/)
tests/                      unit + docker integration tests
Dockerfile                  multi-stage build (dashboard + API)
docker-compose.yml          self-hosted stack
```

## Testing and CI

```bash
python -m pytest tests -m "not docker"    # unit tests, no Docker needed
python -m pytest tests -m docker          # sandbox hardening + timeout tests
(cd frontend && pnpm run build)           # type-check + production build
```

CI (`.github/workflows/ci.yml`) runs the unit suite and the frontend build on every push and pull
request.

---

## Evidence

Real bundles live in `datasets/`:

- [`datasets/accepted/GK-0009`](datasets/accepted/GK-0009) — certified: mutation score 100 %
  (11/11), all isolation probes blocked, alignment judge passed.
- [`datasets/rejected`](datasets/rejected) — 15 real rejections with their evidence: reference
  failures, an existing-test regression, mutation scores of 33–75 %, an inconclusive mutation gate,
  and an unsatisfiable test suite caught by the deterministic contradiction check.
- `datasets/evaluations/GK-0009.json` / `.agent.json` — two protocols × two models × three tiers.
- `datasets/campaigns/` — campaign reports, including runs that recorded operational errors instead
  of inventing a decision.

[`docs/VERIFICATION.md`](docs/VERIFICATION.md) records the commands and captured output behind every
number. [`docs/HANDOFF.md`](docs/HANDOFF.md) is the current state and backlog for the next session.

---

## Limitations and security notes

- **The Docker socket is a trust boundary.** The factory needs a Docker daemon to run untrusted
  repository code. Self-host on a machine you control and keep the port on localhost.
- **Anonymous demo mode** (`GATEKEEPER_ALLOW_ANONYMOUS=1`) serves the shared example data to anyone
  who can reach the port. Leave it off in a real deployment.
- **Provider quota bounds throughput.** Generation and evaluation stop with the provider's error
  recorded when quota runs out — never with a fabricated result.
- **The agent protocol is bounded.** 16 actions, 60 s per command; it is not a general-purpose
  autonomous engineer.
- **Mutation operators are a deliberate subset** (comparisons, booleans, arithmetic, condition
  negation, numeric/string constants, return values, statement deletion). A change with no eligible
  node is *inconclusive*, not passed.
- **Gate 4's judge is not proof.** Deterministic checks run first; the judge verdict is recorded
  verbatim, and uncertainty results in rejection.
- **Python only.** Ingestion targets pytest-based Python projects.
