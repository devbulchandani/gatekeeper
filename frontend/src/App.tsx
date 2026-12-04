import { hrefFor, navigate, useRoute } from "./router";
import { useAsync } from "./hooks";
import { api } from "./api";
import { TaskFactory } from "./views/TaskFactory";
import { Inspector } from "./views/Inspector";
import { Specificity } from "./views/Specificity";
import { Campaigns } from "./views/Campaigns";
import { Portfolio } from "./views/Portfolio";

function Header({ counts }: { counts?: Record<string, number> }) {
  return (
    <header className="sticky top-0 z-20 border-b border-ink-600 bg-ink-900/95 backdrop-blur">
      <div className="mx-auto flex max-w-[1400px] items-center justify-between gap-6 px-6 py-3">
        <a href={hrefFor({ name: "factory" })} className="group flex items-baseline gap-3">
          <span className="font-mono text-sm font-semibold tracking-[0.22em] text-paper group-hover:text-signal-pass">
            GATEKEEPER
          </span>
          <span className="hidden text-xs text-muted sm:inline">Self-validating coding task factory</span>
        </a>
        <nav className="flex items-center gap-4 text-xs">
          <a href={hrefFor({ name: "factory" })} className="text-muted hover:text-paper">
            Factory
          </a>
          <a href={hrefFor({ name: "portfolio" })} className="text-muted hover:text-paper">
            Curve
          </a>
          <a href={hrefFor({ name: "campaigns" })} className="text-muted hover:text-paper">
            Campaigns
          </a>
          {counts ? (
            <div className="flex items-center gap-3 border border-ink-600 bg-ink-800 px-3 py-1 font-mono text-[11px]">
              <span className="text-signal-pass">{counts.accepted ?? 0} accepted</span>
              <span className="text-ink-500">/</span>
              <span className="text-signal-fail">{counts.rejected ?? 0} rejected</span>
              <span className="text-ink-500">/</span>
              <span className="text-signal-warn">{counts.staging ?? 0} staging</span>
            </div>
          ) : null}
        </nav>
      </div>
    </header>
  );
}

function Footer() {
  return (
    <footer className="mt-16 border-t border-ink-600">
      <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-2 px-6 py-4 text-[11px] text-muted">
        <span>
          Evidence over claims — every figure on this dashboard is read from{" "}
          <span className="font-mono">datasets/</span> artifacts produced by real executions.
        </span>
        <span className="font-mono">pipeline v0.1.0</span>
      </div>
    </footer>
  );
}

export default function App() {
  const route = useRoute();
  const overview = useAsync(api.overview, [route.name]);

  return (
    <div className="flex min-h-screen flex-col">
      <Header counts={overview.data?.counts} />
      <main className="mx-auto w-full max-w-[1400px] flex-1 px-6 py-8">
        {route.name === "factory" ? (
          <TaskFactory
            data={overview.data}
            loading={overview.loading}
            error={overview.error}
            onOpen={(taskId) => navigate({ name: "inspector", taskId })}
          />
        ) : null}
        {route.name === "inspector" ? <Inspector taskId={route.taskId} /> : null}
        {route.name === "specificity" ? <Specificity taskId={route.taskId} /> : null}
        {route.name === "campaigns" ? <Campaigns /> : null}
        {route.name === "portfolio" ? <Portfolio /> : null}
      </main>
      <Footer />
    </div>
  );
}
