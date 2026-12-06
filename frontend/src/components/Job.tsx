import type { JobSnapshot } from "../types";
import { CodeBlock, ErrorBanner, StatusChip } from "./Ui";

const KIND_LABEL: Record<string, string> = {
  generate: "Task generation",
  audit: "Four-gate audit",
  evaluate: "Model evaluation",
};

function resultSummary(job: JobSnapshot): string {
  const result = job.result ?? {};
  if (typeof result.task_id === "string") {
    const decision = typeof result.decision === "string" ? ` — ${result.decision}` : "";
    return `${result.task_id}${decision}`;
  }
  return "done";
}

/**
 * Live view of one background job: status, stage, the pipeline's own log lines and the real error.
 * A queued job says so (the registry runs one job at a time), so the UI never looks stuck.
 */
export function JobProgress({
  job,
  error,
  onDismiss,
  onOpenTask,
}: {
  job: JobSnapshot | null;
  error?: string | null;
  onDismiss?: () => void;
  onOpenTask?: (taskId: string) => void;
}) {
  if (!job && !error) return null;

  if (!job) {
    return (
      <div className="mt-3 space-y-2">
        <ErrorBanner error={{ message: error ?? "the request failed" }} />
        {onDismiss ? (
          <button type="button" className="btn-ghost px-3 py-1.5 text-xs" onClick={onDismiss}>
            Dismiss
          </button>
        ) : null}
      </div>
    );
  }

  const active = job.status === "queued" || job.status === "running";
  const label = KIND_LABEL[job.kind] ?? job.kind;

  return (
    <div className="mt-3 rounded-2xl border border-ink-600 bg-ink-700/60 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-paper">{label}</span>
          <StatusChip status={job.status} />
          <span className="num text-[11px] text-muted">
            {active && job.status === "running" ? `${job.elapsed_s.toFixed(1)}s` : job.stage}
          </span>
        </div>
        {!active && onDismiss ? (
          <button type="button" className="btn-ghost px-2.5 py-1 text-[11px]" onClick={onDismiss}>
            Dismiss
          </button>
        ) : null}
      </div>

      {job.status === "queued" ? (
        <div className="mt-2 flex items-center gap-2 text-[11px] text-muted">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-brand-gold" />
          queued — the factory runs one job at a time
        </div>
      ) : null}

      {job.status === "running" ? (
        <div className="mt-2 flex items-center gap-2 text-[11px] text-muted">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-brand-gold" />
          {job.stage} — this can take minutes
        </div>
      ) : null}

      {job.error ? (
        <div className="mt-2">
          <ErrorBanner error={{ message: job.error }} />
        </div>
      ) : null}

      {job.status === "succeeded" ? (
        <div className="mt-2 flex flex-wrap items-center gap-3 text-[11px] text-signal-pass">
          <span>
            finished in {job.elapsed_s.toFixed(1)}s · {resultSummary(job)}
          </span>
          {onOpenTask && typeof (job.result ?? {}).task_id === "string" ? (
            <button
              type="button"
              className="btn-ghost px-2.5 py-1 text-[11px]"
              onClick={() => onOpenTask(String((job.result ?? {}).task_id))}
            >
              Open {(job.result ?? {}).task_id as string}
            </button>
          ) : null}
        </div>
      ) : null}

      {job.log_tail ? (
        <details className="mt-2" open={job.status === "failed"}>
          <summary className="micro-label cursor-pointer select-none">Pipeline log</summary>
          <div className="mt-1.5">
            <CodeBlock text={job.log_tail} maxHeight="11rem" />
          </div>
        </details>
      ) : null}
    </div>
  );
}
