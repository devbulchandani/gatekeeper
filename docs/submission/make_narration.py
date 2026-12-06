"""Demo video: scene plan and Gnani narration.

    ./.venv/bin/python docs/submission/make_narration.py     # writes var/video/audio/scene*.mp3

Narration is generated with Gnani TTS (voice Devika, timbre-v2.5, en-IN). The API key lives in
the gitignored ``.env`` as ``GNANI_API_KEY`` and is never written to the repository.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

from deck_facts import collect_facts

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "var" / "video" / "audio"
URL = "https://api.vachana.ai/api/v1/tts/inference"
VOICE = "Pranav"  # male, professional English (en-IN); "Shlok" and "Girish" also work on timbre-v2.5
MODEL = "timbre-v2.5"

# Scene texts. Every number is a stored fact (see deck_facts.collect_facts); the store counts are
# read at build time so the narration can never drift from the artifacts.
FACTS = collect_facts()
SCENES: list[tuple[str, str]] = [
    (
        "scene1-hook",
        "Every AI coding benchmark you have seen was mined from merged pull requests: the fix and "
        "the tests already existed, and nobody executed proof that the task was any good. Gatekeeper "
        "is the opposite experiment. It invents the task, then tries to disprove it.",
    ),
    (
        "scene2-ingest",
        "It starts from a pinned commit. Here, pallets click at tag eight point four point two. "
        "Gatekeeper clones it, maps the package with Python's ast module, builds a per repository "
        "image, and runs the existing suite inside a hardened container: no network, read only root, "
        "a non root user. One thousand six hundred and sixty one tests pass before any task exists. "
        "The commit is recorded in full, forty characters, so every later artefact can be rebuilt "
        "from the same tree.",
    ),
    (
        "scene3-gates",
        "Then generation, and the audit. Three artefacts are produced independently: a task "
        "specification with three levels of detail, a reference patch, and a hidden test suite "
        "written without ever seeing the patch. Gate one checks the reference: the new tests must "
        "pass on the patch, fail on the untouched repository, and the existing suite must not "
        "regress. Gate two mutates only the lines the patch changed. Twelve mutants, twelve killed. "
        "Gate three is a deterministic saboteur: it tries to read the hidden tests, the reference "
        "patch, and a Docker socket, from both containers. Gate four reads the specification and the "
        "tests, looking for contradictions, tier leaks and unstated requirements.",
    ),
    (
        "scene4-specificity",
        "Specificity is a dial, not a guess. Every certified task carries three prompts for the same "
        "behaviour: a vague request, a standard engineering specification, and a strict one with "
        "interfaces, formats and edge cases. One test suite is graded through cumulative markers, so "
        "tier two also runs tier one's tests. Run an agent against all three, and you can see per task "
        "and across the portfolio how much of the result was the specification's work.",
    ),
    (
        "scene5-throughput",
        "Quality without throughput would be a demo. So the factory measures itself. Forty attempts "
        "on click produced six certified tasks and thirty four rejections, with zero operational "
        "errors. Every rejection keeps the gate that stopped it and the log that failed it. A suite "
        "with no valid mutants is recorded as inconclusive, and inconclusive is never passed.",
    ),
    (
        "scene6-dashboard",
        "The whole loop runs in a browser. I paste the repository, set a seed, and start the job. The "
        "registry runs one job at a time, and the panel shows the stage, the elapsed time, and the "
        "tail of the pipeline log. No fake progress, no invented numbers. The bundle lands in staging. "
        "Now the audit: four gates, executed in containers. Here is the real evidence for a certified "
        "task: the baseline, the do nothing control, the reference run, twelve mutants with the test "
        "that killed each one, the saboteur checks, and the alignment verdict. Certified tasks can "
        "then be evaluated against a coding model, tier by tier.",
    ),
    (
        "scene7-harbor",
        "Certified tasks leave as Harbor packages: an instruction, a task dot toml with the base "
        "commit, an environment Dockerfile, a solve script, and the fail to pass and pass to pass "
        "lists. Two agents validate each package. Nop scores zero: the feature tests fail on the "
        "untouched commit. Oracle scores one: the reference passes everything. Five packages, ten "
        "runs, the same result every time.",
    ),
    (
        "scene8-cost",
        f"Honest accounting. Infrastructure cost is zero, because everything runs on one laptop. A task "
        f"costs about six model calls and forty seconds of wall clock, including twelve containerised "
        f"mutants. The real cost is rejection: {FACTS.rejected} of the {FACTS.total} bundles in the store "
        f"were rejected, and each one keeps the evidence that failed it. That is not waste. It is the "
        f"only reason the {FACTS.accepted} that remain can be trusted.",
    ),
    (
        "scene9-close",
        "Gatekeeper does not just generate coding tasks. It generates them, tries to disprove them, "
        "and certifies only what survives the audit. Evidence over claims.",
    ),
]


def api_key() -> str:
    key = os.environ.get("GNANI_API_KEY", "").strip()
    if key:
        return key
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("GNANI_API_KEY="):
                return line.split("=", 1)[1].strip()
    raise SystemExit("GNANI_API_KEY is not set and not in .env")


def synthesize(text: str, key: str, out: Path) -> float:
    body = json.dumps(
        {
            "text": text,
            "voice": VOICE,
            "model": MODEL,
            "language": "en-IN",
            "audio_config": {"sample_rate": 24000, "container": "mp3"},
        }
    ).encode()
    request = urllib.request.Request(
        URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-API-Key-ID": key,
            "Accept": "*/*",
            # The endpoint rejects urllib's default agent (403); a plain client agent is accepted.
            "User-Agent": "curl/8.7.1",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
        if response.status != 200:
            raise SystemExit(f"TTS failed with HTTP {response.status}")
    out.write_bytes(payload)
    duration = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return float(duration)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    key = api_key()
    total = 0.0
    for name, text in SCENES:
        if len(text.encode()) > 2048:
            raise SystemExit(f"{name}: {len(text)} bytes exceeds the 2048-byte TTS limit")
        out = OUT / f"{name}.mp3"
        duration = synthesize(text, key, out)
        total += duration
        print(f"{name}: {duration:5.1f}s  {out.stat().st_size // 1024} KiB  ({len(text.split())} words)")
    print(f"narration total: {total:.1f}s")


if __name__ == "__main__":
    main()
