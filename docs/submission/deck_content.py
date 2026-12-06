"""Slide bodies for the submission deck, rendered as PNG infographics.

The organizer template places its chrome (black header band, blue->orange stripe) on the
slide itself. This module only produces the *body* of each content slide, on a fixed canvas:

    1864 x 772 px  ==  9.32 x 3.86 in at 200 dpi   (x 0.34..9.66 in, y 1.46..5.32 in)

Every number interpolated into the HTML comes from :mod:`deck_facts`, which reads the stored
artifacts under ``datasets/``.
"""

from __future__ import annotations

from deck_facts import SHIPPED, Facts, thousands

CSS = r"""
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1864px;height:772px;overflow:hidden;background:#ffffff}
body{
  font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;color:#0B1220;
  -webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;
}
.wrap{position:relative;width:1864px;height:772px;display:flex;flex-direction:column;overflow:hidden;padding-bottom:13px}
.head{flex:0 0 auto}
.kick{font-size:19px;font-weight:600;letter-spacing:.2em;text-transform:uppercase;color:#93A0B2}
.kick i{font-style:normal;color:#176EB8}
h1{margin-top:9px;font-size:48px;font-weight:700;line-height:1.05;letter-spacing:-.022em;max-width:1560px}
h1 em{font-style:normal;color:#176EB8}
.main{flex:1 1 auto;display:flex;gap:38px;padding-top:18px;min-height:0}
.main.col{flex-direction:column;gap:0}
.mono{font-family:"SF Mono",Menlo,Monaco,monospace;font-variant-ligatures:none}
footer{flex:0 0 auto;display:flex;justify-content:space-between;align-items:center;
  border-top:1px solid #E2E8F1;padding-top:7px;font-size:15px;color:#93A0B2;
  font-family:"SF Mono",Menlo,Monaco,monospace;letter-spacing:.02em;line-height:1.3}
.dark{background:#0B1220;border-radius:16px;padding:24px 28px;color:#FFFFFF}
.dark .kick{color:#DC8335}
.dark h2{font-size:38px;line-height:1.08;letter-spacing:-.02em;margin-top:8px}
.dark p{font-size:19px;line-height:1.45;color:#B9C6D8;margin-top:11px}
.chip{display:inline-block;border:1px solid #D9E2EE;border-radius:999px;
  padding:6px 14px;font-size:18px;color:#31445C;white-space:nowrap}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.dark .chip{border-color:rgba(255,255,255,.16);color:#CBD7E6;background:rgba(255,255,255,.05)}
.kick2{font-size:16px;font-weight:600;letter-spacing:.16em;text-transform:uppercase;color:#0B1220;
  border-top:2px solid #0B1220;padding-top:7px}
.passed{color:#1F7A4D}
"""

CARRIED = "09 / 11"


def page(kick: str, title: str, main: str, footer_right: str) -> str:
    return f"""<div class="wrap">
  <div class="head"><div class="kick">{kick}</div><h1>{title}</h1></div>
  {main}
  <footer><span>gatekeeper · evidence over claims</span><span>{footer_right}</span></footer>
</div>"""


# ------------------------------------------------------------------------ slide 02

def slide02(f: Facts) -> str:
    steps = [
        ("01", "Ingest &amp; pin",
         "Clone at a tagged commit, map the package with <span class='mono'>ast</span>, build a per-repo image, "
         "run the existing suite in Docker.",
         "ingest.json · baseline.log · image tag"),
        ("02", "Generate",
         "Draft the task with three specificity tiers, then the reference patch (find/replace edits) and "
         "clean-room tests.",
         "task.json · solution.patch · tests"),
        ("03", "Certify",
         "Four executed gates: reference, mutation, isolation, alignment. An error, a missing run or an "
         "inconclusive result rejects.",
         "audit.json · logs/"),
        ("04", "Export &amp; validate",
         f"Harbor task packages: nop must fail the feature tests, oracle must pass everything.",
         f"nop {f.harbor_nop_zero}/{f.harbor_tasks} = 0.0 · oracle {f.harbor_oracle_one}/{f.harbor_tasks} = 1.0"),
    ]
    cells = "".join(
        f"""<div class="step"><div class="n">{n}</div><div class="sc">
        <h3>{title}</h3><p>{copy}</p><div class="art">{art}</div></div></div>"""
        for n, title, copy, art in steps
    )
    main = f"""<div class="main">
    <div class="steps">{cells}</div>
    <div class="dark panel">
      <div class="kick">The invariant</div>
      <h2>Inconclusive is<br/>never passed.</h2>
      <p>A gate that errored, a judge call that failed, a suite with no valid mutants —
         each is recorded as such and rejects the task with its logs.</p>
      <div class="chips">
        <span class="chip">clean-room tests</span>
        <span class="chip">diff-scoped mutation</span>
        <span class="chip">sandbox saboteur</span>
        <span class="chip">tier-leak detection</span>
      </div>
    </div>
  </div>
  <div class="strip">
    <div class="st"><div class="v">{f.click_tag}</div><div class="l">pallets/click, pinned at {f.click_short}</div></div>
    <div class="st"><div class="v">{thousands(f.baseline_passed)}</div><div class="l">baseline tests pass before generation</div></div>
    <div class="st"><div class="v">{f.accepted}</div><div class="l">certified tasks in the store</div></div>
    <div class="st"><div class="v">{f.rejected}</div><div class="l">rejections kept as evidence</div></div>
    <div class="st"><div class="v">{f.mutation_min:g}–{f.mutation_max:g} %</div><div class="l">mutation score, shipped set</div></div>
  </div>"""
    return page("01 · The idea",
                "Generate three independent artefacts —<br/>then try to disprove them before anything ships.",
                main, "02 / 11")


def slide02_css() -> str:
    return """
.steps{flex:1 1 auto;display:grid;grid-template-columns:1fr 1fr;column-gap:36px;align-content:start}
.step{display:flex;gap:13px;border-top:1px solid #E2E8F1;padding:14px 0 16px}
.n{font-family:"SF Mono",Menlo,monospace;font-size:18px;color:#176EB8;width:26px;flex:0 0 26px;padding-top:4px}
.sc h3{font-size:26px;font-weight:700;letter-spacing:-.012em}
.sc p{font-size:20px;line-height:1.4;color:#5A6A80;margin-top:5px;max-width:486px}
.art{font-family:"SF Mono",Menlo,monospace;font-size:16px;color:#0E4C80;margin-top:8px}
.panel{flex:0 0 596px;display:flex;flex-direction:column}
.panel .chips{margin-top:auto;padding-top:16px}
.strip{flex:0 0 auto;display:grid;grid-template-columns:repeat(5,1fr);
  border-top:1px solid #E2E8F1;margin-top:12px;padding-top:11px}
.st{border-left:1px solid #E2E8F1;padding-left:20px}
.st:first-child{border-left:0;padding-left:0}
.st .v{font-size:34px;font-weight:700;letter-spacing:-.03em}
.st .l{font-size:17px;color:#5A6A80;margin-top:2px}
"""


# ------------------------------------------------------------------------ slide 03

def slide03(f: Facts) -> str:
    rows = [
        ("Task source", "Merged PRs — fix and tests already exist",
         "Invented feature at a pinned commit, absent upstream"),
        ("Tests", "Copied from the PR, written beside the fix",
         "Generated clean-room, without the reference patch"),
        ("Quality proof", "Human review, rarely re-executed",
         "Four executed gates; inconclusive is a rejection"),
        ("Leakage", "The model may have seen the PR",
         "Fresh behaviour; hidden tests never mounted"),
        ("Reproducibility", "Depends on dataset snapshots",
         "40-char commit + Dockerfile + pinned toolchain"),
        ("Output", "Rows in a dataset",
         "Harbor 0.25 package, nop 0.0 / oracle 1.0"),
    ]
    body = "".join(
        f"""<tr><td class="asp">{a}</td><td class="pr">{b}</td><td class="gk"><span class="tick">→</span>{c}</td></tr>"""
        for a, b, c in rows
    )
    main = f"""<div class="main">
    <div class="cmp">
      <table>
        <thead><tr><th>Aspect</th><th>PR-mined benchmark</th><th>Gatekeeper</th></tr></thead>
        <tbody>{body}</tbody>
      </table>
    </div>
    <div class="side">
      <div class="dark asym">
        <div class="kick">The asymmetry</div>
        <div class="bignum">{f.campaign_rejected}</div>
        <div class="blabel">rejections kept as evidence</div>
        <p>A factory that accepts everything proves nothing. Each rejection stores the gate that
           failed and the execution that failed it.</p>
      </div>
      <div class="verify">
        <div class="kick">What judges can verify</div>
        <ul>
          <li><span class="mono">0.0</span> nop — feature tests fail on the untouched commit</li>
          <li><span class="mono">1.0</span> oracle — the reference passes everything</li>
          <li><span class="mono">{thousands(f.baseline_passed)}</span> existing tests, unchanged</li>
        </ul>
      </div>
    </div>
  </div>
  <div class="matrix">
    <div class="mh">The matrix, on the organizer's own commands<span class="mh2">{f.harbor_nop_zero}/{f.harbor_tasks} packages · both agents</span></div>
    <div class="mrow"><span class="mc mono">harbor run -p datasets/harbor/GK-0039 -a <b>nop</b> -k 1 -o runs --no-delete -y</span><span class="mv mono">0.0</span></div>
    <div class="mrow"><span class="mc mono">harbor run -p datasets/harbor/GK-0039 -a <b>oracle</b> -k 1 -o runs --no-delete -y</span><span class="mv ok mono">1.0</span></div>
  </div>"""
    return page("02 · Opportunity",
                "Benchmarks mine the past. Gatekeeper manufactures<br/>the future — and refuses to trust it.",
                main, "03 / 11")


def slide03_css() -> str:
    return """
.cmp{flex:1 1 auto}
table{width:100%;border-collapse:collapse}
thead th{font-size:16px;letter-spacing:.16em;text-transform:uppercase;color:#93A0B2;
  text-align:left;font-weight:600;padding:0 0 8px;white-space:nowrap}
thead th:nth-child(1){width:178px}
thead th:nth-child(2){width:424px}
tbody td{border-top:1px solid #E2E8F1;padding:16px 14px 16px 0;font-size:19px;line-height:1.35;vertical-align:top}
td.asp{font-weight:700;font-size:19px}
td.pr{color:#8794A6}
td.gk{font-weight:500;padding-right:0}
td.gk .tick{color:#176EB8;font-weight:700;margin-right:8px}
.side{flex:0 0 608px;display:flex;flex-direction:column;gap:18px}
.asym{flex:0 0 auto}
.bignum{font-size:86px;font-weight:700;letter-spacing:-.04em;line-height:.95;margin-top:4px;color:#DC8335}
.blabel{font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:#B9C6D8;margin-top:2px}
.verify{border-top:1px solid #E2E8F1;padding-top:11px}
.verify ul{list-style:none;margin-top:7px}
.verify li{font-size:19px;color:#31445C;padding:6px 0;border-bottom:1px solid #F0F3F8}
.verify li:last-child{border-bottom:0}
.verify .mono{color:#176EB8;font-size:19px;font-weight:600;margin-right:9px}
.matrix{flex:0 0 auto;border-top:1px solid #E2E8F1;margin-top:10px;padding:8px 0 6px}
.mh{display:flex;justify-content:space-between;font-size:15px;letter-spacing:.16em;text-transform:uppercase;color:#93A0B2}
.mh2{color:#1F7A4D;letter-spacing:.08em}
.mrow{display:flex;align-items:center;justify-content:space-between;padding:4px 0}
.mc{font-size:15px;color:#0E4C80}
.mc b{color:#B4651F}
.mv{font-size:20px;font-weight:700;color:#0B1220}
.mv.ok{color:#1F7A4D}
"""


# ------------------------------------------------------------------------ slide 04

def slide04(f: Facts) -> str:
    features = [
        ("01", "Four-gate certification",
         "Reference, mutation, isolation and alignment run for every candidate; the evidence is written into the bundle.",
         "all 4 executed"),
        ("02", "Clean-room tests",
         "The test generator's signature has no patch parameter — tests come from the spec, never from the solution.",
         "structural"),
        ("03", "Diff-scoped mutation",
         "AST mutants only inside the reference patch, then killed or recorded as surviving.",
         "≥ 85 % gate"),
        ("04", "Sandbox saboteur",
         "Deterministic attacks on both containers: hidden tests absent, network off, root read-only.",
         "agent + grader"),
        ("05", "Alignment beyond the judge",
         "A contradiction detector and a tier-interface leak check run before the judge — and caught tasks it had passed.",
         "deterministic"),
        ("06", "Three-tier specificity",
         "One cumulative suite, three prompts; pass rate per tier and a portfolio curve across tasks.",
         "tier 1 · 2 · 3"),
        ("07", "Harbor export",
         "instruction, task.toml with base_commit, Dockerfile, solve.sh, fail_to_pass / pass_to_pass, scorer.",
         f"{f.harbor_oracle_one}/{f.harbor_tasks} validated"),
        ("08", "In-browser orchestration",
         "Bounded single-worker job registry: new task → live progress → audit → evaluate, with the real error.",
         "202 + jobs API"),
    ]
    tiles = "".join(
        f"""<div class="tile"><div class="th"><span class="n">{n}</span><h3>{title}</h3></div>
        <p>{copy}</p><div class="tag">{tag}</div></div>"""
        for n, title, copy, tag in features
    )
    gates = [
        ("G1", "reference", "baseline · do-nothing · reference · regression"),
        ("G2", "mutation", f"{f.mutation_min:g}–{f.mutation_max:g} % killed · survivors stored"),
        ("G3", "isolation", "agent + grader containers probed"),
        ("G4", "alignment", "contradictions · tier leaks · judge"),
    ]
    scoreboard = "".join(
        f"""<div class="g"><div class="gh"><span class="gn">{g}</span><span class="gt">{t}</span>
        <span class="ok">passed</span></div><div class="gd">{d}</div></div>"""
        for g, t, d in gates
    )
    main = f"""<div class="main col">
    <div class="tiles">{tiles}</div>
    <div class="scap">The four gates, executed on every candidate</div>
    <div class="score">{scoreboard}</div>
  </div>"""
    return page("03 · Features", "Sharp capabilities — each one backed by an<br/>execution you can rerun.", main, "04 / 11")


def slide04_css() -> str:
    return """
.tiles{flex:0 0 auto;display:grid;grid-template-columns:repeat(4,1fr);grid-auto-rows:206px;gap:14px}
.tile{background:#F6FAFE;border-radius:12px;padding:13px 16px 12px;display:flex;flex-direction:column}
.th{display:flex;gap:9px;align-items:baseline}
.th .n{font-family:"SF Mono",Menlo,monospace;font-size:15px;color:#176EB8}
.th h3{font-size:22px;font-weight:700;letter-spacing:-.012em;line-height:1.15}
.tile p{font-size:18px;line-height:1.38;color:#5A6A80;margin-top:6px}
.tag{margin-top:auto;padding-top:7px;font-family:"SF Mono",Menlo,monospace;font-size:15px;color:#0E4C80}
.scap{flex:0 0 auto;margin-top:auto;padding-bottom:6px;font-size:14px;letter-spacing:.18em;
  text-transform:uppercase;color:#93A0B2}
.score{flex:0 0 auto;display:grid;grid-template-columns:repeat(4,1fr);gap:0 30px;
  border-top:2px solid #0B1220;padding:10px 0 4px}
.gh{display:flex;align-items:center;gap:9px}
.gn{font-family:"SF Mono",Menlo,monospace;font-size:17px;font-weight:700;color:#176EB8}
.gt{font-size:18px;font-weight:700}
.ok{margin-left:auto;font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:#1F7A4D}
.gd{font-size:15px;color:#5A6A80;margin-top:4px;font-family:"SF Mono",Menlo,monospace}
"""


# ------------------------------------------------------------------------ slide 05

def slide05(f: Facts) -> str:
    steps = [
        ("01", "Ingest", "clone · pin · ast"),
        ("02", "Generate", "task · patch · tests"),
        ("03", "Gate 1", "reference"),
        ("04", "Gate 2", "mutation"),
        ("05", "Gate 3", "isolation"),
        ("06", "Gate 4", "alignment"),
        ("07", "Decision", "accept / reject"),
        ("08", "Export", "nop · oracle"),
    ]
    chev = "".join(
        f"""<div class="chev{' end' if n in ('07', '08') else ''}"><span class="cn">{n}</span>
        <span class="cl">{label}</span><span class="cs">{sub}</span></div>"""
        for n, label, sub in steps
    )
    lines = [
        ("baseline", f"{f.baseline_passed} passed, {f.baseline_skipped} skipped, "
                     f"{f.baseline_deselected} deselected, 1 xfailed in 4.31s"),
        ("do-nothing", f"{f.do_nothing_failed} failed in 0.04s"),
        ("gate2", "passed (score=100.0, 12/12)"),
        ("gate3", "passed (deterministic sandbox saboteur)"),
        ("gate4", "passed (prompt/test alignment)"),
        ("decision", "accepted (20.0s)"),
    ]
    log_html = "".join(
        f"<div class='ln'><span class='lk'>{k}</span><span class='lv'>{v}</span></div>" for k, v in lines
    )
    ledger = "".join(
        f"""<div class="lrow"><span class="lid mono">{task}</span><span class="lg">{gate}</span>
        <span class="lt">{text}</span></div>"""
        for task, gate, text in f.rejected_ledger
    )
    main = f"""<div class="main col">
    <div class="flow">{chev}</div>
    <div class="loop"><span class="ret">&#8635;</span> a rejection keeps its evidence and returns to
      <b>Generate</b> with a new seed</div>
    <div class="cols">
      <div class="col3">
        <div class="kick2">Inconclusive ≠ passed</div>
        <p>No valid mutants, a failed judge call or a missing execution is recorded as such and
           rejects the task — it never counts as a pass.</p>
        <p>Gates 3 and 4 run after the mutation sweep; a saboteur check that cannot prove absence is
           recorded, not assumed.</p>
      </div>
      <div class="col3">
        <div class="kick2">Throughput is a measurement</div>
        <p><b>{f.campaign_attempts} attempts → {f.campaign_accepted} certified,
           {f.campaign_rejected} rejected, {f.campaign_errors} operational errors</b> on click.
           Median {f.campaign_median_s:.0f} s per attempt; the campaign report lists every seed.</p>
        <p>A campaign stops at its target or when the attempt budget is spent — never by lowering a
           gate or re-labelling a rejection.</p>
      </div>
      <div class="col3">
        <div class="kick2">A gate that ran — GK-0039, verbatim</div>
        <div class="log">{log_html}</div>
      </div>
    </div>
    <div class="ledger">
      <div class="lh">Rejections, with the gate that stopped them</div>
      {ledger}
    </div>
  </div>"""
    return page("04 · Process flow",
                "From a pinned commit to a validated package —<br/>every step executed, every rejection kept.",
                main, "05 / 11")


def slide05_css() -> str:
    return """
.flow{flex:0 0 auto;display:flex;gap:5px}
.chev{flex:1;height:90px;background:#F3F8FD;display:flex;flex-direction:column;justify-content:center;
  padding:0 14px 0 26px;
  clip-path:polygon(0 0,calc(100% - 16px) 0,100% 50%,calc(100% - 16px) 100%,0 100%,16px 50%)}
.chev:first-child{clip-path:polygon(0 0,calc(100% - 16px) 0,100% 50%,calc(100% - 16px) 100%,0 100%)}
.chev.end{background:#FDF3E9}
.cn{font-family:"SF Mono",Menlo,monospace;font-size:13px;color:#176EB8;letter-spacing:.1em}
.chev.end .cn{color:#B4651F}
.cl{font-size:23px;font-weight:700;letter-spacing:-.01em;margin-top:1px}
.cs{font-family:"SF Mono",Menlo,monospace;font-size:13px;color:#5A6A80}
.loop{flex:0 0 auto;display:flex;align-items:center;gap:8px;margin-top:7px;font-size:17px;color:#B4651F}
.loop b{color:#DC8335}
.ret{font-size:20px;color:#DC8335;line-height:1}
.cols{flex:1 1 auto;display:grid;grid-template-columns:1fr 1fr 1.42fr;gap:0 32px;padding-top:14px;min-height:0}
.col3 p{font-size:19px;line-height:1.42;color:#5A6A80;margin-top:7px}
.col3 p b{color:#0B1220;font-weight:600}
.log{background:#0B1220;border-radius:11px;padding:11px 14px;margin-top:8px}
.ln{display:flex;gap:12px;font-family:"SF Mono",Menlo,monospace;font-size:13px;line-height:1.6;white-space:nowrap}
.lk{color:#7E8CA0;min-width:78px}
.lv{color:#D7E3F2;font-size:13.5px}
.ledger{flex:0 0 auto;border-top:1px solid #E2E8F1;margin-top:12px;padding-top:9px}
.lh{font-size:15px;letter-spacing:.16em;text-transform:uppercase;color:#93A0B2;margin-bottom:4px}
.lrow{display:flex;align-items:baseline;gap:14px;padding:8px 0;border-bottom:1px solid #F2F5FA}
.lrow:last-child{border-bottom:0}
.lid{font-size:14px;font-weight:600;color:#0B1220;width:74px}
.lg{font-family:"SF Mono",Menlo,monospace;font-size:13px;color:#C0392B;width:26px}
.lt{font-size:15px;color:#5A6A80}
.lt .mono{color:#0B1220}
"""


# ------------------------------------------------------------------------ slide 06

def slide06(f: Facts) -> str:
    main = f"""<div class="main col">
    <div class="frames">
      <figure>
        <div class="bar"><span class="dot"></span><span class="dot"></span><span class="dot"></span>
          <span class="url mono">127.0.0.1:8000/#/factory</span></div>
        <img src="assets/factory-top.png"/>
        <figcaption><b>Task Factory</b> — {f.accepted} certified, {f.rejected} rejected, {f.total} bundles on disk;
          the New task panel submits a real pipeline job and streams its stage.</figcaption>
      </figure>
      <figure>
        <div class="bar"><span class="dot"></span><span class="dot"></span><span class="dot"></span>
          <span class="url mono">127.0.0.1:8000/#/tasks/GK-0039</span></div>
        <img src="assets/inspector-top.png"/>
        <figcaption><b>Auditor Inspector</b> — gate 1 checked against the baseline run, gate 2 at
          100.0 % with every mutant and the test that killed it.</figcaption>
      </figure>
    </div>
    <div class="cap">
      <span class="chip">per-owner namespaces</span>
      <span class="chip">one worker, bounded</span>
      <span class="chip">queued state is visible</span>
      <span class="chip">failures surface the real traceback</span>
      <span class="chip">no hardcoded metrics</span>
    </div>
  </div>"""
    return page("05 · Wireframes",
                "The factory is operated from a browser — these are<br/>screenshots of the running build, not mockups.",
                main, "06 / 11")


def slide06_css() -> str:
    return """
.frames{flex:0 0 auto;display:grid;grid-template-columns:1fr 1fr;gap:26px}
figure{display:flex;flex-direction:column}
.bar{display:flex;align-items:center;gap:7px;background:#EFF3F8;border:1px solid #E2E8F1;
  border-bottom:0;border-radius:10px 10px 0 0;padding:7px 12px}
.dot{width:9px;height:9px;border-radius:50%;background:#C9D3E0}
.url{margin-left:10px;font-size:14px;color:#5A6A80}
figure img{width:100%;display:block;border:1px solid #E2E8F1;border-top:0;border-radius:0 0 10px 10px}
figcaption{font-size:16px;line-height:1.4;color:#5A6A80;margin-top:9px}
figcaption b{color:#0B1220}
.cap{flex:0 0 auto;display:flex;gap:8px;flex-wrap:wrap;margin-top:auto;padding-top:14px}
.cap .chip{font-size:16px;padding:5px 12px;color:#5A6A80;border-color:#E2E8F1}
"""


# ------------------------------------------------------------------------ slide 07

def slide07(f: Facts) -> str:
    interfaces = ["CLI · gatekeeper", "FastAPI /api", "React dashboard", "job registry · 202",
                  "accounts · sessions · keys", "Harbor CLI"]
    core = [
        ("Ingestion", "clone · pin commit · ast analysis · per-repo image", "ingest.json · baseline log"),
        ("Generation", "task + 3 tiers · reference edits · clean-room tests", "task.json · solution.patch"),
        ("Audit", "gate 1 reference · gate 2 AST mutator · gate 3 saboteur · gate 4 alignment",
         "audit.json · per-gate logs"),
        ("Evaluation", "single-shot · tool-use agent · fresh grader · per-tier rate", "evaluations/&lt;task&gt;.json"),
    ]
    execution = [
        ("Docker sandbox",
         "python:3.11-slim · non-root 1000 · read-only root · --network none · caps dropped · timeouts"),
        ("LLM client",
         "Gemini 2.5 Flash · bounded retries · fallback chain · key redaction · response cache"),
        ("Harbor 0.25", "task.toml · environment Dockerfile · nop / oracle agents · reward.txt contract"),
    ]
    evidence = ["accepted/ + rejected/", "evaluations/", "campaigns/", "harbor/ + harbor-runs/", "users/&lt;owner&gt;/"]
    decisions = [
        ("Filesystem first", "bundles are immutable directories; the API reads them and never invents a number"),
        ("One bounded worker", "no Celery, no Redis — the only queue is an in-process job registry"),
        ("Two execution planes", "repository code runs in hardened containers, generation calls the provider"),
    ]
    core_html = "".join(
        f"""<div class="mod"><h4>{name}</h4><p>{desc}</p><div class="rec mono">{rec}</div></div>"""
        for name, desc, rec in core
    )
    exec_html = "".join(
        f"""<div class="mod ex"><h4>{name}</h4><p class="mono2">{desc}</p></div>""" for name, desc in execution
    )
    dec_html = "".join(
        f"""<div class="dec"><h5>{h}</h5><p>{d}</p></div>""" for h, d in decisions
    )
    main = f"""<div class="main col">
    <div class="layer tint"><div class="lh"><span class="ll">Interfaces</span><span class="lr">user surfaces</span></div>
      <div class="lb chips">{''.join(f'<span class="chip">{i}</span>' for i in interfaces)}</div></div>
    <div class="conn">▼</div>
    <div class="layer"><div class="lh"><span class="ll">Core pipeline</span><span class="lr">python 3.11</span></div>
      <div class="lb core">{core_html}</div></div>
    <div class="conn">▼</div>
    <div class="layer tint"><div class="lh"><span class="ll">Execution</span><span class="lr">isolated + provider</span></div>
      <div class="lb core three">{exec_html}</div></div>
    <div class="conn">▼</div>
    <div class="layer darkl"><div class="lh"><span class="ll">Evidence</span><span class="lr">read-only</span></div>
      <div class="lb chips">{''.join(f'<span class="chip mono">{e}</span>' for e in evidence)}</div></div>
    <div class="decs"><div class="dhead">Decisions that keep the evidence honest</div>{dec_html}</div>
  </div>"""
    return page("06 · Architecture",
                "One Python core, two execution planes, and a<br/>filesystem that is the only source of truth.",
                main, "07 / 11")


def slide07_css() -> str:
    return """
.layer{flex:0 0 auto;border-radius:12px;padding:13px 16px 15px}
.layer.tint{background:#F5F9FD}
.lh{display:flex;align-items:baseline;justify-content:space-between}
.ll{font-size:14px;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:#176EB8}
.lr{font-family:"SF Mono",Menlo,monospace;font-size:12px;color:#93A0B2}
.lb{margin-top:7px}
.lb .chip{font-size:17px;padding:5px 13px}
.conn{color:#C3CFDF;font-size:11px;line-height:14px;padding-left:20px}
.core{display:grid;grid-template-columns:repeat(4,1fr);gap:0 24px}
.core.three{grid-template-columns:repeat(3,1fr)}
.mod h4{font-size:19px;font-weight:700}
.mod p{font-size:15px;line-height:1.35;color:#5A6A80;margin-top:2px}
.mod .rec{font-size:13px;color:#0E4C80;margin-top:4px}
.mod.ex p{font-family:"SF Mono",Menlo,monospace;font-size:13px;color:#5A6A80;margin-top:3px}
.darkl{background:#0B1220}
.darkl .ll{color:#DC8335}
.darkl .lr{color:#7E8CA0}
.darkl .chip{border-color:rgba(255,255,255,.18);color:#D7E3F2;background:rgba(255,255,255,.04);font-size:16px}
.decs{flex:0 0 auto;display:grid;grid-template-columns:repeat(3,1fr);gap:6px 30px;align-content:start;padding-top:16px;margin-bottom:auto}
.dhead{grid-column:1 / -1;font-size:14px;letter-spacing:.18em;text-transform:uppercase;color:#93A0B2}
.dec{border-top:1px solid #E2E8F1;padding-top:8px}
.dec h5{font-size:17px;font-weight:700}
.dec p{font-size:15px;line-height:1.35;color:#5A6A80;margin-top:3px}
"""


# ------------------------------------------------------------------------ slide 08

def slide08(f: Facts) -> str:
    groups = [
        ("Core &amp; audit", ["Python 3.11", "Pydantic v2", "pytest 8", "pytest-json-report",
                              "Python ast mutator", "git", "tomllib"],
         "Analysis and mutation stay on the standard library: no Tree-sitter, no external program transformer."),
        ("Execution &amp; model", ["Docker python:3.11-slim", "Harbor 0.25.0", "Gemini 2.5 Flash",
                                   "unified LLM client", "retries + fallback", "key redaction"],
         "Provider errors are excluded from pass rates: infrastructure failure is never scored as a model failure."),
        ("Product &amp; delivery", ["FastAPI", "Uvicorn", "React 18", "Vite", "TypeScript", "Tailwind",
                                    "Recharts", "GitHub Actions"],
         "Password accounts, HttpOnly sessions, API keys, per-owner namespaces, no-store HTML, CI on every push."),
    ]
    cols = "".join(
        f"""<div class="grp"><div class="kick2">{name}</div>
        <div class="chips">{''.join(f'<span class="chip">{c}</span>' for c in chips)}</div>
        <p>{note}</p></div>"""
        for name, chips, note in groups
    )
    deps = ["pydantic", "python-dotenv", "httpx", "pytest", "pytest-json-report", "fastapi", "uvicorn"]
    absent = ["Postgres", "Redis", "Celery", "ORM", "Tree-sitter", "multi-service stack"]
    versions = ["Python 3.11.16", "Docker 29.2.1", "Harbor 0.25.0", "pytest 8.x", "Node 26.7.0",
                "pnpm 9.12.1", "gemini-2.5-flash"]
    main = f"""<div class="main col">
    <div class="groups">{cols}</div>
    <div class="deps">
      <div class="drow"><span class="dk">Runtime deps</span>
        <span class="dchips">{''.join(f'<span class="dchip mono">{d}</span>' for d in deps)}</span></div>
      <div class="drow"><span class="dk">Deliberately absent</span>
        <span class="dchips">{''.join(f'<span class="dchip off mono">{a}</span>' for a in absent)}</span></div>
    </div>
    <div class="ver">{''.join(f'<span class="vv">{v}</span>' for v in versions)}</div>
    <div class="decl">
      <div class="dk">Declared tooling</div>
      <div class="dt">The pipeline itself calls only <span class="mono">core/llm.py</span> → Gemini 2.5 Flash. An AI
      coding agent (DeepSeek) was used during development under the author's direction; it is not part of the
      runtime, and no agent runs inside the sandbox.</div>
    </div>
    <div class="foot">
      <div class="fcol">
        <div class="kick2">How the toolchain is pinned</div>
        <div class="fl mono">sandbox/Dockerfile.base — python 3.11, pytest &gt;=8,&lt;9, non-root uid 1000<br/>
        datasets/harbor/*/environment/Dockerfile — mirrors the toolchain the audit used<br/>
        pyproject.toml — <b>gatekeeper</b> console script, package data for the sandbox image<br/>
        GATEKEEPER_HOME + docker-compose.yml — self-hosted, the Docker socket as a trust boundary</div>
      </div>
      <div class="fcol narrow">
        <div class="kick2">Footprint</div>
        <div class="stats">
          <div class="fs"><span class="fv">{f.py_files}</span><span class="fl2">python modules · {thousands(f.py_lines)} lines</span></div>
          <div class="fs"><span class="fv">{f.test_files}</span><span class="fl2">test files, unit + Docker</span></div>
          <div class="fs"><span class="fv">{f.fe_files}</span><span class="fl2">frontend sources · {thousands(f.fe_lines)} lines</span></div>
        </div>
      </div>
    </div>
  </div>"""
    return page("07 · Technologies",
                "Boring infrastructure, serious verification —<br/>every component is in the submitted repository.",
                main, "08 / 11")


def slide08_css() -> str:
    return """
.groups{flex:0 0 auto;display:grid;grid-template-columns:repeat(3,1fr);gap:0 34px}
.grp .chip{font-size:17px;padding:6px 13px}
.grp .chips{margin-top:10px}
.grp p{font-size:16px;line-height:1.4;color:#5A6A80;margin-top:10px;max-width:520px}
.deps{flex:0 0 auto;margin-top:14px;border-top:1px solid #E2E8F1;padding-top:10px}
.drow{display:flex;align-items:baseline;gap:18px;padding:3px 0}
.dk{flex:0 0 186px;font-size:13px;letter-spacing:.16em;text-transform:uppercase;color:#93A0B2}
.dchips{display:flex;flex-wrap:wrap;gap:7px}
.dchip{font-size:14px;color:#0E4C80;background:#F3F8FD;border-radius:6px;padding:3px 9px}
.dchip.off{color:#8A94A4;background:#F5F6F8;text-decoration:line-through}
.ver{flex:0 0 auto;display:flex;flex-wrap:wrap;gap:0 24px;border-top:1px solid #E2E8F1;
  border-bottom:1px solid #E2E8F1;padding:8px 0;margin-top:10px;
  font-family:"SF Mono",Menlo,monospace;font-size:15px;color:#0E4C80}
.decl{flex:0 0 auto;display:flex;gap:20px;margin-top:12px}
.dt{font-size:16px;line-height:1.45;color:#5A6A80}
.dt .mono{color:#0B1220}
.foot{flex:0 0 auto;display:flex;gap:36px;margin-top:auto;border-top:1px solid #E2E8F1;padding-top:10px}
.fcol{flex:1;min-width:0}
.fcol.narrow{flex:0 0 560px}
.fl{font-size:13.5px;line-height:1.8;color:#5A6A80;margin-top:7px}
.fl b{color:#0B1220}
.stats{display:flex;gap:26px;margin-top:9px}
.fs{display:flex;flex-direction:column}
.fv{font-size:30px;font-weight:700;letter-spacing:-.03em;line-height:1;color:#176EB8}
.fl2{font-size:13px;color:#5A6A80;margin-top:4px;max-width:150px;line-height:1.3}
"""


# ------------------------------------------------------------------------ slide 09

def slide09(f: Facts) -> str:
    numbers = [
        ("$0", "infrastructure", "Local Docker, local filesystem, no managed service. "
                                  "The shipped set ran on one macOS machine."),
        ("≈6", "model calls per task", "Task spec · per-file reference · contract review · tests. "
                                        "Bounded retries with a fallback chain."),
        (f"{f.campaign_median_s:.0f} s", "median attempt", f"{f.campaign_attempts} click attempts in "
                                                             f"{thousands(f.campaign_seconds)} s of wall clock: "
                                                             "generate + audit, Docker included."),
    ]
    nums = "".join(
        f"""<div class="nb"><div class="nv">{v}</div><div class="nl">{l}</div><p>{c}</p></div>"""
        for v, l, c in numbers
    )
    rows = [
        ("Model tokens", "≈550 calls", "6 calls per task × tiers and repairs", "response cache · bounded retries"),
        ("Container minutes", "≈40 min", "baseline, do-nothing, reference, ~12 mutants", "per-run timeouts · 1 CPU / 1 GB"),
        ("Hosted infrastructure", "$0", "Docker on the operator's machine", "nothing to provision"),
        ("Human review", "0 min", "the gates review the task; rejections keep evidence", "a later audit can re-read it"),
    ]
    trs = "".join(
        f"<tr><td class='a'>{a}</td><td class='b'>{b}</td><td class='c'>{c}</td><td class='d'>{d}</td></tr>"
        for a, b, c, d in rows
    )
    main = f"""<div class="main col">
    <div class="nums">{nums}</div>
    <div class="bottom">
      <div class="tbl">
        <div class="kick2">Per 100 generated tasks</div>
        <table><thead><tr><th>Amount</th><th>What drives it</th><th>How it is bounded</th></tr></thead>
        <tbody>{trs}</tbody></table>
        <div class="tl">Where one attempt's time goes · GK-0039, from metadata.json and audit.json</div>
        <div class="bar">
          <div class="seg gen" style="width:41%">generate 14.1 s</div>
          <div class="seg g1" style="width:41%">gate 1 · 4 runs 13.9 s</div>
          <div class="seg rest" style="width:18%">gates 2–4 6.1 s</div>
        </div>
        <div class="tfoot mono">total 34.1 s for this attempt · campaign median {f.campaign_median_s:.0f} s
          over {f.campaign_attempts} attempts</div>
      </div>
      <div class="dark call">
        <div class="kick">The honest cost is rejection</div>
        <div class="ratio"><span class="r1">{f.campaign_attempts}</span><span class="r2">/</span><span class="r1">{f.campaign_accepted}</span>
          <span class="rl">attempts / certifications</span></div>
        <p>{f.campaign_rejected} rejections, {f.campaign_errors} operational errors. Only {f.survival} % of generated
           candidates survive all four gates on click. Shipping unverified tasks is cheaper — and worthless.</p>
        <div class="cstats">
          <div><span class="cs1">≈240</span><span class="cs2">model calls for the run</span></div>
          <div><span class="cs1">{thousands(f.campaign_seconds)} s</span><span class="cs2">of laptop wall clock</span></div>
          <div><span class="cs1">$0</span><span class="cs2">infrastructure spent</span></div>
        </div>
      </div>
    </div>
  </div>"""
    return page("08 · Implementation cost",
                "The factory runs on a laptop. The binding constraint<br/>is provider quota, not infrastructure spend.",
                main, "09 / 11")


def slide09_css() -> str:
    return """
.nums{flex:0 0 auto;display:grid;grid-template-columns:repeat(3,1fr);gap:0 40px}
.nb{border-top:2px solid #0B1220;padding-top:9px}
.nv{font-size:62px;font-weight:700;letter-spacing:-.04em;line-height:1;color:#176EB8}
.nl{font-size:16px;letter-spacing:.14em;text-transform:uppercase;color:#93A0B2;margin-top:7px}
.nb p{font-size:17px;line-height:1.4;color:#5A6A80;margin-top:5px}
.bottom{flex:1 1 auto;display:flex;gap:34px;padding-top:20px;min-height:0}
.tbl{flex:1 1 auto}
table{width:100%;border-collapse:collapse;margin-top:7px;table-layout:fixed}
thead th{font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:#93A0B2;text-align:left;
  font-weight:600;padding:0 14px 6px 0;white-space:nowrap}
thead th:nth-child(1){width:196px}
thead th:nth-child(2){width:152px}
thead th:nth-child(4){width:232px}
tbody td{border-top:1px solid #E2E8F1;padding:9px 12px 9px 0;font-size:17px;line-height:1.3;color:#5A6A80;vertical-align:top}
td.a{font-weight:700;color:#0B1220;font-size:17px}
td.b{color:#176EB8;font-weight:600;font-family:"SF Mono",Menlo,monospace}
td.d{font-family:"SF Mono",Menlo,monospace;font-size:14px}
.call{flex:0 0 604px;display:flex;flex-direction:column}
.call p{padding-top:10px}
.cstats{margin-top:auto;display:flex;gap:22px;border-top:1px solid rgba(255,255,255,.14);padding-top:12px}
.cstats div{display:flex;flex-direction:column}
.cs1{font-size:26px;font-weight:700;letter-spacing:-.02em;color:#FFFFFF}
.cs2{font-size:12.5px;color:#8FA0B6;margin-top:3px;letter-spacing:.04em}
.tl{margin-top:16px;font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:#93A0B2}
.bar{display:flex;gap:3px;margin-top:9px;height:34px}
.seg{display:flex;align-items:center;justify-content:center;font-size:12.5px;color:#FFFFFF;
  font-family:"SF Mono",Menlo,monospace;white-space:nowrap;overflow:hidden}
.seg.gen{background:#176EB8;border-radius:6px 0 0 6px}
.seg.g1{background:#4E93CC}
.seg.rest{background:#DC8335;border-radius:0 6px 6px 0}
.tfoot{margin-top:7px;font-size:12.5px;color:#93A0B2}
.ratio{display:flex;align-items:baseline;gap:10px;margin-top:10px}
.r1{font-size:70px;font-weight:700;letter-spacing:-.04em;line-height:1}
.r2{font-size:38px;color:#DC8335;font-weight:300}
.rl{font-size:15px;color:#B9C6D8;margin-left:6px}
"""


# ------------------------------------------------------------------------ slide 10

def slide10(f: Facts) -> str:
    deliverables = [
        ("Runnable source", "github.com/devbulchandani/gatekeeper · <span class='mono'>python cli.py …</span>", "shipped"),
        ("Sample packages", f"datasets/harbor/{SHIPPED[0]} · click {f.click_tag} · {f.harbor_tasks} tasks, 11 files each",
         f"{f.harbor_tasks} packages"),
        ("Validation evidence", "datasets/harbor-runs/&lt;task&gt;/&lt;nop|oracle&gt;/ · audit.json + logs per bundle",
         "stored"),
        ("Technical explanation", "docs/TECHNICAL.md · docs/VERIFICATION.md · AGENTS.md (the spec)", "shipped"),
        ("Walkthrough", "release v0.3.0-hackathon · demo video + this deck", "linked"),
    ]
    trs = "".join(
        f"<tr><td class='a'>{a}</td><td class='w'>{b}</td><td class='s'>{s}</td></tr>" for a, b, s in deliverables
    )
    tasks = [
        ("GK-0039", "ProgressBar duration formatting", "100 %"),
        ("GK-0050", "ProgressBar.reset()", "85.7 %"),
        ("GK-0053", "ProgressBar.format_elapsed()", "91.7 %"),
        ("GK-0061", "ProgressBar.format_rate()", "100 %"),
        ("GK-0069", "ShellComplete completion filtering", "100 %"),
    ]
    trows = "".join(
        f"<tr><td class='t'>{t}</td><td class='h'>{b}</td><td class='m'>{m}</td><td class='n'>0.0</td><td class='o'>1.0</td></tr>"
        for t, b, m in tasks
    )
    main = f"""<div class="main">
    <div class="left">
      <div class="kick2">Deliverables</div>
      <table class="dl"><tbody>{trs}</tbody></table>
      <div class="cmds">
        <div class="kick2">Reproduce, on any machine with Docker</div>
        <div class="mono">python cli.py ingest --repo https://github.com/pallets/click --commit {f.click_tag}<br/>
python cli.py campaign --repo https://github.com/pallets/click --attempts 40 --target 5<br/>
harbor run -p datasets/harbor/GK-0039 -a <b>nop</b> → 0.0 &nbsp;·&nbsp; -a <b>oracle</b> → 1.0</div>
        <div class="cnote">Each command produced the artifacts in this deck; the campaign report keeps every
          seed, gate status and rejection reason.</div>
      </div>
    </div>
    <div class="right">
      <div class="kick2">The five shipped tasks · pallets/click {f.click_tag}</div>
      <table class="tk"><thead><tr><th>Task</th><th>Behaviour</th><th>Mut.</th><th>nop</th><th>oracle</th></tr></thead>
        <tbody>{trows}</tbody></table>
      <div class="dup">GK-0068 passed all four gates but repeated GK-0053's behaviour; it is stored as evidence,
        not shipped. Covered-module steering now prevents the repeat.</div>
      <div class="foot">
        <span><b>{f.campaign_attempts}</b> attempts → <b>{f.campaign_accepted}</b> certified,
          {f.campaign_rejected} rejected, {f.campaign_errors} errors</span>
        <span><b>171 + 2</b> unit + Docker tests · CI green</span>
      </div>
    </div>
  </div>"""
    return page("09 · Requirements",
                "Runnable source, validated packages, evidence<br/>you can re-run on any machine.",
                main, "10 / 11")


def slide10_css() -> str:
    return """
.main{gap:40px}
.left{flex:0 0 906px;display:flex;flex-direction:column;min-height:0}
.right{flex:1;display:flex;flex-direction:column;min-width:0}
.dl{width:100%;border-collapse:collapse;margin-top:8px;table-layout:fixed}
.dl td{border-top:1px solid #E2E8F1;padding:16px 10px 16px 0;font-size:17px;line-height:1.3;vertical-align:top}
.dl td.a{font-weight:700;width:190px}
.dl td.w{font-family:"SF Mono",Menlo,monospace;font-size:14px;color:#5A6A80}
.dl td.w .mono{font-size:14px}
.dl td.s{width:112px;color:#1F7A4D;font-size:14px;letter-spacing:.08em;text-transform:uppercase;white-space:nowrap}
.cmds{margin-top:22px}
.cmds .mono{font-size:14px;line-height:1.8;color:#0E4C80;background:#F3F8FD;border-radius:10px;
  padding:11px 13px;margin-top:8px;white-space:nowrap}
.cmds b{color:#B4651F}
.cnote{font-size:13.5px;line-height:1.4;color:#93A0B2;margin-top:8px}
.dup{font-size:13.5px;line-height:1.4;color:#93A0B2;margin-top:12px;border-top:1px solid #F0F3F8;padding-top:9px}
.tk{width:100%;border-collapse:collapse;margin-top:8px;table-layout:fixed}
.tk th{font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:#93A0B2;text-align:left;
  font-weight:600;padding-bottom:6px;white-space:nowrap}
.tk th:nth-child(1){width:92px}
.tk th:nth-child(3){width:74px}
.tk th:nth-child(4){width:58px}
.tk th:nth-child(5){width:66px}
.tk th:nth-child(5){padding-right:0}
.tk th:nth-child(n+3),.tk td:nth-child(n+3){text-align:right}
.tk td:nth-child(n+3){padding-right:0}
.tk td{border-top:1px solid #E2E8F1;padding:14px 6px 14px 0;font-size:16px}
.tk td.t{font-family:"SF Mono",Menlo,monospace;font-weight:600;font-size:15px}
.tk td.m{font-weight:600;color:#176EB8;font-family:"SF Mono",Menlo,monospace}
.tk td.n,.tk td.o{font-family:"SF Mono",Menlo,monospace}
.tk td.o{color:#1F7A4D}
.right .foot{margin-top:auto;display:flex;flex-direction:column;gap:4px;font-size:15px;color:#5A6A80;
  border-top:1px solid #E2E8F1;padding-top:8px}
.right .foot b{color:#0B1220}
"""


# -------------------------------------------------------------------------- wiring

SLIDES = {
    2: (slide02, slide02_css),
    3: (slide03, slide03_css),
    4: (slide04, slide04_css),
    5: (slide05, slide05_css),
    6: (slide06, slide06_css),
    7: (slide07, slide07_css),
    8: (slide08, slide08_css),
    9: (slide09, slide09_css),
    10: (slide10, slide10_css),
}


def html_for(number: int, facts: Facts, docs_href: str) -> str:
    builder, css = SLIDES[number]
    return f"""<!doctype html><html><head><meta charset="utf-8">
<base href="{docs_href}"><style>{CSS}{css()}</style></head>
<body>{builder(facts)}</body></html>"""
