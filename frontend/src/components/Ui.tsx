import type { ReactNode } from "react";

const STATUS_STYLES: Record<string, { label: string; className: string }> = {
  passed: { label: "PASSED", className: "border-signal-pass/25 bg-signal-pass/10 text-signal-pass" },
  accepted: { label: "ACCEPTED", className: "border-signal-pass/25 bg-signal-pass/10 text-signal-pass" },
  failed: { label: "FAILED", className: "border-signal-fail/25 bg-signal-fail/10 text-signal-fail" },
  rejected: { label: "REJECTED", className: "border-signal-fail/25 bg-signal-fail/10 text-signal-fail" },
  inconclusive: { label: "INCONCLUSIVE", className: "border-signal-warn/30 bg-signal-warn/10 text-signal-warn" },
  staging: { label: "STAGING", className: "border-signal-warn/30 bg-signal-warn/10 text-signal-warn" },
  not_run: { label: "NOT RUN", className: "border-ink-600 bg-ink-700 text-muted" },
  killed: { label: "KILLED", className: "border-signal-pass/25 bg-signal-pass/10 text-signal-pass" },
  survived: { label: "SURVIVED", className: "border-signal-fail/25 bg-signal-fail/10 text-signal-fail" },
  excluded: { label: "EXCLUDED", className: "border-ink-600 bg-ink-700 text-muted" },
  error: { label: "ERROR", className: "border-signal-warn/30 bg-signal-warn/10 text-signal-warn" },
  ok: { label: "OK", className: "border-signal-pass/25 bg-signal-pass/10 text-signal-pass" },
  blocked: { label: "BLOCKED", className: "border-signal-pass/25 bg-signal-pass/10 text-signal-pass" },
};

export function StatusChip({
  status,
  label,
  className = "",
}: {
  status: string;
  label?: string;
  className?: string;
}) {
  const style = STATUS_STYLES[status] ?? {
    label: status.toUpperCase().replace(/_/g, " "),
    className: "border-ink-500 bg-ink-700 text-muted",
  };
  return (
    <span
      className={`inline-flex items-center rounded-pill border px-2 py-0.5 font-mono text-[10px] uppercase tracking-micro ${style.className} ${className}`}
    >
      {label ?? style.label}
    </span>
  );
}

export function Panel({
  title,
  kicker,
  right,
  children,
  className = "",
}: {
  title: ReactNode;
  kicker?: string;
  right?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      <header className="flex items-start justify-between gap-4 border-b border-ink-600 px-5 py-4">
        <div>
          {kicker ? <div className="micro-label">{kicker}</div> : null}
          <div className="mt-0.5 text-sm font-semibold text-paper">{title}</div>
        </div>
        {right}
      </header>
      <div className="px-5 py-4">{children}</div>
    </section>
  );
}

export function Metric({
  label,
  value,
  sub,
  tone = "default",
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  tone?: "default" | "pass" | "warn" | "fail";
}) {
  const toneClass =
    tone === "pass"
      ? "text-signal-pass"
      : tone === "warn"
        ? "text-signal-warn"
        : tone === "fail"
          ? "text-signal-fail"
          : "text-paper";
  return (
    <div className="min-w-0">
      <div className="micro-label">{label}</div>
      <div className={`num mt-1 text-2xl leading-none ${toneClass}`}>{value}</div>
      {sub ? <div className="mt-1 truncate text-xs text-muted">{sub}</div> : null}
    </div>
  );
}

export function EmptyState({
  title,
  command,
  children,
}: {
  title: string;
  command?: string;
  children?: ReactNode;
}) {
  return (
    <div className="panel px-6 py-10 text-center">
      <div className="micro-label">No evidence yet</div>
      <div className="mt-2 text-sm text-paper">{title}</div>
      {children ? <div className="mx-auto mt-2 max-w-xl text-xs leading-relaxed text-muted">{children}</div> : null}
      {command ? (
        <pre className="mx-auto mt-4 inline-block max-w-full overflow-x-auto rounded-2xl bg-brand-sage px-4 py-3 text-left font-mono text-[11px] leading-relaxed text-white/90">
          {command}
        </pre>
      ) : null}
    </div>
  );
}

export function ErrorBanner({ error }: { error: { status?: number; message: string } }) {
  return (
    <div className="rounded-2xl border border-signal-fail/25 bg-signal-fail/10 px-4 py-3 text-sm text-signal-fail">
      <span className="micro-label mr-2 text-signal-fail/80">
        {error.status ? `HTTP ${error.status}` : "ERROR"}
      </span>
      {error.message}
    </div>
  );
}

export function CodeBlock({ text, maxHeight = "24rem" }: { text: string; maxHeight?: string }) {
  return (
    <pre
      className="scroll overflow-auto rounded-2xl border border-ink-600 bg-ink-700 p-3 font-mono text-[11px] leading-relaxed text-paper/90"
      style={{ maxHeight }}
    >
      {text}
    </pre>
  );
}

export function CheckRow({ ok, label, detail }: { ok: boolean; label: string; detail?: string }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-ink-700 py-1.5 last:border-0">
      <div className="flex items-baseline gap-2">
        <span className={ok ? "text-signal-pass" : "text-signal-fail"}>{ok ? "✓" : "✕"}</span>
        <span className="text-xs text-paper">{label}</span>
      </div>
      <span className="num text-[11px] text-muted">{detail}</span>
    </div>
  );
}
