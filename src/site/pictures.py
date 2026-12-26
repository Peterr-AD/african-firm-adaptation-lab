"""Draws the website's small pictures with a real browser: the icon as PNG and
the preview that LinkedIn and messengers show (1200 by 630).

    pip install -r requirements-site.txt && playwright install chromium
    python -m src.site.pictures

The city is drawn by the computer's graphics, so a pixel can differ between
computers. The pictures are therefore not compared by a test, only their sizes.
"""

from __future__ import annotations

import tempfile
import threading
from pathlib import Path

from src.site.build import SITE, build, server

PREVIEW = """
header, .panel, .lead, .go, .tag { display: none !important }
.hero { min-height: 630px !important; height: 630px }
.intro { margin: 0; padding: 60px 0 0 64px; max-width: 590px }
.intro h1 { font-size: 62px }
.intro::before { content: "African Firm Adaptation Lab"; display: block; margin-bottom: 26px;
  font: 700 24px "Red Hat Display"; color: #ffd23f }
"""


def main() -> None:
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as p:
        web = server(build(Path(folder) / "site", base="/"))
        threading.Thread(target=web.serve_forever, daemon=True).start()
        here = f"http://127.0.0.1:{web.server_port}/"
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 180, "height": 180})
        page.set_content(f'<style>body{{margin:0}}img{{display:block}}</style><img src="{here}icon.svg" width="180">')
        page.wait_for_function("document.images[0].complete")
        page.screenshot(path=SITE / "icon.png", omit_background=True)
        page = browser.new_page(viewport={"width": 1200, "height": 630}, color_scheme="light",
                                reduced_motion="reduce")
        page.goto(here)
        page.add_style_tag(content=PREVIEW)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(1500)
        page.screenshot(path=SITE / "preview.png")
        browser.close()
        web.shutdown()
        web.server_close()


if __name__ == "__main__":
    main()
