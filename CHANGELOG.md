# Changelog

All notable changes to Gatekeeper are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses semantic versioning.

## [Unreleased]

### Added (submission pass)

- **Harbor 0.25.x export**: `gatekeeper harbor-export --task GK-XXXX | --all` writes
  `instruction.md`, `task.toml` (with `base_commit` and license), `environment/Dockerfile`,
  `solution/solve.sh`, `tests/test.sh`, `tests/score.py`, `tests/fail_to_pass.json` and
  `tests/pass_to_pass.json`. Validated with `harbor run -a nop` (0.0) and `-a oracle` (1.0) on
  `pallets/click` packages; evidence in `datasets/harbor-runs/`.
- **Commit pinning**: `cli.py ingest --commit <tag|sha>` (click 8.4.2 =
  `b2e30a175449cfda909ee4fbf4a29a6a071cad53`).
- **Duplicate-title guard** in the task generator.
- `sandbox/Dockerfile.base` and the Harbor environment install `less`, which click's pager tests
  require; the pinned pytest 8 toolchain keeps the verifier identical to the audit environment.
- Submission assets: `docs/TECHNICAL.md`, the deck (`docs/submission/build_deck.py` → PPTX on the
  organizer's baseline + PDF export) and the demo video (`make_narration.py` + `record_demo.py` +
  `build_video.py` → real screencast with Gnani voiceover), plus ready-to-paste form text.

### Added

- **In-dashboard orchestration.** `core/jobs.py` is a bounded, owner-scoped, single-worker job
  registry. `POST /api/tasks/generate`, `POST /api/tasks/{id}/audit` and
  `POST /api/tasks/{id}/evaluate` now answer `202 {job_id}`; `GET /api/jobs/{job_id}` (and
  `GET /api/jobs`) report status, stage, elapsed time, the pipeline log tail and the real error.
  `?sync=true` keeps the blocking behaviour for tests and scripts. The Task Factory view gained a
  **New task** panel, an **Audit** action on staged bundles and an **Evaluate** panel on certified
  ones, so the whole loop runs in a browser.
- **`gatekeeper export --task GK-XXXX --format json|jsonl`** projects a certified bundle (prompts,
  hidden tests, reference patch, audit summary) into `datasets/exports/`. Uncertified bundles are
  refused.
- `LICENSE` (MIT), `CONTRIBUTING.md` and this changelog.
- `GET /api/evaluations/{task_id}` accepts `protocol`, and the evaluate POST forwards it.

### Changed

- The task generator now demands an unambiguous, executable strict specification: no "or similar"
  alternatives, exact mappings instead of open-ended prose.
- The test generator must cover every enumerated value the specification states
  (`@pytest.mark.parametrize`) and assert every explicit tier-3 requirement, which raised the
  mutation-gate yield.
- `_status_of` compares against the requesting owner's store, so a user's certified bundle is no
  longer displayed as staging.

### Fixed

- `core/generator/base.py` used `re.findall` without importing `re`, so any structured-generation
  retry crashed with `NameError` instead of re-prompting the model. Four of six campaign attempts
  were lost to it.

### Security

- Job ids are owner-scoped: another account's job is indistinguishable from a missing one.

## [0.2.0] — 2026-12-06

The first coherent release: a self-hosted, multi-tenant factory with password accounts, per-owner
data, an installable package and CI.

### Added

- Four-gate auditor: baseline/reference validation, diff-scoped AST mutation testing, deterministic
  sandbox saboteur in agent and grader containers, and a prompt-test alignment audit with a
  deterministic contradiction detector plus a recorded LLM judge.
- Three-tier specificity dial (vague / standard / strict) with one cumulative hidden test suite.
- Clean-room test generation: the test generator cannot receive the reference patch by construction.
- Specificity evaluator with `single_shot` and tool-use `agent` protocols, per-run transcripts and
  provider errors excluded from pass rates.
- Certification campaigns (`gatekeeper campaign`) with a machine-readable report per run.
- Dashboard: landing, docs, auth, Task Factory, Auditor Inspector, Specificity Curve, Campaigns,
  Portfolio and Account & security views; charts read only stored evidence.
- Accounts and tenancy: scrypt passwords, hashed 30-day sessions in an `HttpOnly` cookie, multiple
  revocable API keys, login throttling, owner-scoped data, operator CLI.
- Installable package (`gatekeeper` console script), `GATEKEEPER_HOME` data root, multi-stage
  `Dockerfile`, `docker-compose.yml`.
- CI: backend unit tests plus a frontend type-check and production build on every push.

### Fixed

- Reference generation uses an exact find/replace edit protocol after whole-file rewrites produced
  unparseable output; per-file generation avoids truncated multi-file responses.
- Repository ingestion serialises on a per-repository `flock` so parallel runs cannot race the
  prepared snapshot.
- HTML is served `Cache-Control: no-store`; a React error boundary replaces the blank page on a
  render crash.
- Docker image builds use the legacy builder (`DOCKER_BUILDKIT=0`) because buildx writes outside the
  project directory.
