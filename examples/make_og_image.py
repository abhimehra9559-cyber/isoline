"""Render og.png, the 1200x630 link preview, from the website's own opening scene.

    python examples/make_og_image.py [--chrome PATH]

Needs Playwright. Writes docs/assets/og.png and the copy that the website serves.
"""

from __future__ import annotations

import argparse
import functools
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Only the mark, the headline and the mountain: a preview has nothing to click.
STYLE = """
.nav .wrap > :not(.brand), .hero .lede, .hero .cta, .hero .meta { display: none !important; }
.nav { background: none !important; backdrop-filter: none !important; }
.nav .wrap { height: 120px !important; }
.nav .brand { font-size: 34px !important; }
.nav .brand img { width: 46px; height: 46px; }
.hero .stage { padding-bottom: 60px !important; }
.hero h1 { font-size: 112px !important; }
"""


def main(chrome: str | None = None) -> None:
    from playwright.sync_api import sync_playwright

    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT / "website"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    out = ROOT / "docs" / "assets" / "og.png"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome) if chrome else pw.chromium.launch()
        # Reduced motion draws the finished scene, so the picture is the same on every run.
        page = browser.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.add_style_tag(content=STYLE)
        page.wait_for_timeout(800)
        page.screenshot(path=str(out))
        browser.close()
    server.shutdown()
    shutil.copyfile(out, ROOT / "website" / "og.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--chrome", default=None, help="Path to a Chrome/Chromium binary (optional).")
    main(ap.parse_args().chrome)
