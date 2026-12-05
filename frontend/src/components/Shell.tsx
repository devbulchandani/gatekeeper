import type { ReactNode } from "react";
import { hrefFor, initials, navigate } from "../router";
import type { Route } from "../router";
import type { Account } from "../types";

const NAV = [
  {
    key: "factory",
    label: "Task Factory",
    route: { name: "factory" } as Route,
    icon: (
      <path d="M4 5h7v6H4zM13 5h7v3h-7zM13 10h7v9h-7zM4 13h7v6H4z" />
    ),
  },
  {
    key: "portfolio",
    label: "Portfolio Curve",
    route: { name: "portfolio" } as Route,
    icon: <path d="M4 19V5m0 14h16M7 15l4-5 3 3 4-6" />,
  },
  {
    key: "campaigns",
    label: "Campaigns",
    route: { name: "campaigns" } as Route,
    icon: <path d="M4 7h16M4 12h10M4 17h7" />,
  },
];

function Icon({ children }: { children: ReactNode }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4">
      {children}
    </svg>
  );
}

function MapMark() {
  return (
    <svg viewBox="0 0 220 120" className="h-28 w-full text-white/25" fill="none" aria-hidden>
      <g stroke="currentColor" strokeWidth="1">
        <path d="M18 74c14-10 26-12 38-6s18 4 30-4 26-8 38 2 24 8 36 0" strokeDasharray="3 5" />
        <path d="M28 96c18-6 32-4 44 4s26 6 40-2 28-6 44 2" strokeDasharray="3 5" />
      </g>
      <g fill="currentColor">
        {[
          [52, 66],
          [88, 60],
          [126, 52],
          [160, 62],
          [74, 92],
          [132, 96],
        ].map(([cx, cy]) => (
          <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r="2.4" />
        ))}
      </g>
      <g stroke="#D9A441" strokeWidth="1.4" fill="none">
        <path d="M52 66c22-16 48-18 74-14" />
        <path d="M74 92c26-8 44-6 58 2" />
      </g>
    </svg>
  );
}

export function Shell({
  route,
  account,
  counts,
  onSignOut,
  children,
}: {
  route: Route;
  account: Account;
  counts: Record<string, number> | null;
  onSignOut: () => void;
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen bg-brand-mint px-3 py-3 md:px-5 md:py-5">
      <div className="mx-auto flex w-full max-w-[1560px] gap-5">
        <aside className="sticky top-5 hidden h-[calc(100vh-2.5rem)] w-[264px] shrink-0 overflow-hidden rounded-[28px] bg-brand-sage shadow-sidebar lg:flex lg:flex-col">
          <div className="flex items-center gap-3 px-6 pb-2 pt-7">
            <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-brand-gold text-sm font-bold text-white">GK</span>
            <div>
              <div className="text-sm font-semibold tracking-[0.16em] text-white">GATEKEEPER</div>
              <div className="text-[10px] uppercase tracking-micro text-white/50">Task factory</div>
            </div>
          </div>

          <a
            href={hrefFor({ name: "account" })}
            className="mx-5 mt-4 flex flex-col items-center rounded-3xl bg-white/10 px-4 py-5 text-center transition hover:bg-white/15"
          >
            <div className="flex h-16 w-16 items-center justify-center rounded-full border-2 border-brand-gold/70 bg-white/15 text-lg font-semibold text-white">
              {initials(account.name || account.email)}
            </div>
            <div className="mt-3 max-w-full truncate text-sm font-semibold text-white">{account.name || "Account"}</div>
            <div className="max-w-full truncate text-[11px] text-white/60">{account.email}</div>
            <div className="mt-2 rounded-pill bg-brand-gold/20 px-2.5 py-0.5 font-mono text-[10px] text-brand-gold">
              {account.owner}
            </div>
          </a>

          <nav className="mt-6 space-y-1 px-3">
            {NAV.map((item) => {
              const active =
                route.name === item.key ||
                (item.key === "factory" && (route.name === "inspector" || route.name === "specificity"));
              return (
                <a
                  key={item.key}
                  href={hrefFor(item.route)}
                  className={`flex items-center gap-3 rounded-pill px-4 py-2.5 text-sm transition ${
                    active
                      ? "bg-white font-semibold text-brand-sage shadow-card"
                      : "text-white/75 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  <span className={active ? "text-brand-gold" : "text-white/60"}>
                    <Icon>{item.icon}</Icon>
                  </span>
                  {item.label}
                </a>
              );
            })}
          </nav>

          <a
            href="#/docs"
            className="mx-3 mt-3 flex items-center gap-3 rounded-pill px-4 py-2 text-xs text-white/60 transition hover:bg-white/10 hover:text-white"
          >
            <Icon>
              <path d="M6 4h11a2 2 0 0 1 2 2v14H8a2 2 0 0 1-2-2zM6 4v14" />
            </Icon>
            Documentation
          </a>

          <div className="mt-6 px-6">
            <div className="micro-label text-white/40">Your evidence</div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-white">
              <div className="rounded-2xl bg-white/10 px-3 py-2">
                <div className="num text-lg">{counts?.accepted ?? 0}</div>
                <div className="text-[10px] uppercase tracking-micro text-white/50">accepted</div>
              </div>
              <div className="rounded-2xl bg-white/10 px-3 py-2">
                <div className="num text-lg">{counts?.rejected ?? 0}</div>
                <div className="text-[10px] uppercase tracking-micro text-white/50">rejected</div>
              </div>
            </div>
          </div>

          <div className="mt-auto px-3 pb-4">
            <MapMark />
            <div className="flex items-center gap-2 px-2">
              <a
                href={hrefFor({ name: "account" })}
                className="flex-1 rounded-pill border border-white/20 px-3 py-1.5 text-center text-[11px] text-white/70 transition hover:border-white/40 hover:text-white"
              >
                Settings
              </a>
              <button
                onClick={onSignOut}
                className="flex-1 rounded-pill border border-white/20 px-3 py-1.5 text-[11px] text-white/70 transition hover:border-white/40 hover:text-white"
              >
                Sign out
              </button>
            </div>
           </div>
        </aside>

        <div className="min-w-0 flex-1">
          <header className="mb-4 flex items-center justify-between gap-3 rounded-[24px] border border-ink-600 bg-ink-800 px-4 py-3 shadow-card lg:hidden">
            <a href={hrefFor({ name: "factory" })} className="flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-brand-sage text-[11px] font-bold text-white">GK</span>
              <span className="text-xs font-semibold tracking-[0.14em]">GATEKEEPER</span>
            </a>
            <div className="flex items-center gap-2">
              {NAV.map((item) => (
                <a key={item.key} href={hrefFor(item.route)} className="rounded-pill border border-ink-600 px-2 py-1 text-[10px] text-muted">
                  {item.label.split(" ")[0]}
                </a>
              ))}
              <button onClick={onSignOut} className="text-[10px] text-muted underline">
                out
              </button>
            </div>
          </header>
          <main className="pb-8">{children}</main>
        </div>
      </div>
    </div>
  );
}

export function PageHeader({
  kicker,
  title,
  description,
  actions,
}: {
  kicker?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
      <div>
        {kicker ? <div className="micro-label">{kicker}</div> : null}
        <h1 className="mt-1 font-display text-[26px] leading-tight text-paper">{title}</h1>
        {description ? <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted">{description}</p> : null}
      </div>
      {actions}
    </div>
  );
}

export { navigate };
