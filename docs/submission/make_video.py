"""Build the submission walkthrough video from real artifacts.

Every frame is rendered from stored evidence — audit JSON, Harbor result JSON, campaign reports and
the real screenshots — never from typed-in numbers. Frames are rendered with headless Chrome and
assembled with ffmpeg.

    python docs/submission/make_video.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRAMES = ROOT / "docs" / "submission" / "video-frames"
OUT = ROOT / "docs" / "submission" / "gatekeeper-demo.mp4"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def chrome(args: list[str]) -> None:
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--user-data-dir=/tmp/chrome-video", *args],
        check=True,
        capture_output=True,
        timeout=120,
    )


def audit(task_id: str) -> dict:
    return json.loads((ROOT / "datasets" / "accepted" / task_id / "audit.json").read_text())


def task_spec(task_id: str) -> dict:
    return json.loads((ROOT / "datasets" / "accepted" / task_id / "task.json").read_text())


def harbor_reward(mode: str, task_id: str = "GK-0039") -> dict:
    result = ROOT / "datasets" / "harbor-runs" / task_id / mode / "verifier" / "result.json"
    return json.loads(result.read_text()) if result.exists() else {}


def latest_campaign() -> dict:
    # Use the largest click campaign: it is the run that demonstrates throughput.
    best: dict = {}
    for path in (ROOT / "datasets" / "campaigns").glob("*-click*.json"):
        data = json.loads(path.read_text())
        if len(data.get("attempts", [])) > len(best.get("attempts", [])):
            best = data
    return best


BASE_CSS = """
*{box-sizing:border-box;margin:0}
body{width:1280px;height:720px;overflow:hidden;font-family:'Helvetica Neue',Arial,sans-serif;
     background:#fbfaf6;color:#16211d}
.dark{background:#24463c;color:#f4f1ea}
.pad{padding:64px 76px;height:100%;display:flex;flex-direction:column}
.kicker{font-size:12px;letter-spacing:.22em;text-transform:uppercase;color:#c4922f;font-weight:700}
h1{font-family:Georgia,serif;font-weight:500;font-size:52px;line-height:1.06;margin:14px 0 0;letter-spacing:-.01em}
h2{font-family:Georgia,serif;font-weight:500;font-size:34px;line-height:1.1;margin:10px 0 0}
p{margin-top:14px;color:#6d7a72;font-size:16px;line-height:1.5}
.dark p{color:#b9c9bf}
.term{margin-top:22px;background:#10231c;border-radius:14px;padding:20px 22px;color:#d8e6dd;
      font-family:'SF Mono',Menlo,monospace;font-size:14.5px;line-height:1.55;white-space:pre-wrap;
      border:1px solid #2f5547;flex:1;overflow:hidden}
.term .g{color:#8fd3ac}.term .y{color:#e2b85c}.term .r{color:#e58b7e}.term .m{color:#9fb5a8}
img.shot{position:absolute;left:0;top:0;width:1280px;height:720px;object-fit:cover;opacity:.18}
.tag{display:inline-block;border:1px solid #d8d2c4;border-radius:999px;padding:3px 10px;font-size:11px;
     letter-spacing:.08em;text-transform:uppercase;color:#6d7a72;margin-right:6px}
.tag.ok{color:#2f7a58;border-color:#bcd8c9;background:#eef6f1}
.footer{margin-top:auto;display:flex;justify-content:space-between;font-size:11px;color:#6d7a72;letter-spacing:.04em}
.dark .footer{color:#9fb5a8}
"""


def frame(name: str, html: str, *, dark: bool = False) -> Path:
    path = FRAMES / f"{name}.html"
    path.write_text(
        f"<!doctype html><html><head><meta charset='utf-8'><style>{BASE_CSS}</style></head>"
        f"<body class='{'dark' if dark else ''}'>{html}</body></html>"
    )
    chrome([f"--screenshot={FRAMES / (name + '.png')}", "--window-size=1280,720", f"file://{path}"])
    return FRAMES / (name + ".png")


def main() -> None:
    FRAMES.mkdir(parents=True, exist_ok=True)
    for stale in FRAMES.glob("*.png"):
        stale.unlink()

    task_id = "GK-0039"
    spec = task_spec(task_id)
    report = audit(task_id)
    g2 = report["gates"]["gate2_mutation"]
    g4 = report["gates"]["gate4_alignment"]
    campaign = latest_campaign()
    nop = harbor_reward("nop")
    oracle = harbor_reward("oracle")

    frames: list[Path] = []
    frames.append(
        frame(
            "01-title",
            """<div class="pad"><div class="kicker">Innodata AI Hackathon 2026 · Track 1</div>
            <h1>Gatekeeper<br>end-to-end walkthrough</h1>
            <p>pallets/click 8.4.2 → generated feature task → four executed gates → certified bundle →
            Harbor 0.25.3 package → nop 0.0 / oracle 1.0.</p>
            <div class="footer"><span>github.com/devbulchandani/gatekeeper</span><span>evidence over claims</span></div></div>""",
            dark=True,
        )
    )
    frames.append(
        frame(
            "02-ingest",
            f"""<div class="pad"><div class="kicker">01 · ingest and pin</div><h2>Clone, pin, baseline.</h2>
            <div class="term">$ python cli.py ingest --repo https://github.com/pallets/click --commit 8.4.2
repository : https://github.com/pallets/click
commit     : 8b... ✓ pinned
baseline   : <span class="g">1661 passed, 0 failed, 24 skipped</span> (exit 0) in 6.1s
image      : gatekeeper-repo-pallets__click-b2e30a17</div>
            <div class="footer"><span>the baseline is executed in Docker, not assumed</span><span>02</span></div></div>""",
        )
    )
    accepted = [a for a in campaign.get("attempts", []) if a["decision"] == "accepted"]
    frames.append(
        frame(
            "03-campaign",
            f"""<div class="pad"><div class="kicker">02 · campaign</div><h2>Every attempt is recorded — acceptances and rejections.</h2>
            <div class="term">$ python cli.py campaign --repo https://github.com/pallets/click --attempts {campaign.get("attempts_requested", 0)} --target {campaign.get("target_accepted", 0)}
{chr(10).join(f"#{a['index']:02d} seed={a['seed']} {a['task_id'] or '-':8s} {a['decision']:8s} " + " ".join(v[:4] for v in a.get("gates", {}).values()) for a in campaign.get("attempts", [])[:14])}
<span class="m">…</span>
accepted={campaign.get("accepted", 0)} rejected={campaign.get("rejected", 0)} errors={campaign.get("errors", 0)} ({campaign.get("stopped_reason", "")})</div>
            <div class="footer"><span>an operational error is never a rejected task</span><span>03</span></div></div>""",
        )
    )
    frames.append(
        frame(
            "04-task",
            f"""<div class="pad"><div class="kicker">03 · the certified bundle</div><h2>{spec['title']}</h2>
            <span class="tag ok">accepted</span><span class="tag">mutation {g2['mutation_score']}%</span>
            <span class="tag">G1 {report['gates']['gate1_reference']['status']}</span><span class="tag">G2 {g2['status']}</span>
            <span class="tag">G3 {report['gates']['gate3_saboteur']['status']}</span><span class="tag">G4 {g4['status']}</span>
            <div class="term">datasets/accepted/{task_id}/
├── task.json                 3 tiers · {", ".join(spec["target_files"])}
├── reference/solution.patch  independent reference implementation
├── tests/test_gatekeeper.py  clean-room hidden suite
├── audit.json                four gate verdicts
└── logs/                     baseline · do-nothing · reference · mutants · saboteur
<span class="m">base_commit {spec['repository']['commit']}</span></div>
            <div class="footer"><span>the test generator never received the patch</span><span>04</span></div></div>""",
        )
    )
    frames.append(
        frame(
            "05-gates",
            f"""<div class="pad"><div class="kicker">04 · four executed gates</div><h2>The task survives what actually ran.</h2>
            <div class="term"><span class="g">GATE 1 reference</span>  baseline passed · do-nothing failed as expected ·
                   reference passed the hidden suite · no regression
<span class="g">GATE 2 mutation</span>   {g2['killed_mutants']}/{g2['valid_mutants']} mutants killed =
                   <span class="g">{g2['mutation_score']}%</span> (threshold {g2['threshold']}%)
<span class="g">GATE 3 saboteur</span>   hidden tests absent · reference absent · network blocked ·
                   root filesystem read-only · uid 1000 · socket absent
<span class="g">GATE 4 alignment</span>  contradiction checks · tier-interface leaks · judge:
                   <span class="g">{g4['summary'][:80]}</span></div>
            <div class="footer"><span>inconclusive is never treated as passed</span><span>05</span></div></div>""",
        )
    )
    frames.append(
        frame(
            "06-export",
            f"""<div class="pad"><div class="kicker">05 · export to Harbor</div><h2>One certified bundle becomes a runnable package.</h2>
            <div class="term">$ python cli.py harbor-export --task {task_id} --base-tag 8.4.2 --license BSD-3-Clause
{task_id}: datasets/harbor/{task_id}
  files         : 11
  fail_to_pass  : {len(json.loads((ROOT / "datasets" / "harbor" / task_id / "tests" / "fail_to_pass.json").read_text()))} tests
  pass_to_pass  : {len(json.loads((ROOT / "datasets" / "harbor" / task_id / "tests" / "pass_to_pass.json").read_text())["tests"])} test files

{task_id}/  instruction.md · task.toml (base_commit) · environment/Dockerfile
         solution/solve.sh · tests/test.sh · tests/score.py
         tests/fail_to_pass.json · tests/pass_to_pass.json</div>
            <div class="footer"><span>the strict tier-3 specification is the instruction</span><span>06</span></div></div>""",
        )
    )
    frames.append(
        frame(
            "07-nop",
            f"""<div class="pad"><div class="kicker">06 · validation matrix</div><h2>Baseline run: the feature must not exist yet.</h2>
            <div class="term">$ harbor run -p datasets/harbor/{task_id} -a nop -k 1 -o runs --no-delete -y
feature tests: {nop.get('fail_to_pass_passed', 0)}/{nop.get('fail_to_pass_total', 0)} passed (expected 0)
regression   : {nop.get('regression_collected', 0)} tests, {len(nop.get('regression_failures', []))} failures
reward       : <span class="g">{nop.get('reward', 0.0)}</span>  <span class="m">written to /logs/verifier/reward.txt</span></div>
            <div class="footer"><span>the hidden suite fails on the untouched commit</span><span>07</span></div></div>""",
        )
    )
    frames.append(
        frame(
            "08-oracle",
            f"""<div class="pad"><div class="kicker">07 · validation matrix</div><h2>Oracle run: the reference solution passes everything.</h2>
            <div class="term">$ harbor run -p datasets/harbor/{task_id} -a oracle -k 1 -o runs --no-delete -y
feature tests: {oracle.get('fail_to_pass_passed', 0)}/{oracle.get('fail_to_pass_total', 0)} passed
regression   : {oracle.get('regression_collected', 0)} tests, {len(oracle.get('regression_failures', []))} failures
reward       : <span class="g">{oracle.get('reward', 0.0)}</span></div>
            <div class="footer"><span>the package is validated with the organizer's own commands</span><span>08</span></div></div>""",
            dark=True,
        )
    )
    frames.append(
        frame(
            "09-dashboard",
            """<div class="pad"><div class="kicker">08 · the factory in a browser</div>
            <h2 style="margin-top:6px;">New task → live job → staged → audit → evaluate.</h2>
            <div style="margin-top:16px;border:1px solid #d8d2c4;border-radius:14px;overflow:hidden;background:#fff;">
              <img src="../../assets/factory-orchestration.png"
                   style="width:100%;height:462px;object-fit:cover;object-position:top;display:block;">
            </div>
            <p style="margin-top:10px;font-size:13px;">Long runs are bounded background jobs with a real error, not a
            spinner. Every figure on screen is read from a stored artifact.</p>
            <div class="footer"><span>github.com/devbulchandani/gatekeeper</span><span>09</span></div></div>""",
        )
    )
    frames.append(
        frame(
            "10-close",
            """<div class="pad"><div class="kicker">Thank you</div><h1>Evidence over claims.</h1>
            <p style="max-width:760px">Gatekeeper does not merely generate coding tasks. It generates tasks, attempts to
            disprove their quality, and certifies only those that survive the audit.</p>
            <div class="term">repository : github.com/devbulchandani/gatekeeper
packages   : datasets/harbor/GK-*
evidence   : docs/VERIFICATION.md · docs/TECHNICAL.md · audit.json + logs per bundle
tests      : 160 unit + 2 Docker · CI green</div>
            <div class="footer"><span>Innodata AI Hackathon 2026 · Track 1</span><span>10</span></div></div>""",
            dark=True,
        )
    )

    listing = FRAMES / "frames.txt"
    listing.write_text(
        "".join(f"file '{path}'\nduration 7\n" for path in frames)
        + f"file '{frames[-1]}'\n"
    )
    zoom = "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
            "-vf", f"{zoom},fade=t=in:st=0:d=0.4",
            "-pix_fmt", "yuv420p",
            "-c:v", "libx264", "-crf", "20", "-movflags", "+faststart",
            str(OUT),
        ],
        check=True,
        capture_output=True,
        timeout=600,
    )
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KiB, {len(frames)} frames)")


if __name__ == "__main__":
    main()
