"""Render the submission deck to PDF with the evidence table filled from stored artifacts.

    python docs/submission/build_deck.py
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECK = ROOT / "docs" / "submission" / "deck.html"
PDF = ROOT / "docs" / "submission" / "gatekeeper-deck.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def click_tasks() -> list[dict]:
    rows = []
    for bundle in sorted((ROOT / "datasets" / "accepted").glob("GK-*")):
        task = json.loads((bundle / "task.json").read_text())
        if "pallets/click" not in task["repository"]["url"]:
            continue
        # Only packages that were exported and validated are part of the submission set.
        if not (ROOT / "datasets" / "harbor" / bundle.name).is_dir():
            continue
        audit = json.loads((bundle / "audit.json").read_text())
        nop = ROOT / "datasets" / "harbor-runs" / bundle.name / "nop" / "verifier" / "result.json"
        oracle = ROOT / "datasets" / "harbor-runs" / bundle.name / "oracle" / "verifier" / "result.json"
        rows.append(
            {
                "id": bundle.name,
                "title": task["title"],
                "mutation": audit["gates"]["gate2_mutation"]["mutation_score"],
                "killed": audit["gates"]["gate2_mutation"]["killed_mutants"],
                "valid": audit["gates"]["gate2_mutation"]["valid_mutants"],
                "nop": json.loads(nop.read_text())["reward"] if nop.exists() else None,
                "oracle": json.loads(oracle.read_text())["reward"] if oracle.exists() else None,
            }
        )
    return rows


def main() -> None:
    rows = click_tasks()
    html_rows = []
    for row in rows:
        nop = "—" if row["nop"] is None else f"{row['nop']:.1f}"
        oracle = "—" if row["oracle"] is None else f"{row['oracle']:.1f}"
        html_rows.append(
            f'<tr><td class="mono">{row["id"]}</td><td>{row["title"]}</td>'
            f'<td class="num">{row["mutation"]:.0f} % ({row["killed"]}/{row["valid"]})</td>'
            f'<td class="num">{nop}</td><td class="num">{oracle}</td></tr>'
        )
    table = "\n".join(html_rows) or '<tr><td colspan="5">no packages yet</td></tr>'

    html = DECK.read_text()
    html = re.sub(
        r'<tbody id="evidence-rows">.*?</tbody>',
        f'<tbody id="evidence-rows">\n{table}\n      </tbody>',
        html,
        flags=re.S,
    )
    html = re.sub(
        r'<span class="chip pass">\d+ packages</span>',
        f'<span class="chip pass">{len(rows)} packages</span>',
        html,
    )
    DECK.write_text(html)

    subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--user-data-dir=/tmp/chrome-deck",
            "--no-pdf-header-footer",
            f"--print-to-pdf={PDF}",
            f"file://{DECK}",
        ],
        check=True,
        capture_output=True,
        timeout=120,
    )
    print(f"wrote {PDF} ({PDF.stat().st_size // 1024} KiB, {len(rows)} task rows)")


if __name__ == "__main__":
    main()
