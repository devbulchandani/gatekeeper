"""Build the submission deck: organizer PPTX baseline -> infographic bodies -> PPTX + PDF.

    ./.venv/bin/python docs/submission/build_deck.py            # bodies, pptx, pdf, qa renders
    ./.venv/bin/python docs/submission/build_deck.py --bodies   # only re-render the body PNGs

Why a hybrid build:

* The organizer's template is kept byte-for-byte except for the slide bodies: master,
  backgrounds, header pictures, gradient stripes and slide count all come from it.
* Each content slide's body is an HTML/CSS infographic rendered at 200 dpi
  (1864 x 772 px == 9.32 x 3.86 in) and placed at the body rectangle, so the chrome stays
  visible and the body is dense but crisp.
* The PDF is a real export of the finished PPTX (Keynote, scripted), not a second layout.

All figures come from ``deck_content.collect_facts()``, which reads ``datasets/``.
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))

from deck_content import SLIDES, html_for  # noqa: E402
from deck_facts import collect_facts  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SUBMISSION = ROOT / "docs" / "submission"
TEMPLATE = SUBMISSION / "template" / "innodata-idea-submission.pptx"
OUT_PPTX = SUBMISSION / "gatekeeper-deck.pptx"
OUT_PDF = SUBMISSION / "gatekeeper-deck.pdf"
WORK = ROOT / "var" / "deck"
ASSETS = ROOT / "docs" / "assets"

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

# Body rectangle on the slide (inches). The template's header band ends at 0.60 in and the
# stripe starts at 5.48 in; titles sit at 0.76-1.04 in, so the body runs 1.46 -> 5.32.
BODY_LEFT, BODY_TOP, BODY_W, BODY_H = 0.34, 1.46, 9.32, 3.86
BODY_PX = (1864, 772)  # 200 dpi

TITLE_COLOR = RGBColor(0x0F, 0x10, 0x16)
INK = RGBColor(0x0B, 0x12, 0x20)
SLATE = RGBColor(0x6B, 0x7A, 0x90)
BODY_TEXT = RGBColor(0x31, 0x44, 0x5C)
BLUE = RGBColor(0x17, 0x6E, 0xB8)
ORANGE = RGBColor(0xDC, 0x83, 0x35)
TITLE_FONT = "League Spartan Medium"


# ----------------------------------------------------------------------- rendering


def chrome_screenshot(html: Path, png: Path, size: tuple[int, int]) -> None:
    width, height = size
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--user-data-dir={WORK / 'chrome'}",
        f"--window-size={width},{height}",
        "--default-background-color=FFFFFFFF",
        f"--screenshot={png}",
        html.as_uri(),
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    actual = Image.open(png).size
    if actual != (width, height):
        raise SystemExit(f"{html.name}: expected {width}x{height}, got {actual}")


MEASURE_JS = """
<script>
window.addEventListener('load', () => {
  let max = 0, worst = '';
  for (const el of document.querySelectorAll('*')) {
    if (['HTML','BODY'].includes(el.tagName) || el.classList.contains('wrap')) continue;
    const r = el.getBoundingClientRect();
    if (r.height && r.width && r.bottom > max) { max = r.bottom; worst = el.className || el.tagName; }
  }
  const main = document.querySelector('.main');
  const clipped = main ? main.scrollHeight - main.clientHeight : 0;
  const f = document.querySelector('footer');
  const fb = f ? f.getBoundingClientRect().bottom : 0;
  const m = document.createElement('div');
  m.id = '__metrics';
  m.textContent = 'METRICS' + JSON.stringify({maxBottom: Math.round(max), footerBottom: Math.round(fb),
    clipped: Math.round(clipped), worst: String(worst).slice(0, 46)});
  document.body.appendChild(m);
});
</script>
"""


def measure(html: Path) -> dict:
    """Real layout measurement: the deepest element bottom, so overflow is caught numerically."""
    text = html.read_text()
    probe = html.with_suffix(".measure.html")
    probe.write_text(text.replace("</body>", MEASURE_JS + "</body>"))
    cmd = [
        CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
        f"--user-data-dir={WORK / 'chrome'}",
        "--window-size=1864,772",
        "--virtual-time-budget=3000",
        "--dump-dom",
        probe.as_uri(),
    ]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=120).stdout
    marker = out.find("METRICS{")
    if marker < 0:
        raise SystemExit(f"{html.name}: measurement did not run")
    body = out[marker + len("METRICS"):]
    depth, end = 0, 0
    for index, char in enumerate(body):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                end = index + 1
                break
    return json.loads(body[:end])


def render_bodies(facts) -> dict[int, Path]:
    WORK.mkdir(parents=True, exist_ok=True)
    href = (ROOT / "docs").as_uri() + "/"
    out: dict[int, Path] = {}
    for number in SLIDES:
        html_path = WORK / f"body{number:02d}.html"
        png_path = WORK / f"body{number:02d}.png"
        html_path.write_text(html_for(number, facts, href))
        chrome_screenshot(html_path, png_path, BODY_PX)
        metrics = measure(html_path)
        over = metrics["clipped"] > 2 or metrics["footerBottom"] > BODY_PX[1] - 6
        flag = "  <-- OVERFLOW" if over else ""
        print(f"  body{number:02d}: clipped {metrics['clipped']:>3} px, content bottom "
              f"{metrics['maxBottom']:>4} px, deepest {metrics['worst']}{flag}")
        out[number] = png_path
    return out


BADGE_PX = (1864, 104)


def render_cover_badge(facts) -> Path:
    """Cover badge strip (kicker + product line + chips) above the three template fields."""
    WORK.mkdir(parents=True, exist_ok=True)
    # Chrome renders blank below a minimum window height, so shoot taller and crop.
    size = (BADGE_PX[0], 240)
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1864px;height:104px;background:#fff;overflow:hidden}}
body{{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif;color:#0B1220;-webkit-font-smoothing:antialiased}}
.row{{display:flex;justify-content:space-between;align-items:flex-end;height:104px;
  border-bottom:1px solid #E2E8F1;padding-bottom:9px}}
.kick{{font-size:14px;font-weight:600;letter-spacing:.2em;text-transform:uppercase;color:#176EB8}}
.line{{font-size:25px;font-weight:700;letter-spacing:-.015em;margin-top:6px}}
.line em{{font-style:normal;color:#176EB8}}
.chips{{display:flex;gap:9px}}
.chip{{border:1px solid #D9E2EE;border-radius:999px;padding:5px 13px;font-size:16px;color:#31445C;white-space:nowrap}}
.chip b{{color:#176EB8}}
</style></head><body><div class="row">
  <div><div class="kick">Track 1 · coding task factory</div>
    <div class="line"><em>Gatekeeper</em> — a self-validating coding task factory</div></div>
  <div class="chips">
    <span class="chip"><b>4</b> executed gates</span>
    <span class="chip"><b>{facts.harbor_tasks}</b> Harbor tasks</span>
    <span class="chip">nop <b>0.0</b> / oracle <b>1.0</b></span>
  </div>
</div></body></html>"""
    html_path = WORK / "cover-badge.html"
    png_path = WORK / "cover-badge.png"
    html_path.write_text(html)
    chrome_screenshot(html_path, png_path, size)
    Image.open(png_path).crop((0, 0, BADGE_PX[0], BADGE_PX[1])).save(png_path)
    return png_path


# --------------------------------------------------------------------------- pptx


def _set_run(run, *, size: float, color: RGBColor, bold: bool = False, font: str = TITLE_FONT) -> None:
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def _fill_field(
    box, label: str, value: str, value_size: float, value_color: RGBColor,
    label_size: float = 11.5, bold: bool = True,
) -> None:
    """One cover field: the template label, then the value, on a single line."""
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = Emu(91425)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    para = tf.paragraphs[0]
    para.alignment = PP_ALIGN.LEFT
    para.line_spacing = 1.0
    for existing in list(para.runs):
        existing._r.getparent().remove(existing._r)
    label_run = para.add_run()
    label_run.text = label + "  "
    _set_run(label_run, size=label_size, color=BLUE, bold=False)
    # letter-spaced caps, like the section kickers in the bodies
    label_run.font._element.set("spc", "120")
    value_run = para.add_run()
    value_run.text = value
    _set_run(value_run, size=value_size, color=value_color, bold=bold)


def build_pptx(facts, bodies: dict[int, Path], badge: Path) -> None:
    prs = Presentation(str(TEMPLATE))

    # --- slide 1 (cover): keep picture + the three template fields, fill them in.
    cover = prs.slides[0]
    fields = {
        "Google Shape;56;p14": ("Team Name :", "Gatekeeper", 26.0, BLUE, True),
        "Google Shape;59;p14": ("Team Leader Name :", "Dev Bulchandani", 21.0, INK, True),
        "Google Shape;57;p14": (
            "Problem Statement :",
            "Turn a pinned repository into realistic feature tasks, certify each through four executed "
            "gates, and ship a validated Harbor task package.",
            15.0,
            BODY_TEXT,
            False,
        ),
    }
    for shape in cover.shapes:
        if shape.name in fields:
            label, value, size, color, bold = fields[shape.name]
            _fill_field(shape, label, value, size, color, bold=bold)
            if shape.name == "Google Shape;57;p14":
                shape.height = Inches(0.78)

    cover.shapes.add_picture(
        str(badge), Inches(BODY_LEFT), Inches(2.99), width=Inches(BODY_W), height=Inches(BADGE_PX[1] / 200)
    )

    # --- slides 2-10: title only, then the body infographic at the body rectangle.
    for index in range(1, len(prs.slides) - 1):  # 0-based: slides 2..10
        slide = prs.slides[index]
        number = index + 1
        title_text, title_left, title_top = None, None, None
        for shape in list(slide.shapes):
            if not shape.has_text_frame:
                continue
            paragraphs = [p for p in shape.text_frame.paragraphs if p.text.strip()]
            if not paragraphs:
                continue
            if title_text is None:
                # The template's first paragraph can hold the title and the instruction on
                # separate lines (a vertical tab / line break inside one paragraph): keep the title.
                first_line = paragraphs[0].text.split("\x0b")[0].split("\n")[0]
                title_text = " ".join(first_line.split())
                title_left, title_top = shape.left, shape.top
            slide.shapes._spTree.remove(shape._element)

        # The template title stays a live text box at its measured position and formatting.
        box = slide.shapes.add_textbox(title_left, title_top, Inches(BODY_W), Inches(0.42))
        tf = box.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.margin_left = Emu(91425)
        tf.margin_top = Emu(0)
        tf.margin_bottom = Emu(0)
        tf.vertical_anchor = MSO_ANCHOR.TOP
        para = tf.paragraphs[0]
        para.alignment = PP_ALIGN.LEFT
        run = para.add_run()
        run.text = title_text
        _set_run(run, size=18.0, color=TITLE_COLOR, bold=False)

        slide.shapes.add_picture(
            str(bodies[number]),
            Inches(BODY_LEFT),
            Inches(BODY_TOP),
            width=Inches(BODY_W),
            height=Inches(BODY_H),
        )

    prs.save(str(OUT_PPTX))


def _compact_media(pptx_in: Path, pptx_out: Path, max_mb: float) -> None:
    """Rewrite the embedded photos as JPEG so the Keynote PDF fits a portal size cap.

    The organizers' two hero photographs are 2048x1152 PNGs (5.4 MiB together) and dominate the
    exported PDF. They are opaque photos, so re-encoding at q92 is visually identical at slide
    size. The deck we ship as .pptx keeps the original media; only the PDF build uses this copy.
    """
    import zipfile

    photos = ("ppt/media/image2.png", "ppt/media/image3.png")
    with zipfile.ZipFile(pptx_in) as src:
        entries = {name: src.read(name) for name in src.namelist()}

    renamed: dict[str, str] = {}
    for name in photos:
        if name not in entries:
            continue
        image = Image.open(io.BytesIO(entries[name])).convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=92, optimize=True, progressive=True)
        new_name = name.replace(".png", ".jpg")
        entries[new_name] = buffer.getvalue()
        del entries[name]
        renamed[name] = new_name

    types = entries["[Content_Types].xml"].decode()
    if 'Extension="jpg"' not in types:
        types = types.replace('<Default Extension="png"', '<Default Extension="jpg" ContentType="image/jpeg"/><Default Extension="png"')
    entries["[Content_Types].xml"] = types.encode()

    for name in list(entries):
        if not name.endswith(".rels"):
            continue
        body = entries[name].decode()
        original = body
        for old, new in renamed.items():
            body = body.replace(old.split("ppt/")[-1], new.split("ppt/")[-1])
        if body != original:
            entries[name] = body.encode()

    with zipfile.ZipFile(pptx_out, "w", zipfile.ZIP_DEFLATED) as dst:
        for name, data in entries.items():
            dst.writestr(name, data)
    print(f"  compacted media -> {pptx_out.name} ({pptx_out.stat().st_size // 1024} KiB)")


def export_pdf(max_mb: float = 5.0) -> None:
    """Export the finished PPTX to PDF with Keynote, compressing photos if the cap requires it."""
    if OUT_PDF.exists():
        OUT_PDF.unlink()
    source = WORK / "gatekeeper-deck.pptx"
    target = WORK / "gatekeeper-deck.pdf"
    for stale in (source, target):
        if stale.exists():
            stale.unlink()
    _compact_media(OUT_PPTX, source, max_mb) if OUT_PPTX.stat().st_size > max_mb * 1024 * 1024 else shutil.copyfile(OUT_PPTX, source)
    subprocess.run(["open", "-a", "Keynote"], check=False, timeout=60)
    subprocess.run(["sleep", "3"], check=False)
    script = f"""
tell application "Keynote"
  set d to open POSIX file "{source}"
  delay 6
  export d to POSIX file "{target}" as PDF
  delay 2
  close d saving no
end tell
"""
    subprocess.run(["osascript", "-e", script], check=True, capture_output=True, timeout=240)
    if not target.exists():
        raise SystemExit("Keynote did not write the PDF export")
    shutil.copyfile(target, OUT_PDF)


def qa_pdf() -> list[Path]:
    """Render every page at 96 dpi for visual QA and report geometry."""
    out_dir = WORK / "pdf-pages"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    info = subprocess.run(["pdfinfo", str(OUT_PDF)], check=True, capture_output=True, text=True).stdout
    pages = next(line for line in info.splitlines() if line.startswith("Pages:"))
    size = next(line for line in info.splitlines() if line.startswith("Page size:"))
    print(f"pdfinfo: {pages.strip()} | {size.strip()}")
    subprocess.run(
        ["pdftoppm", "-r", "96", "-png", str(OUT_PDF), str(out_dir / "page")], check=True, capture_output=True
    )
    return sorted(out_dir.glob("page-*.png"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bodies", action="store_true", help="only re-render the body PNGs")
    parser.add_argument("--no-pdf", action="store_true", help="skip the Keynote PDF export")
    args = parser.parse_args()

    facts = collect_facts()
    print(
        f"facts: {facts.accepted} accepted / {facts.rejected} rejected / {facts.total} bundles · "
        f"campaign {facts.campaign_attempts}->{facts.campaign_accepted} · baseline {facts.baseline_passed} · "
        f"mutation {facts.mutation_min:g}-{facts.mutation_max:g}%"
    )
    bodies = render_bodies(facts)
    badge = render_cover_badge(facts)
    print(f"rendered {len(bodies)} bodies + cover badge under {WORK}")
    if args.bodies:
        return

    build_pptx(facts, bodies, badge)
    print(f"wrote {OUT_PPTX} ({OUT_PPTX.stat().st_size // 1024} KiB)")
    if args.no_pdf:
        return
    export_pdf()
    print(f"wrote {OUT_PDF} ({OUT_PDF.stat().st_size // 1024} KiB)")
    for page in qa_pdf():
        print("  ", page.name, Image.open(page).size)


if __name__ == "__main__":
    main()
