# Submission form — ready-to-paste text

Portal limits: Prototype Brief and Technology Stack are 1024 characters each; the deck must be a
PDF under 5 MB. All three values below were measured (`len()`), not estimated.

## Prototype Brief (1019/1024 characters)

```
Gatekeeper is a self-validating coding task factory. It pins a commit (pallets/click 8.4.2, full SHA) and generates three artefacts: a specification in three specificity tiers, an independent reference patch, and a pytest suite written without ever seeing that patch. Four executed gates then try to disprove the result: G1 baseline, do-nothing control, reference run and no regressions; G2 diff-scoped AST mutation at >=85% killed; G3 a Docker saboteur probing both containers (hidden tests absent, network off, read-only root); G4 deterministic contradiction and tier-leak checks, then an LLM judge that never sees the reference. Inconclusive is never passed - a failed or missing run rejects the bundle and keeps its logs. Throughput is measured, not claimed: 40 attempts on click gave 6 certified tasks, 34 rejections and 0 operational errors; 9 certified bundles are stored. Certified tasks export as Harbor 0.25 packages, validated nop=0.0 / oracle=1.0 on 5 of 5, and a React dashboard runs the loop in a browser.
```

## Technology Stack (752/1024 characters)

```
Python 3.11, Pydantic v2, FastAPI + Uvicorn, Docker hardened containers (non-root uid 1000, --network none, read-only root, caps dropped), pytest 8 + pytest-json-report, a custom diff-scoped AST mutation engine on Python's ast module, Harbor 0.25 for task packages and nop/oracle validation, Gemini 2.5 Flash behind one unified LLM client (bounded retries, model fallback, key redaction), React 18 + Vite + TypeScript + Tailwind + Recharts, GitHub Actions CI. The filesystem is the source of truth: JSON artifacts, no Postgres, no Redis, no Celery, no ORM, one process. Declared tooling: the pipeline itself calls only the model API; an AI coding agent (DeepSeek) was used during development under the author's direction and is not part of the runtime.
```

## Links

- GitHub public repository: https://github.com/devbulchandani/gatekeeper
- Demo video: https://github.com/devbulchandani/gatekeeper/releases/download/v0.3.0-hackathon/gatekeeper-demo.mp4
- Solution deck (PDF, 2.8 MB — under the 5 MB cap):
  https://github.com/devbulchandani/gatekeeper/releases/download/v0.3.0-hackathon/gatekeeper-deck.pdf
- Solution deck (PPTX, organizer template — for the release/repo, not the portal):
  https://github.com/devbulchandani/gatekeeper/releases/download/v0.3.0-hackathon/gatekeeper-deck.pptx

## Uploading the deck

Attach `docs/submission/gatekeeper-deck.pdf` (11 pages, 10 x 5.625 in, 2.8 MB). If the portal
complains about the size, rebuild it with
`./.venv/bin/python docs/submission/build_deck.py` — the PDF export re-encodes the two hero
photographs at JPEG q92, which is what keeps it under the cap without touching the PPTX.

## Deck and video, in one line each

- `gatekeeper-deck.pptx` — 11 slides on the organizer's baseline (same master, header picture and
  blue->orange stripe; section titles stay live text). Bodies are HTML infographics rendered at
  200 dpi.
- `gatekeeper-deck.pdf` — Keynote export of that build, 11 pages at 720 x 405 pt.
- `gatekeeper-demo.mp4` — 3:31, 1920x1080, male Gnani voiceover over a real CDP screencast of the
  dashboard and the stdout of real commands (`cli.py ingest`, `harbor run -a nop`, `-a oracle`).
  Subtitles: `gatekeeper-demo.srt`.

Every number in both artefacts is read from `datasets/` at build time (`deck_facts.collect_facts`),
so they cannot drift from the stored evidence.
