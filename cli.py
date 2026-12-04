"""Gatekeeper CLI — the primary way to operate the task factory.

Commands:
    ingest    clone, pin, analyse, containerise and baseline a repository
    generate  generate a task + reference patch + clean-room tests
    audit     run the four gates and store the decision
    evaluate  run coding models across the three specificity tiers
    inspect   print the stored artifacts for a task
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from core.config import get_settings
from core.repo.ingest import IngestError, RepoIngestor


def _print_header(title: str) -> None:
    print(f"\n=== {title} ===")


def cmd_ingest(args: argparse.Namespace) -> int:
    settings = get_settings()
    settings.ensure_dirs()
    ingestor = RepoIngestor(settings)
    try:
        ws = ingestor.ingest(args.repo, refresh=args.refresh, skip_baseline=args.skip_baseline)
    except IngestError as exc:
        print(f"ingest failed: {exc}", file=sys.stderr)
        return 2

    record = ws.record
    _print_header("Ingestion complete")
    print(f"repository : {record.repository.url}")
    print(f"commit     : {record.repository.commit}")
    print(f"image      : {record.image}")
    print(f"python     : {record.python_version} (sandbox 3.11)")
    print(
        f"analysis   : {record.analysis.python_files} python files, "
        f"{record.analysis.total_loc} LOC, {len(record.analysis.functions)} functions, "
        f"{len(record.analysis.test_files)} test files"
    )
    print(f"entrypoints: {', '.join(record.analysis.entry_points[:5]) or '-'}")
    if record.baseline is not None:
        print(f"baseline   : {record.baseline.summary()} in {record.baseline.duration_s}s")
        print(f"log        : {record.baseline.log_file}")
    elif args.skip_baseline:
        print("baseline   : skipped by request")
    else:
        print("baseline   : no test files detected")
    print(f"record     : {ws.root / 'ingest.json'}")

    if args.json:
        print(json.dumps(json.loads(record.model_dump_json()), indent=2))
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    from core.generator.pipeline import generate_task

    settings = get_settings()
    settings.ensure_dirs()
    try:
        bundle = generate_task(
            settings,
            args.repo,
            seed=args.seed,
            refresh_repo=args.refresh_repo,
            mode=args.mode,
        )
    except Exception as exc:  # noqa: BLE001 - surface generation failures as exit code 2
        print(f"generate failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    _print_header("Generation complete")
    print(f"task   : {bundle.task.task_id} — {bundle.task.title}")
    print(f"mode   : {bundle.task.generator_mode}")
    print(f"bundle : {bundle.path}")
    print(f"targets: {', '.join(bundle.task.target_files)}")
    print(f"patch  : {bundle.patch_path}")
    print(f"tests  : {bundle.tests_path}")
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    from core.auditor.orchestrator import audit_task

    settings = get_settings()
    settings.ensure_dirs()
    try:
        report = audit_task(settings, args.task)
    except Exception as exc:  # noqa: BLE001
        print(f"audit failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    _print_header(f"Audit {report.task_id}: {report.decision.upper()}")
    for name, gate in report.gates.model_dump().items():
        print(f"{name:18s} : {gate['status']}")
    if report.rejection_reasons:
        print("\nrejection reasons:")
        for reason in report.rejection_reasons:
            print(f" - {reason}")
    return 0 if report.decision == "accepted" else 1


def cmd_evaluate(args: argparse.Namespace) -> int:
    from core.evaluator.runner import evaluate_task

    settings = get_settings()
    settings.ensure_dirs()
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    if not models:
        print("at least one model is required", file=sys.stderr)
        return 2
    try:
        report = evaluate_task(
            settings,
            args.task,
            models=models,
            tiers=args.tiers,
            max_tokens=args.max_tokens,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"evaluate failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    _print_header(f"Evaluation {report.task_id}")
    for evaluation in report.models:
        print(f"{evaluation.model}")
        for tier, rate in evaluation.pass_rate.items():
            print(f"   {tier}: {rate:.1f}%")
    print(f"\nreport: {settings.evaluations_dir / (report.task_id + '.json')}")
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    from core.store import TaskStore

    settings = get_settings()
    store = TaskStore(settings)
    bundle = store.find_bundle(args.task)
    if bundle is None:
        print(f"task {args.task} not found in datasets/", file=sys.stderr)
        return 2
    _print_header(f"Task {bundle.task.task_id}")
    print(f"title    : {bundle.task.title}")
    print(f"category : {bundle.task.category} / {bundle.task.difficulty}")
    print(f"repo     : {bundle.task.repository.url} @ {bundle.task.repository.commit[:12]}")
    print(f"targets  : {', '.join(bundle.task.target_files)}")
    print(f"location : {bundle.path}")
    for tier in ("tier1", "tier2", "tier3"):
        print(f"\n[{tier}]\n{getattr(bundle.task.specifications, tier)}")
    audit = store.read_audit(bundle)
    if audit is not None:
        print(f"\ndecision : {audit.decision}")
        if audit.rejection_reasons:
            print("reasons  : " + "; ".join(audit.rejection_reasons))
    if args.json:
        print(json.dumps(json.loads(bundle.task.model_dump_json()), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gatekeeper", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="clone, analyse, containerise and baseline a repository")
    ingest.add_argument("--repo", required=True, help="git URL or local git repository path")
    ingest.add_argument("--refresh", action="store_true", help="re-clone the repository")
    ingest.add_argument("--skip-baseline", action="store_true", help="skip the baseline test run")
    ingest.add_argument("--json", action="store_true", help="also print the raw ingest record")
    ingest.set_defaults(func=cmd_ingest)

    generate = sub.add_parser("generate", help="generate a task, reference patch and clean-room tests")
    generate.add_argument("--repo", required=True)
    generate.add_argument("--seed", type=int, default=None)
    generate.add_argument("--mode", choices=["llm", "fixture"], default="llm",
                          help="llm generation, or the deterministic fixture catalog (offline demos/tests)")
    generate.add_argument("--refresh-repo", action="store_true", help="re-ingest the repository first")
    generate.set_defaults(func=cmd_generate)

    audit = sub.add_parser("audit", help="run the four gates for a staged task")
    audit.add_argument("--task", required=True)
    audit.set_defaults(func=cmd_audit)

    evaluate = sub.add_parser("evaluate", help="run coding models against all three tiers")
    evaluate.add_argument("--task", required=True)
    evaluate.add_argument("--models", required=True, help="comma separated model ids")
    evaluate.add_argument("--tiers", default="tier1,tier2,tier3")
    evaluate.add_argument("--max-tokens", type=int, default=8192)
    evaluate.set_defaults(func=cmd_evaluate)

    inspect = sub.add_parser("inspect", help="print stored task artifacts")
    inspect.add_argument("--task", required=True)
    inspect.add_argument("--json", action="store_true")
    inspect.set_defaults(func=cmd_inspect)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not Path("AGENTS.md").exists():
        print("warning: run Gatekeeper from the project root", file=sys.stderr)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
