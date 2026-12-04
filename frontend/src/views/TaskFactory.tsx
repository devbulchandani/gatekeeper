import { Fragment, useState } from "react";
import type { Overview, TaskSummary } from "../types";
import { EmptyState, ErrorBanner, Metric, Panel, StatusChip } from "../components/Ui";

const GATES: { key: string; label: string }[] = [
  { key: "gate1_reference", label: "G1" },
  { key: "gate2_mutation", label: "G2" },
  { key: "gate3_saboteur", label: "G3" },
  { key: "gate4_alignment", label: "G4" },
];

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
}: {
  data: Overview | null;
  loading: boolean;
  error: { status?: number; message: string } | null;
  onOpen: (taskId: string) => void;
}) {
  const [expanded, setExpanded] = useState<string | null>(null);
  const counts = data?.counts ?? { accepted: 0, rejected: 0, staging: 0 };
  const tasks = data?.tasks ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="micro-label">View 1</div>
          <h1 className="mt-1 text-xl font-semibold text-paper">Task Factory</h1>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted">
            Each task is generated from a real repository, then attacked by four gates. Only tasks
            that survive certification appear as accepted; every rejection keeps its evidence.
          </p>
        </div>
        <a
          href="#/"
          onClick={(event) => {
            event.preventDefault();
            window.location.reload();
          }}
          className="border border-ink-600 px-3 py-1.5 text-xs text-muted hover:border-ink-500 hover:text-paper"
        >
          Refresh
        </a>
      </div>

      {error ? <ErrorBanner error={error} /> : null}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <div className="panel px-4 py-3">
          <Metric label="Certified" value={counts.accepted ?? 0} tone="pass" sub="all four gates passed" />
        </div>
        <div className="panel px-4 py-3">
          <Metric label="Rejected" value={counts.rejected ?? 0} tone="fail" sub="evidence preserved" />
        </div>
        <div className="panel px-4 py-3">
          <Metric label="Staging" value={counts.staging ?? 0} tone="warn" sub="awaiting audit" />
        </div>
        <div className="panel px-4 py-3">
          <Metric
            label="Total"
            value={(counts.accepted ?? 0) + (counts.rejected ?? 0) + (counts.staging ?? 0)}
            sub="task bundles on disk"
          />
        </div>
      </div>

      {loading && !data ? (
        <div className="panel px-4 py-10 text-center font-mono text-xs text-muted">loading artifacts…</div>
      ) : null}

      {!loading && tasks.length === 0 ? (
        <EmptyState
          title="No task bundles exist yet."
          command={"python cli.py generate --repo https://github.com/pytest-dev/iniconfig --seed 42\npython cli.py audit --task GK-0001"}
        >
          Generate a task from a real repository, then run the four-gate audit. Accepted and rejected
          bundles are written to <span className="font-mono">datasets/</span> and appear here.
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
            <table className="w-full min-w-[900px] border-collapse text-left">
              <thead>
                <tr className="border-b border-ink-600">
                  {["Task", "Repository", "Gates", "Mutation", "Status"].map((label) => (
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
                    </tr>
                    {expanded === task.task_id ? (
                      <tr className="border-b border-ink-700 bg-ink-900">
                        <td colSpan={5} className="px-6 py-3">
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
