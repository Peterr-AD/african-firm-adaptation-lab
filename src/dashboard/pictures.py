"""The dashboard in a real browser: for its pictures and for the test of its layout.

    python -m src.dashboard.pictures            outputs/pictures/, every page, light and dark,
                                                and the picture of the README

Needs requirements-site.txt (Playwright) and its browser.
"""

from __future__ import annotations

import socket
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs" / "pictures"
IN_README = ROOT / "reports" / "figures" / "dashboard" / "readme_overview.png"
PAGES = {"1_overview": "", "2_test_a_firm": "test_a_firm", "3_second_check": "second_check", "4_who_decides": "who_decides",
         "5_country_profiles": "country_profiles", "6_method": "method"}
# The page as one long picture, instead of a part that scrolls inside the window
WHOLE = """() => Math.ceil(document.querySelector('[data-testid=stMainBlockContainer]').getBoundingClientRect().height
  + document.querySelector('[data-testid=stMain]').scrollTop) + 2"""


@contextmanager
def server(wait: float = 90):
    """The dashboard on a free port."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    run = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app/streamlit_app.py", "--server.headless", "true",
                            "--server.address", "127.0.0.1", "--server.port", str(port), "--server.fileWatcherType", "none"],
                           cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        until = time.time() + wait
        while True:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2)
                break
            except OSError:
                if run.poll() is not None or time.time() > until:
                    raise RuntimeError("the dashboard did not start") from None
                time.sleep(0.3)
        yield f"http://127.0.0.1:{port}/"
    finally:
        run.terminate()
        run.wait()


def settle(page) -> None:
    """Waits until the page has stopped running and its charts are drawn."""
    page.wait_for_selector("h1")
    for _ in range(2):                                       # a run can start a moment after the page is there
        page.wait_for_timeout(600)
        page.wait_for_function("""() => !document.querySelector('[data-testid=stStatusWidget], [data-testid=stSpinner]')
          && !document.querySelector('[data-stale=true]')
          && [...document.querySelectorAll('[data-testid=stVegaLiteChart]')].every((c) => c.querySelector('canvas, svg'))""", timeout=90_000)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)


def open_page(browser, address: str, path: str, width: int, scheme: str):
    page = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme).new_page()
    page.problems = []
    page.on("pageerror", lambda e: page.problems.append(str(e)))
    page.goto(address + path)
    settle(page)
    return page


def whole(page) -> None:
    """Makes the window as high as the page."""
    for _ in range(2):
        page.set_viewport_size({"width": page.viewport_size["width"], "height": page.evaluate(WHOLE)})
        page.wait_for_timeout(400)


def pictures(scheme: str, address: str) -> None:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, path in PAGES.items():
            page = open_page(browser, address, path, 1312, scheme)
            whole(page)
            page.screenshot(path=OUT / f"{name}_{scheme}.png")
            if path == "test_a_firm":
                page.get_by_role("tab").nth(1).click()
                settle(page)
                whole(page)
                page.screenshot(path=OUT / f"{name}_who_decides_{scheme}.png")
            page.context.close()
        if scheme == "light":                                # the top of the first page, for the README
            page = open_page(browser, address, "", 1312, scheme)
            page.set_viewport_size({"width": 1312, "height": 1130})
            page.wait_for_timeout(400)
            page.screenshot(path=IN_README)
            page.context.close()
        for name in ("1_overview", "2_test_a_firm"):
            page = open_page(browser, address, PAGES[name], 390, scheme)
            whole(page)
            page.screenshot(path=OUT / f"phone_{name[2:]}_{scheme}.png")
            page.context.close()
        browser.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with server() as at, ThreadPoolExecutor(2) as both:
        list(both.map(lambda scheme: pictures(scheme, at), ("light", "dark")))
    print(f"Pictures in {OUT.relative_to(ROOT)}")
