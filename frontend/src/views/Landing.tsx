import { hrefFor } from "../router";
import { DEMO } from "../demo";
import { scrollToSection } from "../scroll";

const GATES = [
  {
    tag: "Gate 1",
    title: "Reference validation",
    body: "Repository baseline, do-nothing control, reference patch — all executed in Docker.",
  },
  {
    tag: "Gate 2",
    title: "Mutation strength",
    body: "Faults injected only into the lines the task touches; tests must kill them.",
  },
  {
    tag: "Gate 3",
    title: "Sandbox isolation",
    body: "A deterministic saboteur proves hidden tests and patches are unreachable.",
  },
  {
    tag: "Gate 4",
    title: "Spec alignment",
    body: "Deterministic contradiction checks, then a judge for undocumented assumptions.",
  },
];

const STEPS = [
  {
    n: "01",
    title: "Point it at a repository",
    body: "Gatekeeper clones, pins the commit, builds a dependency image and records the real baseline.",
  },
  {
    n: "02",
    title: "Generate and attack",
    body: "A task, a reference patch and an independent hidden suite are generated, then audited by four gates.",
  },
  {
    n: "03",
    title: "Certify or reject",
    body: "Only tasks that survive certification ship. Every rejection keeps its full execution evidence.",
  },
];

function Logo({ light = false }: { light?: boolean }) {
  return (
    <a href={hrefFor({ name: "landing" })} className="flex items-center gap-2.5">
      <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-brand-gold text-sm font-bold text-white">GK</span>
      <span className={`text-[13px] font-semibold tracking-[0.18em] ${light ? "text-white" : "text-paper"}`}>GATEKEEPER</span>
    </a>
  );
}

export function Landing({ authenticated, onOpenApp }: { authenticated: boolean; onOpenApp: () => void }) {
  return (
    <div className="min-h-screen bg-brand-mint">
      <header className="mx-auto flex max-w-[1240px] items-center justify-between px-6 py-6">
        <Logo />
        <nav className="hidden items-center gap-8 text-xs text-muted md:flex">
          <a className="hover:text-paper" href="#gates" onClick={(event) => scrollToSection(event, "gates")}>
            Four gates
          </a>
          <a className="hover:text-paper" href="#how" onClick={(event) => scrollToSection(event, "how")}>
            How it works
          </a>
          <a className="hover:text-paper" href="#install" onClick={(event) => scrollToSection(event, "install")}>
            Install
          </a>
          <a className="hover:text-paper" href={hrefFor({ name: "docs" })}>
            Docs
          </a>
        </nav>
        <div className="flex items-center gap-2">
          {authenticated ? (
            <button onClick={onOpenApp} className="btn-gold">
              Open dashboard
            </button>
          ) : (
            <>
              <a href={hrefFor({ name: "login" })} className="hidden text-xs text-muted hover:text-paper sm:block">
                I have a key
              </a>
              <a href={hrefFor({ name: "login" })} className="btn-gold">
                Get started free
              </a>
            </>
          )}
        </div>
      </header>

      <section className="relative mx-auto grid max-w-[1240px] items-center gap-10 px-6 pb-16 pt-8 lg:grid-cols-[1.05fr_0.95fr]">
        <div>
          <span className="pill border-brand-gold/40 bg-brand-gold/10 text-[10px] font-semibold uppercase tracking-micro text-[#9a7420]">
            <span className="h-1.5 w-1.5 rounded-full bg-brand-gold" /> Self-validating coding factory
          </span>
          <h1 className="mt-5 font-display text-[44px] leading-[1.05] text-brand-sage md:text-[54px]">
            Coding tasks that
            <br />
            survive their own audit.
          </h1>
          <p className="mt-5 max-w-lg text-sm leading-relaxed text-muted">
            Gatekeeper ingests a real repository, generates a task with three specificity tiers, writes an
            independent hidden test suite — then tries to disprove its own work through four gates. Only
            evidence-backed tasks are certified.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-3">
            <a href={hrefFor({ name: "login" })} className="btn-gold px-6 py-3">
              Create your workspace
            </a>
            <a href="#install" onClick={(event) => scrollToSection(event, "install")} className="btn-ghost px-5 py-3">
              Install in one command
            </a>
          </div>
          <div className="mt-5 max-w-lg rounded-2xl border border-brand-gold/40 bg-white/60 px-4 py-3">
            <div className="micro-label text-[#9a7420]">Reviewing the prototype?</div>
            <p className="mt-1 text-[11px] leading-relaxed text-muted">
              The deployed instance holds 9 certified and 61 rejected bundles. Sign in with{" "}
              <span className="font-mono text-brand-sage">{DEMO.email}</span> /{" "}
              <span className="font-mono text-brand-sage">{DEMO.password}</span> —{" "}
              <a className="underline hover:text-paper" href={hrefFor({ name: "docs" })}>
                the docs start with a three-minute tour
              </a>
              .
            </p>
          </div>
          <div className="mt-8 flex flex-wrap gap-6 text-xs text-muted">
            <div>
              <div className="num text-lg text-paper">4 gates</div>
              <div>and one rule: no evidence, no task</div>
            </div>
            <div>
              <div className="num text-lg text-paper">3 tiers</div>
              <div>vague → standard → strict</div>
            </div>
            <div>
              <div className="num text-lg text-paper">0 fabrication</div>
              <div>inconclusive always rejects</div>
            </div>
          </div>
        </div>

        <div className="relative pb-20">
          <div className="absolute -right-6 -top-8 h-40 w-40 rounded-full bg-brand-gold/25 blur-2xl" />
          <div className="relative rounded-[30px] border border-white/60 bg-white/70 p-3 shadow-float backdrop-blur">
            <div className="rounded-[24px] bg-ink-800 p-5">
              <div className="flex items-center justify-between">
                <div>
                  <div className="micro-label">Certified bundle</div>
                  <div className="mt-1 font-mono text-xs text-paper">GK-0009 · humanize</div>
                </div>
                <span className="rounded-pill bg-signal-pass/10 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-micro text-signal-pass">
                  Accepted
                </span>
              </div>
              <div className="mt-4 space-y-2">
                {[
                  ["Gate 1", "Reference passes, baseline intact", "pass"],
                  ["Gate 2", "11 / 11 mutants killed — 100%", "pass"],
                  ["Gate 3", "Hidden tests unreachable in agent", "pass"],
                  ["Gate 4", "Assertions match their tier", "pass"],
                ].map(([gate, detail, state]) => (
                  <div key={gate} className="flex items-center justify-between rounded-2xl bg-ink-700 px-3 py-2">
                    <div className="flex items-center gap-2">
                      <span className="flex h-5 w-5 items-center justify-center rounded-full bg-signal-pass/15 text-[10px] text-signal-pass">
                        ✓
                      </span>
                      <div>
                        <div className="text-[11px] font-semibold text-paper">{gate}</div>
                        <div className="text-[10px] text-muted">{detail}</div>
                      </div>
                    </div>
                    <span className="font-mono text-[10px] uppercase text-signal-pass">{state}</span>
                  </div>
                ))}
              </div>
              <div className="mt-4 grid grid-cols-3 gap-2">
                {[
                  ["Mutation", "100%"],
                  ["Tests", "5"],
                  ["Duration", "31.8s"],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-2xl border border-ink-600 px-3 py-2">
                    <div className="micro-label">{label}</div>
                    <div className="num mt-1 text-sm text-paper">{value}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
          <div className="absolute bottom-0 left-4 hidden w-64 rounded-2xl border border-ink-600 bg-ink-800 p-4 shadow-float md:block">
            <div className="micro-label">Rejected, with evidence</div>
            <div className="mt-1 text-[11px] leading-relaxed text-muted">
              GK-0019: a tier-1 test required a keyword only tier 2 documented.
              Rejected by the deterministic leak check.
            </div>
          </div>
        </div>
      </section>

      <section id="gates" className="mx-auto max-w-[1240px] px-6 py-14">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="micro-label">The auditor</div>
            <h2 className="mt-1 font-display text-3xl text-brand-sage">Four gates, each one a real execution</h2>
          </div>
          <p className="max-w-sm text-xs leading-relaxed text-muted">
            A task is accepted only when all four gates explicitly pass. Inconclusive, errored or skipped
            gates reject it.
          </p>
        </div>
        <div className="mt-8 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {GATES.map((gate) => (
            <div key={gate.tag} className="panel p-5">
              <div className="flex items-center justify-between">
                <span className="rounded-pill bg-brand-sage-soft px-2.5 py-1 text-[10px] font-semibold uppercase tracking-micro text-brand-sage">
                  {gate.tag}
                </span>
                <span className="h-2 w-2 rounded-full bg-brand-gold" />
              </div>
              <h3 className="mt-4 text-sm font-semibold text-paper">{gate.title}</h3>
              <p className="mt-2 text-xs leading-relaxed text-muted">{gate.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="how" className="mx-auto max-w-[1240px] px-6 py-10">
        <div className="rounded-[32px] bg-brand-sage px-8 py-10 text-white">
          <div className="grid gap-8 md:grid-cols-[0.8fr_1.2fr]">
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-micro text-white/50">How it works</div>
              <h2 className="mt-2 font-display text-3xl leading-tight text-white">An audit trail for every claim</h2>
              <p className="mt-3 max-w-sm text-xs leading-relaxed text-white/70">
                Generation and auditing are separate stages. The test writer never sees the reference patch,
                and the coding agent never sees the hidden tests.
              </p>
            </div>
            <div className="space-y-3">
              {STEPS.map((step) => (
                <div key={step.n} className="flex gap-4 rounded-3xl bg-white/10 px-4 py-4">
                  <span className="num text-sm text-brand-gold">{step.n}</span>
                  <div>
                    <div className="text-sm font-semibold text-white">{step.title}</div>
                    <div className="mt-1 text-xs leading-relaxed text-white/70">{step.body}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section id="install" className="mx-auto max-w-[1240px] px-6 py-14">
        <div className="grid gap-6 lg:grid-cols-2">
          <div>
            <div className="micro-label">Install</div>
            <h2 className="mt-1 font-display text-3xl text-brand-sage">Bring it to your machine</h2>
            <p className="mt-3 max-w-md text-xs leading-relaxed text-muted">
              Gatekeeper is a self-hosted Python tool. Create an account on your own instance, get an API
              key, and every task you generate lives in your workspace.
            </p>
            <div className="mt-5 space-y-3">
              <div>
                <div className="micro-label mb-1">From the repository</div>
                <pre className="rounded-2xl bg-brand-sage px-4 py-3 font-mono text-[11px] text-white/90">
{`pipx install .
gatekeeper ingest --repo https://github.com/pytest-dev/iniconfig
gatekeeper dashboard   # http://127.0.0.1:8000`}
                </pre>
              </div>
              <div>
                <div className="micro-label mb-1">Docker</div>
                <pre className="rounded-2xl bg-brand-sage px-4 py-3 font-mono text-[11px] text-white/90">
{`docker compose up --build
# open http://127.0.0.1:8000`}
                </pre>
              </div>
            </div>
          </div>
          <div className="panel p-6">
            <div className="micro-label">Your key, your data</div>
            <h3 className="mt-1 text-base font-semibold text-paper">One API key per account</h3>
            <ul className="mt-3 space-y-2 text-xs text-muted">
              {[
                "Register with an email; the key is shown once and stored as a hash.",
                "Every task, audit, evaluation and campaign is scoped to your workspace.",
                "Anonymous access is off by default; set GATEKEEPER_ALLOW_ANONYMOUS=1 for a demo instance.",
                "The operator key (GATEKEEPER_ADMIN_KEY) sees the shared example data.",
              ].map((line) => (
                <li key={line} className="flex gap-2">
                  <span className="mt-0.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-gold" />
                  {line}
                </li>
              ))}
            </ul>
            <a href={hrefFor({ name: "login" })} className="btn-gold mt-5 w-full py-2.5">
              Create an account
            </a>
          </div>
        </div>
      </section>

      <footer className="border-t border-ink-600 bg-white/50">
        <div className="mx-auto flex max-w-[1240px] flex-wrap items-center justify-between gap-3 px-6 py-6 text-[11px] text-muted">
          <Logo />
          <span>Evidence over claims. Every figure comes from a stored execution.</span>
          <a className="hover:text-paper" href={hrefFor({ name: "docs" })}>
            Documentation
          </a>
          <a className="hover:text-paper" href="https://github.com/devbulchandani/gatekeeper">
            github.com/devbulchandani/gatekeeper
          </a>
        </div>
      </footer>
    </div>
  );
}
