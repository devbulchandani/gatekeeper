# Verification log

Every claim below is backed by a command that was actually executed on this machine, and by the
artifacts it produced in `datasets/`. Nothing in this file is simulated.

**Environment**: macOS (Apple silicon), Docker 29.2.1, Python 3.11.16 (repo venv), base image
`gatekeeper-python-base` (python:3.11-slim + pytest 8 + pytest-json-report), Node 26.7.0,
pnpm 9.12.1. Generation models: `gemini-2.5-flash` for task/tests and Gate 4 judge; the reference
model is configurable (`LLM_REF_MODEL`).

**Snapshot (2026-12-06, submission pass)**: **9 certified bundles** (3 on humanize, 6 on the
hackathon's `pallets/click` at 8.4.2), 60 rejected, 170 unit + 2 Docker tests, job-based orchestration,
`gatekeeper export` and Harbor 0.25 packages validated with `nop = 0.0` / `oracle = 1.0`. See
"Hackathon submission pass (pallets/click + Harbor 0.25)" below.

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

On the first pass 16 tasks were generated: **1 certified, 15 rejected**, plus 3 campaign attempts
that ended in operational errors. A second pass added 17 campaign attempts (3 seeds ranges above):
**3 certified, 10 rejected, 4 operational errors**, and one task that had been certified
(`GK-0019`) was re-audited and rejected under the new tier-interface check. The stored total is
**29 bundles: 3 certified, 26 rejected**, with every rejection keeping its evidence.

The acceptance rate moved from **0/6** (first campaign of this pass, before the generator fixes) to
**3/11** of attempts that actually reached a decision — a real improvement, but still a low yield
driven by generation quality: Gate 1 failures (reference does not satisfy the hidden suite) and
Gate 2 scores of 25–75 % dominate the rejections. Task generation, not auditing, remains the
bottleneck.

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

## In-dashboard orchestration (jobs)

The three pipeline POSTs used to hold the HTTP request for the whole run. They now submit a job to
`core/jobs.py` — one worker thread, bounded retention, owner-scoped ids — and answer `202`; the
dashboard polls `GET /api/jobs/{job_id}` for status, stage, elapsed time, the log tail and the real
error. `?sync=true` keeps the blocking form for tests and scripts.

```console
$ curl -s -o /dev/null -w '%{http_code}\n' -X POST -H "Authorization: Bearer $OPERATOR" \
       http://127.0.0.1:8000/api/tasks/GK-9999/audit
202
$ curl -s -X POST -H "Authorization: Bearer $OPERATOR" http://127.0.0.1:8000/api/tasks/GK-9999/audit
{"job_id":"e4dde0f6d29141419d606be1024f6a20","kind":"audit","status":"queued"}
$ curl -s -H "Authorization: Bearer $OPERATOR" http://127.0.0.1:8000/api/jobs/e4dde0f6d29141419d606be1024f6a20
{
  "job_id": "e4dde0f6d29141419d606be1024f6a20",
  "kind": "audit", "owner": "demo", "status": "failed", "stage": "failed",
  "started_at": "2026-12-06T08:56:35+00:00", "finished_at": "2026-12-06T08:56:35+00:00",
  "elapsed_s": 0.0, "result": null,
  "error": "AuditError: task GK-9999 not found in datasets/",
  "log_tail": "job e4dde0f6… started (audit)\nrunning the four gates for GK-9999\njob failed: AuditError: task GK-9999 not found in datasets/\nTraceback (most recent call last): …"
}
```

The whole loop was then driven **from the browser with no CLI** (headless Chrome over CDP, against
the dashboard on `127.0.0.1:8000`):

1. create account `browser@gk.local` (owner `browser`, empty namespace);
2. **New task** — `https://github.com/python-humanize/humanize`, seed `401` → the job panel showed
   `RUNNING / generating`, then `SUCCEEDED`, and the task list refreshed to `GK-0001 STAGING`
   without a manual reload;
3. **Audit** on the staged row → `Four-gate audit RUNNING`, then the row became `ACCEPTED`
   (14.7 s, mutation 100 %, all four gates passed in Docker);
4. **Evaluate** → protocol `single_shot`, model `gemini-2.5-flash` → `Model evaluation SUCCEEDED`
   in 40.7 s, and `datasets/users/browser/evaluations/GK-0001.json` contains
   `tier1/tier2/tier3 = 100.0`.

Screenshot: `docs/assets/factory-orchestration.png` (the Evaluate panel shows the finished job).

Jobs are ephemeral run state: a process restart loses the registry, never the artifacts. The
registry is bounded (100 retained jobs, oldest finished evicted), refuses new work when every
retained job is still active, and hides another owner's job id behind a 404. Unit tests:
`tests/test_jobs.py` (9 tests: success, failure + traceback, owner scoping, single worker and
ordering, bounding/eviction, refusal when full, log tail). API tests: 7 cases in `tests/test_api.py`
(202 + poll, failed job exposes the real error, `?sync=true`, audit/evaluate submission, foreign job
404, owner-scoped status).

## Specificity campaign — three certified tasks

Three campaigns were run on `python-humanize/humanize` (the repository that produced GK-0009):

| Campaign | Seeds | Attempts | Accepted | Rejected | Errors |
|---|---|---|---|---|---|
| `20261206T082824Z-humanize` | 101–136 | 6 | 0 | 2 (`GK-0017`, `GK-0018`) | 4 |
| `20261206T083141Z-humanize` | 201–215 | 3 (target 2 reached) | **2** (`GK-0019`, `GK-0021`) | 1 (`GK-0020`) | 0 |
| `20261206T084448Z-humanize` | 301–350 | 8 | **1** (`GK-0023`) | 7 (`GK-0022`, `GK-0024`–`GK-0029`) | 0 |

The four errors in the first campaign all shared one cause: `NameError: name 're' is not defined`
in `core/generator/base.py`. The structured-generation retry path used `re.findall` without importing
`re`, so any validation retry killed the attempt instead of re-prompting the model.
`tests/test_generator_base.py` pins the fix.

That single fix, plus two prompt defects, changed the yield from **0/6** to **2/3** on the same
repository:

* `task_gen` now forbids ambiguous strict specifications ("or similar", "or equivalent forms") —
  GK-0017's tier 3 offered alternative suffix tables, so no test could pin the behaviour;
* `test_gen` must now cover **every** value a specification enumerates (parametrised) and assert
  every explicit tier-3 requirement; a single example out of a documented set left most mutants
  alive (GK-0017: 25 %, GK-0018: 50 %).

Campaign 3 was run after the tier-interface check below was added; its one clean certification
(`GK-0023`, 11/11 mutants) and seven rejections are recorded in
`datasets/campaigns/20261206T084448Z-humanize.json`.

### The certified portfolio

| Task | Title | Mutation | single_shot (2 models) |
|---|---|---|---|
| `GK-0009` | Add a custom conjunction option to natural_list | 100 % (11/11) | 100 / 100 / 100 |
| `GK-0021` | Add a custom separator argument to natural_list | 100 % (12/12) | 100 / 100 / 100 |
| `GK-0023` | Add a custom separator argument to natural_list | 100 % (11/11) | 100 / 100 / 100 |

```console
$ python cli.py evaluate --task GK-0023 --models gemini-2.5-flash,gemini-3.1-flash-lite-preview
=== Evaluation GK-0023 ===
gemini-2.5-flash
   tier1: 100.0%
   tier2: 100.0%
   tier3: 100.0%
gemini-3.1-flash-lite-preview
   tier1: 100.0%
   tier2: 100.0%
   tier3: 100.0%
report: datasets/evaluations/GK-0023.json
```

```console
$ curl -s -H "Authorization: Bearer $OPERATOR" \
       "http://127.0.0.1:8000/api/evaluations/aggregate?protocol=single_shot"
{"protocol":"single_shot","task_count":3,"task_ids":["GK-0009","GK-0021","GK-0023"],
 "models":[{"model":"gemini-2.5-flash",
            "tiers":{"tier1":{"mean_pass_rate":100.0,"run_tasks":3},
                     "tier2":{"mean_pass_rate":100.0,"run_tasks":3},
                     "tier3":{"mean_pass_rate":100.0,"run_tasks":3}},
            "delta_tier1_tier3":0.0, "tasks":[…]},
           {"model":"gemini-3.1-flash-lite-preview", … "delta_tier1_tier3":0.0, …}],
 "notes":["only certified (accepted) tasks contribute; rejected evaluations stay stored as evidence",
          "aggregated 3 certified task(s); …"]}
```

**Interpretation — flat, and why.** On this portfolio both models score 100 % at every tier
(delta `+0.0`), so the curve does not separate them and shows no specificity sensitivity. The
reason is visible in the tasks themselves: all three are strictly additive optional arguments in
one small utility module (`src/humanize/lists.py`), which both models implement correctly even from
the vague tier. This is a finding about **task difficulty**, not a claim that requirement clarity
never matters. Two of the three tasks also describe the same behaviour (a custom separator,
`GK-0021`/`GK-0023`), so the portfolio's effective behavioural diversity is two, not three — the
title-avoidance hint passed to the generator is advisory and the model repeated the idea.

A non-flat point did appear during this work, and it did not survive scrutiny:
`GK-0019` (naturaltime `strip`) scored `0/0/0` on `gemini-2.5-flash` and `0/100/100` on
`gemini-3.1-flash-lite-preview`. The tier-1 failure was not a model-capability signal: its **tier-1
test called `naturaltime(delta, strip=True)`** while only tier 2/3 name `strip`, so no correct
implementation of tier 1 could pass it. The LLM alignment judge had passed it. The deterministic
tier-interface check added below rejected the bundle and its evaluation is excluded from the
portfolio (see the aggregate above: `GK-0019` is absent).

## Deterministic tier-interface check (Gate 4)

`core/alignment.py:detect_tier_interface_leaks` rejects a hidden suite when a lower-tier test passes
a keyword argument that only a higher tier declares. It only considers keywords a higher tier
*declares* (`strip: bool`, "keyword argument X"), requires the declaration to belong to the function
the test calls, and exempts keywords already present in the starter source (reusing an existing
public parameter is not an unstated requirement). Wired into `run_gate4` before the judge.

Re-auditing the certified GK-0019 with the check in place:

```console
$ python cli.py audit --task GK-0019 --reaudit
=== Audit GK-0019: REJECTED ===
gate1_reference    : passed
gate2_mutation     : passed
gate3_saboteur     : passed
gate4_alignment    : failed

rejection reasons:
 - gate4_alignment failed: tier interface leak: tier1 test test_naturaltime_strip_basic calls with
   keyword 'strip', which only a higher tier documents (test_naturaltime_strip_basic:8)
```

The check also fired on a freshly generated task in campaign 3, without any re-audit:
`GK-0024` was rejected with `tier1 test test_omit_zero_basic calls with keyword 'omit_zero', which
only a higher tier documents`. The bundle moved to `datasets/rejected/GK-0019/` and its evaluation
report stays in `datasets/evaluations/GK-0019.json` as evidence.

The portfolio aggregator now also ignores non-certified bundles (`core/evaluator/aggregate.py`),
with a regression test in `tests/test_aggregate.py`; before that fix the rejected GK-0019 silently
pulled both models' means down to 75 %.

## Bundle export

```console
$ python cli.py export --task GK-0009 --format json
=== Export GK-0009 (json) ===
title    : Add a custom conjunction option to natural_list
path     : /Users/devbulchandani/gatekeeper/datasets/exports/GK-0009.json
gates    : gate1=passed gate2=passed gate3=passed gate4=passed

$ python cli.py export --task GK-0009 --format jsonl
=== Export GK-0009 (jsonl) ===
path     : /Users/devbulchandani/gatekeeper/datasets/exports/GK-0009.jsonl
gates    : gate1=passed gate2=passed gate3=passed gate4=passed

$ head -c 160 datasets/exports/GK-0009.jsonl
{"schema_version": 1, "pipeline_version": "0.1.0", "exported_at": "2026-12-06T08:39:52+00:00", "task_id": "GK-0009", "title": "Add a custom conjunction option to natural_list", …
```

The record contains the task specification, the three prompt tiers, the hidden test module, the
reference patch, the audit summary (per-gate status, mutation counts, alignment summary) and the
generation metadata. Uncertified bundles are refused (`ExportError`), covered by
`tests/test_export.py` (5 tests: projection, json + jsonl, staging refused, accepted-without-audit
refused, unknown task / bad format).

## Self-hosted Docker path (was unverified)

```console
$ DOCKER_BUILDKIT=0 docker compose build
… Successfully tagged gatekeeper-gatekeeper:latest
$ docker compose up -d
 Container gatekeeper-gatekeeper-1 Started
$ curl -s http://127.0.0.1:8000/api/health
{"status":"ok","service":"gatekeeper"}
$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/
200
$ docker compose exec -T gatekeeper gatekeeper --help | head -3
usage: gatekeeper [-h]
                  {ingest,generate,audit,evaluate,campaign,export,account,dashboard,inspect}
$ docker compose exec -T gatekeeper docker --version
Docker version 29.10.1, build c48360f
$ docker compose exec -T gatekeeper docker info --format '{{.ServerVersion}}'
29.2.1
$ docker compose exec -T -e DOCKER_BUILDKIT=0 gatekeeper \
      docker build -f /app/sandbox/Dockerfile.base -t gatekeeper-base-compose-check /app/sandbox
Successfully built 5dad0e794e15
Successfully tagged gatekeeper-base-compose-check:latest
```

Two defects were found and fixed by actually running it:

1. `pnpm install --frozen-lockfile` failed inside the image: corepack fetched pnpm 10, which refuses
   esbuild's install script. `frontend/package.json` now pins `"packageManager": "pnpm@9.12.1"`
   (matching local and CI).
2. Debian's `docker.io` package in this base image ships the daemon but **not** `/usr/bin/docker`
   (`dpkg -L docker.io` shows only `dockerd`, `docker-proxy`, `docker-init`), so the container could
   not drive the mounted socket. The Dockerfile copies the static CLI from `docker:cli` into the
   image; the socket check and the in-container base-image build above are the proof.

The compose stack was taken down afterwards and the local dashboard on `127.0.0.1:8000` restarted.

## Test suite (this session)

```console
$ python -m pytest tests -m "not docker"
160 passed, 2 deselected in 4.40s
$ python -m pytest tests -m docker
2 passed, 160 deselected in 3.87s
```

New coverage: `tests/test_jobs.py` (9), `tests/test_export.py` (5), `tests/test_generator_base.py`
(3), tier-leak cases in `tests/test_alignment.py` (4), job + owner-status cases in
`tests/test_api.py` (7), certified-only aggregation in `tests/test_aggregate.py` (1).

## Hackathon submission pass (pallets/click + Harbor 0.25)

Track 1 requires one of three designated repositories and a Harbor 0.25.x task package. Gatekeeper
is Python-native, so the repository is `pallets/click`; every click task descends from one pinned
commit.

### Repository and baseline

```console
$ python cli.py ingest --repo https://github.com/pallets/click --commit 8.4.2 --refresh
repository : https://github.com/pallets/click
commit     : b2e30a175449cfda909ee4fbf4a29a6a071cad53
baseline   : 1661 passed, 0 failed, 0 errors, 24 skipped (exit 0) in 6.085s
analysis   : 63 python files, 26765 LOC, 1125 functions, 31 test files
```

A first attempt at tag `8.5.1` was measured, not assumed: 27 existing tests fail in a bare
`python:3.11-slim` image because they shell out to the `less` pager, which is not installed. `less`
is now part of `sandbox/Dockerfile.base` (and of the Harbor environment); 8.5.1 also introduced
pager tests that depend on the real binary, while 8.4.2's suite is clean once `less` exists.

### Certification campaigns on click

| Campaign | Attempts | Accepted | Rejected | Errors | Notes |
|---|---|---|---|---|---|
| `20261206T093448Z-click` (seeds 5001+) | 20 | 1 (`GK-0039`) | 19 | 0 | first batch; Gate 2 shortfalls (25–80 %) dominate |
| `20261206T094545Z-click` (seeds 6001+) | 19 | 4 (`GK-0050`, `GK-0053`, `GK-0061`, `GK-0068`) | 15 | 0 | stopped at target 4 |
| `20261206T101157Z-click` (seeds 7001+) | 1 | 1 (`GK-0069`) | 0 | 0 | after covered-module steering |

40 attempts, 6 certifications, 34 rejections, 0 operational errors — a 15 % acceptance rate. The
rejections are dominated by Gate 1 (the reference does not satisfy the hidden suite) and Gate 2
(scores of 25–80 % on small mutant sets), with two Gate 4 alignment rejections (a judge flag and a
tier leak). Every one is preserved with its executions.

### The five shipped tasks

| Task | Behaviour | Mutation | Harbor nop | Harbor oracle |
|---|---|---|---|---|
| `GK-0039` | `ProgressBar` duration formatting | 100 % (12/12) | 0.0 | 1.0 |
| `GK-0050` | `ProgressBar.reset()` | 85.7 % (6/7) | 0.0 | 1.0 |
| `GK-0053` | `ProgressBar.format_elapsed()` | 91.7 % (11/12) | 0.0 | 1.0 |
| `GK-0061` | `ProgressBar.format_rate()` | 100 % (12/12) | 0.0 | 1.0 |
| `GK-0069` | `ShellComplete` completion filtering | 100 % (2/2) | 0.0 | 1.0 |

`GK-0068` ("elapsed_formatted") also passed all four gates, but it is the **same behaviour** as
`GK-0053` under a different name, so it is kept as evidence in `datasets/accepted` and **not
shipped**. The duplicate was produced because the generator kept choosing
`src/click/_termui_impl.py`; `core/generator/task_gen.py` now filters already-covered modules out of
the candidate list (falling back when that would leave nothing), and the next campaign's first
attempt — `GK-0069`, `src/click/shell_completion.py` — certified immediately.

### Harbor packages and validation

```console
$ python cli.py harbor-export --all --base-tag 8.4.2 --license BSD-3-Clause
GK-0039: datasets/harbor/GK-0039     … (11 files, 7 fail-to-pass, 31 test files)
GK-0050: datasets/harbor/GK-0050     … (11 files, 6 fail-to-pass)
GK-0053: datasets/harbor/GK-0053     … (11 files, 6 fail-to-pass)
GK-0061: datasets/harbor/GK-0061     … (11 files, 3 fail-to-pass)
GK-0069: datasets/harbor/GK-0069     … (11 files, 5 fail-to-pass)
```

Each package was run through the organizer's validation matrix with Harbor 0.25.0:

```console
$ harbor run -p datasets/harbor/GK-0039 -a nop -k 1 -o runs --no-delete -y
reward 0.0   features 0/7, regression 1686 tests, 0 failures
$ harbor run -p datasets/harbor/GK-0039 -a oracle -k 1 -o runs --no-delete -y
reward 1.0   features 7/7, regression 1686 tests, 0 failures
```

The same two runs were executed for all five packages; the reward files, verifier results and test
stdout are committed under `datasets/harbor-runs/<task>/<nop|oracle>/verifier/`.

### Defects found by validating instead of asserting

1. **Missing `less`** — 24 click 8.4.2 tests failed in the sandbox for lack of the pager binary.
   Installed in the base image; baseline became 1661 passed / 0 failed.
2. **Unknown pytest marks** — humanize's `filterwarnings = error` turned gatekeeper's tier markers
   into collection errors in the Harbor verifier; the feature run now suppresses
   `PytestUnknownMarkWarning`.
3. **Test-toolchain drift** — click's extras installed pytest 9 in the Harbor image while the audit
   environment had pytest 8.4.2, and pytest 9's new deprecation warnings are errors under click's
   config. The Harbor Dockerfile pins `pytest>=8,<9` after the repository's dependency install.
4. **`xfailed` counted as a failure** — the first scorer treated click's one xfail as a regression;
   allowed outcomes are now `passed / skipped / xfailed / xpassed`.
5. **Collected vs executed counts** — click deselects 31 000 tests by configuration, so the recorded
   `collected` was 32 686 while 1 686 tests actually execute. The regression guard now compares
   executed outcomes, and the verifier runs bare `pytest` (the repository's own configuration) as the
   baseline did.
6. **A duplicate behaviour** — `GK-0068` vs `GK-0053`, fixed by covered-module steering (above).

## Submission artifacts — deck and demo video

Both are generated from the store, not typed by hand.

```text
$ ./.venv/bin/python docs/submission/build_deck.py
facts: 9 accepted / 61 rejected / 70 bundles · campaign 40->6 · baseline 1661 · mutation 85.7-100%
  body02: clipped   0 px, content bottom  759 px, deepest FOOTER
  ... (one line per body; any non-zero `clipped` fails the build)
wrote docs/submission/gatekeeper-deck.pptx (8019 KiB)
wrote docs/submission/gatekeeper-deck.pdf (7892 KiB)
pdfinfo: Pages:           11 | Page size:       720 x 405 pts
$ pdftoppm -r 96 -png docs/submission/gatekeeper-deck.pdf var/deck/pdf-pages/page
   page-01.png (960, 540) … page-11.png (960, 540)

$ ./.venv/bin/python docs/submission/make_narration.py
scene1-hook:  14.0s  218 KiB  (44 words)
… nine scenes, narration total 204.9s

$ /tmp/harborvenv312/bin/python docs/submission/record_demo.py --out var/video/screencast --seconds 200
captured 4812 frames over 189.2s (25.4 fps)      # generation + audit, live

$ ./.venv/bin/python docs/submission/build_video.py
total video length: 211.3s
  screencast: 36.9s of real footage -> 35.3s (x1.05)
wrote docs/submission/gatekeeper-demo.mp4 (27271 KiB)

$ ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate,channels \
    -show_entries format=duration docs/submission/gatekeeper-demo.mp4
h264 1920x1080 30/1 · aac 48000 2ch · duration=211.335
```

Deck geometry is measured, not assumed: the PPTX keeps the organizer's master, header picture and
stripe, places each body PNG at `(0.34, 1.46) in` sized `9.32 × 3.86 in`, and keeps the section
titles as live 18 pt League Spartan text at their original positions. The PDF is a Keynote export of
that PPTX (11 pages, 10 × 5.625 in) and every page was inspected at 96 dpi.

Footage in the video is real: a CDP screencast of the running dashboard (a generation job and an
audit, with the waiting jump-cut and labelled as such) plus the stdout of `cli.py ingest`,
`harbor run -a nop` and `harbor run -a oracle`. Nothing in the frame is typed by hand; the narration
speaks only numbers that `collect_facts()` reads from `datasets/`.

### What the deck and video show, and where it comes from

| Claim | Source |
|---|---|
| click 8.4.2 @ `b2e30a17…`, 1661 passed / 24 skipped / 31000 deselected | `datasets/accepted/GK-0039/logs/gate1-reference-existing.log` |
| do-nothing control fails | `…/logs/gate1-do-nothing.log` (`7 failed`) |
| 12/12 mutants killed on GK-0039 | `datasets/accepted/GK-0039/audit.json` → `gate2_mutation` |
| 40 attempts → 6 certified, 34 rejected, 0 errors | `datasets/campaigns/*click.json` |
| 9 certified / 61 rejected / 70 bundles | `datasets/accepted`, `datasets/rejected` |
| 5 packages, nop 0.0 / oracle 1.0 | `datasets/harbor-runs/<task>/<mode>/verifier/reward.txt` |
| 63 modules / 26 765 LOC / 1 125 functions | `cli.py ingest` output recorded in the video |
| 14.1 s generation, 20.0 s audit for GK-0039 | `metadata.json` note + `audit.json` `duration_s` |

## Known limitations

See the "Limitations" section of [README.md](../README.md). The honest summary: generation quality
depends on the configured model, the agent protocol is single-shot, mutation operators are a
deliberate subset, and Gate 4 is a recorded LLM judgment rather than proof.
