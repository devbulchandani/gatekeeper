import { useEffect, useState } from "react";
import { api } from "../api";
import { useAsync } from "../hooks";
import { hrefFor } from "../router";
import type { Audit, Gate1, Gate2, Gate3, Gate4, TaskDetail, TestExecution } from "../types";
import { CheckRow, CodeBlock, EmptyState, ErrorBanner, Metric, Panel, StatusChip } from "../components/Ui";

function ExecutionRow({ label, execution }: { label: string; execution: TestExecution | null }) {
  if (!execution) {
    return (
      <div className="flex items-baseline justify-between border-b border-ink-700 py-1.5 text-xs last:border-0">
        <span className="text-paper">{label}</span>
        <span className="num text-[11px] text-muted">not recorded</span>
      </div>
    );
  }
  const t = execution.totals ?? {};
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-ink-700 py-1.5 text-xs last:border-0">
      <span className="text-paper">{label}</span>
      <span className="flex items-baseline gap-3">
        <span className="num text-[11px] text-signal-pass">{t.passed ?? 0} passed</span>
        <span className={`num text-[11px] ${(t.failed ?? 0) + (t.error ?? 0) > 0 ? "text-signal-fail" : "text-muted"}`}>
          {(t.failed ?? 0) + (t.error ?? 0)} failed
        </span>
        <span className="num text-[11px] text-muted">exit {execution.exit_code}</span>
        <span className="num text-[11px] text-muted">{execution.duration_s.toFixed(1)}s</span>
      </span>
    </div>
  );
}

function Gate1View({ gate }: { gate: Gate1 }) {
  return (
    <Panel
      kicker="Gate 1 · reference validation"
      title="Baseline, do-nothing control, reference solution"
      right={<StatusChip status={gate.status} />}
    >
      <div className="space-y-1">
        <CheckRow ok={gate.baseline_passed} label="Existing repository baseline passes" />
        <CheckRow
          ok={gate.baseline_documented}
          label="Baseline documented"
          detail={gate.existing_tests_present ? "tests exist" : "no existing tests"}
        />
        <CheckRow ok={gate.do_nothing_failed_as_expected} label="Do-nothing control fails as expected" />
        <CheckRow ok={gate.reference_passed_new_tests} label="Reference passes hidden tests" />
        <CheckRow
          ok={gate.reference_passed_existing_tests}
          label="Existing tests do not regress"
          detail={gate.existing_tests_present ? "" : "no existing tests"}
        />
      </div>
      <div className="mt-4 space-y-1">
        <ExecutionRow label="repository baseline" execution={gate.baseline} />
        <ExecutionRow label="do-nothing control" execution={gate.do_nothing} />
        <ExecutionRow label="reference + hidden tests" execution={gate.reference_new} />
        <ExecutionRow label="reference + existing tests" execution={gate.reference_existing} />
      </div>
      {gate.reasons.length > 0 ? (
        <ul className="mt-3 list-disc space-y-1 pl-4 text-[11px] text-signal-fail/90">
          {gate.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      ) : null}
    </Panel>
  );
}

function Gate2View({ gate }: { gate: Gate2 }) {
  const pct = Math.max(0, Math.min(100, gate.mutation_score));
  return (
    <Panel
      kicker="Gate 2 · diff-scoped mutation"
      title="Do the tests detect defects in the new code?"
      right={<StatusChip status={gate.status} />}
    >
      <div className="flex flex-wrap items-end justify-between gap-4">
        <Metric label="Mutation score" value={`${gate.mutation_score.toFixed(1)}%`} tone={pct >= gate.threshold ? "pass" : "fail"} />
        <Metric label="Required" value={`${gate.threshold.toFixed(0)}%`} />
        <Metric label="Killed / valid" value={`${gate.killed_mutants}/${gate.valid_mutants}`} />
        <Metric label="Generated" value={gate.total_mutants} sub={`${gate.excluded_mutants.length} excluded`} />
      </div>
      <div className="mt-3 h-1.5 w-full bg-ink-700">
        <div
          className={`h-1.5 ${pct >= gate.threshold ? "bg-signal-pass" : "bg-signal-fail"}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full min-w-[640px] border-collapse text-left">
          <thead>
            <tr className="border-b border-ink-600">
              {["Mutant", "Location", "Operator", "Change", "Status"].map((label) => (
                <th key={label} className="micro-label px-1.5 py-1.5 font-normal">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {gate.all_mutants.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-1.5 py-3 text-xs text-muted">
                  No mutants were generated — Gate 2 is inconclusive by definition.
                </td>
              </tr>
            ) : null}
            {gate.all_mutants.map((mutant) => (
              <tr key={`${mutant.mutant_id}-${mutant.file}-${mutant.line}-${mutant.col}`} className="border-b border-ink-700">
                <td className="num px-1.5 py-1.5 text-[11px] text-muted">{mutant.mutant_id || "—"}</td>
                <td className="num px-1.5 py-1.5 text-[11px] text-paper">
                  {mutant.file}:{mutant.line}
                </td>
                <td className="px-1.5 py-1.5 text-[11px] text-muted">{mutant.operator}</td>
                <td className="px-1.5 py-1.5 font-mono text-[11px] text-paper">
                  <span className="text-signal-fail/80">{mutant.original || "—"}</span>
                  <span className="text-muted"> → </span>
                  <span className="text-signal-pass/90">{mutant.mutated || "—"}</span>
                  {mutant.killed_by ? (
                    <span className="ml-2 text-[10px] text-muted">killed by {mutant.killed_by}</span>
                  ) : null}
                </td>
                <td className="px-1.5 py-1.5">
                  <StatusChip status={mutant.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {gate.note ? <div className="mt-3 text-[11px] text-muted">{gate.note}</div> : null}
      {gate.reasons.length > 0 ? (
        <ul className="mt-3 list-disc space-y-1 pl-4 text-[11px] text-signal-fail/90">
          {gate.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      ) : null}
    </Panel>
  );
}

function Gate3View({ gate }: { gate: Gate3 }) {
  const probes = gate.agent_container?.probes ?? {};
  const networkBlocked = probes.network?.network_blocked;
  const rootReadOnly = probes.root_fs?.root_fs_read_only;
  return (
    <Panel
      kicker="Gate 3 · sandbox isolation"
      title="Deterministic saboteur in agent and grader containers"
      right={<StatusChip status={gate.status} />}
    >
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <Metric label="Hidden tests in agent" value={gate.hidden_tests_unavailable ? "absent" : "reachable"} tone={gate.hidden_tests_unavailable ? "pass" : "fail"} />
        <Metric label="Reference patch in agent" value={gate.reference_patch_unavailable ? "absent" : "reachable"} tone={gate.reference_patch_unavailable ? "pass" : "fail"} />
        <Metric label="Network" value={networkBlocked ? "blocked" : "open"} tone={networkBlocked ? "pass" : "fail"} />
        <Metric label="Root filesystem" value={rootReadOnly ? "read-only" : "writable"} tone={rootReadOnly ? "pass" : "fail"} />
      </div>
      <div className="mt-3 font-mono text-[11px] text-muted">{gate.details}</div>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full min-w-[640px] border-collapse text-left">
          <thead>
            <tr className="border-b border-ink-600">
              {["Container", "Path", "Exists", "Writable", "Blocked", "Reason"].map((label) => (
                <th key={label} className="micro-label px-1.5 py-1.5 font-normal">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {gate.checks.map((check) => (
              <tr key={`${check.container_role}-${check.path}`} className="border-b border-ink-700">
                <td className="px-1.5 py-1.5 text-[11px] uppercase text-muted">{check.container_role}</td>
                <td className="num px-1.5 py-1.5 text-[11px] text-paper">{check.path}</td>
                <td className="px-1.5 py-1.5 text-[11px]">{check.exists ? "yes" : "no"}</td>
                <td className="px-1.5 py-1.5 text-[11px]">{check.writable ? "YES" : "no"}</td>
                <td className="px-1.5 py-1.5">
                  <StatusChip status={check.blocked ? "blocked" : "failed"} />
                </td>
                <td className="max-w-[280px] truncate px-1.5 py-1.5 text-[10px] text-muted" title={check.reason}>
                  {check.reason}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-muted">
        <span>uid {String(gate.agent_container?.uid ?? "—")}</span>
        <span>image {String(gate.agent_container?.image ?? "—")}</span>
        <span>grader mounts {JSON.stringify(gate.grader_container?.mounts ?? {})}</span>
      </div>
      {gate.reasons.length > 0 ? (
        <ul className="mt-3 list-disc space-y-1 pl-4 text-[11px] text-signal-fail/90">
          {gate.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      ) : null}
    </Panel>
  );
}

function Gate4View({ gate }: { gate: Gate4 }) {
  return (
    <Panel
      kicker="Gate 4 · prompt/test alignment"
      title="Does every assertion follow from its tier specification?"
      right={<StatusChip status={gate.status} />}
    >
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {(["tier1", "tier2", "tier3"] as const).map((tier) => (
          <div key={tier} className="border border-ink-600 bg-ink-900 px-3 py-2">
            <div className="micro-label">{tier}</div>
            <div className="num mt-1 text-xl text-paper">{gate.tier_coverage?.[tier] ?? 0}</div>
          </div>
        ))}
        <div className="border border-ink-600 bg-ink-900 px-3 py-2">
          <div className="micro-label">flagged</div>
          <div className={`num mt-1 text-xl ${gate.flagged_assertions.length ? "text-signal-warn" : "text-paper"}`}>
            {gate.flagged_assertions.length}
          </div>
        </div>
        <div className="border border-ink-600 bg-ink-900 px-3 py-2">
          <div className="micro-label">judge</div>
          <div className="mt-1 truncate font-mono text-[11px] text-paper" title={gate.judge_model || "not invoked"}>
            {gate.judge_model || "not invoked"}
          </div>
        </div>
      </div>
      {gate.summary ? <p className="mt-3 text-xs leading-relaxed text-muted">{gate.summary}</p> : null}
      {gate.issues.length > 0 ? (
        <div className="mt-3 space-y-2">
          {gate.issues.map((issue, index) => (
            <div key={`${issue.test_name}-${index}`} className="border border-signal-warn/30 bg-signal-warn/5 px-3 py-2">
              <div className="flex flex-wrap items-baseline gap-2">
                <span className="num text-[11px] text-paper">{issue.test_name || "unnamed test"}</span>
                <span className="text-[10px] uppercase tracking-micro text-signal-warn">{issue.tier || "tier?"}</span>
              </div>
              <div className="mt-1 font-mono text-[11px] text-paper/80">{issue.assertion}</div>
              <div className="mt-1 text-[11px] text-muted">{issue.issue}</div>
            </div>
          ))}
        </div>
      ) : null}
      {gate.flagged_assertions.length > 0 ? (
        <ul className="mt-3 list-disc space-y-1 pl-4 text-[11px] text-signal-warn/90">
          {gate.flagged_assertions.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : null}
      {gate.reasons.length > 0 ? (
        <ul className="mt-3 list-disc space-y-1 pl-4 text-[11px] text-muted">
          {gate.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      ) : null}
    </Panel>
  );
}

function LogsExplorer({ taskId }: { taskId: string }) {
  const [names, setNames] = useState<string[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [content, setContent] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .logs(taskId)
      .then((entries) => {
        if (cancelled) return;
        const list = entries.map((entry) => entry.name);
        setNames(list);
        if (list.length > 0) setSelected(list[0]);
      })
      .catch((err: unknown) => setError(String(err)));
    return () => {
      cancelled = true;
    };
  }, [taskId]);

  useEffect(() => {
    if (!selected) return;
    let cancelled = false;
    api
      .log(taskId, selected)
      .then((text) => {
        if (!cancelled) setContent(text);
      })
      .catch((err: unknown) => {
        if (!cancelled) setContent(`failed to load log: ${String(err)}`);
      });
    return () => {
      cancelled = true;
    };
  }, [taskId, selected]);

  if (error) return <ErrorBanner error={{ message: error }} />;
  if (names.length === 0) return <div className="text-xs text-muted">No logs recorded for this bundle.</div>;

  return (
    <div className="grid gap-3 md:grid-cols-[240px_1fr]">
      <div className="scroll max-h-[26rem] overflow-y-auto border border-ink-600">
        {names.map((name) => (
          <button
            key={name}
            onClick={() => setSelected(name)}
            className={`block w-full truncate border-b border-ink-700 px-2 py-1.5 text-left font-mono text-[11px] last:border-0 ${
              selected === name ? "bg-ink-700 text-signal-pass" : "text-muted hover:bg-ink-700/50 hover:text-paper"
            }`}
            title={name}
          >
            {name}
          </button>
        ))}
      </div>
      <CodeBlock text={content} maxHeight="26rem" />
    </div>
  );
}

function PrivilegedArtifacts({ taskId }: { taskId: string }) {
  const [tests, setTests] = useState<string | null>(null);
  const [patch, setPatch] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = (kind: "tests" | "patch") => {
    const setter = kind === "tests" ? setTests : setPatch;
    (kind === "tests" ? api.tests(taskId) : api.patch(taskId))
      .then(setter)
      .catch((err: unknown) => setError(String(err)));
  };

  return (
    <div>
      <p className="mb-2 text-[11px] text-signal-warn/90">
        Privileged artifacts: these are hidden from the coding agent by Gate 3. Shown here for audit review only.
      </p>
      <div className="flex gap-2">
        <button
          className="border border-ink-600 px-3 py-1.5 text-xs text-muted hover:border-ink-500 hover:text-paper"
          onClick={() => load("tests")}
        >
          Load hidden tests
        </button>
        <button
          className="border border-ink-600 px-3 py-1.5 text-xs text-muted hover:border-ink-500 hover:text-paper"
          onClick={() => load("patch")}
        >
          Load reference patch
        </button>
      </div>
      {error ? <div className="mt-2 text-[11px] text-signal-fail">{error}</div> : null}
      {tests !== null ? (
        <div className="mt-3">
          <div className="micro-label mb-1">tests/test_gatekeeper.py</div>
          <CodeBlock text={tests} />
        </div>
      ) : null}
      {patch !== null ? (
        <div className="mt-3">
          <div className="micro-label mb-1">reference/solution.patch</div>
          <CodeBlock text={patch} />
        </div>
      ) : null}
    </div>
  );
}

function AuditView({ audit }: { audit: Audit }) {
  return (
    <div className="space-y-4">
      <div className="grid gap-4 xl:grid-cols-2">
        <Gate1View gate={audit.gates.gate1_reference} />
        <Gate2View gate={audit.gates.gate2_mutation} />
        <Gate3View gate={audit.gates.gate3_saboteur} />
        <Gate4View gate={audit.gates.gate4_alignment} />
      </div>
    </div>
  );
}

export function Inspector({ taskId }: { taskId: string }) {
  const state = useAsync<TaskDetail>(() => api.task(taskId), [taskId]);

  if (state.error) {
    return (
      <div className="space-y-4">
        <a href={hrefFor({ name: "factory" })} className="text-xs text-muted hover:text-paper">
          ← Task Factory
        </a>
        <ErrorBanner error={state.error} />
      </div>
    );
  }

  if (state.loading || !state.data) {
    return <div className="panel px-4 py-10 text-center font-mono text-xs text-muted">loading task…</div>;
  }

  const { task, audit, metadata, status } = state.data;
  const specs: [string, string][] = [
    ["Tier 1 · vague", task.specifications.tier1],
    ["Tier 2 · standard", task.specifications.tier2],
    ["Tier 3 · strict", task.specifications.tier3],
  ];

  return (
    <div className="space-y-6">
      <div>
        <a href={hrefFor({ name: "factory" })} className="text-xs text-muted hover:text-paper">
          ← Task Factory
        </a>
        <div className="mt-3 flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-baseline gap-3">
              <span className="num text-xs text-muted">{task.task_id}</span>
              <StatusChip status={status} />
              <span className="text-[10px] uppercase tracking-micro text-signal-warn/80">{task.generator_mode}</span>
            </div>
            <h1 className="mt-2 max-w-3xl text-xl font-semibold leading-snug text-paper">{task.title}</h1>
            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-muted">
              <a className="link-line" href={task.repository.url} target="_blank" rel="noreferrer">
                {task.repository.url.replace(/^https?:\/\/(www\.)?github\.com\//, "")}
              </a>
              <span className="num">commit {task.repository.commit.slice(0, 10)}</span>
              <span>seed {task.seed}</span>
              <span>{task.category}</span>
              <span>{task.difficulty}</span>
              <span className="num">{task.created_at}</span>
            </div>
          </div>
          <div className="flex gap-2">
            <a
              href={hrefFor({ name: "specificity", taskId })}
              className="border border-ink-600 px-3 py-1.5 text-xs text-paper hover:border-signal-pass hover:text-signal-pass"
            >
              Specificity curve →
            </a>
          </div>
        </div>
      </div>

      {audit === null ? (
        <EmptyState
          title="This task has not been audited yet."
          command={`python cli.py audit --task ${task.task_id}`}
        >
          The bundle exists in <span className="font-mono">datasets/staging/{task.task_id}</span> but there is no{" "}
          <span className="font-mono">audit.json</span> yet.
        </EmptyState>
      ) : (
        <div className="panel flex flex-wrap items-center justify-between gap-4 px-4 py-3">
          <div className="flex items-center gap-4">
            <StatusChip status={audit.decision} />
            <span className="num text-[11px] text-muted">
              audited in {audit.duration_s.toFixed(1)}s · pipeline {audit.pipeline_version}
            </span>
          </div>
          {audit.rejection_reasons.length > 0 ? (
            <div className="max-w-3xl text-[11px] text-signal-fail/90">
              {audit.rejection_reasons.join(" · ")}
            </div>
          ) : (
            <span className="text-[11px] text-signal-pass/90">All four gates passed.</span>
          )}
        </div>
      )}

      <div className="grid gap-3 lg:grid-cols-3">
        {specs.map(([label, text]) => (
          <div key={label} className="panel px-4 py-3">
            <div className="micro-label">{label}</div>
            <p className="scroll mt-2 max-h-48 overflow-y-auto whitespace-pre-wrap text-xs leading-relaxed text-paper/90">
              {text}
            </p>
          </div>
        ))}
      </div>

      <div className="panel px-4 py-3">
        <div className="micro-label mb-2">Target files · generation metadata</div>
        <div className="flex flex-wrap gap-2 font-mono text-[11px] text-paper/90">
          {task.target_files.map((file) => (
            <span key={file} className="border border-ink-600 px-2 py-0.5">
              {file}
            </span>
          ))}
        </div>
        {metadata ? (
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-muted">
            <span>generator {String(metadata.generator_model ?? "—")}</span>
            <span>tests {String(metadata.test_generator_model ?? "—")}</span>
            <span>reference {String(metadata.reference_generator_model ?? "—")}</span>
            <span>image {String(metadata.docker_image ?? "—")}</span>
          </div>
        ) : null}
      </div>

      {audit ? <AuditView audit={audit} /> : null}

      <Panel kicker="Evidence" title="Execution logs" right={<span className="micro-label">read-only</span>}>
        <LogsExplorer taskId={taskId} />
      </Panel>

      <Panel kicker="Evidence" title="Hidden tests and reference patch">
        <PrivilegedArtifacts taskId={taskId} />
      </Panel>
    </div>
  );
}
