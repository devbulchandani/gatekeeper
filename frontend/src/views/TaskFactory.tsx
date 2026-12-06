import { Fragment, useState } from "react";
import { api } from "../api";
import type { Overview, TaskSummary } from "../types";
import { EmptyState, ErrorBanner, Metric, Panel, StatusChip } from "../components/Ui";
import { PageHeader } from "../components/Shell";
import { JobProgress } from "../components/Job";
import { useJob } from "../hooks";

const GATES: { key: string; label: string }[] = [
  { key: "gate1_reference", label: "G1" },
  { key: "gate2_mutation", label: "G2" },
  { key: "gate3_saboteur", label: "G3" },
  { key: "gate4_alignment", label: "G4" },
];

const INPUT =
  "w-full rounded-2xl border border-ink-600 bg-ink-700 px-3 py-2 text-sm text-paper outline-none transition focus:border-brand-sage";

function RepoCell({ task }: { task: TaskSummary }) {
  const short = task.repository.url.replace(/^https?:\/\/(www\.)?github\.com\//, "");
  return (
    <div className="min-w-0">
      <a
        className="link-line block truncate text-xs"
        href={task.repository.url}
        target="_blank"
        rel="noreferrer"
        onClick={(event) => event.stopPropagation()}
      >
        {short}
      </a>
      <span className="num text-[10px] text-muted">{task.repository.commit.slice(0, 10)}</span>
    </div>
  );
}

function GateStrip({ task }: { task: TaskSummary }) {
  return (
    <div className="flex items-center gap-1">
      {GATES.map((gate) => {
        const status = task.gates[gate.key] ?? "not_run";
        return (
          <span key={gate.key} title={`${gate.key}: ${status}`}>
            <StatusChip
              status={status}
              label={gate.label}
              className={status === "passed" ? "" : status === "failed" ? "" : "opacity-80"}
            />
          </span>
        );
      })}
    </div>
  );
}

export function TaskFactory({
  data,
  loading,
  error,
  onOpen,
  onRefresh,
}: {
  data: Overview | null;
  loading: boolean;
  error: { status?: number; message: string } | null;
  onOpen: (taskId: string) => void;
  onRefresh: () => void;
}) {
  const [expanded, setExpanded] = useState<string | null>(null);
  const [repo, setRepo] = useState("");
  const [seed, setSeed] = useState("");
  const [evaluateFor, setEvaluateFor] = useState<TaskSummary | null>(null);
  const [models, setModels] = useState("gemini-2.5-flash");
  const [protocol, setProtocol] = useState("single_shot");

  const generate = useJob(() => onRefresh());
  const action = useJob(() => onRefresh());
  const evaluation = useJob(() => onRefresh());

  const counts = data?.counts ?? { accepted: 0, rejected: 0, staging: 0 };
  const tasks = data?.tasks ?? [];

  const submitGenerate = (event: React.FormEvent) => {
    event.preventDefault();
    if (!repo.trim()) return;
    const parsedSeed = seed.trim() === "" ? null : Number(seed);
    void generate.start(() =>
      api.generateTask(repo.trim(), parsedSeed !== null && Number.isFinite(parsedSeed) ? parsedSeed : null),
    );
  };

  const submitEvaluate = (event: React.FormEvent) => {
    event.preventDefault();
    if (!evaluateFor) return;
    const chosen = models
      .split(",")
      .map((model) => model.trim())
      .filter(Boolean);
    if (chosen.length === 0) return;
    void evaluation.start(() =>
      api.evaluateTask(evaluateFor.task_id, chosen, ["tier1", "tier2", "tier3"], protocol),
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Workspace"
        title="Task Factory"
        description="Generate a task from a real repository, audit it through four executed gates, then evaluate coding models across the three specificity tiers. Long runs execute as background jobs you can watch from here."
        actions={
          <button onClick={onRefresh} className="btn-ghost text-xs">
            Refresh evidence
          </button>
        }
      />

      {error ? <ErrorBanner error={error} /> : null}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <div className="panel px-5 py-4">
          <Metric label="Certified" value={counts.accepted ?? 0} tone="pass" sub="all four gates passed" />
        </div>
        <div className="panel px-5 py-4">
          <Metric label="Rejected" value={counts.rejected ?? 0} tone="fail" sub="evidence preserved" />
        </div>
        <div className="panel px-5 py-4">
          <Metric label="Staging" value={counts.staging ?? 0} tone="warn" sub="awaiting audit" />
        </div>
        <div className="panel px-5 py-4">
          <Metric
            label="Total"
            value={(counts.accepted ?? 0) + (counts.rejected ?? 0) + (counts.staging ?? 0)}
            sub="task bundles on disk"
          />
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.35fr_1fr]">
        <Panel
          kicker="Orchestrate"
          title="New task"
          right={<span className="micro-label">background job</span>}
        >
          <form onSubmit={submitGenerate} className="space-y-3">
            <div className="grid gap-3 md:grid-cols-[1fr_8rem]">
              <label className="block text-xs text-muted">
                Repository URL
                <input
                  className={`${INPUT} mt-1 font-mono text-[12px]`}
                  value={repo}
                  onChange={(event) => setRepo(event.target.value)}
                  placeholder="https://github.com/python-humanize/humanize"
                  disabled={generate.running}
                />
              </label>
              <label className="block text-xs text-muted">
                Seed
                <input
                  className={`${INPUT} mt-1`}
                  value={seed}
                  inputMode="numeric"
                  onChange={(event) => setSeed(event.target.value.replace(/[^0-9]/g, ""))}
                  placeholder="42"
                  disabled={generate.running}
                />
              </label>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="submit"
                className="btn-gold text-xs"
                disabled={generate.running || !repo.trim()}
              >
                {generate.running ? "Generating…" : "Generate task"}
              </button>
              <span className="text-[11px] text-muted">
                Clones, pins a commit, writes a reference patch and clean-room tests, and stages the
                bundle. It does not audit yet.
              </span>
            </div>
          </form>
          <JobProgress
            job={generate.job}
            error={generate.error}
            onDismiss={generate.reset}
            onOpenTask={onOpen}
          />
        </Panel>

        <Panel kicker="Evaluate" title={evaluateFor ? `Models × ${evaluateFor.task_id}` : "Model evaluation"}>
          {!evaluateFor ? (
            <p className="text-xs leading-relaxed text-muted">
              Pick <span className="text-paper">Evaluate</span> on a certified task to run coding
              models against tier 1, tier 2 and tier 3. Each run starts from a clean starter repository
              and is graded in a fresh container.
            </p>
          ) : (
            <form onSubmit={submitEvaluate} className="space-y-3">
              <label className="block text-xs text-muted">
                Models (comma separated)
                <input
                  className={`${INPUT} mt-1 font-mono text-[12px]`}
                  value={models}
                  onChange={(event) => setModels(event.target.value)}
                  disabled={evaluation.running}
                />
              </label>
              <label className="block text-xs text-muted">
                Protocol
                <select
                  className={`${INPUT} mt-1`}
                  value={protocol}
                  onChange={(event) => setProtocol(event.target.value)}
                  disabled={evaluation.running}
                >
                  <option value="single_shot">single_shot — one patch per tier</option>
                  <option value="agent">agent — tool-use loop in the sandbox</option>
                </select>
              </label>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="submit"
                  className="btn-gold text-xs"
                  disabled={evaluation.running || models.trim() === ""}
                >
                  {evaluation.running ? "Evaluating…" : `Evaluate ${evaluateFor.task_id}`}
                </button>
                <button
                  type="button"
                  className="btn-ghost text-xs"
                  onClick={() => {
                    setEvaluateFor(null);
                    evaluation.reset();
                  }}
                >
                  Close
                </button>
              </div>
            </form>
          )}
          <JobProgress
            job={evaluation.job}
            error={evaluation.error}
            onDismiss={() => {
              evaluation.reset();
              setEvaluateFor(null);
            }}
          />
        </Panel>
      </div>

      {action.job || action.error ? (
        <Panel kicker="Audit" title="Four-gate run" className="border-brand-sage/40">
          <JobProgress
            job={action.job}
            error={action.error}
            onDismiss={action.reset}
            onOpenTask={onOpen}
          />
        </Panel>
      ) : null}

      {loading && !data ? (
        <div className="panel px-4 py-10 text-center font-mono text-xs text-muted">loading artifacts…</div>
      ) : null}

      {!loading && tasks.length === 0 ? (
        <EmptyState
          title="No task bundles exist yet."
          command={"python cli.py generate --repo https://github.com/pytest-dev/iniconfig --seed 42\npython cli.py audit --task GK-0001"}
        >
          Use <span className="text-paper">New task</span> above — or the CLI — to generate a task from a
          real repository. Accepted and rejected bundles appear here with their full evidence.
        </EmptyState>
      ) : null}

      {tasks.length > 0 ? (
        <Panel
          kicker="Artifacts"
          title={`${tasks.length} task bundle${tasks.length === 1 ? "" : "s"}`}
          right={<span className="num text-[11px] text-muted">click a row to open the audit</span>}
          className="overflow-hidden"
        >
          <div className="overflow-x-auto">
            <table className="w-full min-w-[980px] border-collapse text-left">
              <thead>
                <tr className="border-b border-ink-600 bg-ink-700/60">
                  {["Task", "Repository", "Gates", "Mutation", "Status", "Action"].map((label) => (
                    <th key={label} className="micro-label px-2 py-2 font-normal">
                      {label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {tasks.map((task) => (
                  <Fragment key={task.task_id}>
                    <tr
                      className="cursor-pointer border-b border-ink-700 hover:bg-ink-700/40"
                      onClick={() => onOpen(task.task_id)}
                    >
                      <td className="max-w-[420px] px-2 py-3">
                        <div className="flex items-baseline gap-2">
                          <span className="num text-[11px] text-muted">{task.task_id}</span>
                          <span className="text-signal-warn/80 text-[10px] uppercase tracking-micro">
                            {task.generator_mode}
                          </span>
                        </div>
                        <div className="mt-0.5 truncate text-sm text-paper">{task.title}</div>
                        <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-[10px] text-muted">
                          <span>{task.category}</span>
                          <span>{task.difficulty}</span>
                          {task.target_files.slice(0, 2).map((file) => (
                            <span key={file} className="font-mono">
                              {file}
                            </span>
                          ))}
                        </div>
                      </td>
                      <td className="max-w-[240px] px-2 py-3">
                        <RepoCell task={task} />
                      </td>
                      <td className="px-2 py-3">
                        <GateStrip task={task} />
                      </td>
                      <td className="px-2 py-3">
                        <span className="num text-xs text-paper">
                          {task.mutation_score === null ? "—" : `${task.mutation_score.toFixed(1)}%`}
                        </span>
                      </td>
                      <td className="px-2 py-3">
                        <StatusChip status={task.status} />
                        {task.rejection_reasons.length > 0 ? (
                          <button
                            className="mt-1 block text-[10px] text-muted underline decoration-dotted hover:text-paper"
                            onClick={(event) => {
                              event.stopPropagation();
                              setExpanded(expanded === task.task_id ? null : task.task_id);
                            }}
                          >
                            {task.rejection_reasons.length} reason
                            {task.rejection_reasons.length === 1 ? "" : "s"}
                          </button>
                        ) : null}
                      </td>
                      <td className="px-2 py-3">
                        {task.status === "staging" ? (
                          <button
                            className="btn-ghost px-2.5 py-1 text-[11px]"
                            disabled={action.running}
                            onClick={(event) => {
                              event.stopPropagation();
                              void action.start(() => api.auditTask(task.task_id));
                            }}
                          >
                            Audit
                          </button>
                        ) : null}
                        {task.status === "accepted" ? (
                          <button
                            className="btn-ghost px-2.5 py-1 text-[11px]"
                            disabled={evaluation.running}
                            onClick={(event) => {
                              event.stopPropagation();
                              evaluation.reset();
                              setEvaluateFor(task);
                            }}
                          >
                            Evaluate
                          </button>
                        ) : null}
                        {task.status === "rejected" ? (
                          <span className="text-[10px] text-muted">re-audit via CLI</span>
                        ) : null}
                      </td>
                    </tr>
                    {expanded === task.task_id ? (
                      <tr className="border-b border-ink-700 bg-ink-900">
                        <td colSpan={6} className="px-6 py-3">
                          <div className="micro-label mb-1">Rejection evidence</div>
                          <ul className="list-disc space-y-1 pl-4 text-xs text-signal-fail/90">
                            {task.rejection_reasons.map((reason) => (
                              <li key={reason}>{reason}</li>
                            ))}
                          </ul>
                        </td>
                      </tr>
                    ) : null}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      ) : null}
    </div>
  );
}
