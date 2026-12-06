"""Record the running dashboard through the Chrome DevTools Protocol screencast.

    /tmp/harborvenv312/bin/python docs/submission/record_demo.py --out var/video/screencast --seconds 120

Frames arrive as ``Page.screencastFrame`` events (JPEG, base64) with their own timestamps; each is
acknowledged so the stream keeps flowing. The result is a real screen recording of the real UI —
no synthesized frames. Stop early by creating the ``--stop-file``.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import sys
import time
import urllib.request
from pathlib import Path

import websockets


def page_target(port: int, url_fragment: str) -> str:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10) as response:
        targets = json.load(response)
    pages = [t for t in targets if t.get("type") == "page" and url_fragment in t.get("url", "")]
    if not pages:
        pages = [t for t in targets if t.get("type") == "page"]
    if not pages:
        raise SystemExit("no page target found")
    return pages[0]["webSocketDebuggerUrl"]


async def record(ws_url: str, out: Path, seconds: float, stop_file: Path, quality: int, width: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob("*.jpg"):
        stale.unlink()
    stamps: list[dict] = []
    started = time.monotonic()
    counter = 0

    async with websockets.connect(ws_url, max_size=8 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
        await ws.send(
            json.dumps(
                {
                    "id": 2,
                    "method": "Page.startScreencast",
                    "params": {"format": "jpeg", "quality": quality, "maxWidth": width, "everyNthFrame": 1},
                }
            )
        )
        print(f"recording -> {out} for up to {seconds:.0f}s", flush=True)
        while True:
            if time.monotonic() - started > seconds or stop_file.exists():
                break
            try:
                message = json.loads(await asyncio.wait_for(ws.recv(), timeout=1.0))
            except asyncio.TimeoutError:
                continue
            if message.get("method") != "Page.screencastFrame":
                continue
            params = message["params"]
            data = base64.b64decode(params["data"])
            name = out / f"frame{counter:05d}.jpg"
            name.write_bytes(data)
            stamps.append(
                {
                    "file": name.name,
                    "t": round(time.monotonic() - started, 4),
                    "ts": params.get("metadata", {}).get("timestamp"),
                }
            )
            counter += 1
            await ws.send(
                json.dumps({"id": 1000 + counter, "method": "Page.screencastFrameAck",
                            "params": {"sessionId": params["sessionId"]}})
            )
        await ws.send(json.dumps({"id": 9999, "method": "Page.stopScreencast"}))

    (out / "frames.json").write_text(json.dumps(stamps, indent=1))
    duration = stamps[-1]["t"] if stamps else 0.0
    print(f"captured {len(stamps)} frames over {duration:.1f}s ({len(stamps) / max(duration, 1):.1f} fps)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9223)
    parser.add_argument("--url-fragment", default="127.0.0.1:8000")
    parser.add_argument("--out", default="var/video/screencast")
    parser.add_argument("--seconds", type=float, default=120.0)
    parser.add_argument("--quality", type=int, default=88)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--stop-file", default="var/video/stop")
    args = parser.parse_args()
    ws_url = page_target(args.port, args.url_fragment)
    out = Path(args.out)
    stop = Path(args.stop_file)
    if stop.exists():
        stop.unlink()
    try:
        asyncio.run(record(ws_url, out, args.seconds, stop, args.quality, args.width))
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
