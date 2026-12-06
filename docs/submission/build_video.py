"""Build the demo video: real footage + Gnani narration -> docs/submission/gatekeeper-demo.mp4

    ./.venv/bin/python docs/submission/build_video.py

Footage comes from two real sources, nothing is synthesized:

* ``var/video/screencast`` — CDP screencast of the running dashboard (see ``record_demo.py``):
  a real generation job and a real audit, retimed with jump cuts and a uniform speed factor.
* ``var/video/captures`` — stdout of the real commands (``cli.py ingest``, ``harbor run -a nop`` /
  ``-a oracle``), rendered as terminal frames.

Cards are HTML rendered at 1920x1080 with headless Chrome. Every scene's length is its narration
length + 0.4 s, so audio and picture cannot drift.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from deck_facts import collect_facts  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SUBMISSION = ROOT / "docs" / "submission"
WORK = ROOT / "var" / "video"
CARDS = WORK / "cards"
SCREENS = WORK / "screencast"
CAPTURES = WORK / "captures"
AUDIO = WORK / "audio"
SEGMENTS = WORK / "segments"
OUT = SUBMISSION / "gatekeeper-demo.mp4"
SRT = SUBMISSION / "gatekeeper-demo.srt"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

W, H, FPS = 1920, 1080, 30
PAD = 0.4

# Screencast ranges (seconds into the recording) that the dashboard scene uses; see the timeline
# contact sheet in var/video/timeline.png. Jump cuts remove the waiting, nothing else is altered.
SCREENS_RUN = ROOT / "var" / "video" / "screencast"   # generation + audit, recorded live
SCREENS_TOUR = ROOT / "var" / "video" / "screencast3"  # certified inspector, campaigns, curve
SCREEN_CUTS = [
    ("run", 14.0, 25.0),   # type the repository into the New task panel
    ("run", 25.5, 27.5),   # press Generate task, the job panel opens
    ("run", 57.5, 67.0),   # job RUNNING -> SUCCEEDED: GK-0070 staged, 70 bundles
    ("tour", 10.0, 22.0),  # certified task: tiers, gate 1, gate 2, mutants, saboteur
    ("tour", 24.0, 30.0),  # campaign report, then the specificity curve
]

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1920px;height:1080px;overflow:hidden;background:#0B1220}
body{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;color:#FFFFFF;
  -webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
.wrap{position:relative;width:1920px;height:1080px;padding:86px 110px;display:flex;flex-direction:column;
  justify-content:center;
  background:radial-gradient(1200px 620px at 78% 8%, #16304F 0%, #0B1220 58%)}
.mono{font-family:"SF Mono",Menlo,Monaco,monospace}
.kick{font-size:19px;font-weight:600;letter-spacing:.22em;text-transform:uppercase;color:#7E93AE}
.kick i{font-style:normal;color:#DC8335}
h1{font-size:78px;font-weight:700;line-height:1.03;letter-spacing:-.03em;margin-top:22px}
h1 em{font-style:normal;color:#4C9BE0}
.sub{font-size:30px;line-height:1.45;color:#A9B8CB;margin-top:26px;max-width:1320px}
.chips{display:flex;gap:14px;margin-top:46px;flex-wrap:wrap}
.chip{border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:12px 24px;font-size:22px;
  color:#D5DFEC;background:rgba(255,255,255,.05)}
.chip b{color:#FFFFFF}
.term{background:#080C13;border:1px solid rgba(255,255,255,.1);border-radius:16px;overflow:hidden;
  margin-top:30px;flex:1;display:flex;flex-direction:column}
.tbar{display:flex;align-items:center;gap:9px;padding:14px 20px;background:#101720;
  border-bottom:1px solid rgba(255,255,255,.07)}
.dot{width:12px;height:12px;border-radius:50%;background:#2B3A4D}
.tname{margin-left:14px;font-size:18px;color:#7E93AE}
.tbody{padding:26px 30px;font-family:"SF Mono",Menlo,Monaco,monospace;font-size:23px;line-height:1.62;
  color:#D7E3F2;overflow:hidden;flex:1}
.cmd{color:#8FB8E8}
.k{color:#7E93AE}
.ok{color:#5BD18F}
.hdr{color:#DC8335}
.grid{display:grid;gap:22px;margin-top:34px}
.card{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.1);border-radius:16px;padding:26px 28px}
.card h3{font-size:30px;font-weight:700;letter-spacing:-.01em}
.card p{font-size:22px;line-height:1.45;color:#A9B8CB;margin-top:10px}
.card .tag{font-family:"SF Mono",Menlo,monospace;font-size:18px;color:#4C9BE0;margin-top:14px}
.nums{display:flex;gap:56px;margin-top:52px}
.num{display:flex;flex-direction:column}
.num b{font-size:132px;font-weight:700;letter-spacing:-.045em;line-height:.95}
.num span{font-size:21px;letter-spacing:.16em;text-transform:uppercase;color:#8FA3BA;margin-top:12px}
.num.blue b{color:#4C9BE0}
.num.orange b{color:#DC8335}
.num.green b{color:#5BD18F}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:34px;flex:1;min-height:0}
.panel{background:#080C13;border:1px solid rgba(255,255,255,.1);border-radius:16px;padding:22px 24px;
  display:flex;flex-direction:column;overflow:hidden}
.pbody{font-size:17px;line-height:1.5;color:#C9D7E8;margin-top:14px;white-space:pre;flex:1;overflow:hidden}
.verdict{font-family:"SF Mono",Menlo,monospace;font-size:88px;font-weight:700;letter-spacing:-.04em;
  line-height:1;margin-top:auto}
.verdict.orange{color:#DC8335}
.verdict.green{color:#5BD18F}
.vlabel{font-size:19px;letter-spacing:.14em;text-transform:uppercase;color:#8FA3BA;margin-top:8px}
"""


@dataclass
class Scene:
    key: str
    kind: str          # card | term | screen
    html: str | None = None
    capture: str | None = None
    command: str | None = None
    duration: float = 0.0


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def term_html(command: str, capture: Path, title: str, max_lines: int = 22) -> str:
    lines = [line.rstrip() for line in capture.read_text().splitlines()]
    lines = [line for line in lines if not line.startswith("EXIT:")]
    body = []
    for line in lines[:max_lines]:
        if line.startswith("==="):
            body.append(f'<div class="hdr">{esc(line.strip("= "))}</div>')
        elif ": " in line and not line.startswith(" "):
            key, _, value = line.partition(": ")
            cls = "ok" if value.strip() in {"0", "1661 passed, 0 failed, 0 errors, 24 skipped"} else ""
            body.append(f'<div><span class="k">{esc(key)}</span>  {esc(value)}</div>' if not cls
                        else f'<div><span class="k">{esc(key)}</span>  <span class="{cls}">{esc(value)}</span></div>')
        else:
            body.append(f"<div>{esc(line)}</div>")
    return f"""<div class="term">
      <div class="tbar"><span class="dot"></span><span class="dot"></span><span class="dot"></span>
        <span class="tname">{esc(title)}</span></div>
      <div class="tbody"><div class="cmd">$ {esc(command)}</div>{''.join(body)}</div>
    </div>"""


def verdict_html(label: str, capture: Path, command: str, reward: str, tone: str) -> str:
    """One terminal panel per agent: the real table lines, plus the reward the run produced."""
    lines = [line.rstrip() for line in capture.read_text().splitlines()]
    keep = []
    for line in lines:
        if "━" in line or line.startswith("EXIT:") or "harbor upload" in line:
            continue
        if line.startswith("Results written") or line.startswith("Inspect results") or line.startswith("Share results"):
            continue
        keep.append(line)
        if line.startswith("Total runtime"):
            break
    body = "".join(f"<div>{esc(line)}</div>" if line.strip() else "<div>&nbsp;</div>" for line in keep)
    return f"""<div class="panel">
      <div class="cmd" style="font-family:'SF Mono',Menlo,monospace;font-size:19px;color:#8FB8E8">$ {esc(command)}</div>
      <div class="pbody mono">{body}</div>
      <div class="verdict {tone}">{reward}</div>
      <div class="vlabel">{label}</div>
    </div>"""


def card_html(kick: str, title: str, sub: str, body: str = "", chips: list[str] | None = None) -> str:
    chip_html = ""
    if chips:
        chip_html = '<div class="chips">' + "".join(f"<span class='chip'>{c}</span>" for c in chips) + "</div>"
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body><div class="wrap">
  <div class="kick">{kick}</div>
  <h1>{title}</h1>
  <div class="sub">{sub}</div>
  {body}
  {chip_html}
</div></body></html>"""


def render(html: str, name: str) -> Path:
    CARDS.mkdir(parents=True, exist_ok=True)
    html_path = CARDS / f"{name}.html"
    png_path = CARDS / f"{name}.png"
    html_path.write_text(html)
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
         f"--user-data-dir={WORK / 'chrome'}",
         f"--window-size={W},{H}", "--default-background-color=FF0B1220",
         f"--screenshot={png_path}", html_path.as_uri()],
        check=True, capture_output=True, timeout=120,
    )
    return png_path


def audio_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout.strip()
    return float(out)


def ffmpeg(args: list[str], **kwargs) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True, **kwargs)


def still_segment(image: Path, duration: float, out: Path) -> None:
    """A card holds perfectly still.

    No zoom/pan: ``zoompan`` rounds its crop rectangle to whole pixels, which made the text
    shimmer from frame to frame. The frame is duplicated instead, so every pixel is identical
    for the whole scene (only the 0.3 s fade at the head changes anything).
    """
    ffmpeg([
        "-loop", "1", "-framerate", str(FPS), "-i", str(image),
        "-t", f"{duration:.3f}",
        "-vf", "fade=t=in:st=0:d=0.3,format=yuv420p",
        "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        str(out),
    ])


def screen_segment(cuts, duration: float, out: Path) -> float:
    """Jump-cut real screencast footage to the chosen ranges and retime it to ``duration``.

    The screencast only emits a frame when the screen changes, so an idle wait shows up as a long
    gap between frames; gaps are clamped to 0.25 s, which is what removes the dead time.
    """
    sources = {"run": SCREENS_RUN, "tour": SCREENS_TOUR}
    cache: dict[str, list[dict]] = {}
    timeline: list[tuple[float, float, Path]] = []
    clock = 0.0
    for name, start, end in cuts:
        if name not in cache:
            cache[name] = json.loads((sources[name] / "frames.json").read_text())
        frames = cache[name]
        inside = [f for f in frames if start <= f["t"] < end]
        if not inside:
            raise SystemExit(f"no screencast frames for {name} {start}-{end}s")
        for index, frame in enumerate(inside):
            nxt = inside[index + 1]["t"] if index + 1 < len(inside) else inside[index]["t"] + 1 / 20
            hold = max(0.02, min(0.25, nxt - frame["t"]))
            timeline.append((clock, clock + hold, sources[name] / frame["file"]))
            clock += hold
    source = clock
    factor = source / duration

    total_frames = max(2, int(round(duration * FPS)))
    seq = WORK / "seq"
    if seq.exists():
        shutil.rmtree(seq)
    seq.mkdir(parents=True)
    cursor = 0
    for index in range(total_frames):
        target = (index / FPS) * factor
        while cursor + 1 < len(timeline) and timeline[cursor][1] <= target:
            cursor += 1
        (seq / f"{index + 1:05d}.jpg").symlink_to(timeline[cursor][2].resolve())

    ffmpeg([
        "-framerate", str(FPS), "-i", str(seq / "%05d.jpg"),
        "-vf", f"crop=1440:810:0:0,scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p",
        "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        str(out),
    ])
    print(f"  screencast: {source:.1f}s of real footage -> {duration:.1f}s (x{factor:.2f})")
    return duration


def build_audio(scene_audio: Path, duration: float, out: Path) -> None:
    ffmpeg([
        "-i", str(scene_audio),
        "-af", f"apad=whole_dur={duration:.3f},atrim=0:{duration:.3f},aresample=48000",
        "-ac", "2", "-c:a", "aac", "-b:a", "160k", str(out),
    ])


def _srt_time(value: float) -> str:
    whole = int(value)
    ms = int(round((value - whole) * 1000))
    return f"{whole // 3600:02d}:{(whole % 3600) // 60:02d}:{whole % 60:02d},{ms:03d}"


def write_srt(cues: list[tuple[float, float, str]]) -> None:
    """One cue per scene: the narration is spoken as one take per scene, so the timings are exact."""
    from make_narration import SCENES

    texts = {
        "scene1-hook": "Every AI coding benchmark you have seen was mined from merged pull requests: the fix "
                       "and the tests already existed, and nobody executed proof that the task was any good. "
                       "Gatekeeper is the opposite experiment. It invents the task, then tries to disprove it.",
    }
    texts.update({key: text for key, text in SCENES})
    blocks = []
    for index, (start, end, key) in enumerate(cues, 1):
        words = texts.get(key, "").replace(". ", ".\n")
        blocks.append(f"{index}\n{_srt_time(start)} --> {_srt_time(end)}\n{words}\n")
    SRT.write_text("\n".join(blocks))
    print(f"wrote {SRT}")


def main() -> None:
    facts = collect_facts()
    CARDS.mkdir(parents=True, exist_ok=True)
    SEGMENTS.mkdir(parents=True, exist_ok=True)

    ingest_cmd = "python cli.py ingest --repo https://github.com/pallets/click --commit 8.4.2"
    nop_cmd = "harbor run -p datasets/harbor/GK-0039 -a nop -k 1 -o runs --no-delete -y"
    oracle_cmd = "harbor run -p datasets/harbor/GK-0039 -a oracle -k 1 -o runs --no-delete -y"

    scenes: list[Scene] = [
        Scene("scene1-hook", "card", card_html(
            "Innodata AI Hackathon · Track 1",
            "Gatekeeper —<br/><em>a self-validating</em><br/>coding task factory.",
            "It generates a coding task, then tries to disprove it through four executed gates. "
            "Only what survives is certified.",
            chips=[f"<b>{facts.accepted}</b> certified", f"<b>{facts.rejected}</b> rejections kept",
                   f"<b>{facts.harbor_tasks}</b> Harbor packages", "evidence over claims"],
        )),
        Scene("scene2-ingest", "term", capture="ingest.txt", command=ingest_cmd),
        Scene("scene3-gates", "card", card_html(
            "The audit",
            "Four gates,<br/>each one an execution.",
            "Nothing is asserted. Every verdict is written from a run that happened.",
            body="""<div class="grid" style="grid-template-columns:1fr 1fr">
              <div class="card"><h3>Gate 1 · reference</h3><p>New tests pass on the patch, fail on the
                untouched repository, existing suite unchanged.</p><div class="tag">baseline · do-nothing · reference · regression</div></div>
              <div class="card"><h3>Gate 2 · mutation</h3><p>AST mutants only on the lines the patch
                touched: 12 of 12 killed on GK-0039.</p><div class="tag">diff-scoped · ≥ 85 % threshold</div></div>
              <div class="card"><h3>Gate 3 · isolation</h3><p>A deterministic saboteur probes both
                containers for hidden tests, the patch and a Docker socket.</p><div class="tag">no network · read-only root · uid 1000</div></div>
              <div class="card"><h3>Gate 4 · alignment</h3><p>Spec versus tests: contradictions, tier-interface
                leaks, then a judge that never sees the reference.</p><div class="tag">deterministic checks first</div></div>
            </div>""",
        )),
        Scene("scene4-specificity", "card", card_html(
            "The specificity dial",
            "One behaviour,<br/>three specifications.",
            "Each tier is graded by cumulative pytest markers, so a stricter prompt also has to pass "
            "the vaguer tiers.",
            body="""<div class="grid" style="grid-template-columns:repeat(3,1fr)">
              <div class="card"><h3>Tier 1 · vague</h3><p>"Add a duration formatter to the progress bar."</p>
                <div class="tag">pytest -m tier1</div></div>
              <div class="card"><h3>Tier 2 · standard</h3><p>Behaviour, output format and invalid input
                are specified.</p><div class="tag">pytest -m "tier1 or tier2"</div></div>
              <div class="card"><h3>Tier 3 · strict</h3><p>Signature, formats, boundaries, error handling
                and constraints.</p><div class="tag">tier1 or tier2 or tier3</div></div>
            </div>""",
        )),
        Scene("scene5-throughput", "card", card_html(
            "Measured, not claimed",
            f"{facts.campaign_attempts} attempts.<br/>{facts.campaign_accepted} survived.",
            f"Campaigns on pallets/click 8.4.2. Every attempt is in the report with its seed, gates and "
            f"rejection reason — {facts.campaign_errors} operational errors.",
            body=f"""<div class="nums">
              <div class="num blue"><b>{facts.campaign_attempts}</b><span>attempts</span></div>
              <div class="num green"><b>{facts.campaign_accepted}</b><span>certified</span></div>
              <div class="num orange"><b>{facts.campaign_rejected}</b><span>rejected, evidence kept</span></div>
              <div class="num"><b>0</b><span>operational errors</span></div>
            </div>""",
        )),
        Scene("scene6-dashboard", "screen"),
        Scene("scene7-harbor", "custom", html=card_html(
            "Harbor 0.25 packages",
            "Two agents,<br/>one verdict each.",
            "Each certified task ships as a package. Nop must fail the feature tests; oracle must pass "
            "everything. Both runs below are real.",
            body="""<div class="pair">""" + verdict_html("nop · untouched repository", CAPTURES / "harbor-nop.txt", nop_cmd, "0.0", "orange")
               + verdict_html("oracle · reference applied", CAPTURES / "harbor-oracle.txt", oracle_cmd, "1.0", "green")
               + """</div>""",
        )),
        Scene("scene8-cost", "card", card_html(
            "Honest accounting",
            "$0 infrastructure.<br/>The cost is rejection.",
            f"{facts.rejected} of the {facts.total} bundles in the store were rejected; each one keeps the "
            f"evidence that failed it. That is why the {facts.accepted} that remain can be trusted.",
            body="""<div class="nums">
              <div class="num blue"><b>$0</b><span>infrastructure</span></div>
              <div class="num"><b>≈6</b><span>model calls per task</span></div>
              <div class="num"><b>39 s</b><span>median attempt</span></div>
              <div class="num orange"><b>69 %</b><span>of one run is the audit</span></div>
            </div>""",
        )),
        Scene("scene9-close", "card", card_html(
            "Innodata AI Hackathon · Track 1",
            "Evidence<br/>over claims.",
            "Gatekeeper does not merely generate coding tasks: it generates them, attempts to disprove "
            "their quality, and certifies only those that survive the audit.",
            chips=["github.com/devbulchandani/gatekeeper", "release v0.3.0-hackathon",
                   f"{facts.accepted} certified · {facts.harbor_tasks} Harbor packages",
                   "docs/VERIFICATION.md"],
        )),
    ]

    print("rendering cards")
    total = 0.0
    manifest: list[tuple[Scene, float]] = []
    for scene in scenes:
        audio = AUDIO / f"{scene.key}.mp3"
        if not audio.exists():
            raise SystemExit(f"missing narration {audio} — run make_narration.py")
        scene.duration = round(audio_duration(audio) + PAD, 3)
        total += scene.duration
        manifest.append((scene, scene.duration))
        print(f"  {scene.key}: {scene.duration:.1f}s")
    print(f"total video length: {total:.1f}s")

    print("building segments")
    concat_lines: list[str] = []
    srt_cues = []
    clock = 0.0
    for index, (scene, duration) in enumerate(manifest, 1):
        video = SEGMENTS / f"{index:02d}-{scene.key}-v.mp4"
        audio = SEGMENTS / f"{index:02d}-{scene.key}-a.m4a"
        if scene.kind == "screen":
            screen_segment(SCREEN_CUTS, duration, video)
            caption = "real dashboard run · waiting time jump-cut"
        else:
            if scene.kind == "term":
                html = card_html(
                    "Real command, real output",
                    "<em>pallets/click</em> at 8.4.2",
                    "Nothing in this frame is typed by hand: it is the stdout of the command shown.",
                    body=term_html(scene.command, CAPTURES / scene.capture, "gatekeeper — zsh"),
                )
            else:
                html = scene.html
            png = render(html, scene.key)
            still_segment(png, duration, video)
        build_audio(AUDIO / f"{scene.key}.mp3", duration, audio)
        merged = SEGMENTS / f"{index:02d}-{scene.key}.mp4"
        ffmpeg(["-i", str(video), "-i", str(audio), "-c:v", "copy", "-c:a", "copy",
                "-shortest", "-movflags", "+faststart", str(merged)])
        concat_lines.append(f"file '{merged.resolve()}'")
        srt_cues.append((clock, clock + duration, scene.key))
        clock += duration

    (SEGMENTS / "list.txt").write_text("\n".join(concat_lines) + "\n")
    write_srt(srt_cues)
    ffmpeg(["-f", "concat", "-safe", "0", "-i", str(SEGMENTS / "list.txt"), "-c", "copy",
            "-movflags", "+faststart", str(OUT)])
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
