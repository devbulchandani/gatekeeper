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

@@AUDIT_TABLE@@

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

@@EVAL_SECTION@@

---

## Test suite

```console
$ python -m pytest tests -m "not docker" -q
@@UNIT_COUNT@@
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

---

## Known limitations

See the "Limitations" section of [README.md](../README.md). The honest summary: generation quality
depends on the configured model, the agent protocol is single-shot, mutation operators are a
deliberate subset, and Gate 4 is a recorded LLM judgment rather than proof.
