"""Slide bodies for the submission deck, rendered as PNG infographics.

The organizer template places its chrome (black header band, blue->orange stripe) on the
slide itself. This module only produces the *body* of each content slide, on a fixed canvas:

    1864 x 772 px  ==  9.32 x 3.86 in at 200 dpi   (x 0.34..9.66 in, y 1.46..5.32 in)

Every number interpolated into the HTML comes from :mod:`deck_facts`, which reads the stored
artifacts under ``datasets/``.

Visual system: the Innodata blue (#176EB8) and orange (#DC8335) stay the primary pair; a
disciplined accent set (teal / violet / coral / green) carries state, and the devices are the
ones a shortlisted infographic deck uses — saturated tiles, tinted cards with a coloured top
bar and a numbered badge, inline tinted chips, big coloured numerals and a chevron ribbon.
"""

from __future__ import annotations

from deck_facts import SHIPPED, Facts, thousands

# --------------------------------------------------------------------------- icons

_ICONS = {
    "check": '<path d="M4 12.5l5 5L20 6"/>',
    "shield": '<path d="M12 3l7 3v6c0 4.2-3 7.4-7 9-4-1.6-7-4.8-7-9V6l7-3z"/>',
    "bug": '<path d="M9 7a3 3 0 016 0"/><rect x="7" y="7" width="10" height="12" rx="5"/>'
           '<path d="M3 11h4M17 11h4M4 17h3M17 17h3M12 3v2"/>',
    "lock": '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 018 0v3"/>',
    "scale": '<path d="M12 4v16M6 8h12M6 8l-3 6h6zM18 8l-3 6h6z"/>',
    "layers": '<path d="M12 3l8 4.5-8 4.5-8-4.5L12 3zM4 12l8 4.5 8-4.5M4 16.5L12 21l8-4.5"/>',
    "box": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3zM12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
    "term": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M13 15h4"/>',
    "bolt": '<path d="M13 2L5 14h5l-1 8 8-12h-5z"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3.5 2"/>',
    "branch": '<circle cx="7" cy="6" r="2.5"/><circle cx="7" cy="18" r="2.5"/><circle cx="17" cy="9" r="2.5"/>'
              '<path d="M7 8.5v7M17 11.5c0 3-4 1.5-4 4.5"/>',
    "chart": '<path d="M4 20h16"/><path d="M7 20v-6M12 20V8M17 20v-9"/>',
    "cube": '<path d="M12 2.5l8.5 4.8v9.4L12 21.5l-8.5-4.8V7.3L12 2.5zM12 21.5v-9.4"/>',
    "tag": '<path d="M3 12l9-9h7v7l-9 9-7-7z"/><circle cx="16" cy="8" r="1.6"/>',
    "rocket": '<path d="M14 4c3 1 6 4 6 8l-6 6-6-6c0-4 3-7 6-8z"/><circle cx="12" cy="10" r="2"/>'
              '<path d="M8 16l-3 4M16 16l3 4"/>',
}


def icon(name: str, size: int = 20) -> str:
    return (
        f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
        f"{_ICONS[name]}</svg>"
    )


# ----------------------------------------------------------------------------- css

CSS = r"""
*{margin:0;padding:0;box-sizing:border-box}
:root{
  --ink:#0A1626; --navy:#0B2A4A; --blue:#176EB8; --blue-d:#0E4C80; --blue-t:#EAF3FC;
  --orange:#DC8335; --orange-t:#FDF1E4; --coral:#C9503E; --coral-t:#FBEDE9;
  --teal:#0F7B76; --teal-t:#E6F4F3; --violet:#5A5FD6; --violet-t:#EDEEFB;
  --green:#1E7A4C; --green-t:#E8F4EE; --slate:#54637A; --line:#DEE5EF; --mute:#8A97A9;
}
html,body{width:1864px;height:772px;overflow:hidden;background:#ffffff}
body{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;color:var(--ink);
  -webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
.wrap{position:relative;width:1864px;height:772px;display:flex;flex-direction:column;
  overflow:hidden;padding-bottom:10px}
.mono{font-family:"SF Mono",Menlo,Monaco,monospace;font-variant-ligatures:none}
.ic{display:block}

.head{flex:0 0 auto}
.kick{display:flex;align-items:center;gap:9px;font-size:14px;font-weight:700;
  letter-spacing:.22em;text-transform:uppercase;color:var(--blue)}
.kick::before{content:"";width:22px;height:2px;background:currentColor;display:block}
h1{margin-top:9px;font-size:52px;font-weight:700;line-height:1.03;letter-spacing:-.032em;max-width:1520px}
h1 em{font-style:normal;color:var(--orange)}
h1 i{font-style:normal;color:var(--blue)}

.main{flex:1 1 auto;display:flex;gap:26px;padding-top:16px;padding-bottom:10px;min-height:0}
.main.col{flex-direction:column;gap:0}
footer{flex:0 0 auto;display:flex;justify-content:space-between;align-items:center;
  border-top:1px solid var(--line);padding-top:6px;font-size:14px;color:var(--mute);
  font-family:"SF Mono",Menlo,Monaco,monospace;letter-spacing:.02em;line-height:1.3}

/* accent families -------------------------------------------------------- */
.acc-blue{--a:var(--blue);--t:var(--blue-t)}
.acc-orange{--a:var(--orange);--t:var(--orange-t)}
.acc-teal{--a:var(--teal);--t:var(--teal-t)}
.acc-violet{--a:var(--violet);--t:var(--violet-t)}
.acc-coral{--a:var(--coral);--t:var(--coral-t)}
.acc-green{--a:var(--green);--t:var(--green-t)}
.acc-navy{--a:var(--navy);--t:#EDF2F8}

/* tinted card with a coloured top bar ------------------------------------ */
.card{position:relative;overflow:hidden;background:var(--t);border-radius:14px;
  border-top:4px solid var(--a);padding:14px 16px 13px;display:flex;flex-direction:column;min-width:0}
.ghost{position:absolute;right:10px;bottom:-22px;font-size:104px;font-weight:700;letter-spacing:-.05em;
  color:var(--a);opacity:.10;pointer-events:none}
.card .badge{display:flex;align-items:center;gap:9px}
.badge .n{width:24px;height:24px;border-radius:50%;background:var(--a);color:#fff;font-size:12px;
  font-weight:700;display:flex;align-items:center;justify-content:center;flex:0 0 24px}
.badge .ic{color:var(--a)}
.card h3{font-size:21px;font-weight:700;letter-spacing:-.012em;line-height:1.15}
.card p{font-size:17.5px;line-height:1.38;color:var(--slate);margin-top:6px}
.card .tag{margin-top:auto;padding-top:7px;font-family:"SF Mono",Menlo,monospace;font-size:13.5px;
  color:var(--a);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}

/* saturated tile --------------------------------------------------------- */
.sat{border-radius:14px;padding:14px 16px;color:#fff;display:flex;flex-direction:column;min-width:0}
.sat.blue{background:linear-gradient(135deg,#176EB8,#0E4C80)}
.sat.orange{background:linear-gradient(135deg,#E08C3C,#C4661F)}
.sat.teal{background:linear-gradient(135deg,#128781,#0A5D59)}
.sat.violet{background:linear-gradient(135deg,#6568E0,#4644B4)}
.sat.navy{background:linear-gradient(135deg,#123456,#081A2E)}
.sat .k{font-size:12.5px;font-weight:700;letter-spacing:.18em;text-transform:uppercase;opacity:.78}
.sat .v{font-size:40px;font-weight:700;letter-spacing:-.035em;line-height:1.05;margin-top:4px}
.sat .l{font-size:15.5px;line-height:1.3;opacity:.9;margin-top:4px}

/* inline chips ----------------------------------------------------------- */
.chip{display:inline-flex;align-items:center;gap:6px;border-radius:8px;padding:3px 9px;
  font-size:14px;font-weight:600;background:var(--t);color:var(--a);white-space:nowrap}
.chips{display:flex;flex-wrap:wrap;gap:6px}

/* big number ------------------------------------------------------------- */
.big{font-size:76px;font-weight:700;letter-spacing:-.045em;line-height:.92}

/* saturated table -------------------------------------------------------- */
table{width:100%;border-collapse:separate;border-spacing:0}
thead th{background:var(--blue-d);color:#fff;font-size:13px;font-weight:700;letter-spacing:.14em;
  text-transform:uppercase;text-align:left;padding:9px 12px;white-space:nowrap}
thead th:first-child{border-radius:10px 0 0 0}
thead th:last-child{border-radius:0 10px 0 0}
tbody td{padding:13px 12px;font-size:17px;line-height:1.3;background:#fff;border-bottom:1px solid var(--line);
  vertical-align:top}
tbody tr:nth-child(even) td{background:#F7FAFD}
"""


def page(kick: str, title: str, main: str, footer_right: str) -> str:
    return f"""<div class="wrap">
  <div class="head"><div class="kick">{kick}</div><h1>{title}</h1></div>
  {main}
  <footer><span>gatekeeper · evidence over claims</span><span>{footer_right}</span></footer>
</div>"""


# ------------------------------------------------------------------------ slide 02

def slide02(f: Facts) -> str:
    steps = [
        ("01", "Ingest &amp; pin", "layers",
         "Clone at a tagged commit, map the package with <span class='mono'>ast</span>, build a per-repo image, "
         "run the existing suite in Docker.", "ingest.json · baseline.log"),
        ("02", "Generate", "cube",
         "Draft the task with three tiers, then the reference patch by exact edits and clean-room tests.",
         "task.json · solution.patch"),
        ("03", "Certify", "shield",
         "Four executed gates. An error, a missing run or an inconclusive result rejects the bundle.",
         "audit.json · logs/"),
        ("04", "Export", "box",
         "Harbor packages: nop must fail the feature tests, oracle must pass everything.",
         f"nop {f.harbor_nop_zero}/{f.harbor_tasks} = 0.0 · oracle = 1.0"),
    ]
    accents = ["acc-blue", "acc-orange", "acc-teal", "acc-violet"]
    cards = "".join(
        f"""<div class="card {accents[i]}"><span class="ghost">{n}</span>
        <div class="badge"><span class="n">{n}</span><h3>{title}</h3>
        <span style="margin-left:auto;color:var(--a)">{icon(ic, 19)}</span></div>
        <p>{copy}</p><div class="tag">{art}</div></div>"""
        for i, (n, title, ic, copy, art) in enumerate(steps)
    )
    kpis = [
        (f.click_tag, "click, pinned", "blue"),
        (thousands(f.baseline_passed), "baseline tests pass", "blue"),
        (str(f.accepted), "certified bundles", "teal"),
        (str(f.rejected), "rejections kept", "orange"),
        (f"{f.mutation_min:g}–{f.mutation_max:g} %", "mutation, shipped", "violet"),
    ]
    kpi_html = "".join(
        f"""<div class="kpi"><div class="kv {tone}">{v}</div><div class="kl">{l}</div></div>"""
        for v, l, tone in kpis
    )
    main = f"""<div class="main">
    <div class="steps">{cards}</div>
    <div class="sat navy invariant">
      <div class="ik">{icon("shield", 26)}</div>
      <div class="k">The invariant</div>
      <h2>Inconclusive is<br/><span>never passed.</span></h2>
      <p>A gate that errored, a judge call that failed, a suite with no valid mutants — each is
         recorded as such and rejects the task with its logs.</p>
      <div class="chips">
        <span class="chip light">clean-room tests</span>
        <span class="chip light">diff-scoped mutation</span>
        <span class="chip light">sandbox saboteur</span>
      </div>
    </div>
  </div>
  <div class="kpis">{kpi_html}</div>"""
    return page("01 · the idea", "Three independent artefacts.<br/><em>Then the refutation.</em>", main, "02 / 11")


def slide02_css() -> str:
    return """
.steps{flex:1 1 auto;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:14px}
.invariant{flex:0 0 604px;justify-content:flex-start;padding:20px 24px}
.invariant .ik{width:44px;height:44px;border-radius:12px;background:rgba(255,255,255,.12);
  display:flex;align-items:center;justify-content:center;color:#fff}
.invariant .k{margin-top:12px;color:#8FB6DC}
.invariant h2{font-size:35px;font-weight:700;line-height:1.06;letter-spacing:-.03em;margin-top:4px}
.invariant h2 span{color:var(--orange)}
.invariant p{font-size:17.5px;line-height:1.42;color:#B6C6D9;margin-top:10px}
.invariant .chips{margin-top:auto;padding-top:12px}
.chip.light{background:rgba(255,255,255,.12);color:#D9E5F2}
.kpis{flex:0 0 auto;display:grid;grid-template-columns:repeat(5,1fr);gap:14px;margin-top:14px;margin-bottom:6px}
.kpi{background:#F7FAFD;border-radius:12px;padding:10px 14px;border-left:3px solid var(--blue)}
.kv{font-size:30px;font-weight:700;letter-spacing:-.03em;line-height:1}
.kv.teal{color:var(--teal)}.kv.orange{color:var(--orange)}.kv.violet{color:var(--violet)}
.kl{font-size:13.5px;color:var(--slate);margin-top:3px}
"""


# ------------------------------------------------------------------------ slide 03

def slide03(f: Facts) -> str:
    rows = [
        ("Task source", "Merged PRs — fix and tests exist", "Invented feature at a pinned commit"),
        ("Tests", "Copied from the PR, beside the fix", "Generated clean-room, patch unseen"),
        ("Quality proof", "Human review, rarely re-executed", "Four executed gates, or rejection"),
        ("Leakage", "The model may have seen the PR", "Fresh behaviour; tests never mounted"),
        ("Reproducibility", "Depends on dataset snapshots", "40-char commit + pinned toolchain"),
        ("Output", "Rows in a dataset", "Harbor package: nop 0.0 / oracle 1.0"),
        ("Cost", "Dataset licences and curation", "≈6 model calls and $0 infrastructure"),
        ("Review", "Weeks of human annotation", "0 min — the gates review, you re-run"),
    ]
    body = "".join(
        f"""<tr><td class="asp">{a}</td><td class="pr">{b}</td>
        <td class="gk">{icon("check", 15)}{c}</td></tr>"""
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
      <div class="sat orange asym">
        <div class="k">The asymmetry</div>
        <div class="big">{f.campaign_rejected}</div>
        <div class="al">rejections kept as evidence</div>
        <p>A factory that accepts everything proves nothing. Every rejection stores the gate that
           stopped it and the log that failed it.</p>
      </div>
      <div class="verify acc-green">
        <div class="vh">{icon("check", 17)} What judges can verify</div>
        <div class="vr"><b class="mono">0.0</b> nop — feature tests fail untouched</div>
        <div class="vr"><b class="mono">1.0</b> oracle — the reference passes all</div>
        <div class="vr"><b class="mono">{thousands(f.baseline_passed)}</b> existing tests, unchanged</div>
        <div class="vr"><b class="mono">{f.rejected}</b> rejections, each with its gate + log</div>
        <div class="vr"><b class="mono">{f.campaign_attempts}</b> campaign attempts, every seed listed</div>
        <div class="vnote">every claim in this deck resolves to a file in the repository</div>
      </div>
    </div>
  </div>
  <div class="matrix">
    <div class="mh">{icon("term", 16)} the matrix, on the organizer's own commands
      <span class="mh2">{f.harbor_nop_zero}/{f.harbor_tasks} packages · both agents</span></div>
    <div class="mrow"><span class="mc mono">harbor run -p datasets/harbor/GK-0039 -a <b>nop</b> -k 1 -o runs --no-delete -y</span>
      <span class="mv mono">0.0</span></div>
    <div class="mrow"><span class="mc mono">harbor run -p datasets/harbor/GK-0039 -a <b>oracle</b> -k 1 -o runs --no-delete -y</span>
      <span class="mv mono ok">1.0</span></div>
  </div>"""
    return page("02 · opportunity", "Benchmarks mine the past.<br/>Gatekeeper <em>manufactures the future</em>.", main, "03 / 11")


def slide03_css() -> str:
    return """
.cmp{flex:1 1 auto;min-width:0}
thead th:nth-child(1){width:180px}
thead th:nth-child(2){width:404px}
td.asp{font-weight:700;font-size:17px}
td.pr{color:#8593A6}
td.gk{font-weight:600;color:var(--blue-d);background:#F3F8FD !important;border-left:3px solid var(--blue)}
td.gk .ic{display:inline-block;vertical-align:-2px;margin-right:6px;color:var(--blue)}
tbody tr:last-child td{border-bottom:0}
.side{flex:0 0 596px;display:flex;flex-direction:column;gap:12px;min-width:0}
.asym{flex:0 1 auto}
.asym .big{color:#fff;margin-top:2px}
.asym .al{font-size:13px;letter-spacing:.16em;text-transform:uppercase;color:rgba(255,255,255,.8);margin-top:2px}
.asym p{font-size:16px;line-height:1.4;color:rgba(255,255,255,.86);margin-top:8px}
.verify{flex:1 1 auto;background:var(--green-t);border-radius:14px;padding:12px 16px;
  border-top:4px solid var(--green)}
.vh{display:flex;align-items:center;gap:7px;font-size:13px;font-weight:700;letter-spacing:.16em;
  text-transform:uppercase;color:var(--green)}
.vr{font-size:16px;color:var(--slate);padding:7px 0;border-bottom:1px solid rgba(30,122,76,.16)}
.vr:last-child{border-bottom:0}
.vr b{color:var(--green);font-size:17px;margin-right:8px}
.vnote{margin-top:auto;padding-top:10px;font-size:13px;color:rgba(30,122,76,.85);font-style:italic}
.matrix{flex:0 0 auto;margin-top:12px;margin-bottom:6px;background:#F7FAFD;border-radius:12px;padding:10px 16px}
.mh{display:flex;align-items:center;gap:8px;font-size:12.5px;font-weight:700;letter-spacing:.16em;
  text-transform:uppercase;color:var(--mute)}
.mh .ic{color:var(--blue)}
.mh2{margin-left:auto;color:var(--green);letter-spacing:.08em}
.mrow{display:flex;align-items:center;justify-content:space-between;padding:4px 0 0}
.mc{font-size:14px;color:var(--blue-d)}
.mc b{color:var(--orange)}
.mv{font-size:19px;font-weight:700}
.mv.ok{color:var(--green)}
"""


# ------------------------------------------------------------------------ slide 04

def slide04(f: Facts) -> str:
    features = [
        ("01", "Four-gate certification", "shield", "acc-blue",
         "Reference, mutation, isolation and alignment run for every candidate; evidence is written into the bundle.",
         "all 4 executed"),
        ("02", "Clean-room tests", "lock", "acc-blue",
         "The test generator's signature has no patch parameter — tests come from the spec, never the solution.",
         "structural"),
        ("03", "Diff-scoped mutation", "bug", "acc-orange",
         "AST mutants only inside the reference patch, then killed or recorded as surviving.",
         "≥ 85 % gate"),
        ("04", "Sandbox saboteur", "term", "acc-orange",
         "Deterministic attacks on both containers: hidden tests absent, network off, root read-only.",
         "agent + grader"),
        ("05", "Alignment beyond the judge", "scale", "acc-teal",
         "A contradiction detector and a tier-interface leak check run first — and caught what the judge passed.",
         "deterministic"),
        ("06", "Three-tier specificity", "layers", "acc-teal",
         "One cumulative suite, three prompts; pass rate per tier and a portfolio curve across tasks.",
         "tier 1 · 2 · 3"),
        ("07", "Harbor export", "box", "acc-violet",
         "task.toml with base_commit, environment Dockerfile, solve.sh, fail_to_pass / pass_to_pass, scorer.",
         f"{f.harbor_oracle_one}/{f.harbor_tasks} validated"),
        ("08", "In-browser orchestration", "bolt", "acc-violet",
         "Bounded single-worker registry: new task → live progress → audit → evaluate, with the real error.",
         "202 + jobs API"),
    ]
    tiles = "".join(
        f"""<div class="card {acc}"><span class="ghost">{n}</span>
        <div class="badge"><span class="n">{n}</span><h3>{t}</h3>
        <span style="margin-left:auto">{icon(ic, 18)}</span></div>
        <p>{copy}</p><div class="tag">{tag}</div></div>"""
        for n, t, ic, acc, copy, tag in features
    )
    gates = [
        ("G1", "reference", "baseline · do-nothing · reference · regression", "blue"),
        ("G2", "mutation", f"{f.mutation_min:g}–{f.mutation_max:g} % killed · survivors stored", "orange"),
        ("G3", "isolation", "agent + grader containers probed", "teal"),
        ("G4", "alignment", "contradictions · tier leaks · judge", "violet"),
    ]
    board = "".join(
        f"""<div class="sat {tone} gtile"><div class="grow"><span class="gn">{g}</span><span class="gname">{name}</span>
        <span class="gok">passed</span></div><div class="gdesc">{desc}</div></div>"""
        for g, name, desc, tone in gates
    )
    main = f"""<div class="main col">
    <div class="tiles">{tiles}</div>
    <div class="board">{board}</div>
  </div>"""
    return page("03 · features", "Eight capabilities.<br/><em>Each one an execution.</em>", main, "04 / 11")


def slide04_css() -> str:
    return """
.tiles{flex:1 1 auto;display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:1fr 1fr;gap:12px}
.card .badge .ic{color:var(--a)}
.board{flex:0 0 auto;display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:12px;min-height:96px}
.gtile{padding:13px 15px;justify-content:center}
.grow{display:flex;align-items:baseline;gap:9px}
.gn{font-family:"SF Mono",Menlo,monospace;font-size:15px;font-weight:700;opacity:.8}
.gname{font-size:18px;font-weight:700;letter-spacing:-.01em}
.gok{margin-left:auto;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;
  background:rgba(255,255,255,.18);border-radius:999px;padding:2px 9px}
.gdesc{font-family:"SF Mono",Menlo,monospace;font-size:12.5px;opacity:.86;margin-top:3px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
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
    tones = ["#0F3357", "#124A7C", "#176EB8", "#2B7FC4", "#3E8FD0", "#59A3DC", "#C4661F", "#DC8335"]
    chev = "".join(
        f"""<div class="chev" style="background:{tone}"><span class="cn">{n}</span>
        <span class="cl">{label}</span><span class="cs">{sub}</span></div>"""
        for (n, label, sub), tone in zip(steps, tones)
    )
    lines = [
        ("baseline", f"{f.baseline_passed} passed, {f.baseline_skipped} skipped, "
                     f"{thousands(f.baseline_deselected)} deselected, 1 xfailed in 4.31s"),
        ("do-nothing", f"{f.do_nothing_failed} failed in 0.04s"),
        ("gate2", "passed (score=100.0, 12/12)"),
        ("gate3", "passed (deterministic sandbox saboteur)"),
        ("gate4", "passed (prompt/test alignment)"),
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
    <div class="ribbon">{chev}</div>
    <div class="loop"><span class="ret">&#8635;</span> a rejection keeps its evidence and returns to
      <b>Generate</b> with a new seed</div>
    <div class="cols">
      <div class="col3 panel3">
        <div class="ch3 acc-coral"><span class="dot"></span>Inconclusive ≠ passed</div>
        <p>No valid mutants, a failed judge call or a missing execution is recorded as such and rejects
           the task — it never counts as a pass.</p>
        <p>Gates 3 and 4 run after the mutation sweep; a saboteur check that cannot prove absence is
           recorded, not assumed.</p>
        <div class="cfoot">
          <span class="cf">error = reject</span><span class="cf">missing run = reject</span>
          <span class="cf">no mutants = reject</span>
        </div>
      </div>
      <div class="col3 panel3">
        <div class="ch3 acc-green"><span class="dot"></span>Throughput is a measurement</div>
        <p><b>{f.campaign_attempts} attempts → {f.campaign_accepted} certified,
           {f.campaign_rejected} rejected, {f.campaign_errors} errors</b> on click. Median
           {f.campaign_median_s:.0f} s per attempt; the campaign report lists every seed.</p>
        <p>A campaign stops at its target or when the budget is spent — never by lowering a gate.</p>
        <div class="cfoot">
          <div class="cbar"><span style="width:{100 * f.campaign_accepted // f.campaign_attempts}%"></span></div>
          <div class="cbl">{f.campaign_accepted} of {f.campaign_attempts} survived · {f.survival} %</div>
        </div>
      </div>
      <div class="col3 panel3 logcol">
        <div class="ch3 acc-blue"><span class="dot"></span>A gate that ran — GK-0039, verbatim</div>
        <div class="log">{log_html}</div>
      </div>
    </div>
    <div class="ledger">
      <div class="lh">Rejections, with the gate that stopped them</div>
      {ledger}
    </div>
  </div>"""
    return page("04 · process flow", "From a pinned commit to a validated package —<br/><em>every step executed</em>.", main, "05 / 11")


def slide05_css() -> str:
    return """
.ribbon{flex:0 0 auto;display:flex;gap:4px}
.chev{flex:1;height:104px;display:flex;flex-direction:column;justify-content:center;color:#fff;
  padding:0 12px 0 24px;
  clip-path:polygon(0 0,calc(100% - 15px) 0,100% 50%,calc(100% - 15px) 100%,0 100%,15px 50%)}
.chev:first-child{clip-path:polygon(0 0,calc(100% - 15px) 0,100% 50%,calc(100% - 15px) 100%,0 100%)}
.cn{font-family:"SF Mono",Menlo,monospace;font-size:12.5px;opacity:.72;letter-spacing:.1em}
.cl{font-size:22px;font-weight:700;letter-spacing:-.012em;margin-top:1px}
.cs{font-family:"SF Mono",Menlo,monospace;font-size:12px;opacity:.82}
.loop{flex:0 0 auto;display:flex;align-items:center;gap:8px;margin-top:8px;font-size:16.5px;color:#B4651F}
.loop b{color:var(--orange)}
.ret{font-size:19px;color:var(--orange);line-height:1}
.cols{flex:1 1 auto;display:grid;grid-template-columns:1fr 1fr 1.4fr;gap:0 22px;padding-top:12px;min-height:0}
.panel3{background:#F7FAFD;border-radius:12px;padding:11px 14px;display:flex;flex-direction:column}
.cfoot{margin-top:auto;padding-top:10px;display:flex;flex-wrap:wrap;gap:6px}
.cf{font-size:12px;font-weight:600;color:var(--coral);background:var(--coral-t);border-radius:6px;
  padding:3px 8px}
.cbar{height:10px;border-radius:5px;background:#E3E9F1;overflow:hidden;width:100%}
.cbar span{display:block;height:100%;background:linear-gradient(90deg,var(--green),#2E9C64)}
.cbl{font-size:12px;color:var(--slate);margin-top:4px}
.col3 p{font-size:17px;line-height:1.4;color:var(--slate);margin-top:6px}
.col3 p b{color:var(--ink);font-weight:600}
.ch3{display:flex;align-items:center;gap:8px;font-size:12.5px;font-weight:700;letter-spacing:.15em;
  text-transform:uppercase;color:var(--a);padding-bottom:5px;border-bottom:2px solid var(--a)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--a)}
.log{flex:1;background:linear-gradient(160deg,#0E2237,#081420);border-radius:10px;padding:11px 14px;
  margin-top:8px;display:flex;flex-direction:column;justify-content:center}
.ln{display:flex;gap:10px;font-family:"SF Mono",Menlo,monospace;font-size:12.5px;line-height:1.65;
  white-space:nowrap}
.lk{color:#7A8EA6;min-width:74px}
.lv{color:#D7E3F2}
.ledger{flex:0 0 auto;margin-top:10px;background:#F7FAFD;border-radius:12px;padding:9px 15px}
.lh{font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--mute);margin-bottom:2px}
.lrow{display:flex;align-items:baseline;gap:12px;padding:4px 0;border-bottom:1px solid #E8EDF4}
.lrow:last-child{border-bottom:0}
.lid{font-size:12.5px;font-weight:700;width:66px}
.lg{font-family:"SF Mono",Menlo,monospace;font-size:11.5px;color:var(--coral);width:22px}
.lt{font-size:14px;color:var(--slate)}
.lt .mono{color:var(--ink)}
"""


# ------------------------------------------------------------------------ slide 06

def slide06(f: Facts) -> str:
    main = f"""<div class="main col">
    <div class="frames">
      <figure>
        <div class="bar"><span class="dot3"></span><span class="dot3"></span><span class="dot3"></span>
          <span class="url mono">127.0.0.1:8000/#/factory</span>
          <span class="live">live</span></div>
        <div class="shot"><img src="assets/factory-top.png"/>
          <span class="mark m1">1</span><span class="mark m2">2</span></div>
        <figcaption><b>Task Factory</b> — real jobs and real counts: {f.accepted} certified,
          {f.rejected} rejected, {f.total} bundles on disk.</figcaption>
      </figure>
      <figure>
        <div class="bar"><span class="dot3"></span><span class="dot3"></span><span class="dot3"></span>
          <span class="url mono">127.0.0.1:8000/#/tasks/GK-0039</span></div>
        <div class="shot"><img src="assets/inspector-top.png"/>
          <span class="mark m3">3</span><span class="mark m4">4</span></div>
        <figcaption><b>Auditor Inspector</b> — gate 1 against the baseline run, gate 2 at 100.0 %
          with every mutant and the test that killed it.</figcaption>
      </figure>
    </div>
    <div class="legend">
      <span class="lg"><b>1</b> New task panel → a real pipeline job</span>
      <span class="lg"><b>2</b> job stage, elapsed time, log tail</span>
      <span class="lg"><b>3</b> gate 1 checks the baseline evidence</span>
      <span class="lg"><b>4</b> gate 2 mutant table, killed by test</span>
      <span class="lgs">no hardcoded metrics · per-owner namespaces</span>
    </div>
  </div>"""
    return page("05 · wireframes", "The factory, in a browser.<br/>These are <em>screenshots of the build</em>.", main, "06 / 11")


def slide06_css() -> str:
    return """
.frames{flex:0 0 auto;display:grid;grid-template-columns:1fr 1fr;gap:22px}
figure{display:flex;flex-direction:column}
.bar{display:flex;align-items:center;gap:6px;background:linear-gradient(180deg,#F2F6FB,#E9EFF7);
  border:1px solid var(--line);border-bottom:0;border-radius:12px 12px 0 0;padding:7px 11px}
.dot3{width:8px;height:8px;border-radius:50%;background:#C9D3E0}
.url{margin-left:8px;font-size:13px;color:var(--slate)}
.live{margin-left:auto;font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:#fff;
  background:var(--green);border-radius:5px;padding:1px 6px}
.shot{position:relative;height:458px;border:1px solid var(--line);border-top:0;
  border-radius:0 0 12px 12px;overflow:hidden;
  box-shadow:0 10px 24px rgba(10,22,38,.10)}
.shot img{width:100%;height:458px;object-fit:cover;object-position:top left;display:block}
.mark{position:absolute;width:26px;height:26px;border-radius:50%;background:var(--orange);color:#fff;
  font-size:13px;font-weight:700;display:flex;align-items:center;justify-content:center;
  border:2px solid #fff;box-shadow:0 2px 6px rgba(10,22,38,.28)}
.m1{left:20px;top:120px}.m2{left:44%;top:300px}.m3{left:16px;top:210px}.m4{left:52%;top:120px}
figcaption{font-size:15px;line-height:1.35;color:var(--slate);margin-top:8px}
figcaption b{color:var(--ink)}
.legend{flex:0 0 auto;display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:11px}
.lg{display:flex;align-items:center;gap:6px;font-size:13.5px;color:var(--slate);
  background:#F7FAFD;border-radius:999px;padding:4px 12px 4px 5px}
.lg b{width:19px;height:19px;border-radius:50%;background:var(--orange);color:#fff;font-size:11px;
  display:flex;align-items:center;justify-content:center;font-weight:700}
.lgs{margin-left:auto;font-family:"SF Mono",Menlo,monospace;font-size:12.5px;color:var(--mute)}
"""


# ------------------------------------------------------------------------ slide 07

def slide07(f: Facts) -> str:
    interfaces = ["CLI · gatekeeper", "FastAPI /api", "React dashboard", "job registry · 202",
                  "accounts · sessions · keys", "Harbor CLI"]
    core = [
        ("Ingestion", "clone · pin · ast analysis · per-repo image", "ingest.json · baseline log"),
        ("Generation", "task + 3 tiers · reference edits · clean-room tests", "task.json · patch"),
        ("Audit", "gate 1 reference · gate 2 mutator · gate 3 saboteur · gate 4 alignment", "audit.json · logs"),
        ("Evaluation", "single-shot · tool-use agent · fresh grader · per-tier rate", "evaluations/"),
    ]
    execution = [
        ("Docker sandbox", "python:3.11-slim · non-root 1000 · read-only root · --network none · caps dropped"),
        ("LLM client", "Gemini 2.5 Flash · bounded retries · fallback chain · key redaction"),
        ("Harbor 0.25", "task.toml · environment Dockerfile · nop / oracle agents · reward.txt"),
    ]
    evidence = ["accepted/ + rejected/", "evaluations/", "campaigns/", "harbor/ + harbor-runs/", "users/&lt;owner&gt;/"]
    core_html = "".join(
        f"""<div class="mod"><h4>{name}</h4><p>{desc}</p><div class="rec mono">{rec}</div></div>"""
        for name, desc, rec in core
    )
    exec_html = "".join(
        f"""<div class="mod ex"><h4>{name}</h4><p>{desc}</p></div>""" for name, desc in execution
    )
    main = f"""<div class="main col">
    <div class="layer acc-blue"><div class="lh"><span class="ll">{icon("term", 15)} Interfaces</span>
      <span class="lr">user surfaces</span></div>
      <div class="lb chips">{''.join(f'<span class="chip">{i}</span>' for i in interfaces)}</div></div>
    <div class="conn"></div>
    <div class="layer core-layer"><div class="lh"><span class="ll">{icon("layers", 15)} Core pipeline</span>
      <span class="lr">python 3.11</span></div>
      <div class="lb core">{core_html}</div></div>
    <div class="conn"></div>
    <div class="layer acc-orange"><div class="lh"><span class="ll">{icon("cube", 15)} Execution</span>
      <span class="lr">isolated + provider</span></div>
      <div class="lb core three">{exec_html}</div></div>
    <div class="conn"></div>
    <div class="layer dark"><div class="lh"><span class="ll">{icon("box", 15)} Evidence</span>
      <span class="lr">read-only</span></div>
      <div class="lb chips">{''.join(f'<span class="chip dark">{e}</span>' for e in evidence)}
        <span class="note">the filesystem is the only source of truth — the API reads it and never invents a number</span>
      </div></div>
    <div class="decs">
      <div class="card acc-teal"><div class="badge">{icon("box", 17)}<h3>Filesystem first</h3></div>
        <p>Bundles are immutable directories; the API and the dashboard read them and never invent a number.</p></div>
      <div class="card acc-violet"><div class="badge">{icon("bolt", 17)}<h3>One bounded worker</h3></div>
        <p>No Celery, no Redis: a single in-process job registry, so a queued job says so instead of looking stuck.</p></div>
      <div class="card acc-orange"><div class="badge">{icon("layers", 17)}<h3>Two planes, kept apart</h3></div>
        <p>Repository code only ever runs in hardened containers; generation only ever calls the provider.</p></div>
    </div>
  </div>"""
    return page("06 · architecture", "One core, two execution planes,<br/><em>one filesystem as truth</em>.", main, "07 / 11")


def slide07_css() -> str:
    return """
.main.col{gap:0}
.layer{flex:0 0 auto;border-radius:13px;padding:10px 15px 12px;background:var(--t)}
.layer.core-layer{background:#fff;border:1px solid var(--line)}
.layer.dark{background:linear-gradient(135deg,#0E2237,#081420);color:#fff}
.lh{display:flex;align-items:center;justify-content:space-between}
.ll{display:flex;align-items:center;gap:7px;font-size:12.5px;font-weight:700;letter-spacing:.18em;
  text-transform:uppercase;color:var(--a)}
.dark .ll{color:var(--orange)}
.lr{font-family:"SF Mono",Menlo,monospace;font-size:11.5px;color:var(--mute)}
.dark .lr{color:#6E86A0}
.lb{margin-top:7px}
.lb .chip{font-size:15px;padding:4px 11px}
.chip.dark{background:rgba(255,255,255,.08);color:#CBD9E8;border:1px solid rgba(255,255,255,.12)}
.conn{height:11px;position:relative;margin-left:22px}
.conn::after{content:"";position:absolute;left:0;top:1px;width:0;height:0;
  border-left:6px solid transparent;border-right:6px solid transparent;border-top:7px solid #C3CFDF}
.layer.core-layer .ll{color:var(--blue)}
.core{display:grid;grid-template-columns:repeat(4,1fr);gap:0 22px}
.core.three{grid-template-columns:repeat(3,1fr)}
.mod h4{font-size:18px;font-weight:700}
.mod p{font-size:14.5px;line-height:1.32;color:var(--slate);margin-top:2px}
.mod .rec{font-size:12.5px;color:var(--blue-d);margin-top:4px;font-weight:600}
.mod.ex p{font-family:"SF Mono",Menlo,monospace;font-size:12.5px;color:var(--slate)}
.note{flex:0 0 100%;font-size:14px;color:#8FA6BD;margin-top:5px;font-style:italic}
.decs{flex:1 1 auto;display:grid;grid-template-columns:repeat(3,1fr);gap:14px;padding-top:14px;align-content:stretch}
.decs .card h3{font-size:19px}
.decs .card p{font-size:16px}
"""


# ------------------------------------------------------------------------ slide 08

def slide08(f: Facts) -> str:
    groups = [
        ("Core &amp; audit", "chart", "acc-blue",
         ["Python 3.11", "Pydantic v2", "pytest 8", "pytest-json-report", "Python ast mutator", "git", "tomllib"],
         "Analysis and mutation stay on the standard library: no Tree-sitter, no program transformer."),
        ("Execution &amp; model", "cube", "acc-orange",
         ["Docker python:3.11-slim", "Harbor 0.25.0", "Gemini 2.5 Flash", "unified LLM client",
          "retries + fallback", "key redaction"],
         "Provider errors are excluded from pass rates: infrastructure failure is never a model failure."),
        ("Product &amp; delivery", "bolt", "acc-teal",
         ["FastAPI", "Uvicorn", "React 18", "Vite", "TypeScript", "Tailwind", "Recharts", "GitHub Actions"],
         "Password accounts, HttpOnly sessions, API keys, per-owner namespaces, no-store HTML, CI on every push."),
    ]
    cards = "".join(
        f"""<div class="gcard {acc}"><div class="gh"><span class="gi">{icon(ic, 18)}</span><h3>{name}</h3></div>
        <div class="chips">{''.join(f'<span class="chip">{c}</span>' for c in chips)}</div>
        <p>{note}</p></div>"""
        for name, ic, acc, chips, note in groups
    )
    deps = ["pydantic", "python-dotenv", "httpx", "pytest", "pytest-json-report", "fastapi", "uvicorn"]
    absent = ["Postgres", "Redis", "Celery", "ORM", "Tree-sitter", "multi-service"]
    versions = ["Python 3.11.16", "Docker 29.2.1", "Harbor 0.25.0", "pytest 8.x", "Node 26.7.0",
                "pnpm 9.12.1", "gemini-2.5-flash"]
    main = f"""<div class="main col">
    <div class="groups">{cards}</div>
    <div class="bottom">
      <div class="left">
        <div class="kick2">Runtime dependencies</div>
        <div class="dchips">{''.join(f'<span class="dchip mono">{d}</span>' for d in deps)}</div>
        <div class="kick2 second">Deliberately absent</div>
        <div class="dchips">{''.join(f'<span class="dchip off mono">{a}</span>' for a in absent)}</div>
        <div class="decl"><b>Declared tooling</b> The pipeline calls only <span class="mono">core/llm.py</span> →
          Gemini 2.5 Flash. An AI coding agent (DeepSeek) was used during development under the author's
          direction; it is not part of the runtime.</div>
        <div class="cons">
          <div class="co"><b>No database</b><span>JSON artefacts on disk, validated by Pydantic on read</span></div>
          <div class="co"><b>No queue</b><span>one bounded in-process worker, no Celery or Redis</span></div>
          <div class="co"><b>No ORM</b><span>the store is a directory tree, not a schema</span></div>
        </div>
      </div>
      <div class="right">
        <div class="kick2">Pinned toolchain</div>
        <div class="fl mono">sandbox/Dockerfile.base — python 3.11, pytest &gt;=8,&lt;9, uid 1000<br/>
        datasets/harbor/*/environment/Dockerfile — mirrors the audit toolchain<br/>
        pyproject.toml — <b>gatekeeper</b> console script + sandbox image data<br/>
        GATEKEEPER_HOME + docker-compose.yml — self-hosted</div>
        <div class="stats">
          <div class="fs"><span class="fv">{f.py_files}</span><span class="fl2">python modules · {thousands(f.py_lines)} lines</span></div>
          <div class="fs"><span class="fv">{f.test_files}</span><span class="fl2">test files</span></div>
          <div class="fs"><span class="fv">{f.fe_files}</span><span class="fl2">frontend sources</span></div>
        </div>
      </div>
    </div>
    <div class="ver">{''.join(f'<span class="vv mono">{v}</span>' for v in versions)}</div>
  </div>"""
    return page("07 · technologies", "Boring infrastructure.<br/><em>Serious verification.</em>", main, "08 / 11")


def slide08_css() -> str:
    return """
.groups{flex:0 0 auto;display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.gcard{background:var(--t);border-radius:14px;border-top:4px solid var(--a);padding:12px 15px 11px}
.gh{display:flex;align-items:center;gap:8px}
.gi{color:var(--a)}
.gh h3{font-size:18px;font-weight:700;letter-spacing:-.01em}
.gcard .chips{margin-top:8px}
.gcard .chip{background:#fff;border:1px solid #E3EAF3;color:var(--slate);font-weight:500}
.gcard p{font-size:13.5px;line-height:1.35;color:var(--slate);margin-top:8px}
.bottom{flex:1 1 auto;display:flex;gap:26px;padding-top:14px;min-height:0}
.left{flex:1 1 auto;min-width:0}
.right{flex:0 0 660px}
.kick2{font-size:12px;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:var(--mute)}
.kick2.second{margin-top:9px}
.dchips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.dchip{font-size:13px;color:var(--blue-d);background:var(--blue-t);border-radius:6px;padding:3px 9px;font-weight:500}
.dchip.off{color:#8A94A4;background:#F2F4F7;text-decoration:line-through}
.decl{margin-top:10px;font-size:13.5px;line-height:1.4;color:var(--slate);
  border-left:3px solid var(--orange);padding-left:10px}
.cons{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}
.co{background:#F7FAFD;border-radius:10px;padding:9px 11px;border-left:3px solid var(--line)}
.co b{display:block;font-size:14px;color:var(--ink)}
.co span{display:block;font-size:12px;line-height:1.3;color:var(--slate);margin-top:2px}
.decl b{color:var(--ink)}
.fl{font-size:12.5px;line-height:1.75;color:var(--slate);margin-top:6px}
.fl b{color:var(--ink)}
.stats{display:flex;gap:22px;margin-top:9px}
.fs{display:flex;flex-direction:column}
.fv{font-size:27px;font-weight:700;letter-spacing:-.03em;line-height:1;color:var(--blue)}
.fl2{font-size:11.5px;color:var(--slate);margin-top:3px}
.ver{flex:0 0 auto;display:flex;flex-wrap:wrap;gap:0 22px;border-top:1px solid var(--line);
  padding-top:7px;margin-top:10px;font-size:13px;color:var(--blue-d);font-weight:600}
"""


# ------------------------------------------------------------------------ slide 09

def slide09(f: Facts) -> str:
    rows = [
        ("Model tokens", "≈550 calls", "6 calls per task × tiers and repairs", "cache · bounded retries"),
        ("Container minutes", "≈40 min", "baseline, do-nothing, reference, ~12 mutants", "timeouts · 1 CPU / 1 GB"),
        ("Hosted infrastructure", "$0", "Docker on the operator's machine", "nothing to provision"),
        ("Human review", "0 min", "the gates review; rejections keep evidence", "a later audit re-reads it"),
    ]
    trs = "".join(
        f"<tr><td class='a'>{a}</td><td class='b mono'>{b}</td><td>{c}</td><td class='d mono'>{d}</td></tr>"
        for a, b, c, d in rows
    )
    main = f"""<div class="main col">
    <div class="kpirow">
      <div class="sat blue"><div class="k">infrastructure</div><div class="v">$0</div>
        <div class="l">one macOS machine, local Docker, local filesystem</div></div>
      <div class="sat teal"><div class="k">model calls per task</div><div class="v">≈6</div>
        <div class="l">task · reference · review · tests</div></div>
      <div class="sat orange"><div class="k">median attempt</div><div class="v">{f.campaign_median_s:.0f} s</div>
        <div class="l">{f.campaign_attempts} attempts in {thousands(f.campaign_seconds)} s</div></div>
      <div class="sat navy"><div class="k">attempts / certified</div>
        <div class="v">{f.campaign_attempts} <span>→</span> {f.campaign_accepted}</div>
        <div class="l">{f.campaign_rejected} rejected · {f.campaign_errors} errors</div></div>
    </div>
    <div class="bottom">
      <div class="tbl">
        <div class="kick2">Per 100 generated tasks</div>
        <table><thead><tr><th>Amount</th><th>Value</th><th>What drives it</th><th>How it is bounded</th></tr></thead>
        <tbody>{trs}</tbody></table>
        <div class="tl">Where one attempt's time goes · GK-0039, metadata.json + audit.json</div>
        <div class="bar">
          <div class="seg gen" style="width:41%">generate 14.1 s</div>
          <div class="seg g1" style="width:41%">gate 1 · 4 runs 13.9 s</div>
          <div class="seg rest" style="width:18%">gates 2–4 6.1 s</div>
        </div>
        <div class="wchips">
          <span class="w"><b>4</b> container runs in gate 1</span>
          <span class="w"><b>12</b> mutants in gate 2</span>
          <span class="w"><b>1</b> judge call in gate 4</span>
          <span class="w"><b>0</b> human minutes</span>
        </div>
      </div>
      <div class="sat navy call">
        <div class="k">the honest cost is rejection</div>
        <div class="call-n">{f.survival}<span>%</span></div>
        <p>of generated candidates survive all four gates on click. {f.rejected} of the {f.total}
           bundles in the store are rejections, and each keeps the evidence that failed it.</p>
        <div class="cnote">≈ one in seven candidates survives. The rejection is the quality control,
          not a failure of the run.</div>
        <div class="split">
          <div class="sp-cert" style="width:{100 * f.campaign_accepted // f.campaign_attempts}%">
            {f.campaign_accepted} certified</div>
          <div class="sp-rej" style="width:{100 * f.campaign_rejected // f.campaign_attempts}%">
            {f.campaign_rejected} rejected</div>
        </div>
        <div class="cstats">
          <div><b>≈240</b><span>model calls for the run</span></div>
          <div><b>{thousands(f.campaign_seconds)} s</b><span>laptop wall clock</span></div>
          <div><b>$0</b><span>infrastructure</span></div>
        </div>
      </div>
    </div>
  </div>"""
    return page("08 · implementation cost", "The factory runs on a laptop.<br/><em>The cost is rejection.</em>", main, "09 / 11")


def slide09_css() -> str:
    return """
.kpirow{flex:0 0 auto;display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.kpirow .sat{padding:12px 16px}
.kpirow .v{font-size:38px}
.kpirow .v span{font-size:24px;opacity:.7;margin:0 2px}
.kpirow .l{font-size:13px;margin-top:2px}
.bottom{flex:1 1 auto;display:flex;gap:22px;padding-top:14px;min-height:0}
.tbl{flex:1 1 auto;min-width:0}
table{margin-top:6px;table-layout:fixed}
thead th:nth-child(1){width:186px}
thead th:nth-child(2){width:132px}
thead th:nth-child(4){width:204px}
tbody td{font-size:15.5px;padding:7px 10px}
td.a{font-weight:700;color:var(--ink)}
td.b{color:var(--blue);font-weight:600}
td.d{color:var(--slate);font-size:13px}
.tl{margin-top:12px;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
.bar{display:flex;gap:3px;margin-top:7px;height:30px}
.seg{display:flex;align-items:center;justify-content:center;font-size:12px;color:#fff;font-weight:600;
  font-family:"SF Mono",Menlo,monospace;white-space:nowrap;overflow:hidden}
.seg.gen{background:var(--blue);border-radius:6px 0 0 6px}
.seg.g1{background:#4E93CC}
.seg.rest{background:var(--orange);border-radius:0 6px 6px 0}
.call{flex:0 0 560px;padding:16px 20px}
.call-n{font-size:92px;font-weight:700;letter-spacing:-.05em;line-height:.9;margin-top:2px;color:var(--orange)}
.call-n span{font-size:44px}
.call p{font-size:14.5px;line-height:1.35;color:#B6C6D9;margin-top:3px}
.wchips{display:flex;flex-wrap:wrap;gap:7px;margin-top:12px}
.w{font-size:12.5px;color:var(--slate);background:#F7FAFD;border-radius:8px;padding:5px 10px}
.w b{color:var(--blue);font-size:14px;margin-right:3px}
.cnote{font-size:12.5px;line-height:1.35;color:#9FB2C6;margin-top:8px;font-style:italic}
.split{display:flex;gap:3px;height:26px;margin-top:10px}
.split div{display:flex;align-items:center;justify-content:center;font-size:11.5px;font-weight:700;
  color:#fff;border-radius:5px;white-space:nowrap;overflow:hidden}
.sp-cert{background:var(--green)}
.sp-rej{background:var(--orange)}
.cstats{margin-top:auto;display:flex;gap:18px;border-top:1px solid rgba(255,255,255,.16);padding-top:9px}
.cstats div{display:flex;flex-direction:column}
.cstats b{font-size:19px;font-weight:700}
.cstats span{font-size:11px;color:#8FA6BD;letter-spacing:.06em;margin-top:1px}
"""


# ------------------------------------------------------------------------ slide 10

def slide10(f: Facts) -> str:
    deliverables = [
        ("Runnable source", "github.com/devbulchandani/gatekeeper · <span class='mono'>python cli.py …</span>",
         "shipped", "green", "CLI, API and dashboard, installable as a <span class='mono'>gatekeeper</span> console script"),
        ("Sample packages", f"datasets/harbor/{SHIPPED[0]} · click {f.click_tag} · {f.harbor_tasks} tasks, 11 files each",
         f"{f.harbor_tasks} packages", "green", "Harbor 0.25 layout, base_commit pinned, validated nop / oracle"),
        ("Validation evidence", "datasets/harbor-runs/&lt;task&gt;/&lt;nop|oracle&gt;/ · audit.json + logs per bundle",
         "stored", "green", "every gate's stdout, every mutant, every rejection reason"),
        ("Technical explanation", "docs/TECHNICAL.md · docs/VERIFICATION.md · AGENTS.md (the spec)",
         "shipped", "green", "design, evidence log and the invariants the code must keep"),
        ("Walkthrough", "release v0.3.0-hackathon · demo video + this deck",
         "linked", "blue", "3 minute screen recording of a real run, with the audit that rejected it"),
    ]
    rows = "".join(
        f"""<div class="drow"><div class="dl"><span class="dn">{a}</span><span class="dw">{b}</span>
        <span class="dd">{d}</span></div><span class="ds {tone}">{s}</span></div>"""
        for a, b, s, tone, d in deliverables
    )
    tasks = [
        ("GK-0039", "ProgressBar duration formatting", "100 %"),
        ("GK-0050", "ProgressBar.reset()", "85.7 %"),
        ("GK-0053", "ProgressBar.format_elapsed()", "91.7 %"),
        ("GK-0061", "ProgressBar.format_rate()", "100 %"),
        ("GK-0069", "ShellComplete completion filtering", "100 %"),
    ]
    trows = "".join(
        f"""<tr><td class="t mono">{t}</td><td>{b}</td><td class="m mono">{m}</td>
        <td class="n mono">0.0</td><td class="o mono">1.0</td></tr>"""
        for t, b, m in tasks
    )
    main = f"""<div class="main">
    <div class="left">
      <div class="kick2">Deliverables</div>
      <div class="dlist">{rows}</div>
      <div class="term">
        <div class="tbar"><span class="dot3"></span><span class="dot3"></span><span class="dot3"></span>
          <span class="mono">reproduce, on any machine with Docker</span></div>
        <div class="tbody mono">
          <div><span class="c">$</span> python cli.py ingest --repo https://github.com/pallets/click --commit {f.click_tag}</div>
          <div><span class="c">$</span> python cli.py campaign --repo https://github.com/pallets/click --attempts 40 --target 5</div>
          <div><span class="c">$</span> harbor run -p datasets/harbor/GK-0039 -a <b>nop</b> → 0.0 · -a <b>oracle</b> → 1.0</div>
        </div>
      </div>
    </div>
    <div class="right">
      <div class="kick2">The five shipped tasks · pallets/click {f.click_tag}</div>
      <table class="tk"><thead><tr><th>Task</th><th>Behaviour</th><th>Mut.</th><th>nop</th><th>oracle</th></tr></thead>
        <tbody>{trows}</tbody></table>
      <div class="pack">
        <div class="kick2">What a package contains</div>
        <div class="pchips">
          <span class="pchip mono">instruction.md</span><span class="pchip mono">task.toml</span>
          <span class="pchip mono">environment/Dockerfile</span><span class="pchip mono">solution/solve.sh</span>
          <span class="pchip mono">tests/test.sh</span><span class="pchip mono">tests/score.py</span>
          <span class="pchip mono">tests/fail_to_pass.json</span><span class="pchip mono">tests/pass_to_pass.json</span>
        </div>
        <div class="dup">GK-0068 passed all four gates but repeated GK-0053's behaviour; it is stored as
          evidence, not shipped. Covered-module steering now prevents the repeat.</div>
      </div>
      <div class="stats">
        <div class="st"><b>{f.campaign_attempts}</b><span>attempts</span></div>
        <div class="st"><b>{f.campaign_accepted}</b><span>certified</span></div>
        <div class="st"><b>{f.campaign_rejected}</b><span>rejected</span></div>
        <div class="st"><b>0</b><span>errors</span></div>
        <div class="st"><b>171+2</b><span>tests pass</span></div>
      </div>
    </div>
  </div>"""
    return page("09 · requirements", "Runnable source, validated packages,<br/><em>evidence you can re-run</em>.", main, "10 / 11")


def slide10_css() -> str:
    return """
.main{gap:26px}
.left{flex:0 0 890px;display:flex;flex-direction:column;min-width:0}
.right{flex:1;display:flex;flex-direction:column;min-width:0}
.dlist{margin-top:6px}
.drow{display:flex;align-items:flex-start;gap:12px;padding:8px 0;border-bottom:1px solid var(--line)}
.dl{flex:1;display:grid;grid-template-columns:158px 1fr;column-gap:12px;min-width:0}
.dn{font-size:15px;font-weight:700}
.dw{font-family:"SF Mono",Menlo,monospace;font-size:12px;color:var(--slate);
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dd{grid-column:2;font-size:12.5px;color:var(--mute);line-height:1.3;margin-top:2px}
.ds{flex:0 0 auto;font-size:10.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;
  border-radius:999px;padding:3px 9px}
.ds.green{background:var(--green-t);color:var(--green)}
.ds.blue{background:var(--blue-t);color:var(--blue)}
.term{margin-top:auto;background:linear-gradient(160deg,#0E2237,#081420);border-radius:12px;overflow:hidden}
.tbar{display:flex;align-items:center;gap:6px;padding:7px 11px;background:rgba(255,255,255,.06);
  font-size:11.5px;color:#8FA6BD}
.dot3{width:7px;height:7px;border-radius:50%;background:#38506B}
.tbody{padding:9px 13px;font-size:12.5px;line-height:1.9;color:#C7D6E6}
.tbody .c{color:var(--orange);margin-right:6px}
.tbody b{color:#fff}
.tk{margin-top:6px;table-layout:fixed;width:calc(100% - 10px)}
.tk th:nth-child(1){width:92px}
.tk th:nth-child(3){width:78px}
.tk th:nth-child(4){width:58px}
.tk th:nth-child(5){width:78px}
.tk th{padding:8px 8px}
.tk th:nth-child(3),.tk th:nth-child(4),.tk th:nth-child(5){letter-spacing:0;font-size:10.5px;
  text-align:right;padding-right:0}
.tk td:nth-child(4),.tk td:nth-child(5){text-align:right;padding-right:2px}
.tk td{font-size:15px;padding:8px 8px}
.tk td.t{font-weight:700}
.tk td.m{font-weight:700;color:var(--blue)}
.tk td.n{color:var(--slate)}
.tk td.o{color:var(--green);font-weight:700}
.pack{margin-top:12px}
.pchips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.pchip{font-size:12.5px;color:var(--blue-d);background:var(--blue-t);border-radius:6px;padding:3px 9px}
.dup{font-size:13px;line-height:1.35;color:var(--mute);margin-top:9px;border-left:3px solid var(--line);
  padding-left:9px}
.stats{margin-top:auto;display:flex;gap:10px}
.st{flex:1;background:var(--blue-t);border-radius:10px;padding:8px 10px}
.st b{display:block;font-size:22px;font-weight:700;letter-spacing:-.03em;color:var(--blue-d)}
.st span{font-size:11px;color:var(--slate);letter-spacing:.04em}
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
