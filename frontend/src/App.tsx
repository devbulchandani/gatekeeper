import { useEffect, useState } from "react";
import { api } from "./api";
import { Shell } from "./components/Shell";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { useAsync } from "./hooks";
import { hrefFor, isAppRoute, navigate, useRoute } from "./router";
import { useSession } from "./session";
import { Inspector } from "./views/Inspector";
import { Landing } from "./views/Landing";
import { Login } from "./views/Login";
import { Campaigns } from "./views/Campaigns";
import { Docs } from "./views/Docs";
import { Portfolio } from "./views/Portfolio";
import { Specificity } from "./views/Specificity";
import { TaskFactory } from "./views/TaskFactory";

function Splash() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-brand-mint">
      <div className="flex items-center gap-3 rounded-pill border border-ink-600 bg-ink-800 px-5 py-2.5 text-xs text-muted shadow-card">
        <span className="h-2 w-2 animate-pulse rounded-full bg-brand-gold" />
        checking credentials…
      </div>
    </div>
  );
}

function Routed() {
  const route = useRoute();
  const session = useSession();
  const [rotateNotice, setRotateNotice] = useState("");

  const overview = useAsync(api.overview, [route.name, session.account?.owner]);

  useEffect(() => {
    // Keep the session counts in sync with the last overview fetch.
    if (overview.data) session.refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [overview.data?.counts.accepted, overview.data?.counts.rejected]);

  const handleRotate = async () => {
    try {
      const { api_key } = await api.rotateKey();
      session.setKey(api_key);
      setRotateNotice(api_key);
    } catch {
      setRotateNotice("rotation failed");
    }
  };

  if (route.name === "landing") {
    return <Landing authenticated={Boolean(session.account)} onOpenApp={() => navigate({ name: "factory" })} />;
  }

  if (route.name === "docs") {
    return <Docs authenticated={Boolean(session.account)} />;
  }

  if (route.name === "login") {
    return <Login session={session} onDone={() => navigate({ name: "factory" })} />;
  }

  if (session.loading) return <Splash />;

  if (!session.account || !isAppRoute(route)) {
    return <Login session={session} onDone={() => navigate({ name: "factory" })} />;
  }

  // Plain function (not a hook): hooks must run before the early returns above.
  const renderContent = () => {
    switch (route.name) {
      case "factory":
        return (
          <TaskFactory
            data={overview.data}
            loading={overview.loading}
            error={overview.error}
            onOpen={(taskId) => navigate({ name: "inspector", taskId })}
          />
        );
      case "inspector":
        return <Inspector taskId={route.taskId} />;
      case "specificity":
        return <Specificity taskId={route.taskId} />;
      case "portfolio":
        return <Portfolio />;
      case "campaigns":
        return <Campaigns />;
      default:
        return null;
    }
  };

  return (
    <Shell
      route={route}
      account={session.account}
      counts={session.counts}
      onSignOut={() => {
        session.signOut();
        navigate({ name: "landing" });
      }}
      onRotate={handleRotate}
    >
      {rotateNotice ? (
        <div className="mb-4 rounded-2xl border border-brand-gold/40 bg-brand-gold/10 px-4 py-2 text-[11px] text-[#8a6720]">
          New key (shown once): <span className="font-mono">{rotateNotice}</span>
        </div>
      ) : null}
      {renderContent()}
      <footer className="mt-10 flex flex-wrap items-center justify-between gap-2 border-t border-ink-600 pt-4 text-[10px] text-muted">
        <span>Evidence over claims — every figure is read from stored execution artifacts.</span>
        <a className="hover:text-paper" href={hrefFor({ name: "landing" })}>
          About Gatekeeper
        </a>
      </footer>
    </Shell>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <Routed />
    </ErrorBoundary>
  );
}
