import { Fragment, useState } from "react";
import { api } from "../api";
import { useAsync } from "../hooks";
import { hrefFor } from "../router";
import type { CampaignReport } from "../types";
import { EmptyState, ErrorBanner, Metric, StatusChip } from "../components/Ui";

const GATE_KEYS = ["gate1_reference", "gate2_mutation", "gate3_saboteur", "gate4_alignment"];

function GateChips({ gates }: { gates: Record<string, string> }) {
  return (
    <div className="flex items-center gap-1">
      {GATE_KEYS.map((key, index) => {
        const status = gates[key] ?? "not_run";
        return (
          <span key={key} title={`${key}: ${status}`}>
            <StatusChip status={status} label={`G${index + 1}`} />
          </span>
        );
      })}
    </div>
  );
}

function CampaignCard({ campaign }: { campaign: CampaignReport }) {
  const [expanded, setExpanded] = useState(campaign.attempts.length > 0);
  const repo = campaign.repository.replace(/^https?:\/\/(www\.)?github\.com\//, "");

  return (
    <section className="panel">
      <header className="flex flex-wrap items-start justify-between gap-3 border-b border-ink-600 px-4 py-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-baseline gap-2">
            <span className="num text-[11px] text-muted">{campaign.campaign_id}</span>
            <StatusChip
              status={campaign.accepted >= campaign.target_accepted ? "accepted" : campaign.errors > 0 ? "inconclusive" : "staging"}
              label={campaign.accepted >= campaign.target_accepted ? "TARGET MET" : campaign.errors > 0 ? "ERRORS" : "SHORT"}
            />
          </div>
          <div className="mt-1 text-sm text-paper">{repo}</div>
          <div className="mt-1 text-[10px] text-muted">
            {campaign.started_at} · {campaign.stopped_reason}
          </div>
        </div>
        <div className="flex items-center gap-5">
          <Metric label="accepted" value={campaign.accepted} tone="pass" />
          <Metric label="rejected" value={campaign.rejected} tone="fail" />
          <Metric label="errors" value={campaign.errors} tone="warn" />
          <Metric label="attempts" value={campaign.attempts.length} sub={`of ${campaign.attempts_requested}`} />
          <button
            className="border border-ink-600 px-2 py-1 text-[11px] text-muted hover:border-ink-500 hover:text-paper"
            onClick={() => setExpanded(!expanded)}
            aria-expanded={expanded}
          >
            {expanded ? "hide" : "show"}
          </button>
        </div>
      </header>

      {expanded ? (
        <div className="overflow-x-auto px-4 py-3">
          <table className="w-full min-w-[900px] border-collapse text-left">
            <thead>
              <tr className="border-b border-ink-600">
                {["#", "Seed", "Task", "Decision", "Gates", "Duration", "Evidence"].map((label) => (
                  <th key={label} className="micro-label px-2 py-2 font-normal">
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {campaign.attempts.map((attempt) => (
                <Fragment key={`${campaign.campaign_id}-${attempt.index}`}>
                  <tr className="border-b border-ink-700 align-top">
                    <td className="num px-2 py-2 text-[11px] text-muted">{attempt.index}</td>
                    <td className="num px-2 py-2 text-[11px] text-paper">{attempt.seed}</td>
                    <td className="px-2 py-2">
                      {attempt.task_id ? (
                        <a className="link-line num text-[11px]" href={hrefFor({ name: "inspector", taskId: attempt.task_id })}>
                          {attempt.task_id}
                        </a>
                      ) : (
                        <span className="num text-[11px] text-muted">—</span>
                      )}
                      {attempt.title ? <div className="mt-0.5 max-w-[320px] truncate text-xs text-paper">{attempt.title}</div> : null}
                    </td>
                    <td className="px-2 py-2">
                      <StatusChip status={attempt.decision} />
                    </td>
                    <td className="px-2 py-2">
                      <GateChips gates={attempt.gates} />
                    </td>
                    <td className="num px-2 py-2 text-[11px] text-muted">
                      {attempt.duration_s ? `${attempt.duration_s.toFixed(1)}s` : "—"}
                    </td>
                    <td className="max-w-[420px] px-2 py-2 text-[10px]">
                      {attempt.error ? (
                        <span className="line-clamp-2 text-signal-warn/90" title={attempt.error}>
                          {attempt.error}
                        </span>
                      ) : null}
                      {attempt.rejection_reasons.slice(0, 1).map((reason) => (
                        <span key={reason} className="line-clamp-2 text-signal-fail/90" title={reason}>
                          {reason}
                        </span>
                      ))}
                      {!attempt.error && attempt.rejection_reasons.length === 0 && attempt.decision === "accepted" ? (
                        <span className="text-signal-pass/80">all four gates passed</span>
                      ) : null}
                    </td>
                  </tr>
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}

export function Campaigns() {
  const state = useAsync<CampaignReport[]>(() => api.campaigns(), []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="micro-label">View 4</div>
          <h1 className="mt-1 text-xl font-semibold text-paper">Certification Campaigns</h1>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted">
            Throughput, measured: every attempt the factory made, its seed, its decision and the reason
            it stopped. Operational failures are recorded as errors — they are never counted as
            rejections or as certifications.
          </p>
        </div>
        <span className="num text-[11px] text-muted">datasets/campaigns/</span>
      </div>

      {state.error ? <ErrorBanner error={state.error} /> : null}

      {state.loading && !state.data ? (
        <div className="panel px-4 py-10 text-center font-mono text-xs text-muted">loading campaigns…</div>
      ) : null}

      {state.data && state.data.length === 0 ? (
        <EmptyState
          title="No campaign has been run yet."
          command={"python cli.py campaign --repo https://github.com/python-humanize/humanize --attempts 5 --target 1"}
        >
          A campaign samples generation seeds, audits every candidate and stops once the target number
          of tasks is certified. Reports are written to{" "}
          <span className="font-mono">datasets/campaigns/</span>.
        </EmptyState>
      ) : null}

      <div className="space-y-4">
        {(state.data ?? []).map((campaign) => (
          <CampaignCard key={campaign.campaign_id} campaign={campaign} />
        ))}
      </div>
    </div>
  );
}
