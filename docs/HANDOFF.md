# Session handoff — Gatekeeper

_Last updated: 2026-12-06. Written for a fresh agent picking up this repository._

## Snapshot

| | |
|---|---|
| Repo | https://github.com/devbulchandani/gatekeeper (branch `main`, pushed) |
| HEAD | `d46e062 feat(auth): password accounts, server-side sessions, revocable API keys` |
| Local checkout | `/Users/devbulchandani/gatekeeper` |
| Stack | Python 3.11.16, FastAPI, Pydantic v2, Docker 29.2.1, React 18 + Vite + Tailwind + Recharts, pnpm 9.12 |
| Tests | **132 unit + 2 Docker integration** pass; CI (`.github/workflows/ci.yml`) green |
| Bundles | **1 certified** (`GK-0009`), **15 rejected** (`GK-0001…0016` minus 0009), 2 evaluation reports, 3 campaign reports |
| Auth | Password accounts + HttpOnly sessions + revocable API keys; **anonymous disabled** in `.env` |
| Dashboard | `http://127.0.0.1:8000` (landing `#/`, docs `#/docs`, app `#/factory`) |

Read `AGENTS.md` first — it is the spec and its §19 lists every extension not to regress.
Read `docs/VERIFICATION.md` for the commands and captured output behind the numbers.

## How to run

```bash
cd /Users/devbulchandani/gatekeeper
source .venv/bin/activate                       # Python 3.11 venv with deps
python -m pytest tests -m "not docker"          # 132 tests, no Docker needed
python -m pytest tests -m docker                # 2 sandbox tests, needs the daemon

(cd frontend && pnpm install && pnpm run build) # required after any UI change
python cli.py dashboard                         # or: .venv/bin/uvicorn backend.main:app --port 8000
```

CLI is also installed as a console script (`gatekeeper …`). `GATEKEEPER_HOME` controls the data root.

## What is verified (do not re-litigate)

- Real repository ingestion with pinned commits and recorded baselines (iniconfig 96 passed,
  humanize 762, blinker 25).
- Four-gate audits executed in Docker: Gate 1 (baseline / do-nothing / reference / regression),
  Gate 2 (diff-scoped mutants, 100 % on GK-0009, 33–75 % rejections elsewhere), Gate 3 (saboteur in
  agent *and* grader containers), Gate 4 (deterministic contradiction detector + LLM judge).
- Clean-room test generation enforced structurally (the test generator cannot receive the patch).
- Auth: scrypt passwords, hashed 30-day sessions in `HttpOnly; SameSite=Lax` cookies, multiple
  revocable API keys, login throttling, per-owner data under `datasets/users/<owner>/`, operator key,
  operator CLI (`gatekeeper account …`), legacy-key account migration.
- Packaging: wheel builds (48 files incl. `sandbox/Dockerfile.base`), installs in a clean venv
  (`gatekeeper --help` works), `GATEKEEPER_HOME` layout.
- Web: landing page, docs page, three-tab auth, sidebar shell, five evidence views, account/settings,
  error boundary, `Cache-Control: no-store` on HTML.

## Backlog (ranked; each item has an acceptance test)

### P0 — make the dashboard able to start work (currently CLI-only)

The API exposes `POST /api/tasks/generate|{id}/audit|{id}/evaluate`, but **no UI calls them**. Long
runs are synchronous HTTP requests today.

1. Add an in-process job registry (`core/jobs.py`): `submit(callable) -> job_id`, `GET /api/jobs/{id}`
   returning `{status, started_at, finished_at, result, error, log_tail}`, one worker thread,
   bounded concurrency 1.
2. Wrap the three POSTs to submit jobs and return `202 {job_id}` (keep the synchronous variants behind
   `?sync=true` for tests).
3. UI: "New task" panel in Task Factory (repo URL, seed, owner) → job progress → refresh list; "Audit"
   button on staged bundles; "Evaluate" panel on accepted tasks. Show failures verbatim.
   **Acceptance:** from a browser, generate a task for a small repo with an existing image, watch it
   reach `staged`, then audit it, without touching the CLI; a killed job surfaces an error, not a
   spinner forever.

### P0 — get a real specificity signal (n=1 today, curve is flat)

- Run `cli.py campaign --repo <url> --attempts 6 --target 2` on 2–3 repositories with the best current
  generator prompts; keep every rejection.
- Target **≥ 3 certified tasks**, then re-run `evaluate` on each (single_shot at minimum, agent where
  time allows) and check the Portfolio view.
- If the curve stays flat, say so honestly in `docs/VERIFICATION.md` and explain that the tasks were
  too easy for the models, with the evidence.
  **Acceptance:** `datasets/accepted` has ≥ 3 bundles with evaluations; `docs/VERIFICATION.md` has the
  updated table and a stated interpretation (flat or sensitive).

### P1 — repository hygiene and distribution

4. Add `LICENSE` (MIT, matches `pyproject.toml`), `CONTRIBUTING.md`, `CHANGELOG.md` (start at 0.2.0).
5. `gatekeeper export --task GK-XXXX --format jsonl|json` emitting the certified bundle (task spec,
  tiers as prompts, hidden tests, patch, audit summary) into `datasets/exports/`; add a test.
6. Verify the Docker path once: `docker compose build && docker compose up`, image can run
  `gatekeeper --help`, base image builds inside the container (Docker socket passed through), and the
  dashboard loads. Document the result in VERIFICATION (today it is marked **unverified**).

### P2 — hardening and polish

7. Frontend tests (Vitest + Testing Library): auth tabs, 401 redirect, account key creation.
8. Coverage report for `core/` (`pytest-cov`), recorded in VERIFICATION.
9. Rate limiter is in-process only — document or make it file-backed for multi-worker deployments.
10. Session/API-key pruning job (expired sessions are pruned on write; add an explicit sweep + test).
11. Bundle retention: `cli.py prune --keep-last N` or archive rejected bundles.
12. Link `/docs` (OpenAPI) from the docs page; add `openapi_url` to the landing footer.
13. Remove dead `AuthStore.rotate` (kept only for legacy tests).

## Gotchas learned the hard way

1. **`.env` is gitignored but easily overwritten.** Copying `.env.example` over it blanks the LLM key;
   the client now says so explicitly. Never commit `.env`, `var/`, `datasets/users/`.
2. **Docker builds need the legacy builder** (`DOCKER_BUILDKIT=0`) because buildx writes to
   `~/.docker/buildx`, which the agent sandbox denies. `sandbox/docker_runner.py` sets this.
3. **Docker daemon must be running**; the factory fails loudly (`DockerUnavailable`) rather than faking
   evidence.
4. **Gemini free tier is quota-bound and flaky** (429/503). The client retries with backoff and falls
   back across models. OpenRouter has **0 credits** on this account — do not rely on it.
5. **Legacy accounts have no password.** `devbulchandani876@gmail.com` and
   `devbulchandani87@gmail.com` predate password auth. Fix with
   `gatekeeper account set-password --email …`.
6. **Anonymous mode is off** (`GATEKEEPER_ALLOW_ANONYMOUS=0`). Set `1` only for a local demo; an
   invalid/revoked key is still 401.
7. **Rebuild the frontend** after UI edits; HTML is served `no-store`, so a reload always matches the
   current bundle. A React render crash shows the error boundary, not a blank page.
8. **Hooks before returns** in `App.tsx` — the early returns for landing/login/docs sit after all hooks.
   Violating this blanks every app route.
9. **Audited bundles cannot be re-audited** without `--reaudit` (it moves the bundle back to staging).
10. **Owner scoping**: `demo` maps to `datasets/`; any other owner to `datasets/users/<owner>/`. The
    CLI needs `--owner <name>` to operate on a user's tasks.
11. **Two credential paths**: explicit bearer key wins over the session cookie; the browser uses the
    cookie, the CLI uses a key.
12. **Long POSTs are synchronous** today — that is why P0-1 exists. Do not put them behind a proxy
    with a 30 s timeout.
13. **Task ids are atomic** (`os.mkdir` reservation); parallel generation is safe, parallel *ingests*
    of the same repo serialize on a `flock`.
14. **Gate 4 runs even when Gate 1 fails** — this is intentional, it tells you which side is broken.

## Map of the important files

```
cli.py                     ingest | generate | audit | evaluate | campaign | dashboard | account | inspect
core/llm.py                Gemini/OpenRouter client, JSON mode, retries, fallback chain, redaction
core/auth.py               scrypt passwords, sessions, API keys, owners, migration
core/store.py              owner-scoped bundles (staging/accepted/rejected/evaluations/campaigns)
core/generator/            task_gen (3 tiers), ref_gen (edits + review), test_gen (clean room)
core/auditor/              gate1..gate4, mutator.py (diff-scoped AST), orchestrator.py
core/evaluator/            runner.py (single_shot|agent), agent.py, diagnostics.py, aggregate.py
core/alignment.py          deterministic contradiction detector
sandbox/                   Dockerfile.base, docker_runner.py (hardened), saboteur.py
backend/main.py            auth endpoints, read API, pipeline POSTs, static dashboard
frontend/src/              router, session, api, Shell, Landing, Docs, Login, Account, views/*
datasets/                  committed evidence: accepted/, rejected/, evaluations/, campaigns/
tests/                     132 unit tests; docker-marked integration tests
```

## Do not regress (from `AGENTS.md` §19)

Clean-room tests, diff-scoped mutation, gate 3 isolation, deterministic alignment checks, model
fallback chain, key redaction, criteria-driven tests, per-file reference generation with edit
protocol, atomic task ids, re-audit, gate 4 on failure, password sessions + keys, theme/shell, docs
page + error boundary + no-store, package/Docker assets, CI.

## End-of-session protocol

1. `python -m pytest tests -m "not docker"` and `python -m pytest tests -m docker` — both green.
2. `cd frontend && pnpm run build` if any UI changed.
3. Update `docs/VERIFICATION.md` with what you ran and what it printed (no claims without output).
4. Update `AGENTS.md` §19 if you added a capability.
5. Commit with a message that states what was verified; push; confirm the CI run is green
   (`gh run view $(gh run list --limit 1 --json databaseId -q '.[0].databaseId')`).
