#!/usr/bin/env python3
"""Render windy.html as 800x480 JPG forecast frames for the ESP32 display.

Output: frames/rain_0.jpg ... rain_7.jpg and frames/frames.json
"""
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

FRAMES = 8            # one frame per 3 hours: 8 = 24 h
STEP_MS = 3 * 3600 * 1000
JPG_QUALITY = 80
WIND_MS = 1500        # let the wind streaks build up before each shot
ROOT = Path(__file__).parent
OUT = ROOT / "frames"

READY = """() => window.W && W.store && W.broadcast
    && W.store.get('calendar') && W.store.get('calendar').timestamps
    && document.querySelector('.main-timecode .box')"""

# Move the forecast time and wait until Windy says the map is redrawn.
SET_TIME = """ts => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('Windy redraw timed out')), 25000);
    W.broadcast.once('redrawFinished', () => { clearTimeout(timer); resolve(); });
    W.store.set('timestamp', ts);
})"""


def main():
    shots = []
    with sync_playwright() as p:
        # BROWSER_CHANNEL=chrome uses an installed Chrome instead of Playwright's
        browser = p.chromium.launch(channel=os.environ.get("BROWSER_CHANNEL"))
        page = browser.new_page(viewport={"width": 800, "height": 480},
                                timezone_id="Asia/Bahrain", locale="en-GB")
        page.goto((ROOT / "windy.html").as_uri(), wait_until="domcontentloaded")
        windy = page.wait_for_selector(".windy-map iframe").content_frame()
        windy.wait_for_function(READY, timeout=45000)
        windy.add_style_tag(content="#embed-zoom { display: none !important; }")
        page.wait_for_timeout(4000)      # first map load
        # GitHub's servers are in the US, where Windy defaults to inches and AM/PM
        windy.evaluate("W.store.set('metric_rain', 'mm'); W.store.set('hourFormat', '24h')")

        # Next 3-hour forecast step (00, 03, 06 ... UTC)
        start = (int(time.time() * 1000) // STEP_MS + 1) * STEP_MS
        # Step away first, so that selecting the first frame always redraws
        windy.evaluate(SET_TIME, start + FRAMES * STEP_MS)

        for i in range(FRAMES):
            ts = start + i * STEP_MS
            windy.evaluate(SET_TIME, ts)
            page.wait_for_timeout(WIND_MS)
            # path is the forecast file Windy is really showing, e.g. 2026/12/29/15
            shown = re.sub(r"\D", "", windy.evaluate("W.store.get('path')"))[:10]
            wanted = f"{datetime.fromtimestamp(ts / 1000, timezone.utc):%Y%m%d%H}"
            if shown != wanted:
                raise SystemExit(f"Frame {i}: wanted {wanted}, Windy shows {shown}")
            label = windy.inner_text(".main-timecode .box").strip()
            shots.append((ts, page.screenshot(type="jpeg", quality=JPG_QUALITY)))
            print(f"rain_{i}.jpg  {label}  {len(shots[-1][1]) // 1024} KB", flush=True)
        browser.close()

    # write only after every frame succeeded
    OUT.mkdir(exist_ok=True)
    for i, (_, data) in enumerate(shots):
        (OUT / f"rain_{i}.jpg").write_bytes(data)
    (OUT / "frames.json").write_text(json.dumps({
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(shots),
        "frames": [{"file": f"rain_{i}.jpg",
                    "valid": datetime.fromtimestamp(ts / 1000, timezone.utc).isoformat()}
                   for i, (ts, _) in enumerate(shots)],
    }, indent=1))


if __name__ == "__main__":
    main()
