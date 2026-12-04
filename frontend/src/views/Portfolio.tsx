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
import type { AggregateCurve } from "../types";
import { EmptyState, ErrorBanner, Metric, Panel, StatusChip } from "../components/Ui";

const TIERS = ["tier1", "tier2", "tier3"] as const;
const LABELS: Record<string, string> = { tier1: "T1 · vague", tier2: "T2 · standard", tier3: "T3 · strict" };
const COLOURS = ["#35d07f", "#f0b429", "#7aa2f7", "#c792ea", "#fb7185"];
const PROTOCOLS = [
  { id: "single_shot", label: "single-shot" },
  { id: "agent", label: "agent" },
] as const;

export function Portfolio() {
  const [protocol, setProtocol] = useState<(typeof PROTOCOLS)[number]["id"]>("single_shot");
  const state = useAsync<AggregateCurve>(() => api.aggregate(protocol), [protocol]);

  const chartData = useMemo(() => {
    const data = state.data;
    if (!data) return [];
    return TIERS.map((tier) => {
      const row: Record<string, string | number | null> = { tier: LABELS[tier] };
      for (const model of data.models) {
        row[model.model] = model.tiers[tier]?.mean_pass_rate ?? null;
      }
      return row;
    });
  }, [state.data]);

  const header = (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <div className="micro-label">Portfolio</div>
        <h1 className="mt-1 text-xl font-semibold text-paper">Specificity Across Certified Tasks</h1>
        <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted">
          Mean task pass rate per tier, averaged over every certified task that has a graded
          evaluation for that model. Each point states how many tasks contributed — a point built
          from one task is not evidence of a model-wide trend.
        </p>
      </div>
      <div className="flex border border-ink-600">
        {PROTOCOLS.map((option) => (
          <button
            key={option.id}
            onClick={() => setProtocol(option.id)}
            aria-pressed={protocol === option.id}
            className={`px-3 py-1.5 font-mono text-[11px] ${
              protocol === option.id ? "bg-ink-700 text-signal-pass" : "text-muted hover:bg-ink-700/50 hover:text-paper"
            }`}
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  );

  if (state.error) {
    return (
      <div className="space-y-6">
        {header}
        <ErrorBanner error={state.error} />
      </div>
    );
  }

  if (state.loading || !state.data) {
    return (
      <div className="space-y-6">
        {header}
        <div className="panel px-4 py-10 text-center font-mono text-xs text-muted">aggregating evaluations…</div>
      </div>
    );
  }

  const curve = state.data;
  if (curve.task_count === 0) {
    return (
      <div className="space-y-6">
        {header}
        <EmptyState
          title={`No ${protocol === "agent" ? "agent-protocol " : ""}evaluations exist yet.`}
          command={`python cli.py evaluate --task GK-0009 --models gemini-2.5-flash${protocol === "agent" ? " --protocol agent" : ""}`}
        >
          Certified tasks with a stored evaluation contribute to this curve. Evaluate a task first,
          then come back.
        </EmptyState>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {header}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <div className="panel px-4 py-3">
          <Metric label="Certified tasks" value={curve.task_count} sub={curve.task_ids.join(" · ")} />
        </div>
        <div className="panel px-4 py-3">
          <Metric label="Models" value={curve.models.length} sub="with graded runs" />
        </div>
        <div className="panel px-4 py-3">
          <Metric label="Protocol" value={<span className="text-base">{curve.protocol}</span>} />
        </div>
        <div className="panel px-4 py-3">
          <Metric
            label="Tiers covered"
            value={curve.models.reduce((best, model) => Math.max(best, Object.keys(model.tiers).length), 0)}
            sub="highest tier count across models"
          />
        </div>
      </div>

      <Panel kicker="Curve" title="Mean pass rate vs specification specificity">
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
              {curve.models.map((model, index) => (
                <Line
                  key={model.model}
                  type="monotone"
                  dataKey={model.model}
                  name={model.model}
                  stroke={COLOURS[index % COLOURS.length]}
                  strokeWidth={2.5}
                  dot={{ r: 3, fill: "#0b0f14", stroke: COLOURS[index % COLOURS.length], strokeWidth: 2 }}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Panel>

      {curve.models.map((model) => (
        <Panel
          key={model.model}
          kicker="Model"
          title={<span className="font-mono text-[12px]">{model.model}</span>}
          right={
            <span className="text-[11px] text-signal-warn">
              Δ T1→T3 {model.delta_tier1_tier3 === null ? "—" : `${model.delta_tier1_tier3 > 0 ? "+" : ""}${model.delta_tier1_tier3}`}
            </span>
          }
        >
          <div className="overflow-x-auto">
            <table className="w-full min-w-[620px] border-collapse text-left">
              <thead>
                <tr className="border-b border-ink-600">
                  {["Tier", "Mean pass rate", "Contributing tasks"].map((label) => (
                    <th key={label} className="micro-label px-2 py-2 font-normal">
                      {label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {TIERS.filter((tier) => model.tiers[tier]).map((tier) => (
                  <tr key={tier} className="border-b border-ink-700">
                    <td className="px-2 py-2 text-[11px] uppercase text-muted">{tier}</td>
                    <td className="num px-2 py-2 text-[11px] text-paper">
                      {model.tiers[tier].mean_pass_rate === null ? "—" : `${model.tiers[tier].mean_pass_rate}%`}
                    </td>
                    <td className="num px-2 py-2 text-[11px] text-muted">{model.tiers[tier].run_tasks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {model.tasks.map((task) => (
              <a
                key={task.task_id}
                href={hrefFor({ name: "specificity", taskId: task.task_id })}
                className="border border-ink-600 bg-ink-900 px-2 py-1 text-[10px] text-muted hover:border-signal-pass hover:text-paper"
                title={Object.entries(task.pass_rate)
                  .map(([tier, rate]) => `${tier}: ${rate}%`)
                  .join(" · ")}
              >
                <span className="num">{task.task_id}</span>{" "}
                {TIERS.map((tier) => (task.pass_rate[tier] === undefined ? "" : `${tier.replace("tier", "T")} ${task.pass_rate[tier]}%`)).join(" · ")}
              </a>
            ))}
          </div>
        </Panel>
      ))}

      <Panel kicker="Notes" title="How to read this">
        <ul className="list-disc space-y-1 pl-4 text-[11px] text-muted">
          {curve.notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
          <li>
            A flat curve on one easy task means the task did not separate the models; it does not mean
            the models are equally capable.
          </li>
        </ul>
        <div className="mt-3">
          <StatusChip status={curve.task_count > 1 ? "passed" : "inconclusive"} label={curve.task_count > 1 ? "PORTFOLIO" : "SINGLE TASK"} />
        </div>
      </Panel>
    </div>
  );
}
