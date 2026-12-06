"""Score a Gatekeeper Harbor task.

Reward rule (Innodata validation matrix):

* any existing (regression) test fails or disappears  -> 0.0
* every fail-to-pass feature test passes              -> 1.0
* otherwise                                           -> share of feature tests passing

The feature list is the exact node-id list Gate 1 recorded when it ran the hidden suite against the
unchanged starter repository, so a nop run scores 0.0 by construction and an oracle run scores 1.0.
"""

from __future__ import annotations

import json
from pathlib import Path

VERIFIER = Path("/logs/verifier")
FEATURE_REPORT = Path("/tmp/verifier/feature.json")
REGRESSION_REPORT = Path("/tmp/verifier/regression.json")
TESTS = Path("/tests")


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception:  # noqa: BLE001 - a missing report is a failed run, not a crash
        return {}


def _outcomes(report: dict) -> dict[str, str]:
    return {entry["nodeid"]: entry.get("outcome", "") for entry in report.get("tests", [])}


def score() -> tuple[float, dict]:
    fail_to_pass = json.loads((TESTS / "fail_to_pass.json").read_text())
    pass_to_pass = json.loads((TESTS / "pass_to_pass.json").read_text())
    expected_executed = int(pass_to_pass.get("expected_executed", 0))

    feature = _outcomes(_load(FEATURE_REPORT))
    regression = _outcomes(_load(REGRESSION_REPORT))

    regressions = sorted(
        node
        for node, outcome in regression.items()
        if outcome not in {"passed", "skipped", "xfailed", "xpassed"}
    )
    missing = max(0, expected_executed - len(regression))
    total = len(fail_to_pass)
    passed = sum(1 for node in fail_to_pass if feature.get(node) == "passed")

    detail = {
        "fail_to_pass_total": total,
        "fail_to_pass_passed": passed,
        "regression_collected": len(regression),
        "regression_expected": expected_executed,
        "regression_failures": regressions[:20],
        "regression_missing": missing,
    }

    if regressions or (expected_executed and missing):
        return 0.0, detail
    if total == 0:
        return 0.0, detail
    if passed == total:
        return 1.0, detail
    return round(passed / total, 4), detail


def main() -> int:
    reward, detail = score()
    VERIFIER.mkdir(parents=True, exist_ok=True)
    (VERIFIER / "reward.txt").write_text(f"{reward}\n")
    (VERIFIER / "result.json").write_text(json.dumps({"reward": reward, **detail}, indent=2) + "\n")
    print(json.dumps({"reward": reward, **detail}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
