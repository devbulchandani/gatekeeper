# Session handoff — Gatekeeper

_Last updated: 2026-12-06 (second pass). Written for a fresh agent picking up this repository._

## Snapshot

| | |
|---|---|
| Repo | https://github.com/devbulchandani/gatekeeper (branch `main`, pushed) |
| HEAD | `feat(orchestration): in-dashboard jobs, tier-interface check, campaign evidence, export` (this session — see `git log -1`) |
| Local checkout | `/Users/devbulchandani/gatekeeper` |
| Stack | Python 3.11.16, FastAPI, Pydantic v2, Docker 29.2.1, React 18 + Vite + Tailwind + Recharts, pnpm 9.12.1 |
| Tests | **171 unit + 2 Docker integration** pass; CI (`.github/workflows/ci.yml`) green |
| Bundles | **9 certified** (3 humanize: `GK-0009/0021/0023`; 5 shipped click: `GK-0039/0050/0053/0061/0069`; `GK-0068` is a duplicate behaviour kept as evidence), **61 rejected**, 0 staging |
| Harbor | 5 packages in `datasets/harbor/`, each `nop = 0.0` / `oracle = 1.0`; runs in `datasets/harbor-runs/` |
| Evaluations | `single_shot` for all 3 certified tasks (2 models), plus `GK-0009.agent.json`; `GK-0019` was certified then re-audited and rejected — its report is kept as evidence but excluded from the portfolio |
| Campaigns | 6 reports in `datasets/campaigns/` (3 from the first pass, 3 from this pass) |
| Auth | Password accounts + HttpOnly sessions + revocable API keys; **anonymous disabled** in `.env` |
| Dashboard | `http://127.0.0.1:8000` (landing `#/`, docs `#/docs`, app `#/factory`) |

**Hackathon submission:** Innodata AI Hackathon 2026, Track 1. Repository `pallets/click` at tag
`8.4.2` (`b2e30a175449cfda909ee4fbf4a29a6a071cad53`), baseline 1661 passed / 0 failed. Deck and
walkthrough video: `docs/submission/` and the `v0.3.0-hackathon` GitHub release. Read
`docs/TECHNICAL.md` for the design explanation and `docs/VERIFICATION.md` for the evidence.

Read `AGENTS.md` first — it is the spec and its §19 lists every extension not to regress.
Read `docs/VERIFICATION.md` for the commands and captured output behind the numbers.

## How to run

```bash
cd /Users/devbulchandani/gatekeeper
source .venv/bin/activate                       # Python 3.11 venv with deps
python -m pytest tests -m "not docker"          # 160 tests, no Docker needed
python -m pytest tests -m docker                # 2 sandbox tests, needs the daemon

(cd frontend && pnpm install && pnpm run build) # required after any UI change
python cli.py dashboard                         # or: .venv/bin/python cli.py dashboard
```

CLI is also installed as a console script (`gatekeeper …`). `GATEKEEPER_HOME` controls the data root.
The dashboard runs uvicorn **without** `--reload`: restart it after backend changes.

## What is verified (do not re-litigate)

- Real repository ingestion with pinned commits and recorded baselines (iniconfig 96 passed,
  humanize 762, blinker 25).
- Four-gate audits executed in Docker: Gate 1 (baseline / do-nothing / reference / regression),
  Gate 2 (diff-scoped mutants, 100 % on the three certified tasks), Gate 3 (saboteur in agent
  *and* grader containers), Gate 4 (structural checks, deterministic contradiction detector,
  deterministic tier-interface leak check, LLM judge).
- Clean-room test generation enforced structurally (the test generator cannot receive the patch).
- **In-dashboard orchestration**: `core/jobs.py` (bounded, owner-scoped, single worker);
  the three pipeline POSTs answer `202 {job_id}` (`?sync=true` preserved); the Task Factory view
  drives New task → staged → Audit → Evaluate and polls `GET /api/jobs/{id}`. Verified end to end in
  a real Chrome session with no CLI: generate → audit (accepted, 14.7 s) → evaluate (40.7 s).
  Screenshot `docs/assets/factory-orchestration.png`.
- **Specificity campaign**: 3 certified tasks, both models at 100 % on every tier → the portfolio
  curve is **flat**, and `docs/VERIFICATION.md` says why (all three are additive optional arguments
  in one small utility module; two are the same behaviour).
- **Tier-interface leak check**: GK-0019's tier-1 test required the tier-2 keyword `strip`; the
  deterministic check rejects it, GK-0019 was re-audited to `rejected`, and only certified tasks
  contribute to the portfolio aggregate.
- **Export**: `gatekeeper export --task GK-0009 --format json|jsonl` writes
  `datasets/exports/GK-0009.{json,jsonl}`; uncertified bundles are refused.
- **Docker path**: `DOCKER_BUILDKIT=0 docker compose build && docker compose up -d` serves the
  dashboard on 127.0.0.1:8000, `gatekeeper --help` works in the container, the mounted socket is
  usable (`docker info` → 29.2.1) and `sandbox/Dockerfile.base` builds **inside** the container.
- Auth: scrypt passwords, hashed 30-day sessions in `HttpOnly; SameSite=Lax` cookies, multiple
  revocable API keys, login throttling, per-owner data under `datasets/users/<owner>/`, operator key,
  operator CLI (`gatekeeper account …`), legacy-key account migration.
- Packaging: wheel builds, installs in a clean venv, `GATEKEEPER_HOME` layout.
- Web: landing page, docs page, three-tab auth, sidebar shell, five evidence views, account/settings,
  error boundary, `Cache-Control: no-store` on HTML.

## Backlog (ranked; each item has an acceptance test)

### P0 — none open

The two P0 items from the previous handoff are done (in-dashboard orchestration; a real specificity
campaign with ≥ 3 certified bundles and evaluations). The curve is flat and the reason is recorded.

### P1 — research depth

1. **Make hard tasks certifiable.** Every certified task is an additive optional argument; Gate 2
   rejects most changes that touch real branching logic (25–75 %). Options: a controlled
   test-strengthening pass that is still clean-room, or task templates that enumerate behaviour
   exhaustively. Without this, the specificity curve cannot move.
2. **Portfolio diversity.** `GK-0021` and `GK-0023` are the same behaviour ("custom separator").
   The `avoid_titles` hint in `core/generator/task_gen.py` is advisory; the model repeated it.
   Add a deterministic duplicate-title check or pass the rejected/accepted titles more forcibly.
3. **Agent-protocol evaluations for the new tasks** (`--protocol agent` on `GK-0021`/`GK-0023`);
   only `GK-0009` has an agent report so far.

### P2 — hardening and polish

4. Frontend tests (Vitest + Testing Library): auth tabs, 401 redirect, account key creation, job
   polling (queued → running → failed).
5. Coverage report for `core/` (`pytest-cov`), recorded in VERIFICATION.
6. Rate limiter is in-process only — document or make it file-backed for multi-worker deployments.
7. Session/API-key pruning job (expired sessions are pruned on write; add an explicit sweep + test).
8. Bundle retention: `cli.py prune --keep-last N` or archive rejected bundles.
9. Link `/docs` (OpenAPI) from the docs page; add `openapi_url` to the landing footer.
10. Remove dead `AuthStore.rotate` (kept only for legacy tests).

## Gotchas learned the hard way

1. **`.env` is gitignored but easily overwritten.** Copying `.env.example` over it blanks the LLM key;
   the client now says so explicitly. Never commit `.env`, `var/`, `datasets/users/`.
2. **Jobs are in-process.** Restarting the dashboard loses the job registry (the task list is
   unaffected because artifacts are on disk). The registry refuses new work when 100 retained jobs
   are all still active; it never reports a killed job as succeeded.
3. **The dashboard has no `--reload`.** After a backend change, restart it or the old modules answer.
4. **Docker builds need the legacy builder** (`DOCKER_BUILDKIT=0`) because buildx writes to
   `~/.docker/buildx`, which the agent sandbox denies. `sandbox/docker_runner.py` sets this; do the
   same for `docker compose build`.
5. **`pnpm` is pinned** (`frontend/package.json` → `packageManager: pnpm@9.12.1`). Without the pin,
   corepack fetches pnpm 10 inside Docker, which refuses esbuild's install script and fails the build.
6. **Debian's `docker.io` has no client.** The base image ships `dockerd`, `docker-proxy` and
   `docker-init` only; the Dockerfile copies `/usr/local/bin/docker` from `docker:cli` so the
   mounted socket is usable.
7. **Docker daemon must be running**; the factory fails loudly (`DockerUnavailable`) rather than
   faking evidence.
8. **Gemini free tier is quota-bound and flaky** (429/503). The client retries with backoff and falls
   back across models. OpenRouter has **0 credits** on this account — do not rely on it.
9. **Legacy accounts have no password.** `devbulchandani876@gmail.com` and
   `devbulchandani87@gmail.com` predate password auth. Fix with
   `gatekeeper account set-password --email …`.
10. **Anonymous mode is off** (`GATEKEEPER_ALLOW_ANONYMOUS=0`). Set `1` only for a local demo; an
    invalid/revoked key is still 401.
11. **Rebuild the frontend** after UI edits; HTML is served `no-store`. A React render crash shows the
    error boundary, not a blank page.
12. **Hooks before returns** in `App.tsx` — the early returns for landing/login/docs sit after all
    hooks. Violating this blanks every app route.
13. **Audited bundles cannot be re-audited** without `--reaudit` (it moves the bundle back to staging).
    A re-audit can change the decision — that is how `GK-0019` became rejected.
14. **Owner scoping**: `demo` maps to `datasets/`; any other owner to `datasets/users/<owner>/`. The
    CLI needs `--owner <name>` to operate on a user's tasks. The browser test account
    (`browser@gk.local`) has its own namespace under `datasets/users/browser/` (gitignored).
15. **Two credential paths**: explicit bearer key wins over the session cookie; the browser uses the
    cookie, the CLI uses a key.
16. **Task ids are atomic** (`os.mkdir` reservation); parallel generation is safe, parallel *ingests*
    of the same repo serialize on a `flock`.
17. **Gate 4 runs even when Gate 1 fails** — this is intentional, it tells you which side is broken.
18. **The tier-leak check needs the starter source.** `run_gate4(..., starter_text=…)` receives the
    target files from `ws.prepared_dir`; keywords already present there are exempt. A new caller of
    `run_gate4` that omits `starter_text` will over-flag existing public parameters (the unit tests
    cover both directions).
19. **Evaluations of rejected tasks stay on disk but never enter the portfolio.** Keep the report as
    evidence; the aggregator filters to `store.accepted_dir`.
20. **Harbor on this host needs a writable HOME and an explicit DOCKER_CONFIG**: the CLI writes
    `~/.cache/harbor` (blocked outside the workspace) and must find the Compose plugin. Run it as
    `HOME=/tmp/harborhome DOCKER_CONFIG=$HOME/.docker DOCKER_BUILDKIT=0 harbor run …`, with a Python
    3.12 venv (Harbor 0.25 requires ≥ 3.12).
21. **The Harbor image pins pytest 8.x on purpose.** click's own extras pull pytest 9, whose new
    deprecation warnings are errors under click's config and turn collection into a failure; the
    audit environment ran pytest 8.4.2.
22. **`less` is required by click's pager tests.** It is installed in `sandbox/Dockerfile.base` and in
    the exported Harbor Dockerfile; without it the 8.4.2 baseline has 24 failures.
23. **Candidate modules already used by a task are filtered out** of the task generator's list
    (`filter_covered_candidates`) so variation is behavioural; `GK-0068` (a renamed duplicate of
    `GK-0053`) is why that guard exists.

## Map of the important files

```
cli.py                     ingest | generate | audit | evaluate | campaign | export | dashboard | account | inspect
core/jobs.py               bounded single-worker job registry (status, log tail, errors)
core/export.py             certified-bundle projection (json / jsonl)
core/llm.py                Gemini/OpenRouter client, JSON mode, retries, fallback chain, redaction
core/auth.py               scrypt passwords, sessions, API keys, owners, migration
core/store.py              owner-scoped bundles (staging/accepted/rejected/evaluations/campaigns/exports)
core/generator/            task_gen (3 tiers, unambiguous strict spec), ref_gen (edits + review),
                           test_gen (clean room, parametrised coverage of enumerated values)
core/auditor/              gate1..gate4, mutator.py (diff-scoped AST), orchestrator.py
core/alignment.py          contradiction detector + tier-interface leak detector
core/evaluator/            runner.py (single_shot|agent), agent.py, diagnostics.py, aggregate.py
sandbox/                   Dockerfile.base, docker_runner.py (hardened), saboteur.py
backend/main.py            auth endpoints, read API, job-submitting pipeline POSTs, static dashboard
frontend/src/              router, session, api, hooks (useJob), Shell, Landing, Docs, Login, Account, views/*
datasets/                  committed evidence: accepted/, rejected/, evaluations/, campaigns/, exports/
tests/                     160 unit tests; docker-marked integration tests
```

## Submission artifacts (deck + video)

Both deliverables are generated from repository data — no figure in either is typed by hand.

| Artifact | Built by | What it is |
|---|---|---|
| `docs/submission/gatekeeper-deck.pptx` | `build_deck.py` + `deck_content.py` + `deck_facts.py` | 11 slides on the organizer's baseline: chrome, header picture, stripe and layout untouched; the body of slides 2–10 is an HTML infographic rendered at 200 dpi and placed at the body rectangle |
| `docs/submission/gatekeeper-deck.pdf` | `build_deck.py` (Keynote export) | 11 pages, 720 × 405 pt = 10 × 5.625 in |
| `docs/submission/gatekeeper-demo.mp4` | `make_narration.py` + `record_demo.py` + `build_video.py` | 3:31, 1920×1080, H.264/AAC, Gnani voiceover over real footage |

```bash
./.venv/bin/python docs/submission/build_deck.py       # bodies -> pptx -> Keynote pdf -> var/deck/pdf-pages
./.venv/bin/python docs/submission/make_narration.py    # Gnani TTS (GNANI_API_KEY in .env)
/tmp/harborvenv312/bin/python docs/submission/record_demo.py --out var/video/screencast --seconds 200
./.venv/bin/python docs/submission/build_video.py       # cards + segments + concat -> mp4 + srt
```

Gotchas that cost time, so they are written down:

- **Every number comes from `collect_facts()`** (`deck_facts.py`), which reads `datasets/`. Re-run both
  builders after a new bundle, otherwise the deck and the narration drift from the store.
- The deck body canvas is **1864 × 772 px = 9.32 × 3.86 in at 200 dpi**, placed at
  `(0.34, 1.46)`; the header band ends at 0.60 in, the stripe starts at 5.48 in. Titles stay live text
  (League Spartan Medium, 18 pt) at their measured positions.
- `build_deck.py` **measures** every body in Chrome (`--dump-dom` plus a metrics probe) and reports the
  deepest element; treat any non-zero `clipped` value as a build failure.
- The PDF is a real Keynote export of the finished PPTX. Apple Events to Keynote are blocked under the
  DSH file sandbox (`osascript` returns `-10004`); run with full disk access, and `open -a Keynote`
  first because Keynote quits after a scripted export (`-600` otherwise).
- `chrome --headless --screenshot` returns a **blank** PNG for windows shorter than ~200 px; the cover
  badge is rendered at 240 px and cropped to 104 px.
- `record_demo.py` needs `websockets` — `/tmp/harborvenv312/bin/python` has it. Chrome must be on
  `127.0.0.1:9223`, and the dashboard session is the operator API key in `localStorage`
  (`gatekeeper.apiKey`). Clicking "Sign out" clears that key; re-set it and reload.
- The screencast only emits a frame when the screen changes, so idle waiting is a gap in the
  timestamps. `build_video.py` clamps gaps to 0.25 s (that is the jump-cut) and then retimes the cut
  list to the narration length, so audio and picture cannot drift.

## Do not regress (from `AGENTS.md` §19)

Clean-room tests, diff-scoped mutation, gate 3 isolation, deterministic alignment checks (including
the tier-interface leak check), model fallback chain, key redaction, criteria-driven tests, per-file
reference generation with edit protocol, atomic task ids, re-audit, gate 4 on failure, password
sessions + keys, theme/shell, docs page + error boundary + no-store, package/Docker assets, CI,
in-dashboard jobs, bundle export, certified-only portfolio aggregation.

## End-of-session protocol

1. `python -m pytest tests -m "not docker"` and `python -m pytest tests -m docker` — both green.
2. `cd frontend && pnpm run build` if any UI changed.
3. Update `docs/VERIFICATION.md` with what you ran and what it printed (no claims without output).
4. Update `AGENTS.md` §19 if you added a capability.
5. Commit with a message that states what was verified; push; confirm the CI run is green
   (`gh run view $(gh run list --limit 1 --json databaseId -q '.[0].databaseId')`).
