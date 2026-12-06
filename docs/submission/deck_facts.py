"""Slide bodies for the submission deck, rendered as PNG infographics.

The organizer template places its chrome (black header band, blue->orange stripe) on the
slide itself. This module only produces the *body* of each content slide, on a fixed canvas:

    1864 x 772 px  ==  9.32 x 3.86 in at 200 dpi   (x 0.34..9.66 in, y 1.46..5.32 in)

Every number interpolated into the HTML comes from :func:`collect_facts`, which reads the
stored artifacts under ``datasets/``. Nothing here is typed in by hand.
"""

from __future__ import annotations

import json
import re
import statistics
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASETS = ROOT / "datasets"

SHIPPED = ["GK-0039", "GK-0050", "GK-0053", "GK-0061", "GK-0069"]
GATE_SHORT = {"gate1_reference": "G1", "gate2_mutation": "G2", "gate3_saboteur": "G3", "gate4_alignment": "G4"}


# --------------------------------------------------------------------------- facts


@dataclass(frozen=True)
class Facts:
    accepted: int
    rejected: int
    total: int
    rejected_ledger: tuple[tuple[str, str, str], ...]
    campaign_attempts: int
    campaign_accepted: int
    campaign_rejected: int
    campaign_errors: int
    campaign_seconds: int
    campaign_median_s: float
    baseline_passed: int
    baseline_skipped: int
    baseline_deselected: int
    mutation_min: float
    mutation_max: float
    harbor_tasks: int
    harbor_nop_zero: int
    harbor_oracle_one: int
    click_tag: str
    click_commit: str
    click_short: str
    task_tests: int
    do_nothing_failed: int
    shipped_mutation: str
    llm_model: str
    py_files: int
    py_lines: int
    test_files: int
    fe_files: int
    fe_lines: int

    @property
    def survival(self) -> str:
        return f"{round(100 * self.campaign_accepted / self.campaign_attempts):d}"


def _load(path: Path) -> dict:
    with path.open() as handle:
        return json.load(handle)


def _short_reason(reason: str) -> tuple[str, str, str]:
    """(gate, failure class, one-line reason) for the rejection ledger, from the stored reason text."""
    head, _, rest = reason.partition(": ")
    gate = GATE_SHORT.get(head.split()[0], "")
    match = re.search(r"mutation score ([\d.]+)% is below the required ([\d.]+)% \((\d+)/(\d+)", rest)
    if match:
        return gate, "threshold", f"{match.group(1)} % &lt; {match.group(2)} % ({match.group(3)}/{match.group(4)} killed)"
    if "no valid mutants" in rest:
        return gate, "inconclusive", "no valid mutants on the changed lines"
    match = re.search(r"pass(?:es)? the hidden tests: (\d+) passed, (\d+) failed", rest)
    if match:
        return gate, "reference", f"reference fails {match.group(2)} of {int(match.group(1)) + int(match.group(2))} hidden tests"
    if "regresses existing tests" in rest:
        name = rest.split("existing tests: ")[-1].split("::")[-1]
        return gate, "regress", f"reference regresses <span class='mono'>{name[:24] + '…' if len(name) > 24 else name}</span>"
    match = re.search(r"tier interface leak: (tier\d) test \w+ calls with keyword '(\w+)'", rest)
    if match:
        return gate, "tier", f"{match.group(1)} test uses '{match.group(2)}', documented only higher"
    return gate, "other", (rest[:74] + "…") if len(rest) > 75 else rest


def _ledger(rejected_dirs: list[Path]) -> tuple[tuple[str, str, str], ...]:
    picked: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    for directory in rejected_dirs:
        audit = _load(directory / "audit.json")
        reasons = audit.get("rejection_reasons") or []
        if not reasons:
            continue
        gate, klass, text = _short_reason(reasons[0])
        shape = (gate, klass)
        if shape in seen:
            continue
        seen.add(shape)
        picked.append((audit["task_id"], gate, text))
        if len(picked) == 5:
            break
    return tuple(picked)


def _footprint() -> tuple[int, int, int, int, int]:
    def lines(paths: list[Path]) -> int:
        total = 0
        for path in paths:
            try:
                total += len(path.read_text(errors="ignore").splitlines())
            except OSError:
                continue
        return total

    py = [p for base in (ROOT / "core", ROOT / "backend", ROOT / "sandbox") for p in base.rglob("*.py")]
    py.append(ROOT / "cli.py")
    tests = sorted((ROOT / "tests").glob("*.py"))
    fe = [p for p in (ROOT / "frontend" / "src").rglob("*.ts*") if p.is_file()]
    return len(py), lines(py), len(tests), len(fe), lines(fe)


def _click_campaigns() -> list[dict]:
    reports = []
    for path in sorted((DATASETS / "campaigns").glob("*click.json")):
        report = _load(path)
        if report.get("repository", "").endswith("pallets/click"):
            reports.append(report)
    return reports


def collect_facts() -> Facts:
    accepted_dirs = sorted(p for p in (DATASETS / "accepted").glob("GK-*") if p.is_dir())
    rejected_dirs = sorted(p for p in (DATASETS / "rejected").glob("GK-*") if p.is_dir())

    gate2 = [_load(d / "audit.json")["gates"]["gate2_mutation"] for d in accepted_dirs]
    scores = [m["mutation_score"] for m in gate2 if m.get("mutation_score") is not None]
    shipped_mut = [
        f"{_load(DATASETS / 'accepted' / t / 'audit.json')['gates']['gate2_mutation']['mutation_score']:g}"
        for t in SHIPPED
    ]

    campaigns = _click_campaigns()
    attempts = sum(len(c["attempts"]) for c in campaigns)
    campaign_accepted = sum(c["accepted"] for c in campaigns)
    campaign_rejected = sum(c["rejected"] for c in campaigns)
    campaign_errors = sum(c["errors"] for c in campaigns)
    durations = [a["duration_s"] for c in campaigns for a in c["attempts"] if a.get("duration_s")]

    # The baseline/regression numbers and the pinned commit are quoted from the shipped task the
    # deck screenshots show (GK-0039, logs/ inside the bundle).
    detail = DATASETS / "accepted" / SHIPPED[0]
    click_commit = _load(detail / "task.json")["repository"]["commit"]

    def _count(pattern: str, text: str) -> int:
        match = re.search(pattern, text)
        return int(match.group(1)) if match else 0

    existing = (detail / "logs" / "gate1-reference-existing.log").read_text()
    baseline_passed = _count(r"(\d+) passed", existing)
    baseline_skipped = _count(r"(\d+) skipped", existing)
    baseline_deselected = _count(r"(\d+) deselected", existing)
    task_tests = _count(r"(\d+) passed", (detail / "logs" / "gate1-reference-new.log").read_text())
    do_nothing_failed = _count(r"(\d+) failed", (detail / "logs" / "gate1-do-nothing.log").read_text())
    llm_model = _load(detail / "metadata.json").get("generator_model", "").split(":")[-1]
    for line in (DATASETS / "harbor" / SHIPPED[0] / "task.toml").read_text().splitlines():
        if line.startswith("base_commit"):
            click_commit = line.split('"')[1]

    harbor_tasks = sorted(p for p in (DATASETS / "harbor").glob("GK-*") if p.is_dir())
    nop_zero = oracle_one = 0
    for task in harbor_tasks:
        for mode in ("nop", "oracle"):
            reward = DATASETS / "harbor-runs" / task.name / mode / "verifier" / "reward.txt"
            if not reward.exists():
                continue
            value = reward.read_text().strip()
            if mode == "nop" and value in {"0.0", "0"}:
                nop_zero += 1
            if mode == "oracle" and value in {"1.0", "1"}:
                oracle_one += 1

    py_files, py_lines, test_files, fe_files, fe_lines = _footprint()
    return Facts(
        py_files=py_files,
        py_lines=py_lines,
        test_files=test_files,
        fe_files=fe_files,
        fe_lines=fe_lines,
        accepted=len(accepted_dirs),
        rejected=len(rejected_dirs),
        total=len(accepted_dirs) + len(rejected_dirs),
        rejected_ledger=_ledger(rejected_dirs),
        campaign_attempts=attempts,
        campaign_accepted=campaign_accepted,
        campaign_rejected=campaign_rejected,
        campaign_errors=campaign_errors,
        campaign_seconds=int(round(sum(durations))),
        campaign_median_s=float(statistics.median(durations)) if durations else 0.0,
        baseline_passed=baseline_passed,
        baseline_skipped=baseline_skipped,
        baseline_deselected=baseline_deselected,
        mutation_min=min(scores) if scores else 0.0,
        mutation_max=max(scores) if scores else 0.0,
        harbor_tasks=len(harbor_tasks),
        harbor_nop_zero=nop_zero,
        harbor_oracle_one=oracle_one,
        click_tag="8.4.2",  # the tag the shipped click tasks were generated from
        click_commit=click_commit,
        click_short=click_commit[:8],
        task_tests=task_tests,
        do_nothing_failed=do_nothing_failed,
        shipped_mutation=" / ".join(shipped_mut),
        llm_model=llm_model,
    )


def thousands(value: int) -> str:
    return f"{value:,}".replace(",", " ")
