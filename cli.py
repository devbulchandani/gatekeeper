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
        ws = ingestor.ingest(
            args.repo,
            refresh=args.refresh,
            skip_baseline=args.skip_baseline,
            commit=args.commit or None,
        )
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
            settings, args.repo, seed=args.seed, refresh_repo=args.refresh_repo, owner=args.owner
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
        report = audit_task(settings, args.task, reaudit=args.reaudit, owner=args.owner)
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
            tiers=[t.strip() for t in args.tiers.split(",") if t.strip()],
            max_tokens=args.max_tokens,
            protocol=args.protocol,
            owner=args.owner,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"evaluate failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    _print_header(f"Evaluation {report.task_id}")
    for evaluation in report.models:
        print(f"{evaluation.model}")
        for tier, rate in evaluation.pass_rate.items():
            print(f"   {tier}: {rate:.1f}%")
    from core.evaluator.runner import report_filename

    print(f"\nreport: {settings.evaluations_dir / report_filename(report.task_id, report.protocol)}")
    return 0


def cmd_campaign(args: argparse.Namespace) -> int:
    from core.campaign import run_campaign

    settings = get_settings()
    settings.ensure_dirs()
    try:
        report = run_campaign(
            settings,
            args.repo,
            attempts=args.attempts,
            owner=args.owner,
            target=args.target,
            base_seed=args.seed,
            stop_on_error=args.stop_on_error,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"campaign failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    _print_header(f"Campaign {report.campaign_id}")
    for attempt in report.attempts:
        gates = " ".join(f"{k.split('_')[0]}={v[:4]}" for k, v in attempt.gates.items()) or attempt.error
        print(f"#{attempt.index} seed={attempt.seed} {attempt.task_id or '-'} {attempt.decision:8s} {gates}")
        for reason in attempt.rejection_reasons[:1]:
            print(f"      {reason[:160]}")
    print(
        f"\naccepted={report.accepted} rejected={report.rejected} errors={report.errors} "
        f"({report.stopped_reason})"
    )
    print(f"report: {settings.datasets_dir / 'campaigns' / (report.campaign_id + '.json')}")
    return 0 if report.accepted >= report.target_accepted else 1


def cmd_export(args: argparse.Namespace) -> int:
    """Project one certified bundle into a portable JSON or JSONL record."""
    from core.export import ExportError, build_export, write_export
    from core.store import TaskStore

    settings = get_settings()
    store = TaskStore(settings, args.owner)
    store.ensure_dirs()
    try:
        record = build_export(store, args.task)
        target = write_export(
            store,
            record,
            fmt=args.format,
            out=Path(args.out) if args.out else None,
        )
    except ExportError as exc:
        print(f"export failed: {exc}", file=sys.stderr)
        return 2
    gates = record["audit"]["gates"]
    _print_header(f"Export {record['task_id']} ({args.format})")
    print(f"title    : {record['title']}")
    print(f"path     : {target}")
    print("gates    : " + " ".join(f"{name.split('_')[0]}={value['status']}" for name, value in gates.items()))
    return 0


def cmd_harbor(args: argparse.Namespace) -> int:
    """Export certified bundles as Harbor 0.25.x task packages."""
    from core.harbor import HarborExportError, build_harbor_package
    from core.store import TaskStore

    settings = get_settings()
    store = TaskStore(settings, args.owner)
    store.ensure_dirs()

    if args.all:
        task_ids = sorted(child.name for child in store.accepted_dir.iterdir() if child.is_dir())
        if not task_ids:
            print("no certified bundles to export", file=sys.stderr)
            return 2
    elif args.task:
        task_ids = [args.task]
    else:
        print("pass --task GK-XXXX or --all", file=sys.stderr)
        return 2

    out_root = Path(args.out) if args.out else None
    failures = 0
    for task_id in task_ids:
        try:
            package = build_harbor_package(
                store,
                task_id,
                out_root=out_root,
                license_id=args.license,
                base_tag=args.base_tag,
            )
        except HarborExportError as exc:
            print(f"{task_id}: export failed: {exc}", file=sys.stderr)
            failures += 1
            continue
        print(f"{package.task_id}: {package.path}")
        print(f"  files         : {len(package.files)}")
        print(f"  fail_to_pass  : {len(package.fail_to_pass)} tests")
        print(f"  pass_to_pass  : {package.pass_to_pass_count} test files")
        print(f"  validate      : harbor run -p {package.path} -a nop -k 1 -o runs --no-delete -y")
    return 0 if failures == 0 else 1


def cmd_account(args: argparse.Namespace) -> int:
    """Operator-side account management (runs on the server, no HTTP)."""
    import getpass

    from core.auth import AuthError, AuthStore

    settings = get_settings()
    settings.ensure_dirs()
    auth = AuthStore(settings)

    if args.action == "list":
        accounts = auth.list_accounts()
        if not accounts:
            print("no accounts yet")
            return 0
        print(f"{'EMAIL':38s} {'OWNER':16s} {'PASSWORD':9s} KEYS")
        for account in accounts:
            print(
                f"{account.email:38s} {account.owner:16s} "
                f"{'set' if account.has_password else 'none':9s} {len(account.keys)}"
            )
        return 0

    if args.action == "create":
        password = args.password or getpass.getpass("Password: ")
        try:
            account = auth.register(args.email, password, args.name or "")
        except AuthError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"created {account.email} (owner {account.owner})")
        return 0

    if args.action == "set-password":
        account = auth.get_by_email(args.email)
        if account is None:
            print(f"error: no account for {args.email}", file=sys.stderr)
            return 2
        password = args.password or getpass.getpass("New password: ")
        try:
            auth.set_password(account.id, password)
        except AuthError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"password updated for {account.email}; other sessions were revoked")
        return 0

    if args.action == "create-key":
        account = auth.get_by_email(args.email)
        if account is None:
            print(f"error: no account for {args.email}", file=sys.stderr)
            return 2
        record, key = auth.create_api_key(account.id, args.label or "cli")
        print(f"key {record.id} ({record.label}) for {account.email}:")
        print(key)
        print("copy it now — it is not stored in plaintext")
        return 0

    if args.action == "delete":
        account = auth.get_by_email(args.email)
        if account is None:
            print(f"error: no account for {args.email}", file=sys.stderr)
            return 2
        auth.delete(account.id)
        print(f"deleted {account.email} (its data directory is left in place)")
        return 0

    print(f"unknown action {args.action}", file=sys.stderr)
    return 2


def cmd_dashboard(args: argparse.Namespace) -> int:
    """Serve the API and the built dashboard."""
    import uvicorn

    from backend.main import _FRONTEND_DIST as dist
    if not dist.exists():
        print(
            "frontend/dist is missing — build it first:\n  cd frontend && pnpm install && pnpm run build",
            file=sys.stderr,
        )
    print(f"Gatekeeper dashboard: http://{args.host}:{args.port}")
    uvicorn.run("backend.main:app", host=args.host, port=args.port, log_level=args.log_level)
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    from core.store import TaskStore

    settings = get_settings()
    store = TaskStore(settings, args.owner)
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
    ingest.add_argument("--commit", default="", help="pin a commit or tag before analysis (e.g. 8.5.1)")
    ingest.add_argument("--skip-baseline", action="store_true", help="skip the baseline test run")
    ingest.add_argument("--json", action="store_true", help="also print the raw ingest record")
    ingest.set_defaults(func=cmd_ingest)

    generate = sub.add_parser("generate", help="generate a task, reference patch and clean-room tests")
    generate.add_argument("--repo", required=True)
    generate.add_argument("--seed", type=int, default=None)
    generate.add_argument("--refresh-repo", action="store_true", help="re-ingest the repository first")
    generate.add_argument("--owner", default="demo", help="data owner (demo = shared datasets root)")
    generate.set_defaults(func=cmd_generate)

    audit = sub.add_parser("audit", help="run the four gates for a staged task")
    audit.add_argument("--task", required=True)
    audit.add_argument("--owner", default="demo", help="data owner (demo = shared datasets root)")
    audit.add_argument("--reaudit", action="store_true",
                       help="move an already audited bundle back to staging and run the gates again")
    audit.set_defaults(func=cmd_audit)

    evaluate = sub.add_parser("evaluate", help="run coding models against all three tiers")
    evaluate.add_argument("--task", required=True)
    evaluate.add_argument("--models", required=True, help="comma separated model ids")
    evaluate.add_argument("--tiers", default="tier1,tier2,tier3")
    evaluate.add_argument("--max-tokens", type=int, default=8192)
    evaluate.add_argument("--owner", default="demo", help="data owner (demo = shared datasets root)")
    evaluate.add_argument("--protocol", choices=["single_shot", "agent"], default="single_shot",
                          help="single-shot patch generation, or a tool-use agent inside the sandbox")
    evaluate.set_defaults(func=cmd_evaluate)

    campaign = sub.add_parser("campaign", help="generate and audit several seeds until N tasks certify")
    campaign.add_argument("--repo", required=True)
    campaign.add_argument("--attempts", type=int, default=4)
    campaign.add_argument("--target", type=int, default=1)
    campaign.add_argument("--seed", type=int, default=None)
    campaign.add_argument("--owner", default="demo", help="data owner (demo = shared datasets root)")
    campaign.add_argument("--stop-on-error", action="store_true",
                          help="stop the campaign on an operational error instead of continuing")
    campaign.set_defaults(func=cmd_campaign)

    export = sub.add_parser("export", help="export a certified task as JSON or JSONL")
    export.add_argument("--task", required=True)
    export.add_argument("--format", choices=["json", "jsonl"], default="json")
    export.add_argument("--out", default="", help="explicit output path (default: datasets/exports/)")
    export.add_argument("--owner", default="demo", help="data owner (demo = shared datasets root)")
    export.set_defaults(func=cmd_export)

    harbor = sub.add_parser("harbor-export", help="export certified tasks as Harbor 0.25.x packages")
    harbor.add_argument("--task", default="", help="one certified task id")
    harbor.add_argument("--all", action="store_true", help="export every certified task")
    harbor.add_argument("--out", default="", help="output root (default: <datasets>/harbor)")
    harbor.add_argument("--license", default="", help="SPDX license id recorded in task.toml")
    harbor.add_argument("--base-tag", default="", help="the repository tag the commit came from")
    harbor.add_argument("--owner", default="demo", help="data owner (demo = shared datasets root)")
    harbor.set_defaults(func=cmd_harbor)

    account = sub.add_parser("account", help="operator-side account management")
    account.add_argument("action", choices=["list", "create", "set-password", "create-key", "delete"])
    account.add_argument("--email", default="")
    account.add_argument("--password", default="")
    account.add_argument("--name", default="")
    account.add_argument("--label", default="cli")
    account.set_defaults(func=cmd_account)

    dashboard = sub.add_parser("dashboard", help="serve the API and dashboard (requires frontend/dist)")
    dashboard.add_argument("--host", default="127.0.0.1")
    dashboard.add_argument("--port", type=int, default=8000)
    dashboard.add_argument("--log-level", default="info")
    dashboard.set_defaults(func=cmd_dashboard)

    inspect = sub.add_parser("inspect", help="print stored task artifacts")
    inspect.add_argument("--task", required=True)
    inspect.add_argument("--json", action="store_true")
    inspect.add_argument("--owner", default="demo", help="data owner (demo = shared datasets root)")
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
