import { useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api";
import { useAsync } from "../hooks";
import { hrefFor } from "../router";
import type { EvaluationDetail } from "../types";
import { EmptyState, ErrorBanner, Metric, Panel, StatusChip } from "../components/Ui";

const TIERS = ["tier1", "tier2", "tier3"] as const;
const SERIES_COLOURS = ["#35d07f", "#f0b429", "#7aa2f7", "#c792ea", "#fb7185"];

const TIER_LABEL: Record<string, string> = {
  tier1: "T1 · vague",
  tier2: "T2 · standard",
  tier3: "T3 · strict",
};

function buildChartData(detail: EvaluationDetail) {
  return TIERS.map((tier) => {
    const row: Record<string, string | number | null> = { tier: TIER_LABEL[tier] };
    for (const model of detail.evaluation.models) {
      row[`${model.model} · task`] = model.pass_rate?.[tier] ?? null;
      const diagnostic = detail.diagnostics?.models.find((entry) => entry.model === model.model);
      row[`${model.model} · tests`] = diagnostic?.test_pass_rate?.[tier] ?? null;
    }
    return row;
  });
}

const PROTOCOLS = [
  { id: "single_shot", label: "single-shot" },
  { id: "agent", label: "agent" },
] as const;

export function Specificity({ taskId }: { taskId: string }) {
  const [protocol, setProtocol] = useState<(typeof PROTOCOLS)[number]["id"]>("single_shot");
  const state = useAsync<EvaluationDetail>(() => api.evaluation(taskId, protocol), [taskId, protocol]);
  const chartData = useMemo(() => (state.data ? buildChartData(state.data) : []), [state.data]);

  const header = (
    <div>
      <a href={hrefFor({ name: "inspector", taskId })} className="text-xs text-muted hover:text-paper">
        ← Auditor Inspector
      </a>
      <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="micro-label">View 3</div>
          <h1 className="mt-1 text-xl font-semibold text-paper">Specificity Sensitivity Curve</h1>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted">
            Pass rate as requirement clarity increases. Solid lines are task-completion rate per tier;
            dashed lines are the share of individual hidden tests passed.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex border border-ink-600">
            {PROTOCOLS.map((option) => (
              <button
                key={option.id}
                onClick={() => setProtocol(option.id)}
                className={`px-3 py-1.5 font-mono text-[11px] ${
                  protocol === option.id
                    ? "bg-ink-700 text-signal-pass"
                    : "text-muted hover:bg-ink-700/50 hover:text-paper"
                }`}
                aria-pressed={protocol === option.id}
              >
                {option.label}
              </button>
            ))}
          </div>
          <span className="num text-xs text-muted">{taskId}</span>
        </div>
      </div>
    </div>
  );

  if (state.error) {
    const missing = state.error.status === 404;
    return (
      <div className="space-y-6">
        {header}
        {missing ? (
          <EmptyState
            title={`No ${protocol === "agent" ? "agent-protocol " : ""}evaluation has been run for ${taskId}.`}
            command={`python cli.py evaluate --task ${taskId} --models gemini-2.5-flash${protocol === "agent" ? " --protocol agent" : ""} --tiers tier1,tier2,tier3`}
          >
            The evaluator runs each model against all three tiers from a clean checkout and grades the
            resulting patch in a fresh container. Results are written to{" "}
            <span className="font-mono">datasets/evaluations/{taskId}.json</span>.
          </EmptyState>
        ) : (
          <ErrorBanner error={state.error} />
        )}
      </div>
    );
  }

  if (state.loading || !state.data) {
    return (
      <div className="space-y-6">
        {header}
        <div className="panel px-4 py-10 text-center font-mono text-xs text-muted">loading evaluation…</div>
      </div>
    );
  }

  const { evaluation, diagnostics } = state.data;
  const models = evaluation.models;
  const series: { key: string; colour: string; dashed: boolean; model: string }[] = [];
  models.forEach((model, index) => {
    const colour = SERIES_COLOURS[index % SERIES_COLOURS.length];
    series.push({ key: `${model.model} · task`, colour, dashed: false, model: model.model });
    series.push({ key: `${model.model} · tests`, colour, dashed: true, model: model.model });
  });

  return (
    <div className="space-y-6">
      {header}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <div className="panel px-4 py-3">
          <Metric label="Models" value={models.length} sub="evaluated on this task" />
        </div>
        <div className="panel px-4 py-3">
          <Metric label="Tiers" value={evaluation.executed_tiers.length} sub={evaluation.executed_tiers.join(" · ")} />
        </div>
        <div className="panel px-4 py-3">
          <Metric label="Runs" value={models.reduce((sum, model) => sum + model.runs.length, 0)} sub="fresh checkout per run" />
        </div>
        <div className="panel px-4 py-3">
          <Metric
            label="Protocol"
            value={<span className="text-base">{evaluation.protocol ?? protocol}</span>}
            sub={evaluation.created_at.slice(0, 19)}
          />
        </div>
      </div>

      <Panel kicker="Curve" title="Pass rate vs specification specificity">
        <div className="h-[360px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 12, right: 24, bottom: 8, left: -8 }}>
              <CartesianGrid stroke="#1f2a37" strokeDasharray="2 4" vertical={false} />
              <XAxis
                dataKey="tier"
                stroke="#8b9bb0"
                tick={{ fill: "#8b9bb0", fontSize: 11, fontFamily: "ui-monospace" }}
                tickLine={false}
                axisLine={{ stroke: "#1f2a37" }}
              />
              <YAxis
                domain={[0, 100]}
                stroke="#8b9bb0"
                tick={{ fill: "#8b9bb0", fontSize: 11, fontFamily: "ui-monospace" }}
                tickLine={false}
                axisLine={{ stroke: "#1f2a37" }}
                unit="%"
              />
              <Tooltip
                contentStyle={{ background: "#111821", border: "1px solid #1f2a37", fontSize: 12, fontFamily: "ui-monospace" }}
                labelStyle={{ color: "#e6edf3" }}
                formatter={(value: number | string) => [`${value}%`, ""]}
              />
              <Legend wrapperStyle={{ fontSize: 11, fontFamily: "ui-monospace", color: "#8b9bb0" }} />
              {series.map((line) => (
                <Line
                  key={line.key}
                  type="monotone"
                  dataKey={line.key}
                  name={line.key}
                  stroke={line.colour}
                  strokeWidth={line.dashed ? 1.5 : 2.5}
                  strokeDasharray={line.dashed ? "4 4" : undefined}
                  dot={{ r: 3, fill: "#0b0f14", stroke: line.colour, strokeWidth: 2 }}
                  activeDot={{ r: 5 }}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Panel>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[760px] border-collapse text-left">
          <thead>
            <tr className="border-b border-ink-600">
              {["Model", "Tier", "Result", "Passed", "Failed", "Errors", "Steps", "Latency", "Tokens"].map((label) => (
                <th key={label} className="micro-label px-2 py-2 font-normal">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {models.flatMap((model) =>
              model.runs.map((run) => (
                <tr key={`${model.model}-${run.tier}`} className="border-b border-ink-700">
                  <td className="num max-w-[240px] truncate px-2 py-2 text-[11px] text-paper" title={model.model}>
                    {model.model}
                  </td>
                  <td className="px-2 py-2 text-[11px] uppercase text-muted">{run.tier}</td>
                  <td className="px-2 py-2">
                    <StatusChip status={run.passed ? "passed" : "failed"} label={run.passed ? "PASS" : "FAIL"} />
                  </td>
                  <td className="num px-2 py-2 text-[11px] text-signal-pass">{run.tests_passed}</td>
                  <td className={`num px-2 py-2 text-[11px] ${run.tests_failed ? "text-signal-fail" : "text-muted"}`}>
                    {run.tests_failed}
                  </td>
                  <td className={`num px-2 py-2 text-[11px] ${run.tests_errors ? "text-signal-warn" : "text-muted"}`}>
                    {run.tests_errors}
                  </td>
                  <td className="num px-2 py-2 text-[11px] text-muted">{run.steps || "—"}</td>
                  <td className="num px-2 py-2 text-[11px] text-muted">{run.latency_s.toFixed(1)}s</td>
                  <td className="num px-2 py-2 text-[11px] text-muted">
                    {(run.token_usage?.prompt_tokens ?? 0) + (run.token_usage?.completion_tokens ?? 0)}
                  </td>
                </tr>
              )),
            )}
          </tbody>
        </table>
      </div>

      {diagnostics ? (
        <Panel kicker="Diagnosis" title="Sensitivity summary">
          <div className="space-y-3">
            {diagnostics.models.map((model) => (
              <div key={model.model} className="border border-ink-600 bg-ink-900 px-3 py-2">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <span className="num text-[11px] text-paper">{model.model}</span>
                  <span className="text-[11px] text-signal-warn">{model.sensitivity}</span>
                </div>
                <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-[10px] text-muted">
                  <span>delta T1→T3: {model.tier1_to_tier3_delta ?? "—"}</span>
                  {Object.entries(model.test_pass_rate).map(([tier, rate]) => (
                    <span key={tier} className="num">
                      {tier} tests {rate === null ? "—" : `${rate}%`}
                    </span>
                  ))}
                </div>
              </div>
            ))}
            {diagnostics.notes.length > 0 ? (
              <ul className="list-disc space-y-1 pl-4 text-[11px] text-muted">
                {diagnostics.notes.map((note) => (
                  <li key={note}>{note}</li>
                ))}
              </ul>
            ) : null}
          </div>
        </Panel>
      ) : null}

      {evaluation.notes.length > 0 ? (
        <Panel kicker="Notes" title="Evaluation remarks">
          <ul className="list-disc space-y-1 pl-4 text-[11px] text-muted">
            {evaluation.notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </Panel>
      ) : null}
    </div>
  );
}
