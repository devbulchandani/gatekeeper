# Verification log

Every claim below is backed by a command that was actually executed on this machine, and by the
artifacts it produced in `datasets/`. Nothing in this file is simulated.

**Environment**: macOS (Apple silicon), Docker 29.2.1, Python 3.11.16 (repo venv), base image
`gatekeeper-python-base` (python:3.11-slim + pytest 8 + pytest-json-report), Node 26.7.0,
pnpm 9.12.1. Generation models: `gemini-2.5-flash` for task/tests and Gate 4 judge; the reference
model is configurable (`LLM_REF_MODEL`).

---

## Milestone 0 — repository initialisation

```console
$ gh auth status
github.com
  ✓ Logged in to github.com account devbulchandani (keyring)
  - Token scopes: 'gist', 'read:org', 'repo', 'workflow'

$ gh repo create gatekeeper --public --source=. --remote=origin --push \
      --description "Gatekeeper: Self-Validating Coding Task Factory"
https://github.com/devbulchandani/gatekeeper
```

Repository: <https://github.com/devbulchandani/gatekeeper>. Commits are pushed after every verified
milestone.

---

## Milestone 1 — sandbox and ingestion

```console
$ python cli.py ingest --repo https://github.com/pytest-dev/iniconfig
repository : https://github.com/pytest-dev/iniconfig
commit     : 9ca67e309af254ff7b6ff0622fb4b1cd9d227551
image      : gatekeeper-repo-pytest-dev__iniconfig-9ca67e30
analysis   : 7 python files, 1147 LOC, 85 functions, 2 test files
baseline   : 96 passed, 0 failed, 0 errors, 0 skipped (exit 0) in 2.875s
```

```console
$ python cli.py ingest --repo https://github.com/pallets-eco/blinker
commit     : c3364059663df1ddce32799d6b1922af89a345f6
baseline   : 25 passed, 0 failed, 0 errors, 0 skipped (exit 0) in 0.944s

$ python cli.py ingest --repo https://github.com/python-humanize/humanize
commit     : 8faaddc54607624e0acf3bce59f85b400969db24
baseline   : 762 passed, 0 failed, 0 errors, 0 skipped, 146 skipped (exit 0) in 8.222s
```

The baseline run is executed inside the hardened container described below and its output is parsed
from `pytest-json-report`, so the pass/fail counts come from pytest itself.

### Container hardening (asserted by tests, not prose)

`tests/test_sandbox.py::test_container_is_hardened_and_root_filesystem_is_read_only` runs a container
and checks, from inside, that:

* `uid 1000` (non-root),
* `ROOT_READ_ONLY` — writing to `/opt` on the container root filesystem is denied,
* `NETWORK_BLOCKED` — `socket.create_connection(("1.1.1.1", 53))` fails,
* the docker argv contains `--network none --cap-drop ALL --security-opt no-new-privileges
  --user 1000:1000 --read-only`.

Both docker integration tests pass:

```console
$ python -m pytest tests -m docker -q
..                                                                       [100%]
```

### Concurrency (found by running two audits at once)

Running two generation/audit flows against the same repository in parallel produced a random
`FileNotFoundError: 'RELEASING.md'` inside an audit: one process re-ingested and re-snapshotted
`prepared/` while the other was copying it. `core/repo/ingest.py` now takes a `flock` on
`<workbench>/.lock` around ingestion and snapshot rebuilds, and `tests/test_repo_lock.py` asserts the
serialisation with two real processes. Sequential runs were never affected — this only shaped up
under parallel load.

### Reference generation: edit protocol (found by a real failure)

Generating from `pallets-eco/blinker` failed twice with
`file src/blinker/base.py does not parse: closing parenthesis '}' does not match opening parenthesis '('`
at line 435 and then 456. The model was returning the complete ~600-line file as one JSON string and
corrupting it while rewriting. `core/generator/ref_gen.py` now defaults to an **exact find/replace
protocol**: the model returns small edits, each `find` must occur exactly once, edits are applied in
order, and the result must parse before it is accepted. Whole-file generation remains as a fallback,
and its retry prompt now shows the failing region with line numbers (decoded from the JSON) instead
of a blind prefix of the response. Tests: `tests/test_edit.py`.

A note on image builds: Docker's buildx writes activity files to `~/.docker/buildx`, outside this
project directory, which the agent's file sandbox denies. `sandbox/docker_runner.py` therefore builds
images with `DOCKER_BUILDKIT=0` (legacy builder), keeping build state inside the daemon.

---

## Milestone 2 — generation

```console
$ python cli.py generate --repo https://github.com/pytest-dev/iniconfig --seed 42
task   : GK-0001 — Add case-insensitive key lookup option via case_sensitive parameter in IniConfig.parse
targets: src/iniconfig/__init__.py, src/iniconfig/_parse.py
patch  : datasets/staging/GK-0001/reference/solution.patch
tests  : datasets/staging/GK-0001/tests/test_gatekeeper.py
```

The clean-room boundary is structural: `core/generator/test_gen.py:generate_tests(client, workspace,
task, seed, acceptance_criteria)` has no patch or reference parameter, and
`tests/test_pipeline.py::test_clean_room_signature_has_no_patch_parameter` pins that signature. The
reference patch is generated first and never passed into the test generator; prompts for both stages
are stored under `datasets/*/GK-*/logs/prompts/` for inspection.

Generated test modules are validated deterministically before any judge sees them
(`core/testing.py`): syntax, one tier marker per test, at least one test per tier, no network imports,
no reference-artifact references.

---

## Milestone 3 — four-gate audit

Every audit below ran real containers: Gate 1 executed the repository suite, the do-nothing control
and the reference solution; Gate 2 executed individual mutants; Gate 3 executed the saboteur in both
the agent and grader container.

| Task | Repository | Title | Decision | G1 | G2 | G3 | G4 | Failure evidence |
|---|---|---|---|---|---|---|---|---|
| GK-0009 | python-humanize/humanize | Add a custom conjunction option to natural_list | accepted | pass | pass 100% | pass | pass |  |
| GK-0001 | pytest-dev/iniconfig | Add case-insensitive key lookup option via case_sensitive  | rejected | fail | inco | pass | pass | gate1_reference failed: reference solution does not pass the hidden tests: 5 passed, 1 failed, 0 errors, 0 skipped (exit 1); gate2_mutation inconclusi |
| GK-0002 | pytest-dev/iniconfig | Add case-insensitive key and section lookup support to Ini | rejected | fail | inco | pass | inco | gate1_reference failed: reference solution does not pass the hidden tests: 2 passed, 4 failed, 0 errors, 0 skipped (exit 1); gate2_mutation inconclusi |
| GK-0003 | pytest-dev/iniconfig | Add a keys() method to SectionWrapper and IniConfig | rejected | pass | inco | pass | inco | gate2_mutation inconclusive: no valid mutants could be generated from the changed lines; gate4_alignment inconclusive: not run: alignment audit only r |
| GK-0004 | pytest-dev/iniconfig | Add case-insensitive key lookup option via case_sensitive  | rejected | fail | inco | pass | inco | gate1_reference failed: reference solution does not pass the hidden tests: 4 passed, 2 failed, 0 errors, 0 skipped (exit 1); gate2_mutation inconclusi |
| GK-0005 | pytest-dev/iniconfig | Add a values() method to IniConfig sections and SectionWra | rejected | fail | inco | pass | inco | gate1_reference failed: reference solution does not pass the hidden tests: 1 passed, 5 failed, 0 errors, 0 skipped (exit 1); gate2_mutation inconclusi |
| GK-0006 | pallets-eco/blinker | Add a clear method to Namespace to remove signals | rejected | fail | inco | pass | inco | gate1_reference failed: reference solution does not pass the hidden tests: 2 passed, 1 failed, 0 errors, 0 skipped (exit 1); gate2_mutation inconclusi |
| GK-0007 | python-humanize/humanize | Add title case option to natural_list | rejected | pass | fail 50% | pass | inco | gate2_mutation failed: mutation score 50.0% is below the required 85.0% (1/2 valid mutants killed); gate4_alignment inconclusive: not run: alignment a |
| GK-0008 | python-humanize/humanize | Add per-unit minimum unit support to naturaldelta | rejected | fail | inco | pass | inco | gate1_reference failed: reference patch regresses existing tests: tests/test_time.py::test_precisedelta_bogus_call; gate2_mutation inconclusive: not r |
| GK-0010 | python-humanize/humanize | Add a 'compact' mode to naturaltime | rejected | pass | fail 75% | pass | inco | gate2_mutation failed: mutation score 75.0% is below the required 85.0% (9/12 valid mutants killed); gate4_alignment inconclusive: not run: alignment  |
| GK-0011 | python-humanize/humanize | Add a padding option to intcomma | rejected | fail | inco | pass | inco | gate1_reference failed: reference patch regresses existing tests: src/humanize/number.py::humanize.number.metric, tests/test_benchmarks.py::test_metri |
| GK-0012 | python-humanize/humanize | Add per-unit minimum unit support to precisedelta | rejected | pass | fail 50% | pass | inco | gate2_mutation failed: mutation score 50.0% is below the required 85.0% (6/12 valid mutants killed); gate4_alignment inconclusive: not run: alignment  |
| GK-0013 | python-humanize/humanize | Add a per-unit minimum unit support or custom strip featur | rejected | pass | fail 33% | pass | inco | gate2_mutation failed: mutation score 33.3% is below the required 85.0% (4/12 valid mutants killed); gate4_alignment inconclusive: not run: alignment  |
| GK-0014 | pallets-eco/blinker | Add a method to count connected receivers on a Signal | rejected | fail | inco | pass | inco | gate1_reference failed: reference solution does not pass the hidden tests: 2 passed, 1 failed, 0 errors, 0 skipped (exit 1); gate2_mutation inconclusi |
| GK-0015 | pallets-eco/blinker | Add a method to check if a specific receiver is connected  | rejected | pass | fail 58% | pass | fail | gate2_mutation failed: mutation score 58.3% is below the required 85.0% (7/12 valid mutants killed); gate4_alignment failed: alignment judge found 1 i |
| GK-0016 | pallets-eco/blinker | Add receiver filtering method to Signal | rejected | fail | inco | pass | pass | gate1_reference failed: reference solution does not pass the hidden tests: 2 passed, 1 failed, 0 errors, 0 skipped (exit 1); gate2_mutation inconclusi |


### The certified bundle (GK-0009)

```
task      GK-0009 · Add a custom conjunction option to natural_list
repo      https://github.com/python-humanize/humanize @ 8faaddc5
targets   src/humanize/lists.py, src/humanize/__init__.py
decision  accepted (31.8 s)
gate 1    baseline passed · do-nothing failed as expected · reference passed hidden tests ·
          existing tests did not regress
gate 2    mutation score 100.0% (11/11 valid mutants killed, 0 excluded)
gate 3    agent: hidden tests absent, reference patch absent, network blocked, root fs read-only,
          uid 1000, docker socket absent · grader: hidden tests read-only
gate 4    judge passed · tier coverage {tier1: 1, tier2: 1, tier3: 3} · no flagged assertions
```

Gate 2's kills include string constants (`'and'` → `""`), numeric boundaries (`0` → `1`,
`1` → `2`), arithmetic (`+` → `-`), return values and statement deletion, each attributed to the
specific hidden test that detected it (`killed_by`).

The reference patch and the hidden tests were produced independently: the test generator received
the starter workspace, the task specification and the acceptance criteria — never the patch.

### What the rejections actually prove

* A rejected task was **not** discarded: `datasets/rejected/GK-*/audit.json` plus `logs/` contain the
  failing executions, mutant records, saboteur checks and judge output.
* `GK-0003` shows the mutation gate refusing to fabricate strength: Gate 1 passed, but the reference
  change contained no eligible mutation point, so Gate 2 reported **inconclusive** with
  `total_mutants: 0` and the task was rejected rather than certified with a made-up 100%.
* Gate 3 passes on every bundle: the agent container cannot see `tests/test_gatekeeper.py` or
  `reference/solution.patch`, while the grader container has them mounted read-only and rejects
  writes.

---

## Milestone 4 — specificity evaluator


```console
$ python cli.py evaluate --task GK-0009 --models gemini-2.5-flash,gemini-3.1-flash-lite-preview
=== Evaluation GK-0009 ===
gemini-2.5-flash
   tier1: 100.0%
   tier2: 100.0%
   tier3: 100.0%
gemini-3.1-flash-lite-preview
   tier1: 100.0%
   tier2: 100.0%
   tier3: 100.0%
report: datasets/evaluations/GK-0009.json
```

Each (model, tier) run starts from a fresh copy of the starter repository, turns the model's
returned file contents into `candidate.patch`, applies it in another fresh container and runs the
pinned hidden suite with the cumulative marker filter:

| Model | Tier | Graded tests | Result | Latency |
|---|---|---|---|---|
| gemini-2.5-flash | tier1 | 1 | pass | 18.6 s |
| gemini-2.5-flash | tier2 | 2 | pass | 4.4 s |
| gemini-2.5-flash | tier3 | 5 | pass | 4.6 s |
| gemini-3.1-flash-lite-preview | tier1 | 1 | pass | 4.4 s |
| gemini-3.1-flash-lite-preview | tier2 | 2 | pass | 6.0 s |
| gemini-3.1-flash-lite-preview | tier3 | 5 | pass | 3.6 s |

**Interpretation (honest):** both models are flat at 100% — a delta of `+0.0` points, classified as
"robust to specification detail". The one certified task is an additive optional argument, so both
models solve it even from the vague tier. Gatekeeper reports what happened; it does not assume that
stricter prompts must score better. A harder certified task would be needed to separate the models.

Two provider notes from this run: `openai/gpt-5.1` via OpenRouter returned HTTP 402 (the account has
no credits), and `gemini-3-flash-preview` returned repeated HTTP 503s. Those runs produced **no
candidate patch** and were excluded from the pass rate with the error recorded in
`execution_errors` — infrastructure failure is never scored as a model failure.



### Agent protocol (tool-use evaluation)

The `agent` protocol gives the model a shell inside the hardened agent container: one action per
turn (`bash`, `write_file`, `finish`), command output fed back, working-tree diff graded in a fresh
grader container. Nothing else changes — the hidden tests are still absent from the agent container.

```console
$ python cli.py evaluate --task GK-0009 --models gemini-2.5-flash,gemini-3.1-flash-lite-preview --protocol agent
gemini-2.5-flash                tier1 100.0%  tier2 100.0%  tier3 100.0%
gemini-3.1-flash-lite-preview   tier1 100.0%  tier2 100.0%  tier3 100.0%
report: datasets/evaluations/GK-0009.agent.json
```

| Model | Tier | Agent steps | Graded tests | Result | Latency |
|---|---|---|---|---|---|
| gemini-2.5-flash | tier1 | 12 | 1 | pass | 68.8 s |
| gemini-2.5-flash | tier2 | 7 | 2 | pass | 46.0 s |
| gemini-2.5-flash | tier3 | 9 | 5 | pass | 55.9 s |
| gemini-3.1-flash-lite-preview | tier1 | 11 | 1 | pass | 67.8 s |
| gemini-3.1-flash-lite-preview | tier2 | 12 | 2 | pass | 236.9 s |
| gemini-3.1-flash-lite-preview | tier3 | 11 | 5 | pass | 357.3 s |

The transcripts (stored per run) show the loop doing real work: `cat` the target module, `cat` the
existing tests, `write_file` the implementation, `python -m pytest tests/test_lists.py`, then
`finish`. Action counts and wall-clock time are 4-40x the single-shot protocol for the same outcome
on this task — the agent is slower, and on an easy task it is not more accurate.

**Interpretation (honest):** both protocols and both models are flat at 100 % on the one certified
task, so this run does not separate model capability; it validates the harness. A harder certified
task (or a campaign that certifies several) is what would turn the curve into a measurement.

Two harness fixes were required to make the agent protocol honest:

1. the editable install in the image points at `/opt/source`, so the agent container now starts with
   `PYTHONPATH=/workspace[:<package roots>]` — otherwise the agent's own test runs observed the
   *unmodified* package and it could "verify" broken code;
2. every `write_file` is followed by `python -m py_compile` and a syntax error is returned to the
   model as the tool result. Before this guard, one run finished with a broken f-string and 0 tests
   collected; after the fix the same tier was re-run and passed.


Two harness fixes were required to make the agent protocol honest:

1. the editable install in the image points at `/opt/source`, so the agent container now starts with
   `PYTHONPATH=/workspace[:<package roots>]` — otherwise the agent's own test runs observed the
   *unmodified* package and it could "verify" broken code;
2. every `write_file` is followed by `python -m py_compile` and a syntax error is returned to the
   model as the tool result. Before this guard, one run finished with a broken f-string and 0 tests
   collected; that run is preserved as evidence of the failure mode, not hidden.

### Certification campaign

```console
$ python cli.py campaign --repo https://github.com/python-humanize/humanize --attempts 1 --target 1 --seed 61
=== Campaign 20261204T145757Z-humanize ===
#1 seed=61 -        error    LLMError: all models in the fallback chain failed: ...
accepted=0 rejected=0 errors=1 (attempt budget exhausted)
report: datasets/campaigns/20261204T145757Z-humanize.json
```

Campaign reports are stored per run; both runs recorded an **operational error** with its cause
rather than a fabricated decision:

| Report | Attempt | Recorded error |
|---|---|---|
| `20261204T145704Z-humanize.json` | seed 61 | `DockerUnavailable`: Docker daemon was down at that moment |
| `20261204T145757Z-humanize.json` | seed 61 | `LLMError`: Gemini quota exhausted for every model in the fallback chain |
| `20261204T154133Z-humanize.json` | seeds 71–85 | 3/3 attempts errored: provider 503s, then a repeated malformed-JSON response |

This is the intended behaviour (an operational failure is not a rejected task and is never counted as
one), and the second report is also evidence that the fallback chain ran: the error lists
`gemini-2.5-flash` then `gemini-3-flash-preview` before giving up.

A third run used a freshly created API key (free-tier project). It replaced the quota failure, but
the provider returned HTTP 503 for `gemini-3-flash-preview`/`gemini-flash-latest`, and one generation
stage returned malformed JSON twice in a row. All three attempts are recorded as errors — a fresh key
does not make a flaky provider reliable, and the campaign reports say so.

The loop semantics themselves are covered by unit tests (`tests/test_campaign.py`): seed stride
(`seed + 7*i`), stop-at-target, error accounting, argument validation and report round-trip. A full
multi-attempt campaign needs provider quota, which this account's free tier no longer had once the
certification and evaluation runs above were complete.



### Portfolio (cross-task curve)

```console
$ curl -s "http://127.0.0.1:8000/api/evaluations/aggregate?protocol=single_shot"
{"protocol":"single_shot","task_count":1,"task_ids":["GK-0009"],
 "models":[{"model":"gemini-2.5-flash","tiers":{"tier1":{"mean_pass_rate":100.0,"run_tasks":1}, ...},
            "delta_tier1_tier3":0.0, ...}]}
```

The portfolio view (`#/curve`, screenshot `docs/assets/portfolio.png`) averages the stored pass rates
across certified tasks and states how many tasks contributed to each point. With one certified task it
labels itself **SINGLE TASK** rather than implying a model-wide trend.

### Throughput (honest aggregate)

16 tasks were generated with real execution: **1 certified, 15 rejected**, plus 3 campaign attempts
that ended in operational errors. That is the auditor working as designed — and it is the number a
campaign exists to report. The measured acceptance rate on this model/provider combination is low
(~1 in 16), which is itself a finding: task generation, not auditing, is the bottleneck.

---

### Deterministic alignment: the unsatisfiable test

`GK-0014` (blinker) was generated successfully with the edit protocol but rejected by Gate 1 with
`2 passed, 1 failed`. The failing assertion reveals a defect **in the test suite**, not in the
implementation:

```python
sig.connect(receiver_any, sender=ANY, weak=False)
sig.connect(receiver_strong, sender="s1", weak=False)
sig.connect(receiver_weak, sender="s1", weak=True)
assert sig.subscriber_count() == 3       # defaults to sender=ANY
assert sig.subscriber_count(ANY) == 1    # identical effective call
```

Both calls pass exactly the same arguments (`ANY` is the declared default), so no implementation can
satisfy both. The LLM judge **passed** this suite when asked, which is why Gate 4 now runs a
deterministic contradiction check first (`core/alignment.py`): it normalises assertions, fills in
declared defaults from the strict specification, respects state changes between assertions, and
rejects the suite with the exact locations. Re-running Gate 4 on `GK-0014` now fails without any
model call:

```console
$ python -c "from core.auditor.gate4_alignment import run_gate4; ..."
status: failed
 - contradictory assertions: subscriber_count(sender=ANY) is asserted to return 1 and 3 (test_subscriber_count_exact_behavior:60, test_subscriber_count_exact_behavior:61)
```

Gate 4 also runs when Gate 1 failed, so a rejection now says which side is at fault.

That change is visible in the stored evidence: re-running `cli.py audit --task GK-0001 --reaudit`
afterwards re-executed the gates and recorded `gate4_alignment: passed` (previously "not run"),
which pins the rejection on the implementation rather than on the specification. `GK-0015` shows the
other direction: it failed Gate 2 (58.3%) *and* Gate 4, whose judge flagged a test that passes a dead
weak reference (`None`) into a callback-typed API.

Audit scratch files (`pytest` JSON reports) are now created under `.work/tmp` instead of inside task
bundles, so `datasets/` only ever contains final evidence and a running audit cannot race with tools
that scan it.

## Accounts, sessions and per-owner data

Authentication is password-based with server-side sessions; API keys are separate, revocable
credentials for the CLI. Passwords are hashed with `hashlib.scrypt`; session tokens and API keys are
stored only as SHA-256 digests.

```console
$ curl -s -c jar.txt -X POST localhost:8000/api/auth/signup -H 'Content-Type: application/json' \
       -d '{"email":"ada@example.com","password":"a strong password","name":"Ada"}'
{"account":{"owner":"ada","has_password":true,...}}
$ curl -s -b jar.txt localhost:8000/api/auth/me
{"account":{"email":"ada@example.com",...},"counts":{...},"method":"session"}
$ curl -s -X POST localhost:8000/api/auth/login -H 'Content-Type: application/json' \
       -d '{"email":"ada@example.com","password":"wrong"}'
{"detail":"invalid email or password"}          # 401
$ curl -s -b jar.txt -X POST localhost:8000/api/auth/keys -H 'Content-Type: application/json' -d '{"label":"laptop"}'
{"api_key":"gk_…","record":{"id":"…","prefix":"gk_…","label":"laptop"}}
```

Verified behaviours (unit: `tests/test_auth.py`; HTTP: `tests/test_api.py`):

| Behaviour | Evidence |
|---|---|
| Password never stored | `auth.json` contains only `scrypt$n$r$p$salt$digest`; short passwords rejected |
| Session cookie | `Set-Cookie: gk_session=…; HttpOnly; SameSite=lax; Path=/; Max-Age=2592000` |
| Session lifecycle | logout deletes the server-side session; `/api/auth/me` then returns 401 |
| Expiry | a session with a past `expires_at` no longer resolves (unit test) |
| Password change | current password required; other sessions revoked, current one kept |
| Login throttle | the 11th failed attempt for one email returns 429 |
| API keys | created from a session, work as bearer, listed, revocable; revoked key → 401 |
| Key precedence | an explicit bearer key wins over the cookie; invalid credentials always 401 |
| Anonymous mode | missing credential + `GATEKEEPER_ALLOW_ANONYMOUS=1` → guest; invalid key still 401 |
| Owner isolation | a new account sees `0` tasks while `demo` sees the shared 16 bundles |
| Legacy migration | old single-key records load as a one-key account with no password; `gatekeeper account set-password` upgrades them |

The whole browser flow was re-run over CDP in real Chrome: sign-in with password → dashboard →
**Account & security** → create key (shown once) → change password → sign out → sign in with the new
password, with no console errors.

## Test suite

```console
$ python -m pytest tests -m "not docker"
132 passed, 2 deselected in 4.08s
$ python -m pytest tests -m docker -q
..                                                                       [100%]
```

Coverage of the required test targets:

| Requirement | Test |
|---|---|
| mutation engine unit tests | `tests/test_mutator.py` (all operators, UTF-8 offsets, validity) |
| mutations never affect unchanged lines | `test_mutations_are_restricted_to_changed_lines`, `test_unchanged_lines_are_never_mutated` |
| patch parsing: added / removed / modified | `tests/test_patch.py::test_parse_changed_lines_counts_only_added_lines` |
| invalid patches | `test_apply_rejects_invalid_patch`, `test_validate_patch_rejects_*` |
| docker timeout behaviour | `test_host_command_timeout_is_reported`, `test_container_timeout_kills_the_container` |
| hidden-test isolation | `tests/test_sandbox.py` + Gate 3 saboteur evidence |
| acceptance decision logic | `tests/test_models.py::test_certify_*` |
| tier filtering | `tests/test_pipeline.py::test_marker_expression_is_cumulative` |

---

## API and dashboard

```console
$ (cd frontend && pnpm run build)
dist/index.html                   0.49 kB │ gzip:   0.32 kB
dist/assets/index-Df3NLO0C.css   14.68 kB │ gzip:   3.61 kB
dist/assets/index-Co5tF4X8.js   576.83 kB │ gzip: 164.34 kB
✓ built in 1.29s
```

```console
$ curl -s http://127.0.0.1:8000/api/health
{"status":"ok","service":"gatekeeper"}
$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/
200
$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/api/tasks/GK-9999
404
$ curl -s -o /dev/null -w '%{http_code}\n' 'http://127.0.0.1:8000/api/tasks/GK-0001/logs/../../task.json'
400
```

The dashboard reads only these endpoints; there are no hardcoded metrics, and every view renders an
explicit empty state (with the CLI command that produces the missing artifact) when a task has no
audit or no evaluation.

Verified via the running server:

```console
$ curl -s http://127.0.0.1:8000/api/overview
{"counts":{"accepted":1,"rejected":8,"staging":0}, ...}
$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/api/evaluations/GK-0009
200
```

Visual QA was performed with headless Chrome (`--no-sandbox` was required because the host sandbox
blocks Chrome's own sandbox init). Screenshots of every view are stored under `docs/assets/`:

| View | Screenshot | What it shows |
|---|---|---|
| Landing | `docs/assets/landing.png` | public page: hero, certified-bundle mock, four gates, install |
| Sign in | `docs/assets/login.png` | sign in / create account / API-key tabs |
| Settings | `docs/assets/account.png` | profile, password change, API keys with revoke |
| Task Factory | `docs/assets/factory.png` | sidebar shell, 16 bundles, gate chips, mutation scores |
| Auditor Inspector | `docs/assets/inspector.png` | GK-0009: four gate panels, 11 mutants with `killed_by`, saboteur checks, logs |
| Specificity Curve | `docs/assets/specificity.png` | protocol switch, per-model curve, per-run steps/latency/tokens |
| Portfolio | `docs/assets/portfolio.png` | cross-task means with contributing-task counts |
| Campaigns | `docs/assets/campaigns.png` | every attempt, seeds, gate chips, recorded errors |
| Documentation | `docs/assets/docs.png` | public docs page: quickstart, install, accounts, CLI, API, gates, security, troubleshooting |

The account flow was re-tested end to end in a real Chrome session
(`agent-browser` attached over CDP): create account → key panel → **Enter dashboard** → factory with
the new account's empty namespace, with no console errors. The blank-page report matched a stale
bundle; HTML is now served `Cache-Control: no-store` and a React error boundary renders failures
instead of a white screen.

The curve is flat by design of the data (one easy certified task, both models at 100 %), and the
campaign view shows errors rather than hiding them.


---

## Known limitations

See the "Limitations" section of [README.md](../README.md). The honest summary: generation quality
depends on the configured model, the agent protocol is single-shot, mutation operators are a
deliberate subset, and Gate 4 is a recorded LLM judgment rather than proof.
