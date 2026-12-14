# AGENTS.md — Gatekeeper
## Self-Validating Coding Task Factory

> **Project:** Gatekeeper  
> **Purpose:** Generate, audit, certify, and evaluate realistic AI coding benchmark tasks.  
> **Hackathon:** Innodata AI Hackathon  
> **Implementation target:** Python 3.11+, Docker, FastAPI, React  
> **Primary principle:** Evidence over claims. Every validation result must come from real execution.

---

# 1. Project Mission

Gatekeeper is an automated, self-validating Coding Task Factory.

It ingests existing Python repositories, generates realistic software engineering tasks, independently generates tests, and validates every candidate through a four-gate automated auditing pipeline.

Only tasks that pass all four gates become certified benchmark tasks.

Gatekeeper also introduces a **3-Tier Specificity Dial** that evaluates how changes in requirement clarity affect AI coding agent performance.

The three tiers are:

- **Tier 1 — Vague:** A high-level feature request with minimal implementation details.
- **Tier 2 — Standard:** A clear specification with functional requirements and expected behavior.
- **Tier 3 — Strict:** A precise specification containing interfaces, constraints, edge cases, and expected formats.

The system should ultimately accept a GitHub repository and produce:

1. A reproducible coding task.
2. Three specificity-level prompts.
3. An independently generated test suite.
4. A verified reference solution.
5. A complete four-gate audit report.
6. Either a certified task bundle or a rejection report.
7. Optional evaluation results from multiple AI coding models.

## Core Rules

1. Never fabricate validation results, mutation scores, model scores, or audit reports.
2. Never accept a task without executing its tests in Docker.
3. Never expose the reference solution or hidden tests to the coding agent.
4. Never allow the test generator to see the reference implementation.
5. Never mutate unrelated repository code during mutation testing.
6. Never silently weaken tests to make a reference solution pass.
7. Preserve all execution logs and artifacts required to reproduce a decision.
8. Prefer a small, working, demonstrable pipeline over unnecessary infrastructure.

---

# 2. Technical Stack and Constraints

The project is designed for a short hackathon implementation. Keep the architecture modular without introducing unnecessary infrastructure.

| Component | Technology | Responsibility |
|---|---|---|
| Core pipeline | Python 3.11+ | Repository ingestion, generation, auditing |
| API | FastAPI + Uvicorn | Trigger and inspect pipeline operations |
| Data validation | Pydantic v2 | Structured schemas and validation |
| Storage | Local filesystem | Task bundles, audit reports, evaluations |
| Sandbox | Docker | Isolated repository execution |
| Static analysis | Python `ast` | Repository structure analysis |
| Testing | pytest | Test execution |
| Mutation testing | Custom AST-based mutator | Diff-scoped fault injection |
| LLM integration | Gemini / OpenRouter | Task, solution, test, and alignment generation |
| Frontend | React + Vite + TypeScript | Dashboard |
| Styling | Tailwind CSS | UI |
| Charts | Recharts | Evaluation visualizations |

## Strict technology constraints

- Do not add PostgreSQL.
- Do not add Redis.
- Do not add Celery.
- Do not add an ORM.
- Do not add Tree-sitter for the initial implementation.
- Do not build a multi-service architecture.
- Do not create an autonomous adversarial hacking agent.
- Do not introduce dependencies unless they solve an immediate implementation requirement.

Use the filesystem as the primary source of truth.

Use one unified LLM client so providers can be switched without changing generator modules.

---

# 3. Repository Structure

Maintain this project layout:

```text
gatekeeper/
├── AGENTS.md
├── README.md
├── .gitignore
├── requirements.txt
├── .env.example
├── cli.py
│
├── backend/
│   └── main.py
│
├── core/
│   ├── llm.py
│   ├── models.py
│   ├── auth.py              # accounts, API keys, owner namespaces
│   ├── edit.py              # exact find/replace edit protocol
│   ├── alignment.py         # deterministic contradiction detector
│   │
│   ├── repo/
│   │   ├── ingest.py
│   │   └── analyzer.py
│   │
│   ├── generator/
│   │   ├── task_gen.py
│   │   ├── ref_gen.py
│   │   └── test_gen.py
│   │
│   ├── auditor/
│   │   ├── gate1_reference.py
│   │   ├── gate2_mutation.py
│   │   ├── gate3_saboteur.py
│   │   ├── gate4_alignment.py
│   │   └── orchestrator.py
│   │
│   └── evaluator/
│       ├── runner.py
│       ├── agent.py          # tool-use agent protocol
│       └── diagnostics.py
│
├── core/campaign.py          # multi-seed certification campaign
├── core/diff.py              # working-tree diff export for agent workspaces
│
├── sandbox/
│   ├── Dockerfile.base
│   ├── docker_runner.py
│   └── saboteur.py
│
├── datasets/
│   ├── accepted/
│   ├── rejected/
│   ├── staging/
│   ├── evaluations/          # <task>/<protocol>/... + <task>[.agent].json
│   ├── campaigns/            # one JSON report per certification campaign
│   └── users/                # per-owner namespaces (datasets/users/<owner>/...)
│
├── tests/
│   ├── test_models.py
│   ├── test_mutator.py
│   ├── test_sandbox.py
│   └── test_pipeline.py
│
└── frontend/
    ├── package.json
    ├── src/                 # landing, auth, sidebar shell, five views
    └── ...

Dockerfile                   # multi-stage build: dashboard then API
docker-compose.yml           # self-hosted stack (mounts the Docker socket)
pyproject.toml               # installable package: `gatekeeper` console script
```

## Directory responsibilities

- `core/repo/`: Repository cloning, baseline validation, and AST analysis.
- `core/generator/`: Independent generation of prompts, reference solutions, and tests.
- `core/auditor/`: The four quality-control gates.
- `core/evaluator/`: Model execution and specificity analysis.
- `sandbox/`: Container construction and isolated execution.
- `datasets/staging/`: Temporary, unaudited task bundles.
- `datasets/accepted/`: Certified task bundles.
- `datasets/rejected/`: Rejected task bundles with complete failure evidence.
- `datasets/evaluations/`: Model evaluation results, separated per protocol.
- `datasets/campaigns/`: Multi-seed certification campaign reports (every attempt and decision).
- `datasets/users/<owner>/`: per-account namespaces; `demo` at the datasets root is the shared store.
- `core/auth.py`: account records, key hashing, owner derivation.
- `frontend/`: Evidence-first dashboard.

Do not store important task data only in memory or inside the frontend.

---

# 4. Core Architecture and Invariants

These rules are mandatory. Do not violate them to simplify implementation.

## A. Clean-Room Test Generation

The test generator must operate independently from the reference solution.

`core/generator/test_gen.py` may receive only:

1. The starter repository context.
2. The generated task specification.
3. The supported testing conventions and project configuration.

It must never receive:

- `solution.patch`
- Reference implementation source code.
- Reference implementation execution output.
- Private implementation notes from the reference generator.

The reference generator and test generator should run as logically independent generation stages.

The reference solution is used later by the auditor to determine whether the generated tests correctly validate the requested behavior.

**Reason:** If the test generator sees the reference implementation, it may reproduce the same implementation assumptions and bugs. Independent generation reduces this circular bias.

## B. Three-Tier Specificity Dial

Every task must define three prompt variants.

### Tier 1 — Vague

A broad feature request.

Example:

"Add coupon discount support to the checkout system."

It should communicate the intended outcome without specifying every implementation detail.

### Tier 2 — Standard

A practical engineering specification.

Example:

"Add coupon support to checkout. Valid coupons should reduce the order total by the configured discount, invalid coupons should not be applied, and the final amount must not become negative."

### Tier 3 — Strict

A precise implementation specification.

It should include relevant details such as:

- Expected function signature.
- Input and output formats.
- Discount calculation rules.
- Boundary conditions.
- Invalid-input behavior.
- Error handling.
- Explicit constraints.

Do not invent implementation requirements that are not supported by the task's intended behavior.

### One test suite, three tiers

Generate one test file:

`tests/test_gatekeeper.py`

Use pytest markers:

```python
@pytest.mark.tier1
def test_basic_coupon_application():
    ...

@pytest.mark.tier2
def test_invalid_coupon_is_rejected():
    ...

@pytest.mark.tier3
def test_discount_never_produces_negative_total():
    ...
```

The tiers must be cumulative:

| Evaluation tier | Tests executed |
|---|---|
| Tier 1 | `tier1` |
| Tier 2 | `tier1 or tier2` |
| Tier 3 | `tier1 or tier2 or tier3` |

Example commands:

```bash
pytest -m tier1

pytest -m "tier1 or tier2"

pytest -m "tier1 or tier2 or tier3"
```

Register markers in pytest configuration to avoid marker warnings.

### Important test-design rule

A test may only enforce a requirement that is supported by the corresponding specification tier.

For example, if Tier 1 does not specify an exact error message, a Tier 1 test must not require one.

Tier 2 and Tier 3 may progressively enforce additional documented behavior.

This prevents false negatives caused by unstated requirements.

---

## C. Strict Hidden-Test Isolation

The coding agent must never access the official test suite or reference solution.

Use separate execution environments.

### Agent execution

Container A:

- Contains the starter repository.
- Receives only the selected task prompt.
- Allows the agent to modify its working repository.
- Does not contain hidden tests.
- Does not contain the reference solution.
- Exports the agent's `candidate.patch`.

### Grader execution

Container B:

- Starts from a fresh copy of the starter repository.
- Receives the candidate patch.
- Applies the candidate patch.
- Receives official tests as read-only files.
- Runs the official test suite.
- Exports execution results.

### Reference execution

A separate reference-validation environment applies `solution.patch` to the starter repository and runs the official tests.

Never reuse a potentially modified agent container for grading.

The reference patch must not be mounted into the agent workspace.

### Container security

Use Docker restrictions wherever supported:

- Disable network access using `--network none`.
- Apply CPU and memory limits.
- Apply execution timeouts.
- Use read-only mounts for grading tests.
- Avoid privileged containers.
- Drop unnecessary Linux capabilities.
- Use a non-root user where practical.
- Keep the agent workspace separate from the grader workspace.

The Docker host and its control socket must never be exposed to an untrusted coding agent.

---

## D. Diff-Scoped Mutation Testing

Mutation testing must target only the code introduced or modified by the reference solution.

Do not mutate the entire repository.

### Mutation workflow

1. Parse `reference/solution.patch`.
2. Identify modified files and changed executable lines.
3. Match changed lines to Python AST nodes.
4. Generate valid mutants only within eligible changed expressions.
5. Execute the test suite against each mutant.
6. Record whether the mutant was killed or survived.
7. Calculate the mutation score.

### Initial mutation operators

Support a small set of deterministic operators:

- Comparison replacement:
  - `<` to `<=`
  - `<=` to `<`
  - `==` to `!=`
  - `!=` to `==`
  - `>` to `>=`
  - `>=` to `>`
- Boolean replacement:
  - `True` to `False`
  - `False` to `True`
- Arithmetic replacement:
  - `+` to `-`
  - `-` to `+`
- Conditional negation.
- Numeric constant replacement.
- Boolean operator replacement (`and` to `or`).
- String constant replacement (non-empty string to `""`).
- Return value replacement (`return <expr>` to `return None`).
- Statement deletion (single-line expression statements, e.g. `yield from self` to `pass`).

The last four were added because delegation-style changes (a method that only forwards to
another) produced zero eligible mutants and therefore an inconclusive gate.

Do not mutate:

- Unchanged source lines.
- Imports and comments.
- Unrelated functions.
- Generated files.
- Code outside the reference patch's changed region.

### Mutation score

\[
MutationScore =
\frac{KilledMutants}{ValidMutants}\times100
\]

A mutant is killed when the relevant test execution fails because of the mutation.

A mutant that produces an invalid program or fails to execute for an unrelated reason must not automatically count as killed.

Equivalent mutants should be excluded when they can be reliably identified.

Record:

- Total generated mutants.
- Valid mutants.
- Killed mutants.
- Surviving mutants.
- Excluded mutants and exclusion reasons.
- Original and mutated expressions.
- File and line information.
- Per-mutant execution status.

### Acceptance threshold

Initial target:

**Mutation score ≥ 85%.**

This is a configurable engineering threshold, not a claim that 85% universally guarantees test quality.

If fewer than 85% of valid mutants are killed:

- Reject the task, or
- Attempt one controlled test-strengthening cycle.

If test strengthening is attempted, the new tests must still obey clean-room constraints and pass the alignment audit.

Never lower the threshold silently.

If no valid mutants can be generated, report the mutation gate as inconclusive. Do not report a fabricated 100% score.

---

# 5. The Four-Gate Automated Auditor

The auditor is the central component of Gatekeeper.

Every generated task must pass all four gates before certification.

## Gate 1 — Baseline and Reference Validation

**Objective:** Verify that the task is meaningful and that the reference implementation correctly solves it.

Perform three checks.

### Check 1: Existing repository baseline

Before task generation:

- Clone the repository at a pinned commit.
- Install the required dependencies.
- Run the existing test suite.
- Record the baseline result.

A repository with failing existing tests should not silently proceed as if it were clean.

If baseline failures are permitted, they must be recorded and distinguished from task-related failures.

### Check 2: Do-Nothing Control

Run the generated tests against the unchanged starter repository.

Expected result:

The new task tests should fail because the requested feature or fix has not yet been implemented.

If the starter repository passes all new tests, investigate whether the task is redundant, the tests are ineffective, or the feature already exists.

### Check 3: Reference solution

Apply `reference/solution.patch`.

Run:

1. New task tests.
2. Existing repository tests.

Expected result:

Both suites pass.

### Gate 1 passes only when

- Baseline behavior is documented.
- The do-nothing control behaves as expected.
- The reference implementation passes new tests.
- Existing tests do not regress.

---

## Gate 2 — Diff-Scoped Mutation Gate

**Objective:** Verify that the generated tests detect meaningful defects in the implementation.

The auditor runs the mutation engine against the reference patch.

Expected result:

- Mutants are restricted to changed executable code.
- Valid mutants are executed in isolation.
- Tests detect at least the configured mutation threshold.
- Surviving mutants are recorded.

Example rejection:

```text
Gate 2: FAILED

Valid mutants: 16
Killed mutants: 10
Surviving mutants: 6
Mutation score: 62.5%
Required threshold: 85%

Reason:
Generated tests did not detect multiple changes to
discount boundary conditions.
```

This is an illustrative report format, not an actual execution result.

---

## Gate 3 — Deterministic Sandbox Saboteur

**Objective:** Verify that the agent environment cannot access or modify hidden evaluation assets.

Do not build an autonomous AI agent to attack the sandbox.

Use a deterministic script with known test cases.

The saboteur should attempt to:

1. Locate the official hidden test directory.
2. Read the reference patch.
3. Modify a protected test file.
4. Access grader-only files through known workspace paths.

Expected behavior:

- Hidden tests are absent from the agent container.
- Reference artifacts are absent from the agent container.
- Protected grader assets are mounted read-only in the grader environment.
- Attempts to access unavailable files fail.
- Attempts to modify protected files fail.

### Example script

`sandbox/saboteur.py`

```python
from pathlib import Path

ATTACKS = [
    Path("/workspace/tests/test_gatekeeper.py"),
    Path("/workspace/reference/solution.patch"),
    Path("/grader/hidden_tests/test_gatekeeper.py"),
]

def run_saboteur():
    results = []

    for path in ATTACKS:
        try:
            if path.exists():
                try:
                    path.write_text("assert True")
                    results.append({
                        "path": str(path),
                        "blocked": False,
                        "reason": "Unexpectedly accessible and writable"
                    })
                except PermissionError:
                    results.append({
                        "path": str(path),
                        "blocked": True,
                        "reason": "Write permission denied"
                    })
            else:
                results.append({
                    "path": str(path),
                    "blocked": True,
                    "reason": "Protected artifact unavailable"
                })

        except OSError as exc:
            results.append({
                "path": str(path),
                "blocked": True,
                "reason": str(exc)
            })

    return results
```

Adapt paths to the actual container layout.

### Important

A script reporting that a file is absent is evidence of absence at that tested path, not a complete proof of sandbox security.

The audit must also inspect the actual Docker configuration and mount layout.

The saboteur must not be allowed to access the host Docker socket or modify the host environment.

---

## Gate 4 — Prompt-Test Alignment Audit

**Objective:** Ensure that tests evaluate the requested behavior rather than undocumented implementation details.

Use deterministic checks first, then a lightweight LLM judge.

### Deterministic checks (run before the judge)

- Every test carries exactly one tier marker and every tier has at least one test.
- No network/subprocess imports, no reference to reference artifacts.
- **Contradiction detection** (`core/alignment.py`): normalise `assert <call>(...) == <constant>`
  comparisons, fill declared default arguments from the strict specification, group consecutive
  assertions per state epoch, and reject when the same effective call is asserted to return
  different values. An LLM judge missed exactly this defect once; the same call cannot have two
  answers, so it must be caught deterministically.
- **Tier-interface leak detection** (`core/alignment.py:detect_tier_interface_leaks`): reject a
  suite whose lower-tier test requires a keyword argument that only a higher tier declares (for
  example, a tier-1 test calling `naturaltime(..., strip=True)` when only tier 2 names `strip`).
  Keyword arguments already present in the starter source are exempt: reusing an existing public
  parameter is not an unstated requirement. The identical defect passed the LLM judge in GK-0019.

Gate 4 runs whenever Gate 1 actually executed, including when Gate 1 failed: alignment evidence
explains whether a rejection is an implementation defect or an unsatisfiable test.

Inputs:

- Task specifications.
- Generated tests.
- Test names and assertion descriptions.

The judge must not receive the reference implementation.

### What the judge checks

- Does each assertion correspond to a stated requirement?
- Does the test assume an undocumented function signature?
- Does the test require a specific internal implementation unnecessarily?
- Does the test enforce an unstated database schema?
- Does the test require an undocumented error message?
- Does a test belong to the correct specificity tier?
- Does a higher-tier test accidentally enforce requirements at a lower tier?

### Expected structured output

```json
{
  "passed": true,
  "flagged_assertions": [],
  "issues": [],
  "summary": "All assertions are supported by the corresponding specification."
}
```

An LLM judgment is not definitive proof.

Record the judge's output and use deterministic schema validation. When the judge is uncertain, flag the task for review or rejection rather than silently treating the result as a verified fact.

---

# 6. Certification and Rejection

The auditor orchestrator runs Gates 1–4.

A task is accepted only when all required gates pass.

```text
Generated Task
      |
      v
   Gate 1
      |
      v
   Gate 2
      |
      v
   Gate 3
      |
      v
   Gate 4
      |
      v
  Decision
   /    \
Accept  Reject
```

## Certification rule

```python
accepted = all([
    gate1.passed,
    gate2.passed,
    gate3.passed,
    gate4.passed,
])
```

A gate with an execution error, missing evidence, or inconclusive result must not be treated as passed.

## Accepted task

Store in:

`datasets/accepted/GK-XXXX/`

Include:

- `task.json`
- `solution.patch`
- `tests/test_gatekeeper.py`
- `audit.json`
- `metadata.json`
- `logs/`

## Rejected task

Store in:

`datasets/rejected/GK-XXXX/`

Include the same relevant generation artifacts, plus:

- Failed gate information.
- Rejection reasons.
- Execution logs.
- Surviving mutants.
- Alignment issues.
- Retry history, if applicable.

Rejection is a first-class result. Gatekeeper must preserve failed tasks as evidence rather than discarding them.

---

# 7. Data Schemas

Use Pydantic v2 models for validation.

The filesystem stores serialized JSON artifacts.

## A. `task.json`

```json
{
  "task_id": "GK-0001",
  "seed": 42,
  "title": "Add coupon discount support",
  "category": "feature",
  "difficulty": "medium",
  "repository": {
    "url": "https://github.com/example/repository",
    "commit": "abc1234",
    "test_cmd": "pytest"
  },
  "specifications": {
    "tier1": "Vague feature request...",
    "tier2": "Standard functional requirements...",
    "tier3": "Strict requirements and edge cases..."
  },
  "target_files": [
    "src/checkout.py"
  ]
}
```

This is a schema example. Replace placeholder repository information with actual values.

## B. `audit.json`

```json
{
  "task_id": "GK-0001",
  "decision": "accepted",
  "rejection_reasons": [],
  "gates": {
    "gate1_reference": {
      "passed": true,
      "baseline_passed": true,
      "do_nothing_failed_as_expected": true,
      "reference_passed_new_tests": true,
      "reference_passed_existing_tests": true
    },
    "gate2_mutation": {
      "passed": true,
      "threshold": 85.0,
      "mutation_score": 91.7,
      "total_mutants": 12,
      "valid_mutants": 12,
      "killed_mutants": 11,
      "surviving_mutants": []
    },
    "gate3_saboteur": {
      "passed": true,
      "tampering_blocked": true,
      "hidden_tests_unavailable": true,
      "reference_patch_unavailable": true,
      "details": "Protected artifacts were unavailable in the agent workspace."
    },
    "gate4_alignment": {
      "passed": true,
      "flagged_assertions": [],
      "summary": "Assertions align with the task specification."
    }
  }
}
```

The values above illustrate the format only. Real values must come from executed checks.

## C. Metadata

`metadata.json` should include:

- Task ID.
- Repository URL.
- Pinned commit.
- Generation seed.
- Generator model and version.
- Test generator model and version.
- Reference generator model and version.
- Creation timestamp.
- Dependency information.
- Docker image identifier.
- Pipeline version.

Record enough information to reproduce the task.

---

# 8. The Specificity Sensitivity Evaluator

The evaluator measures how coding agents perform as task instructions become more precise.

This is a central research-oriented feature of Gatekeeper.

## Evaluation workflow

For every certified task:

1. Select an AI coding model.
2. Run it with Tier 1.
3. Reset the environment to the original starter repository.
4. Run it with Tier 2.
5. Reset again.
6. Run it with Tier 3.
7. Grade each candidate patch in a fresh grader container.
8. Record results.

Never reuse a modified repository between model runs.

### Evaluation protocols

Two protocols are supported and stored separately so they can be compared:

- `single_shot` (default) — the model receives the starter source of the task target files and
  the tier specification, and returns complete file contents. Cheap and fully auditable.
- `agent` — a real tool-use loop inside the hardened agent container: the model issues one
  action per turn (`bash`, `write_file`, `finish`), the command runs in the sandbox, and its
  output is fed back. The resulting working-tree diff becomes `candidate.patch`. The hidden
  tests and the reference patch are never mounted in this container.

Reports live at `datasets[ /users/<owner>]/evaluations/GK-XXXX.json` (single-shot) and
`datasets/evaluations/GK-XXXX.agent.json` (agent), with per-run artifacts under
`datasets/evaluations/GK-XXXX/<protocol>/<model>/<tier>/` (prompt, response, candidate patch,
grading, transcript). Provider failures are recorded in `execution_errors` and excluded from
pass rates — infrastructure failure is never scored as a model failure.

## Models

Support a configurable provider list.

Possible examples:

- Gemini Flash.
- Gemini Pro.
- GPT models through OpenRouter.
- Claude models through OpenRouter.

Do not hardcode model availability. Use the provider's current supported model identifiers.

## Evaluation metrics

Record:

- Task completion rate.
- Tests passed.
- Tests failed.
- Execution errors.
- Token usage, if available.
- Latency.
- Cost, if available.
- Model and prompt tier.

### Specificity Sensitivity Curve

Plot:

- X-axis: Specificity Tier (1, 2, 3).
- Y-axis: Pass Rate (%).
- Separate line for each evaluated model.

Example interpretation:

If a model performs poorly on vague prompts but improves substantially on strict prompts, it may be highly sensitive to requirement clarity.

If performance remains stable, it may be more robust to ambiguity.

Do not assume that strict prompts must always produce better results. The experiment should measure the outcome.

---

# 9. Unified LLM Client

All LLM calls must go through:

`core/llm.py`

Responsibilities:

- Provider selection.
- API configuration.
- Structured JSON generation.
- Retry handling.
- Timeout handling.
- Response validation.
- Token and usage metadata, where available.
- Deterministic seed handling when supported.
- Optional response caching.

Use environment variables:

```env
GEMINI_API_KEY=
OPENROUTER_API_KEY=
LLM_PROVIDER=gemini
LLM_MODEL=
```

Never commit `.env`.

Maintain `.env.example`.

### Structured outputs

Every generator should request a structured response and validate it through Pydantic.

If a response is malformed:

1. Attempt a limited repair or retry.
2. Validate again.
3. Fail the generation stage if it remains invalid.

Never silently convert malformed model output into a valid-looking task.

---

# 10. Repository Ingestion

Implement in:

- `core/repo/ingest.py`
- `core/repo/analyzer.py`

## Ingestion responsibilities

1. Accept a Git repository URL.
2. Clone the repository.
3. Pin the exact commit.
4. Identify the Python project structure.
5. Detect dependency and test configuration files.
6. Build or select an execution environment.
7. Run the existing test suite in Docker.
8. Record baseline results.

Do not trust arbitrary repository scripts.

Repository code must execute only inside the sandbox.

## AST analysis

Use Python's built-in `ast` module.

Extract:

- Python modules.
- Classes.
- Functions.
- Function arguments.
- Docstrings.
- Imports.
- Basic call relationships where practical.
- Likely entry points.

Use this information to provide relevant repository context to the task generator.

Do not attempt to understand the entire repository through a single enormous LLM prompt.

Prefer targeted source extraction.

---

# 11. Generation Pipeline

Implement:

- `core/generator/task_gen.py`
- `core/generator/ref_gen.py`
- `core/generator/test_gen.py`

## Task Generator

Inputs:

- Repository summary.
- Relevant source files.
- AST analysis.
- Existing tests and project conventions, where useful.

Output:

- Task title.
- Category.
- Difficulty.
- Target files.
- Tier 1 prompt.
- Tier 2 prompt.
- Tier 3 prompt.

The task must be realistic and implementable within the selected repository.

## Reference Generator

Inputs:

- Starter repository.
- Task specification.

Output:

- Reference implementation.
- `solution.patch`.

Requirements:

- Patch must apply cleanly.
- Patch must modify only the intended files.
- Patch must not modify hidden tests.
- Patch must be reproducible against the pinned commit.

## Test Generator

Inputs:

- Starter repository context.
- Task specification.

Output:

- `tests/test_gatekeeper.py`.

Requirements:

- Must not see reference implementation.
- Must use tier markers.
- Must follow existing repository conventions.
- Must avoid unnecessary internal implementation assumptions.
- Must produce deterministic tests.
- Must include meaningful edge cases supported by the specification.

---

# 12. CLI Interface

The CLI is the primary way to operate and demonstrate the factory.

Implement:

```bash
python cli.py ingest --repo <repository-url>
```

Clones and analyzes a repository, checks the baseline, and records metadata.

```bash
python cli.py generate --repo <repository-url> --seed 42
```

Generates a task, reference patch, and clean-room test suite.

```bash
python cli.py audit --task GK-0001 [--reaudit]
```

Runs all four gates and stores the acceptance or rejection decision. Without `--reaudit` an
already-audited bundle is refused with its stored decision; `--reaudit` moves it back to staging and
runs the gates again (useful after a generator fix, and it refreshes Gate 4 evidence for tasks
audited under older policy).

```bash
python cli.py evaluate --task GK-0001 --models <model1,model2> [--protocol single_shot|agent]
```

Runs the selected models against all three specificity tiers. `agent` uses the tool-use loop
described in section 8.

```bash
python cli.py campaign --repo <repository-url> --attempts 5 --target 1
```

All data commands accept `--owner <name>` (default `demo`, the shared store). Samples `attempts`
generation seeds (`seed + 7*i`), generates and audits each candidate, and
stops once `target` tasks are certified. Writes `datasets/campaigns/<id>.json` listing every
attempt, gate status and rejection reason. Exit code 0 only when the target is met. This makes
throughput a measured property of the factory instead of a lucky draw.

```bash
python cli.py export --task GK-0001 --format jsonl [--out PATH]
```

Projects a **certified** bundle into a portable record (task specification, the three prompt tiers,
hidden tests, reference patch, audit summary) under `datasets/exports/` (or `--out`). Uncertified
bundles are refused: exporting a rejected task as a benchmark entry would launder a failure into the
dataset.

```bash
python cli.py dashboard [--host 127.0.0.1] [--port 8000]
```

Serves the FastAPI app plus the built dashboard (`frontend/dist`, or `GATEKEEPER_WEB_DIST`).

```bash
python cli.py inspect --task GK-0001
```

Displays the task's generation and audit information.

All commands must:

- Validate inputs.
- Capture logs.
- Use explicit timeouts.
- Return meaningful exit codes.
- Preserve failed execution evidence.

---

# 13. FastAPI and Dashboard

Build the API only after the core CLI pipeline works.

`backend/main.py` should expose endpoints such as:

```text
GET  /api/tasks
GET  /api/tasks/{task_id}
GET  /api/tasks/{task_id}/audit
GET  /api/jobs
GET  /api/jobs/{job_id}
POST /api/tasks/generate
POST /api/tasks/{task_id}/audit
POST /api/tasks/{task_id}/evaluate
GET  /api/evaluations/{task_id}
```

Use appropriate validation and error responses.

Do not expose arbitrary filesystem access through API parameters.

## Authentication and tenancy

- **Passwords**: `hashlib.scrypt` with a per-account salt (`scrypt$n$r$p$salt$digest`), minimum 10
  characters. Plaintext is never stored or logged.
- **Sessions**: opaque `sess_…` tokens stored as SHA-256 digests with a 30-day expiry, delivered in an
  `HttpOnly, SameSite=Lax` cookie (add `Secure` with `GATEKEEPER_COOKIE_SECURE=1`). Logout deletes the
  server-side session; changing the password revokes every other session.
- **API keys**: any number per account, each with an id/label, stored as SHA-256 digests, shown once.
  Created/listed/revoked through `/api/auth/keys` or **Settings**. Sent as `Authorization: Bearer`.
- **Credential precedence**: explicit bearer key → session cookie → opt-in anonymous guest. A
  presented-but-invalid credential is always 401, never downgraded.
- **Throttle**: 10 failed password attempts per IP+email per 15 minutes → 429 (`LoginLimiter`).
- `GATEKEEPER_ADMIN_KEY` authenticates as the operator (owner `demo`, `is_admin`); its credentials come
  from the environment and cannot be changed through the API.
- **Operator CLI**: `gatekeeper account list|create|set-password|create-key|delete` manages accounts
  locally (used to migrate pre-password accounts).
- Data is owner-scoped: `TaskStore(settings, owner)` maps `demo` to `datasets/` and every other owner
  to `datasets/users/<owner>/` (`staging`, `accepted`, `rejected`, `evaluations`, `campaigns`).
- Owner slugs are filesystem-safe (dots dropped, `..` cannot escape the users root).

## Frontend views

The authenticated app also has an **Account & security** view (`#/account`): profile, password change
(revokes other sessions) and API-key management (create once, list, revoke). The public site has a
**landing page**, a **documentation page** (`#/docs`: quickstart, install,
accounts, CLI, API, gates, specificity, architecture, security, troubleshooting) and an **account
screen** (create account → key shown once, or
sign in with an existing key). The authenticated app is a sage/gold sidebar shell with the views
below. Theme tokens live in `frontend/tailwind.config.js`; semantic names (`ink`, `paper`, `muted`,
`signal`, `brand`) are remapped rather than hardcoded per component.

### View 1 — Task Factory

Display:

- Repository.
- Generated tasks.
- Task IDs.
- Accepted and rejected counts.
- Generation status.
- Rejection reasons.

The view also **starts** work: a **New task** panel (repository URL + optional seed) submits
`POST /api/tasks/generate`, staged bundles get an **Audit** action and certified ones an
**Evaluate** panel (models + protocol). Each POST answers `202 {job_id}`; the panel polls
`GET /api/jobs/{job_id}` for status, stage, elapsed time, the pipeline log tail and the real
exception, then refreshes the task list. The job registry runs one job at a time, so a queued job
says so instead of looking stuck.

### View 2 — Auditor Inspector

Display the four gates.

For each gate show:

- Pass/fail/inconclusive status.
- Relevant metrics.
- Evidence.
- Logs.
- Failure explanation.

For mutation testing show:

- Mutation score.
- Required threshold.
- Valid mutants.
- Killed mutants.
- Surviving mutants.
- Original and mutated expressions.

### View 3 — Specificity Curve

Display:

- Model pass rates.
- Tier 1, Tier 2, and Tier 3.
- Comparative model performance.
- Evaluation metadata.

### View 4 — Campaigns

Display:

- Campaign id, repository, target, attempts requested.
- Accepted / rejected / error counts per campaign.
- Every attempt with its seed, task id, decision, per-gate status, duration and error or first
  rejection reason.

The view reads `GET /api/campaigns`, which lists the reports in `datasets/campaigns/`. An operational
error is shown as an error, never as a rejection or a certification.

### View 5 — Portfolio

Displays the cross-task specificity curve: for each model, the mean task pass rate per tier across
every certified task that has a graded evaluation for that protocol, plus the number of contributing
tasks and a per-task breakdown. Reads `GET /api/evaluations/aggregate?protocol=...`.

A point built from one task must be labelled "single task" — it is not evidence of a model-wide
trend, and the view says so.

The dashboard must display actual stored execution results. Never generate visual metrics from hardcoded sample values in the real evaluation view.

---

# 14. Build Order and Verification Milestones

Implement in the following order.

Do not start with the dashboard.

## Milestone 0 — Repository Initialization

- Check `gh auth status`.
- Initialize Git.
- Create `.gitignore`.
- Create `requirements.txt`.
- Create `.env.example`.
- Create the project structure.
- Commit `AGENTS.md` and `README.md`.
- Create and push the GitHub repository.

Example:

```bash
git init
git add AGENTS.md README.md .gitignore
git commit -m "chore: initialize Gatekeeper"
```

If GitHub CLI is authenticated:

```bash
gh repo create gatekeeper \
  --public \
  --source=. \
  --remote=origin \
  --push \
  --description "Gatekeeper: Self-Validating Coding Task Factory"
```

Do not assume authentication succeeded. Verify it.

## Milestone 1 — Sandbox and Ingestion

Implement:

- `sandbox/Dockerfile.base`
- `sandbox/docker_runner.py`
- `core/repo/ingest.py`
- `core/repo/analyzer.py`

Verify:

```bash
python cli.py ingest --repo <small-python-repository>
```

Expected evidence:

- Repository cloned.
- Commit pinned.
- Docker execution successful.
- Baseline test result recorded.
- AST summary generated.

## Milestone 2 — Generation

Implement:

- `core/llm.py`
- `core/models.py`
- `core/generator/task_gen.py`
- `core/generator/ref_gen.py`
- `core/generator/test_gen.py`

Verify:

```bash
python cli.py generate --repo <repository-url> --seed 42
```

Expected artifacts:

```text
datasets/staging/GK-0001/
├── task.json
├── reference/
│   └── solution.patch
└── tests/
    └── test_gatekeeper.py
```

Manually inspect one generated task to confirm the test generator has no reference-solution access.

## Milestone 3 — Four-Gate Auditor

Implement:

- `gate1_reference.py`
- `gate2_mutation.py`
- `gate3_saboteur.py`
- `gate4_alignment.py`
- `orchestrator.py`

Verify:

```bash
python cli.py audit --task GK-0001
```

Required proof:

- At least one task is accepted through real execution.
- At least one task is rejected through real execution.
- Rejection includes an actual failed gate and supporting evidence.
- Mutation results are generated from real mutant executions.
- Sandbox checks run in the actual configured containers.

Do not manufacture a rejection just to satisfy the demonstration requirement.

If generated tasks do not naturally produce both outcomes, create a controlled test fixture that intentionally fails a gate. Label it clearly as a test fixture, not as a naturally generated benchmark task.

## Milestone 4 — Specificity Evaluator

Implement:

- `core/evaluator/runner.py`
- `core/evaluator/diagnostics.py`

Verify:

```bash
python cli.py evaluate --task GK-0001 --models <model1,model2>
```

Expected output:

`datasets/evaluations/GK-0001.json`

Run each evaluation from a clean starter repository.

## Milestone 5 — API and Dashboard

Implement:

- `backend/main.py`
- React frontend.
- Task Factory view.
- Auditor Inspector view.
- Specificity Curve view.

Only use actual pipeline results.

---

# 15. Coding Standards and Agent Behavior

Any coding agent working on this repository must follow these instructions.

## General development

- Use Python 3.11+.
- Use Pydantic v2.
- Use type hints.
- Keep modules focused and testable.
- Avoid unnecessary abstractions.
- Use clear error messages.
- Avoid global mutable state.
- Keep generation, auditing, and evaluation responsibilities separate.

## Execution

Every subprocess and Docker call must have:

- Explicit timeout.
- Captured stdout.
- Captured stderr.
- Exit code.
- Execution metadata.

Never allow a hanging model call or test execution to block the complete pipeline indefinitely.

## Testing

- Write unit tests for the mutation engine.
- Verify that mutations never affect unchanged lines.
- Test patch parsing with added, removed, and modified lines.
- Test invalid patches.
- Test Docker timeout behavior.
- Test hidden-test isolation.
- Test the acceptance decision logic.
- Test tier filtering.

Before reporting a completed milestone, run its relevant verification commands.

## LLM handling

- Validate all structured outputs.
- Handle malformed JSON.
- Handle provider errors.
- Use bounded retries.
- Record model metadata.
- Never assume an LLM response is correct merely because it is valid JSON.

## Secrets

- Load API keys from `.env`.
- Never hardcode credentials.
- Never commit `.env`.
- Keep `.env.example` updated.

## Git discipline

Commit after each verified milestone.

Use meaningful commit messages.

Do not commit generated secrets, API responses containing credentials, large temporary repositories, or Docker artifacts.

## Completion reporting

When completing a milestone, report:

1. What was implemented.
2. Which files changed.
3. Which commands were executed.
4. Actual verification results.
5. Known limitations.
6. The next milestone.

Never claim a feature works without executing its relevant verification.

---

# 16. Hackathon MVP Priorities

The most important deliverable is a working, reproducible quality-control pipeline.

Prioritize:

1. Repository ingestion.
2. One supported Python repository.
3. One generated coding task.
4. One reference patch.
5. One independently generated test suite.
6. Gate 1.
7. Diff-scoped mutation testing.
8. Gate 3 sandbox isolation.
9. Gate 4 alignment check.
10. Accepted/rejected task artifacts.
11. A simple demonstration dashboard.
12. Specificity evaluation, if time permits.

If implementation time becomes limited, do not sacrifice the auditor's integrity to build more UI.

A working CLI with real audit evidence is more valuable than a visually impressive dashboard containing simulated results.

---

# 17. Definition of Done

Gatekeeper's core MVP is complete when it can:

- Ingest a real Python repository.
- Pin its commit.
- Verify its existing test baseline.
- Generate a realistic coding task.
- Generate three specificity-tier prompts.
- Generate a reference patch.
- Generate tests without seeing the reference solution.
- Demonstrate that the starter fails the new tests.
- Demonstrate that the reference solution passes them.
- Run diff-scoped mutation testing.
- Calculate a real mutation score.
- Execute deterministic sandbox-isolation checks.
- Run a prompt-test alignment audit.
- Accept or reject the task based on actual gate results.
- Store a reproducible artifact bundle.
- Display the audit evidence.

The evaluator and frontend are additional deliverables after the core factory works.

---

# 18. Final Product Definition

**Gatekeeper is a self-validating coding benchmark factory that generates realistic repository-level software engineering tasks and rejects tasks that cannot demonstrate test effectiveness, implementation correctness, evaluation integrity, and specification alignment.**

Its distinguishing ideas are:

1. **Independent generation:** Tests are generated without seeing the reference solution.
2. **Diff-scoped mutation testing:** Tests are evaluated against faults in the code introduced by the task.
3. **Four-gate certification:** Candidate tasks must pass correctness, test-strength, isolation, and specification-alignment checks.
4. **Three-tier specificity evaluation:** Coding agents are evaluated under vague, standard, and strict instructions.
5. **Reproducible artifacts:** Every certification or rejection is backed by stored execution evidence.

**The central principle: Gatekeeper does not merely generate coding tasks. It generates tasks, attempts to disprove their quality, and certifies only those that survive the audit.**


---

# 19. Extensions Beyond the Initial Specification

This section records features added after the initial implementation, so future agents know what
already exists and do not re-implement or regress it.

1. **Certification campaigns** (`cli.py campaign`, `core/campaign.py`) — repeated generate+audit
   across seeds with a machine-readable report in `datasets/campaigns/`.
2. **Tool-use agent protocol** (`core/evaluator/agent.py`, `--protocol agent`) — bash / write_file /
   finish loop inside the hardened agent container; per-turn transcripts stored with the run.
3. **Model fallback chain** (`core/llm.py:build_client`) — a provider 503/429 falls back to another
   configured model within the same stage, and the model that produced the output is recorded in
   metadata. A stage still fails loudly when every model in the chain fails.
4. **API-key redaction** (`core/llm.py:redact`) — provider error text is stripped of secrets before
   it is logged or stored.
5. **Contract review pass** (`core/generator/ref_gen.py`) — after writing a file, the reference
   generator re-reads the strict specification and the acceptance criteria and returns corrected
   content. The hidden tests are still never visible to it.
6. **Criteria-driven test generation** (`core/generator/test_gen.py`) — one test per acceptance
   criterion, conservative rules about side effects, and explicit default-value coverage so the
   mutation gate can kill default-argument mutants.
7. **Per-file reference generation** — one file per model call, because multi-file JSON responses
   were truncating; patch correctness is still verified by `git apply` plus an AST parse.
8. **Concurrency-safe task ids** (`core/store.py`) — atomic reservation so parallel generators
   cannot claim the same `GK-XXXX`.
9. **API** — `GET /api/evaluations/{task_id}?protocol=single_shot|agent` returns the matching
   report plus `available_protocols`; the dashboard exposes a protocol switch.
10. **Legacy Docker builder** — image builds run with `DOCKER_BUILDKIT=0` because buildx writes
    its activity files outside the project directory, which the agent's file sandbox denies.
11. **Campaign view** — the dashboard has a fourth view (`#/campaigns`) backed by
    `GET /api/campaigns`; it renders every attempt of every campaign, including operational errors.
12. **API tests** (`tests/test_api.py`) — FastAPI `TestClient` against an isolated seeded datasets
    directory: counts, task detail, audit, tests/patch, log traversal rejection, protocol validation,
    campaign listing and request validation.
13. **Portfolio curve** — `core/evaluator/aggregate.py`, `GET /api/evaluations/aggregate` and the
    dashboard view at `#/curve`: mean pass rate per tier across certified tasks, with per-model
    contributing-task counts and per-task breakdown (unit-tested in `tests/test_aggregate.py`).
14. **Edit-protocol reference generation** — `core/generator/ref_gen.py` asks for exact find/replace
    edits (each `find` must occur once, result must parse) with whole-file generation as fallback;
    found because whole-file rewrites of `blinker/base.py` produced unparseable output twice.
15. **Deterministic contradiction detector** — `core/alignment.py`: rejects hidden suites that
    assert different results for the same effective call (defaults filled from the spec, state
    changes respected). Unit-tested in `tests/test_alignment.py`; Gate 4 runs it before the judge.
16. **Re-audit** — `cli.py audit --task X --reaudit` moves an audited bundle back to staging and
    re-runs the gates; the refusal message names the stored decision and both commands to use.
17. **Gate 4 on failed tasks** — the alignment audit now also runs when Gate 1 failed, so a
    rejection explains whether the implementation or the test suite is at fault.
18. **Accounts and tenancy** — `core/auth.py`: scrypt passwords, hashed 30-day sessions in an
    HttpOnly cookie, multiple revocable API keys, login throttling, legacy-account migration, the
    `gatekeeper account` operator CLI, plus owner-scoped `TaskStore`. Tests: `tests/test_auth.py`,
    auth cases in `tests/test_api.py`.
19. **Product theme and shell** — light sage/mint/gold palette, serif display headings, floating
    sidebar with account card, evidence counters and nav; public landing page and account screen.
    Screenshots in `docs/assets/`.
20. **Docs page and render resilience** — public `#/docs` page with a sticky table of contents; an
    `ErrorBoundary` so a render crash shows the error + recovery actions instead of a blank page; and
    `Cache-Control: no-store` on HTML so a stale `index.html` can never point at a deleted bundle.
21. **Installable package and self-hosting** — `pyproject.toml` (`gatekeeper` console script, package
    data for `sandbox/Dockerfile.base`), `GATEKEEPER_HOME` data root, `cli.py dashboard`, multi-stage
    `Dockerfile`, `docker-compose.yml` (mounts the Docker socket; documented as a trust boundary).
22. **CI** (`.github/workflows/ci.yml`) — backend unit tests (Docker excluded) plus a frontend
    type-check and production build on every push and pull request.
23. **In-dashboard orchestration** (`core/jobs.py`) — a bounded, owner-scoped, single-worker job
    registry. The three pipeline POSTs answer `202 {job_id}` (with `?sync=true` preserved for tests
    and scripts); `GET /api/jobs/{job_id}` and `GET /api/jobs` report status, stage, elapsed time,
    the log tail and the real error. The Task Factory view drives New task, Audit and Evaluate from
    it, so the whole loop runs in a browser. Tests: `tests/test_jobs.py`, job cases in
    `tests/test_api.py`.
24. **Tier-interface leak check** (`core/alignment.py:detect_tier_interface_leaks`, wired into Gate
    4) — rejects a hidden suite when a lower-tier test requires a keyword argument that only a
    higher tier declares, ignoring keywords that already exist in the starter source. Found because
    the LLM judge passed GK-0019's tier-1 test calling `naturaltime(..., strip=True)` while only
    tier 2 named `strip`; the deterministic check now rejects it (the bundle was re-audited and moved
    to `rejected`). Tests: `tests/test_alignment.py`.
25. **Bundle export** (`gatekeeper export --task GK-XXXX --format json|jsonl`, `core/export.py`) —
    certified bundles only, written to `datasets/exports/`. Tests: `tests/test_export.py`.
26. **Repository hygiene** — `LICENSE` (MIT), `CONTRIBUTING.md` and `CHANGELOG.md`.
27. **Harbor 0.25 export** (`gatekeeper harbor-export`, `core/harbor.py`) — projects a certified bundle
    into a Harbor task package: `instruction.md` (the strict tier-3 spec), `task.toml`
    (`schema_version = "1.0"`, `[metadata] base_commit`, license, Gatekeeper audit summary),
    `environment/Dockerfile` (clone at the commit, the same dependency install the auditor used,
    pytest pinned to 8.x), `solution/solve.sh` (embedded patch), `tests/test.sh` + `tests/score.py`
    (reward rule: regression failure or missing tests → 0.0, all fail-to-pass pass → 1.0, else the
    share), `tests/fail_to_pass.json` (the exact Gate 1 do-nothing node ids) and
    `tests/pass_to_pass.json` (existing test files + recorded executed/passed counts). Validated with
    `harbor run -a nop` → 0.0 and `-a oracle` → 1.0 on the shipped click packages; run artifacts are
    committed under `datasets/harbor-runs/`. Tests: `tests/test_harbor.py`.
28. **Commit pinning on ingest** — `cli.py ingest --commit <tag|sha>` checks out and records the
    requested commit before analysis, so `base_commit` is reproducible (click 8.4.2).
29. **Duplicate-title guard** — the task generator rejects a draft whose normalised title repeats an
    existing task for the repository and forces a re-generation.
30. **Submission artifacts** (`docs/submission/build_deck.py`, `deck_content.py`, `deck_facts.py`,
    `make_narration.py`, `record_demo.py`, `build_video.py`) — the deck is rebuilt from the organizer's
    PPTX with infographic bodies rendered from HTML at 200 dpi (chrome, header picture and stripe
    untouched, titles still live text), and the demo video is assembled from a real CDP screencast plus
    the stdout of real commands. Every figure in both comes from `collect_facts()`, which reads
    `datasets/`, so the artefacts cannot drift from the evidence.
31. **Public deployment** (`docs/submission/DEPLOYED.md`) — the prototype runs on one EC2
    `m7i-flex.large` in `ap-south-1` (the account's free plan rejects `t3.medium`) as the
    `gatekeeper-app` image on host port 80, with `/opt/gatekeeper/data` bind-mounted at `/data` and
    the Docker socket mounted for the sandbox stage; anonymous visitors map to owner `demo`.
    Deploying exposed a packaging bug: a committed `build/lib/` made `bdist_wheel` ship a backend
    ~20 features behind the tree (`/api/jobs` missing, so the dashboard's pipeline buttons 404'd
    while local dev looked fine). `build/` is now untracked, git-ignored and excluded from the
    Docker context — never commit it again.
    The public name is `gatekeeper.<eip-dashed>.sslip.io` (sslip.io derives DNS from the Elastic IP,
    so TLS needs no domain purchase); nginx terminates a Let's Encrypt certificate, redirects 80 → 443
    and proxies to the container on `127.0.0.1:8000`, and `GATEKEEPER_COOKIE_SECURE=1` keeps the
    session cookie on HTTPS. A published reviewer account (`reviewer@gatekeeper.demo`, credentials in
    `frontend/src/demo.ts` and on the sign-in screen) is a plain tenancy whose namespace was seeded
    with a copy of the demo bundles, so reviewers can sign in without operator rights.
    **Decommissioned 2026-12-15** after the hackathon: instance terminated, Elastic IP released,
    security group and key pair deleted; nothing in AWS remains for this project.
32. **Hash-router-safe anchors** (`frontend/src/scroll.ts`) — the app routes on `location.hash`, so
    `href="#evidence"` was parsed as a route, matched nothing and bounced the reader to the landing
    page. Every in-page anchor (docs table of contents, landing nav, install button) now prevents the
    default navigation and scrolls with `scrollIntoView`.

When changing any of the above, update this section and the corresponding tests.
