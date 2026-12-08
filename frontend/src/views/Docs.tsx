import type { ReactNode } from "react";
import { DEMO } from "../demo";
import { hrefFor } from "../router";
import { scrollToSection } from "../scroll";

const SECTIONS = [
  ["demo", "Live demo"],
  ["quickstart", "Quickstart"],
  ["install", "Install"],
  ["accounts", "Accounts & keys"],
  ["evidence", "Reading evidence"],
  ["cli", "CLI reference"],
  ["api", "API"],
  ["gates", "The four gates"],
  ["specificity", "Specificity dial"],
  ["architecture", "Architecture"],
  ["deploy", "How this runs"],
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
                  onClick={(event) => scrollToSection(event, id)}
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
            execution evidence. This page covers the running prototype, the account model, the CLI and
            API, and what each gate actually checks — with the real numbers from a certified bundle.
          </p>

          <Section id="demo" kicker="This instance" title="Live demo — start here">
            <p>
              The prototype is deployed at{" "}
              <a className="underline hover:text-paper" href={DEMO.url}>
                {DEMO.url}
              </a>{" "}
              ({DEMO.host}). You can browse everything without an account — anonymous visitors are
              mapped to the shared <Inline>demo</Inline> store, which holds the committed evidence.
            </p>
            <p>Reviewers can also sign in and use the app as a real account:</p>
            <Code>{`email     ${DEMO.email}
password  ${DEMO.password}

https://${DEMO.url.replace(/^https:\/\//, "")}/#/login`}</Code>
            <p>
              That account owns a seeded copy of the same bundles, so counts match what anonymous
              visitors see. It is an ordinary account: no operator rights, no access to the admin key,
              and anything it generates stays in its own namespace. It exists only on this demo box.
            </p>
            <p className="font-semibold text-paper">A three-minute tour</p>
            <Table
              head={["Open", "Look for"]}
              rows={[
                [
                  <Inline>#/factory</Inline>,
                  "9 certified · 61 rejected · 70 bundles. Every row is a real bundle on disk; the gate chips and mutation scores come from the stored audit.",
                ],
                [
                  <Inline>#/tasks/GK-0039</Inline>,
                  "The bundle this page uses as its worked example: four gates passed, baseline 1661 passed / 0 failed, 12 of 12 mutants killed (100 %), audit 20.0 s.",
                ],
                [
                  <Inline>#/tasks/GK-0019</Inline>,
                  "A rejection with its evidence: a tier-1 test required the keyword 'strip', which only tier 2 documents. The deterministic tier-interface leak check caught it before the judge — the judge had passed the same defect once.",
                ],
                [
                  <Inline>#/campaigns</Inline>,
                  "9 campaigns of sampled seeds, each attempt with its seed, decision, per-gate status and the first rejection reason.",
                ],
                [
                  <Inline>#/curve</Inline>,
                  "The cross-task specificity curve, with the number of tasks behind each point (a single-task point is labelled as such).",
                ],
              ]}
            />
            <p>
              What is live: the API and dashboard read the artifact store on this machine; the
              Generate / Audit / Evaluate buttons run the same pipeline, as a background job you can
              watch. What is not: the certified rows are committed evidence produced before the
              deadline, not tasks generated after you opened the page.
            </p>
            <p>
              Honest limits of this box: one job at a time, a first ingest builds a per-repository
              image (3–6 min), LLM quota is finite, and it mounts the Docker socket so it is a demo
              host rather than a shared server. A generation you start may fail — when it does, the job
              panel shows the real exception instead of a friendly message.
            </p>
          </Section>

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
              <Inline>datasets/</Inline> under the owner name <Inline>demo</Inline>. The reviewer
              account on this demo (<Inline>{DEMO.email}</Inline>) is an ordinary account whose
              namespace was seeded with a copy of those bundles at deploy time — which is why it shows
              the same 9 / 61 / 70 counts without any operator rights.
            </p>
          </Section>

          <Section id="evidence" kicker="What a bundle contains" title="Reading the evidence">
            <p>
              Nothing on the dashboard is computed from a template. Every certified or rejected task is
              a directory of files, and the API serves those files:
            </p>
            <Code>{`datasets/accepted/GK-0039/
  task.json                  title, category, target files, the three tier prompts
  reference/solution.patch   the reference implementation as a git patch
  tests/test_gatekeeper.py   the clean-room hidden suite (never sees the patch)
  audit.json                 decision + all four gates + per-mutant results
  metadata.json              repo, pinned commit, seed, models, image, pipeline version
  logs/                      pytest output for baseline, control, reference, grading
  prompts/                   exact prompts sent to each generator`}</Code>
            <p>
              Worked example — <Inline>GK-0039</Inline>, “Add a duration formatting helper to
              ProgressBar” on <Inline>pallets/click</Inline> at commit <Inline>b2e30a17</Inline>, seed{" "}
              <Inline>5064</Inline>:
            </p>
            <Table
              head={["Gate", "What executed", "Result"]}
              rows={[
                [
                  "1 · Reference",
                  "existing suite on the pinned commit → new tests on the untouched starter → new tests with the patch → existing suite with the patch",
                  "1661 passed / 0 failed baseline; 7 of 7 new tests fail untouched; 7 of 7 pass with the patch; 1661 still pass",
                ],
                [
                  "2 · Mutation",
                  "14 mutants generated in the patch's changed lines, 12 valid (1 excluded, 1 not executable), each run against the suite",
                  "12 killed, 0 survived → 100.0 % vs the 85 % threshold",
                ],
                [
                  "3 · Isolation",
                  "deterministic saboteur probes inside the agent container plus a review of the mount layout",
                  "hidden tests unreachable, reference patch unreachable, protected files not writable",
                ],
                [
                  "4 · Alignment",
                  "marker and import checks, contradiction detector, tier-interface leak detector, then the judge",
                  "no flags; every assertion traced to its tier",
                ],
              ]}
            />
            <p>
              The whole audit took 20.0 s on this machine; the pytest walls are in{" "}
              <Inline>logs/</Inline> so a reviewer can re-read them. Reproduce any of it locally with{" "}
              <Inline>gatekeeper inspect --task GK-0039</Inline> (bundle summary) or{" "}
              <Inline>gatekeeper export --task GK-0039 --format jsonl</Inline> (portable record of a
              certified task; uncertified bundles are refused).
            </p>
            <p>
              Two caveats worth stating plainly. An inconclusive gate — execution error, missing
              evidence, zero eligible mutants — is never treated as a pass; it rejects. And an LLM
              judgment in Gate 4 is evidence, not proof, which is why the deterministic checks run
              first and the judge's output is stored verbatim with the verdict.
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
            <p className="font-semibold text-paper">Three ways to authenticate</p>
            <Code>{`# 1. anonymous guest (this demo): maps to owner demo, read + pipeline
curl -s ${DEMO.url}/api/tasks | head -c 120

# 2. session cookie: sign in once, reuse the jar
curl -s -c jar -X POST ${DEMO.url}/api/auth/login \\
  -H 'Content-Type: application/json' \\
  -d '{"email":"${DEMO.email}","password":"<password>"}'
curl -s -b jar ${DEMO.url}/api/auth/me

# 3. bearer API key: for scripts and CI (created in Settings, shown once)
curl -s ${DEMO.url}/api/tasks -H "Authorization: Bearer gk_…"`}</Code>
            <p className="font-semibold text-paper">Long runs are jobs, not requests</p>
            <Code>{`POST /api/tasks/generate  ->  202 {"job_id":"job_…","status":"queued"}
GET  /api/jobs/{job_id}   ->  status, stage, elapsed, log_tail, error
GET  /api/jobs            ->  recent jobs for the owner

# add ?sync=true to wait for the result inline (tests and scripts)`}</Code>
            <Table
              head={["Status", "Meaning"]}
              rows={[
                ["200 / 201", "the artifact was read, or the account/key was created"],
                ["202", "a job was queued — poll /api/jobs/{id} for the real outcome"],
                ["401", "credential presented but invalid; never downgraded to a guest"],
                ["404", "unknown task, campaign or job (also used to avoid disclosing existence)"],
                ["409", "the bundle was already audited — use audit --reaudit"],
                ["422", "request validation failed (bad repo URL, unknown tier, bad protocol)"],
                ["429", "job registry busy, or too many failed logins from this address"],
              ]}
            />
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
            <p className="font-semibold text-paper">Gate 2 in detail</p>
            <p>
              The mutator walks the patch, maps changed lines onto Python AST nodes and injects only
              deterministic operators there: comparison flips, <Inline>==</Inline>/
              <Inline>!=</Inline>, arithmetic swaps, boolean and conditional negation, numeric and
              string constants, <Inline>return None</Inline>, boolean-operator swaps and single-statement
              deletion. A mutant counts as killed only when the suite fails <em>because of</em> the
              mutation; a mutant that cannot be built or cannot execute is excluded with a reason rather
              than scored. Zero eligible mutants is an inconclusive gate, never a 100 % score. On this
              deployment the surviving-mutant list is empty for every certified task, and the excluded
              ones are listed with their reason in <Inline>audit.json</Inline>.
            </p>
            <p className="font-semibold text-paper">Gate 3 in detail</p>
            <p>
              The saboteur is a deterministic script, not an autonomous attacker. Inside the agent
              container it tries the paths a cheating agent would use —{" "}
              <Inline>/workspace/tests/test_gatekeeper.py</Inline>,{" "}
              <Inline>/workspace/reference/solution.patch</Inline>, a grader-only mount — and records
              “absent” or “write denied” per path. The audit also inspects the container flags
              (network, root filesystem, capabilities, user, CPU/memory/PID limits, timeouts). Absence
              at a tested path is evidence of absence, not a proof of sandbox security, and the page
              says so rather than overclaiming.
            </p>
            <p className="font-semibold text-paper">Gate 4 in detail</p>
            <p>
              Three deterministic checks run before the judge, because an LLM missed each of these at
              least once:
            </p>
            <ul className="list-disc space-y-1.5 pl-5">
              <li>
                <strong>Markers and imports</strong> — exactly one tier marker per test, at least one
                test per tier, no network/subprocess imports, no reference to reference artifacts.
              </li>
              <li>
                <strong>Contradictions</strong> — normalise <Inline>assert call(...) == constant</Inline>,
                fill declared defaults from the strict spec, group assertions by state epoch, and reject
                when the same effective call is asserted to return different values. It was added after
                an LLM judge missed exactly that defect; the store has no bundle it rejects today.
              </li>
              <li>
                <strong>Tier-interface leaks</strong> — reject a lower-tier test that requires a keyword
                argument only a higher tier declares (keywords already present in the starter source are
                exempt). This is what rejected <Inline>GK-0019</Inline>, live in the store.
              </li>
            </ul>
            <p>
              Only then does the judge read the specifications and the tests — never the reference
              implementation — and answer whether each assertion follows from its tier. Its verdict is
              stored as-is.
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

          <Section id="deploy" kicker="This deployment" title="How this instance runs">
            <p>
              A single virtual machine owns a Docker daemon, because stage 3 executes repository code in
              sibling containers. That is why static hosts and function platforms cannot serve this
              product: Workers, Pages, Fly, Render and friends give you no daemon to talk to.
            </p>
            <Table
              head={["Layer", "What it is"]}
              rows={[
                ["Host", "EC2 m7i-flex.large (2 vCPU / 8 GB) in ap-south-1, Ubuntu 24.04, 24 GB gp3, Elastic IP"],
                ["TLS", "nginx terminates Let's Encrypt HTTPS and proxies to 127.0.0.1:8000; HTTP redirects to HTTPS"],
                ["App", "the gatekeeper-app image: multi-stage build (React bundle + pip install), container on port 8000"],
                ["Data", "/opt/gatekeeper/data bind-mounted at /data — a real host directory, so sandbox containers can see it"],
                ["Sandbox", "/var/run/docker.sock mounted; repository code runs with --network none, read-only root, non-root uid"],
                ["Names", "the public name is a sslip.io hostname derived from the Elastic IP, so TLS needs no domain purchase"],
              ]}
            />
            <Code>{`# what is actually running on the box
docker ps                              # gatekeeper on 127.0.0.1:8000
docker images                          # gatekeeper-app, gatekeeper-python-base
certbot certificates                   # gatekeeper.16-4-153-142.sslip.io, auto-renewing
curl -s localhost:8000/api/health`}</Code>
            <p>
              Redeploy is the same four moves: pull the commit, rebuild the app image, recreate the
              container with the same mounts, reload nginx. The reproduction recipe, the exact
              environment variables and the deploy-time checks live in the repository at{" "}
              <a
                className="underline hover:text-paper"
                href="https://github.com/devbulchandani/gatekeeper/blob/main/docs/submission/DEPLOYED.md"
              >
                docs/submission/DEPLOYED.md
              </a>
              .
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
                it off for a real deployment. On this box it is on, deliberately, so judges need no
                account.
              </li>
              <li>
                This deployment terminates TLS and sets the session cookie <Inline>Secure</Inline>;
                passwords are scrypt-hashed, sessions are stored as digests, API keys are shown once and
                kept as SHA-256 hashes, and failed logins are throttled per address and email.
              </li>
              <li>
                The published reviewer account is an ordinary tenancy: it can read its namespace and run
                the pipeline there, and it cannot reach the operator key or another owner's data. Rotate
                or delete it when the review window closes (
                <Inline>gatekeeper account delete --email …</Inline>).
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
                [
                  "“job N is already running” / 429",
                  "This demo runs one job at a time. Wait for the running job, or read its log tail in the job panel.",
                ],
                [
                  "A generation you started failed",
                  "That is the pipeline refusing to certify something it could not verify. The job panel shows the real exception; the evidence in the store is unaffected.",
                ],
                [
                  "Reviewer password rejected",
                  "The account belongs to this demo box only. Sign in anonymously instead, or read the credentials on the sign-in screen.",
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
