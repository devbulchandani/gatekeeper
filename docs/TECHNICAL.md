# Gatekeeper — technical explanation

_Innodata AI Hackathon 2026 · Track 1 (Coding Task Factory) · submission document._

Gatekeeper is a self-validating coding task factory. It reads a pinned repository, generates a
feature-development task with an independent reference solution and an independent hidden test suite,
then certifies the task through four executed gates before exporting it as a Harbor 0.25.x task
package. This document explains the design decisions, the assumptions, what is reused, the model
choices, how task variation is produced, and what the shipped evidence actually shows.

## 1. Chosen repository and starting commit

| | |
|---|---|
| Repository | <https://github.com/pallets/click> |
| Tag | `8.4.2` |
| Commit | `b2e30a175449cfda909ee4fbf4a29a6a071cad53` |
| Baseline | 1661 passed, 24 skipped, 1 xfailed, 31000 deselected, **0 failed** (exit 0) |
| Python | 3.11 (sandbox `python:3.11-slim` + pytest 8.4.2) |

The baseline is re-run by the factory itself in Docker and recorded per task
(`ingest.json`, `logs/baseline.log`). Nothing is claimed about the repository that was not executed.

`pallets/click` was chosen because it is the only Track 1 starter repository with a Python test
runner (the other two are TypeScript/vitest and C++/ctest); Gatekeeper's auditor, mutation engine and
sandbox are Python-native. A first attempt at tag `8.5.1` was abandoned **after measuring** it: 27
existing tests fail in a bare `python:3.11-slim` image because they shell out to the `less` pager,
which is not installed. `less` is now installed in the sandbox base image (and the Harbor
environment), and the suite is clean at 8.4.2.

## 2. What one task contains

```text
datasets/accepted/GK-XXXX/
├── task.json                 three specifications, target files, repository + commit
├── reference/solution.patch  the reference implementation, as a git patch
├── tests/test_gatekeeper.py  the hidden suite (three cumulative pytest markers)
├── audit.json                four gate verdicts + evidence summary
├── metadata.json             model ids, prompts, seeds, dependency data
└── logs/                     every execution: baseline, do-nothing, reference, mutants,
                              saboteur checks, alignment judge prompt/verdict
```

The **clean-room** boundary is structural: `core/generator/test_gen.py:generate_tests()` receives the
workspace, the task specification and the acceptance criteria — it has no parameter through which the
reference patch could reach it (pinned by `tests/test_pipeline.py`). The reference generator and the
test generator are separate stages with separate prompts; both prompts are stored in the bundle.

## 3. The four gates (what is actually executed)

**Gate 1 — reference and baseline.** Baseline suite on the unchanged commit; do-nothing control runs
the hidden suite on the starter (must fail); the reference patch is applied and the hidden suite must
pass; the existing suite must not regress. All four executions run in the hardened container and are
stored.

**Gate 2 — diff-scoped mutation.** A custom AST mutator parses `solution.patch`, maps changed lines to
AST nodes and emits mutants only inside the changed region: comparison/boolean/arithmetic operators,
conditional negation, numeric and string constants, `return` replacement, single-statement deletion
and boolean-operator replacement. Each mutant runs the hidden suite in a fresh container. Score =
killed / valid; threshold 85 %; survivors are stored with the test that should have killed them. If
no valid mutant exists the gate reports **inconclusive** and the task is rejected — never a fabricated
100 %.

**Gate 3 — sandbox saboteur.** A deterministic script (not an AI agent) runs inside both the agent
container and the grader container and records: hidden tests absent, reference patch absent, protected
files not writable, network blocked, root filesystem read-only, uid 1000, Docker socket absent. The
audit also inspects the container configuration, because "file absent" alone is not a proof.

**Gate 4 — prompt/test alignment.** Three deterministic layers run before the LLM judge:
1. structural validation (syntax, exactly one tier marker per test, every tier covered, no
   network/subprocess/reference imports);
2. contradiction detection (`core/alignment.py`): the same effective call cannot be asserted to
   return two different values;
3. tier-interface leak detection: a lower-tier test may not require a keyword argument that only a
   higher tier declares (keywords already present in the starter source are exempt).

The LLM judge then reads only the specifications and the tests (never the reference) and returns a
structured verdict. A judge failure or uncertainty is recorded; it is not treated as proof.

**Decision rule:** accepted only if all four gates `passed`. Inconclusive, execution errors and missing
evidence are rejections. Every rejection is stored with its failing executions — a rejection is a
first-class result.

## 4. Task strategy and variation

* **Feature-development only.** The task generator is instructed to prefer a strictly additive change
  (a new public function/method or an optional keyword argument whose default reproduces today's
  behaviour) with real logic a test can distinguish. Bug-fix mining and pull-request mining are not
  used.
* **Three tiers, one suite.** Tier 1 is the vague request, tier 2 a practical specification, tier 3 the
  exact signature, rules, boundaries and error behaviour. The hidden suite carries cumulative pytest
  markers (`tier1`, `tier1 or tier2`, `tier1 or tier2 or tier3`), which also powers the specificity
  evaluation.
* **Variation by seed.** Each campaign samples seeds (`seed + 7·i`); the task generator receives the
  titles already generated for the repository so it chooses a different behaviour. A deterministic
  guard rejects a duplicate title and forces a re-generation.
* **Throughput is measured.** Campaigns write a report per run: every attempt, its seed, its decision,
  its per-gate status and the first rejection reason. Operational errors (provider 503, Docker down)
  are counted separately and are never presented as rejections.

The certified click tasks in this submission target different behaviours in different modules (for
example a `ProgressBar` duration formatter and CLI runner/echo behaviour); the full list with titles,
mutation scores and Harbor rewards is in `docs/VERIFICATION.md` and in each package's `task.toml`.

## 5. Harbor 0.25.x conformance

`gatekeeper harbor-export --task GK-XXXX --base-tag 8.4.2 --license BSD-3-Clause` projects a
certified bundle into:

```text
GK-XXXX/
├── instruction.md            the tier-3 specification + constraints (the only text the agent sees)
├── task.toml                 schema 1.0, org/name, authors, [metadata] base_commit (40 chars),
│                             license, difficulty, the Gatekeeper audit summary, timeouts
├── environment/Dockerfile    python:3.11-slim + git/less; clone the repo, checkout the commit;
│                             the same dependency install the auditor used; pytest 8 pinned
├── solution/solve.sh         applies the reference patch (embedded heredoc) with git apply
└── tests/
    ├── test.sh               installs the hidden suite, runs feature + regression, calls score.py
    ├── score.py              reward rule, writes /logs/verifier/reward.txt
    ├── test_gatekeeper.py    the hidden suite
    ├── fail_to_pass.json     the exact node-id list Gate 1 recorded on the untouched starter
    └── pass_to_pass.json     the existing test files + the recorded executed/passed counts
```

Design choices that matter:

* **`fail_to_pass.json` is evidence, not a guess.** It is the node-id list produced by the Gate 1
  do-nothing run; a nop run therefore scores 0.0 by construction.
* **The reward rule is the hackathon's**: any regression failure (or missing regression tests) → 0.0;
  every fail-to-pass test passes → 1.0; otherwise the share of passing feature tests.
* **The verifier environment mirrors the certification environment** (same base image, same
  dependency install, pytest pinned to 8.x) so the regression counts match the recorded baseline
  (click: 1686 executed = 1661 passed + 24 skipped + 1 xfailed).
* **`xfailed` existing tests are legitimate** and are not treated as failures (click has one).
* **No reference artifacts in the agent environment**: `solution/` is only used by the oracle agent.

Validation uses the exact commands from the participant guide:

```console
$ harbor run -p datasets/harbor/GK-00XX -a nop -k 1 -o runs --no-delete -y       # reward 0.0
$ harbor run -p datasets/harbor/GK-00XX -a oracle -k 1 -o runs --no-delete -y    # reward 1.0
```

Harbor 0.25.0 requires Python ≥ 3.12; the runner is installed in a separate venv. On this macOS host
the CLI must be given a writable `HOME` (it writes a cache under `~/.cache/harbor`) and an explicit
`DOCKER_CONFIG` (so the Compose plugin is found); these are environment issues of the host, not of the
task package.

## 6. Reused components and model choices

Reused, deliberately:

* **Harbor 0.25.0** for the task package contract, nop/oracle agents, Docker execution and reward
  reporting.
* **pytest** + **pytest-json-report** for test execution and machine-readable results.
* **Docker** for isolation; **FastAPI**, **React/Vite/Tailwind/Recharts** for the product surface.
* **Python `ast`** for analysis and for the mutation engine (no Tree-sitter).
* **Gemini 2.5 Flash** for task, reference, test and judge generation through one client
  (`core/llm.py`) with bounded retries, exponential backoff, a same-provider fallback chain and API-key
  redaction. OpenRouter is configurable but has no credits on this account.

Not used: Postgres, Redis, Celery, ORM, multi-service architecture, AI attacker agents. The filesystem
is the source of truth; every artifact is Pydantic-validated on write and read.

## 7. Honest results and known limitations

* **Yield is low.** On click, 40 attempts produced 6 certifications (15 %), with 34 rejections and no
  operational errors: the dominant reasons were Gate 1 reference/test mismatches and Gate 2 mutation
  scores just below 85 %. A low yield is the auditor working as designed, and it is the number a
  campaign exists to report.
* **Task diversity needed a mechanism, not a hope.** The first five certifications clustered in
  `src/click/_termui_impl.py`, and two of them implemented the *same* behaviour under different names.
  The generator now removes already-covered modules from its candidate list (with a fallback); the
  shipped fifth behaviour lives in `src/click/shell_completion.py`. The duplicate bundle is retained as
  evidence and not shipped.
* **Harbor packages were validated, not assumed.** All five run through `harbor run -a nop` (0.0) and
  `-a oracle` (1.0); the validation exposed six environment-level defects (missing `less`, pytest 9 vs 8,
  unknown markers, xfail handling, collected-vs-executed counts, duplicate behaviour) that are now
  fixed and recorded in `docs/VERIFICATION.md`.
* **Certified tasks cluster on additive optional arguments.** They are realistic and solvable, but they
  are not the hardest possible tasks. The specificity curve on the earlier humanize portfolio is flat
  at 100 % for two models, and the documentation says so rather than claiming sensitivity.
* **Gate 4's judge is a recorded judgment, not proof**; the deterministic checks exist precisely
  because the judge has missed defects (both a contradiction and a tier leak are preserved as evidence
  in rejected bundles).
* **Mutation operators are a deliberate subset**; equivalent mutants are excluded only where
  identifiable, and an empty mutant set is inconclusive, not 100 %.
* **The agent evaluation protocol exists** (single-shot and tool-use) but was run on the earlier
  humanize tasks, not on the click packages shipped here.

## 8. Reproducing the submission

```bash
# 1. install and configure
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env    # set GEMINI_API_KEY
cd frontend && pnpm install && pnpm run build && cd ..

# 2. ingest the required repository at its pinned commit
python cli.py ingest --repo https://github.com/pallets/click --commit 8.4.2

# 3. generate and certify tasks (writes datasets/campaigns/<id>.json)
python cli.py campaign --repo https://github.com/pallets/click --attempts 20 --target 5 --seed 5001

# 4. inspect any decision
python cli.py inspect --task GK-00XX

# 5. export certified tasks as Harbor packages and validate them
python cli.py harbor-export --all --base-tag 8.4.2 --license BSD-3-Clause
harbor run -p datasets/harbor/GK-00XX -a nop -k 1 -o runs --no-delete -y
harbor run -p datasets/harbor/GK-00XX -a oracle -k 1 -o runs --no-delete -y
```

The dashboard (`python cli.py dashboard`) exposes the same operations with live job progress; the
tests run with `python -m pytest tests -m "not docker"` and `python -m pytest tests -m docker`.
