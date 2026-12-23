"""Film the full-screen Rolefora pages and the laptop email (ui/screens.html) frame by frame with
headless Chrome, stepping the page's own clock:

    python ui_render.py            -> build/ui/<segment>_<en|ar>/NNNN.jpg, build/ui/laptop/NNNN.jpg
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

import timeline as T

HERE = Path(__file__).resolve().parent
OUT = HERE / "build" / "ui"
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="segment names, comma-separated")
    ap.add_argument("--sample", type=float, help="render one still at this local time (s), for checks")
    a = ap.parse_args(argv)
    tl = T.load()
    want = set(a.only.split(",")) if a.only else None
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--force-color-profile=srgb"])
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto((HERE / "ui" / "screens.html").as_uri())
        pg.evaluate("document.fonts.ready")
        for seg in tl:
            name = seg["name"]
            if want and name not in want:
                continue
            n = round(seg["len"] * T.FPS)
            times = [a.sample] if a.sample is not None else [k / T.FPS for k in range(n)]
            if name == "laptop":
                pg.set_viewport_size({"width": 1280, "height": 800})
                pg.evaluate(f"window.STAMP = {seg['len'] * 60 / 99}")
                d = OUT / "laptop"; d.mkdir(parents=True, exist_ok=True)
                for k, t in enumerate(times):
                    pg.evaluate(f"setT('laptop', {t}, 'en')")
                    pg.screenshot(path=str(d / f"{k:04d}.jpg"), type="jpeg", quality=92)
                pg.set_viewport_size({"width": 1080, "height": 1920})
            elif seg["kind"] == "ui":
                screen = name[3:]
                for lang in ("en", "ar"):
                    d = OUT / f"{name}_{lang}"; d.mkdir(parents=True, exist_ok=True)
                    for k, t in enumerate(times):
                        pg.evaluate(f"setT('{screen}', {t}, '{lang}')")
                        pg.screenshot(path=str(d / f"{k:04d}.jpg"), type="jpeg", quality=93)
            print(name, len(times), flush=True)
        b.close()


if __name__ == "__main__":
    main()
