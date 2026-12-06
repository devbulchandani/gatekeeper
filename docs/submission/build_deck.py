"""Render the submission deck to PDF (11 slides, 13.33x7.5in).

    python docs/submission/build_deck.py
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECK = ROOT / "docs" / "submission" / "deck.html"
PDF = ROOT / "docs" / "submission" / "gatekeeper-deck.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def main() -> None:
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
    print(f"wrote {PDF} ({PDF.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
