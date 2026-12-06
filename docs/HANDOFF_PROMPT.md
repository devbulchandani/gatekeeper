# Handoff prompt (paste this into a new session)

> Work on **Gatekeeper** at `/Users/devbulchandani/gatekeeper` (GitHub:
> `devbulchandani/gatekeeper`, branch `main`). It is a self-hosted, multi-tenant factory that
> generates AI coding benchmark tasks and certifies them through four executed gates (reference,
> mutation, sandbox isolation, prompt/test alignment). Read `AGENTS.md` first — it is the spec and
> §19 lists extensions that must not regress — then `docs/HANDOFF.md` for exact state, commands and
> gotchas, and `docs/VERIFICATION.md` for the evidence behind every number.
>
> **Current state:** HEAD `d46e062`; 1 certified task (`GK-0009`) and 15 rejected bundles; 132 unit +
> 2 Docker tests pass; CI green; password auth + HttpOnly sessions + revocable API keys; dashboard at
> `http://127.0.0.1:8000` (landing `#/`, docs `#/docs`, app `#/factory`). The cache of bundles lives
> in `datasets/`; per-user data in `datasets/users/<owner>/`; do not touch `.env`, `var/`,
> `datasets/users/` in commits.
>
> **Your objective, in order:**
>
> 1. **In-dashboard orchestration (P0).** The API already has `POST /api/tasks/generate`,
>    `POST /api/tasks/{id}/audit`, `POST /api/tasks/{id}/evaluate`, but no UI calls them and they run
>    synchronously. Add `core/jobs.py` (bounded single-worker job registry), `GET /api/jobs/{id}`,
>    make those POSTs submit jobs and return `202 {job_id}` (keep `?sync=true` for tests), and wire
>    the Task Factory (New task → progress → refresh), staged tasks (Audit) and accepted tasks
>    (Evaluate) to them. Acceptance: the whole loop works from a browser with no CLI; failures show
>    the real error.
> 2. **Get a real specificity signal (P0).** Run `cli.py campaign --repo <url> --attempts 6
>    --target 2` on 2–3 repositories until `datasets/accepted` has ≥ 3 bundles, evaluate each
>    (`--protocol single_shot`, then `agent` if time allows), and update the Portfolio view and
>    `docs/VERIFICATION.md` with the honest interpretation — flat or sensitive.
> 3. **Distribution polish (P1).** Add `LICENSE` (MIT), `CONTRIBUTING.md`, `CHANGELOG.md`; implement
>    `gatekeeper export --task GK-XXXX --format jsonl` (with a test); verify the Docker path once
>    (`docker compose build && up`) and record the result.
>
> **Constraints:** Python 3.11+, Pydantic v2, filesystem as source of truth — no Postgres/Redis/Celery/
> ORM. Every subprocess needs a timeout and captured output. Never fabricate a validation result:
> inconclusive means not passed, and every decision must leave stored evidence.
>
> **Gotchas:** image builds need `DOCKER_BUILDKIT=0` (already handled) and a running Docker daemon;
> Gemini free tier is quota-bound/503-prone and OpenRouter has no credits; `.env` is easy to blank by
> copying `.env.example`; legacy accounts (`devbulchandani876@gmail.com`, `devbulchandani87@gmail.com`)
> have no password — set one with `gatekeeper account set-password --email …`; anonymous mode is off;
> rebuild the frontend after UI edits (`cd frontend && pnpm run build`); hooks must run before the
> early returns in `App.tsx`; audited bundles need `--reaudit`.
>
> **Finish by:** running `python -m pytest tests -m "not docker"` and `python -m pytest tests -m docker`,
> rebuilding the frontend, updating `docs/VERIFICATION.md` with the commands and their real output,
> updating `AGENTS.md` §19 for any new capability, committing with a message that states what was
> verified, pushing, and confirming CI is green
> (`gh run view $(gh run list --limit 1 --json databaseId -q '.[0].databaseId')`).
