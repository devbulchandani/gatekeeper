import type { ReactNode } from "react";
import { hrefFor } from "../router";

const SECTIONS = [
  ["quickstart", "Quickstart"],
  ["install", "Install"],
  ["accounts", "Accounts & keys"],
  ["cli", "CLI reference"],
  ["api", "API"],
  ["gates", "The four gates"],
  ["specificity", "Specificity dial"],
  ["architecture", "Architecture"],
  ["security", "Security model"],
  ["troubleshooting", "Troubleshooting"],
] as const;

function Code({ children }: { children: ReactNode }) {
  return (
    <pre className="mt-3 overflow-x-auto rounded-2xl bg-brand-sage px-4 py-3 font-mono text-[11px] leading-relaxed text-white/90">
      {children}
    </pre>
  );
}

function Section({
  id,
  kicker,
  title,
  children,
}: {
  id: string;
  kicker: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <section id={id} className="scroll-mt-24 border-b border-ink-600 py-8 first:pt-0 last:border-0">
      <div className="micro-label">{kicker}</div>
      <h2 className="mt-1 font-display text-2xl text-brand-sage">{title}</h2>
      <div className="mt-3 space-y-3 text-sm leading-relaxed text-muted">{children}</div>
    </section>
  );
}

function Table({ head, rows }: { head: string[]; rows: ReactNode[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[520px] border-collapse text-left">
        <thead>
          <tr className="border-b border-ink-600">
            {head.map((label) => (
              <th key={label} className="micro-label px-2 py-2 font-normal">
                {label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index} className="border-b border-ink-700 align-top">
              {row.map((cell, cellIndex) => (
                <td key={cellIndex} className="px-2 py-2 text-xs text-paper">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Inline({ children }: { children: ReactNode }) {
  return <code className="rounded bg-brand-sage-soft px-1.5 py-0.5 font-mono text-[11px] text-brand-sage">{children}</code>;
}

export function Docs({ authenticated }: { authenticated: boolean }) {
  return (
    <div className="min-h-screen bg-brand-mint">
      <header className="mx-auto flex max-w-[1240px] items-center justify-between px-6 py-5">
        <a href={hrefFor({ name: "landing" })} className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-brand-gold text-sm font-bold text-white">GK</span>
          <span className="text-[13px] font-semibold tracking-[0.18em] text-paper">GATEKEEPER</span>
          <span className="rounded-pill bg-brand-sage-soft px-2 py-0.5 text-[10px] font-semibold uppercase tracking-micro text-brand-sage">
            docs
          </span>
        </a>
        <div className="flex items-center gap-3 text-xs">
          <a href={hrefFor({ name: "landing" })} className="text-muted hover:text-paper">
            Home
          </a>
          <a href={hrefFor(authenticated ? { name: "factory" } : { name: "login" })} className="btn-gold px-4 py-2">
            {authenticated ? "Open dashboard" : "Get started"}
          </a>
        </div>
      </header>

      <div className="mx-auto grid max-w-[1240px] gap-8 px-6 pb-16 lg:grid-cols-[210px_1fr]">
        <aside className="hidden lg:block">
          <div className="sticky top-6">
            <div className="micro-label">On this page</div>
            <nav className="mt-3 space-y-1">
              {SECTIONS.map(([id, label]) => (
                <a
                  key={id}
                  href={`#${id}`}
                  className="block rounded-pill px-3 py-1.5 text-xs text-muted transition hover:bg-ink-800 hover:text-paper"
                >
                  {label}
                </a>
              ))}
            </nav>
          </div>
        </aside>

        <article className="panel px-6 py-6 md:px-8">
          <div className="micro-label">Documentation</div>
          <h1 className="mt-1 font-display text-[32px] leading-tight text-brand-sage">
            Gatekeeper, end to end
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-muted">
            A self-hosted factory that generates coding tasks and refuses to certify them without
            execution evidence. This page covers running it, the account model, the CLI and API, and
            what each gate actually checks.
          </p>

          <Section id="quickstart" kicker="Five minutes" title="Quickstart">
            <p>
              You need Docker (with the daemon running), Python 3.11+ and an LLM key (Gemini or
              OpenRouter). The factory executes repository code in containers, so the Docker daemon is
              not optional.
            </p>
            <Code>{`git clone https://github.com/devbulchandani/gatekeeper && cd gatekeeper
cp .env.example .env          # set GEMINI_API_KEY or OPENROUTER_API_KEY
docker compose up --build     # http://127.0.0.1:8000

# or, with pipx:
pipx install .
export GATEKEEPER_HOME=$HOME/.gatekeeper
gatekeeper dashboard`}</Code>
            <p>
              Open the dashboard, choose <strong>Get started free</strong>, and create an account with an
              email and a password (10+ characters). You are signed in immediately with an HttpOnly
              session cookie; API keys for the CLI are created later in Settings.
            </p>
          </Section>

          <Section id="install" kicker="Distribution" title="Install">
            <Table
              head={["Method", "What you get", "Dashboard"]}
              rows={[
                [
                  <Inline>docker compose</Inline>,
                  "API + prebuilt dashboard + sandbox control",
                  "Bundled at :8000",
                ],
                [
                  <Inline>pipx install .</Inline>,
                  "CLI + API, packaged base image",
                  "Build frontend/dist, or set GATEKEEPER_WEB_DIST",
                ],
                [
                  <Inline>git clone + pnpm</Inline>,
                  "Development checkout",
                  "pnpm dev (proxies /api)",
                ],
              ]}
            />
            <p>
              A pip install keeps its data under <Inline>GATEKEEPER_HOME</Inline> (datasets, var,
              .work). The dashboard is a static build; the backend serves <Inline>frontend/dist</Inline>{" "}
              or the directory named by <Inline>GATEKEEPER_WEB_DIST</Inline>.
            </p>
          </Section>

          <Section id="accounts" kicker="Multi-tenant" title="Accounts and API keys">
            <p>
              One account = one API key = one namespace. Keys are generated with{" "}
              <Inline>secrets.token_urlsafe(32)</Inline> and stored only as SHA-256 hashes plus an
              11-character prefix.
            </p>
            <Code>{`curl -s -X POST localhost:8000/api/auth/register \\
  -H 'Content-Type: application/json' \\
  -d '{"email":"ada@example.com","name":"Ada"}'
# {"account":{"owner":"ada",...},"api_key":"gk_…"}

curl -s localhost:8000/api/auth/me -H "Authorization: Bearer gk_…"`}</Code>
            <Table
              head={["Rule", "Behaviour"]}
              rows={[
                ["Missing key + GATEKEEPER_ALLOW_ANONYMOUS=1", "guest account sees the shared demo data"],
                ["Missing key, anonymous off", "401"],
                ["Presented but invalid/rotated key", "401 — never silently downgraded"],
                ["GATEKEEPER_ADMIN_KEY", "operator account (owner demo), lists accounts"],
                ["Rotation", "new key issued, previous key invalid immediately"],
              ]}
            />
            <p>
              Data lives in <Inline>datasets/users/&lt;owner&gt;/</Inline>; the shared examples stay in{" "}
              <Inline>datasets/</Inline> under the owner name <Inline>demo</Inline>.
            </p>
          </Section>

          <Section id="cli" kicker="Command line" title="CLI reference">
            <Table
              head={["Command", "Purpose"]}
              rows={[
                [<Inline>ingest --repo URL</Inline>, "clone, pin commit, build image, record baseline"],
                [<Inline>generate --repo URL --seed N</Inline>, "task + three tiers + reference patch + hidden tests"],
                [<Inline>audit --task GK-XXXX [--reaudit]</Inline>, "run the four gates; --reaudit re-runs an audited bundle"],
                [<Inline>evaluate --task GK-XXXX --models a,b</Inline>, "tier1/2/3 model runs (--protocol agent for tool use)"],
                [<Inline>campaign --repo URL --attempts N --target K</Inline>, "sampled generate+audit with a per-attempt report"],
                [<Inline>inspect --task GK-XXXX</Inline>, "print stored artifacts"],
                [<Inline>dashboard [--port 8000]</Inline>, "serve API + built dashboard"],
                [
                  <Inline>account list|create|set-password|create-key|delete</Inline>,
                  "operator-side account management (no HTTP)",
                ],
              ]}
            />
            <p>
              Exit codes: <Inline>0</Inline> success/accepted, <Inline>1</Inline> rejected (the run
              succeeded), <Inline>2</Inline> operational error. Every command accepts{" "}
              <Inline>--owner</Inline> (default <Inline>demo</Inline>).
            </p>
          </Section>

          <Section id="api" kicker="HTTP" title="API">
            <Code>{`GET  /api/health
POST /api/auth/signup            create account (password), starts a session
POST /api/auth/login             email + password, starts a session
POST /api/auth/logout            ends the session and clears the cookie
GET  /api/auth/me                account + counts + auth method
POST /api/auth/password          change password (revokes other sessions)
GET|POST /api/auth/keys          list / create API keys
DELETE /api/auth/keys/{id}       revoke one key
GET  /api/admin/accounts         operator key only
GET  /api/overview               counts + task summaries
GET  /api/tasks/{id}[/audit|/tests|/patch|/logs]
GET  /api/evaluations/{id}?protocol=single_shot|agent
GET  /api/evaluations/aggregate?protocol=…
GET  /api/campaigns
POST /api/tasks/generate         {repo, seed}
POST /api/tasks/{id}/audit
POST /api/tasks/{id}/evaluate    {models, tiers}`}</Code>
            <p>
              Task ids are validated against <Inline>GK-XXXX</Inline>; no endpoint accepts a
              filesystem path, and log reads are confined to the bundle.
            </p>
          </Section>

          <Section id="gates" kicker="The auditor" title="The four gates">
            <Table
              head={["Gate", "Question", "Evidence stored"]}
              rows={[
                ["1 · Reference", "Is the task real, and does the reference solve it?", "baseline, do-nothing control, reference run, regression check"],
                ["2 · Mutation", "Do the tests detect defects in the new code?", "every mutant execution, score vs threshold, survivors"],
                ["3 · Isolation", "Can the agent reach hidden tests or the patch?", "saboteur checks per container, uid/network/root-fs probes"],
                ["4 · Alignment", "Does each assertion follow from its tier?", "deterministic contradiction checks + judge verdict"],
              ]}
            />
            <p>
              A gate that errors, is skipped, or cannot produce evidence is <strong>inconclusive</strong>{" "}
              — and inconclusive rejects. Mutation testing is diff-scoped: only lines added by the
              reference patch are mutated. Gate 4 also runs when Gate 1 fails, so a rejection says
              whether the implementation or the test suite is at fault.
            </p>
          </Section>

          <Section id="specificity" kicker="Measurement" title="The specificity dial">
            <p>
              Every task ships three prompts for the same feature: vague, standard and strict. Tests
              are cumulative across tiers (<Inline>tier1</Inline> → <Inline>tier1 or tier2</Inline> →
              all three) and may only enforce behaviour their own tier states.
            </p>
            <p>
              The evaluator runs models from clean checkouts and grades patches in fresh containers.
              Two protocols exist: <Inline>single_shot</Inline> (return complete files) and{" "}
              <Inline>agent</Inline> (a bounded bash/write_file/finish loop inside the sandbox). The
              Portfolio view averages pass rate per tier across certified tasks and shows how many
              tasks contributed to each point.
            </p>
          </Section>

          <Section id="architecture" kicker="How it is built" title="Architecture">
            <Code>{`cli.py            ingest | generate | audit | evaluate | campaign | dashboard | inspect
core/             llm client, auth, models, store, patch/edit/alignment, gates, evaluator
sandbox/          hardened DockerRunner, base image, deterministic saboteur
backend/main.py   FastAPI (auth + read API + pipeline)
frontend/         React + Vite + Tailwind + Recharts
datasets/         staging / accepted / rejected / evaluations / campaigns (+ users/)`}</Code>
            <p>
              The filesystem is the source of truth: bundles are JSON + patches + test modules plus
              execution logs. The API and dashboard only read those artifacts.
            </p>
          </Section>

          <Section id="security" kicker="Trust boundaries" title="Security model">
            <ul className="list-disc space-y-1.5 pl-5">
              <li>
                Repository code executes only in hardened containers: no network, read-only root,
                dropped capabilities, non-root uid, CPU/memory/PID limits and wall-clock timeouts.
              </li>
              <li>
                Hidden tests and the reference patch exist only as read-only mounts in the grader
                container; Gate 3 verifies their absence from the agent container.
              </li>
              <li>
                Docker is a trust boundary: the compose file mounts the host socket. Run it locally,
                keep the port on localhost, and never expose it to untrusted users.
              </li>
              <li>
                Anonymous demo mode serves shared example data to anyone who can reach the port; leave
                it off for a real deployment.
              </li>
            </ul>
          </Section>

          <Section id="troubleshooting" kicker="When something breaks" title="Troubleshooting">
            <Table
              head={["Symptom", "Cause / fix"]}
              rows={[
                [
                  "Blank page after signing in",
                  "The browser cached an older dashboard bundle. Reload once (the server now sends no-store for HTML). If it persists, open DevTools → Console and use “Sign in again” on the error screen.",
                ],
                [
                  "“this account has no password yet”",
                  "The account predates password login. On the server run `gatekeeper account set-password --email you@example.com` (or sign in with one of its API keys and set it in Settings).",
                ],
                [
                  "“session expired — sign in again”",
                  "Sessions last 30 days; changing the password revokes all other sessions. Sign in again.",
                ],
                [
                  "“no usable LLM client”",
                  "GEMINI_API_KEY / OPENROUTER_API_KEY is empty. Re-copying .env.example over .env blanks keys — re-enter them.",
                ],
                [
                  "“has already been audited”",
                  "Audits are terminal. Use `audit --task GK-XXXX --reaudit` to move the bundle back to staging, or `inspect` to read evidence.",
                ],
                [
                  "DockerUnavailable",
                  "Start Docker Desktop (`open -a Docker`) and wait for `docker info` to succeed.",
                ],
                [
                  "Provider 503/429",
                  "Quota or an outage. The client retries and falls back across models; a stage fails loudly rather than inventing a task.",
                ],
              ]}
            />
          </Section>
        </article>
      </div>

      <footer className="border-t border-ink-600 bg-white/50">
        <div className="mx-auto flex max-w-[1240px] flex-wrap items-center justify-between gap-3 px-6 py-6 text-[11px] text-muted">
          <span>Evidence over claims.</span>
          <div className="flex gap-4">
            <a className="hover:text-paper" href={hrefFor({ name: "landing" })}>
              Home
            </a>
            <a className="hover:text-paper" href="https://github.com/devbulchandani/gatekeeper">
              GitHub
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
