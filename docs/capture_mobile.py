"""Recapture the phone screenshot of the dashboard.

The earlier capture came out clipped: headless Chrome laid the page out wider
than the window it then cropped to, so the cards ran off the right edge. This
script drives Chrome through the DevTools protocol instead and sets a real
mobile viewport with Emulation.setDeviceMetricsOverride, so the page itself
reflows to phone width before the picture is taken.

    python docs/capture_mobile.py [url]
"""
import base64
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "screenshots" / "mobile.png"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
URL = "https://elmerson.me/climate-trends-bigdata/#now"

WIDTH, HEIGHT, SCALE = 390, 1500, 2


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def ws_send(ws, msg_id, method, params=None):
    ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
    while True:
        reply = json.loads(ws.recv())
        if reply.get("id") == msg_id:
            if "error" in reply:
                raise RuntimeError(f"{method}: {reply['error']}")
            return reply.get("result", {})


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else URL
    try:
        from websocket import create_connection      # websocket-client
    except ImportError:
        raise SystemExit("pip install websocket-client")

    port = free_port()
    profile = tempfile.mkdtemp(prefix="chrome-shot-")
    proc = subprocess.Popen([
        str(CHROME), "--headless=new", f"--remote-debugging-port={port}",
        f"--user-data-dir={profile}", "--hide-scrollbars",
        "--no-first-run", "--no-default-browser-check", "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        for _ in range(60):
            try:
                tabs = json.loads(urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/json").read())
                break
            except Exception:
                time.sleep(0.5)
        else:
            raise SystemExit("Chrome did not start")

        target = next(t for t in tabs if t["type"] == "page")
        ws = create_connection(target["webSocketDebuggerUrl"], timeout=60)

        ws_send(ws, 1, "Emulation.setDeviceMetricsOverride", {
            "width": WIDTH, "height": HEIGHT, "deviceScaleFactor": SCALE,
            "mobile": True,
        })
        ws_send(ws, 2, "Emulation.setTouchEmulationEnabled", {"enabled": True})
        ws_send(ws, 3, "Page.enable")
        ws_send(ws, 4, "Page.navigate", {"url": url})
        time.sleep(12)          # let the live weather request come back
        shot = ws_send(ws, 5, "Page.captureScreenshot",
                       {"format": "png", "captureBeyondViewport": True})
        OUT.write_bytes(base64.b64decode(shot["data"]))
        # The whole page is about 5,000 CSS pixels tall on a phone, which is
        # far too long to place in a report, so keep the first screenful and a
        # half - enough to show the tab strip and the single-column cards.
        from PIL import Image
        with Image.open(OUT) as im:
            im.crop((0, 0, im.width, min(im.height, 1250 * SCALE))).save(OUT)
        print(f"wrote {OUT}  ({OUT.stat().st_size / 1024:.0f} KB)")
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
