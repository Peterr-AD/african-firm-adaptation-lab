"""Shared by the tests of the website. Node and a browser may be missing on a
personal computer: then these tests are skipped and say why. On GitHub a
missing program is an error."""

import os
import re
import shutil
import sys
import threading

import pytest

from src.site.build import ROOT, build, server

sys.path.insert(0, str(ROOT / "app"))                                                   # the dashboard's colors
FAILURES = ROOT / "outputs" / "site_failures"
# On GitHub every page is recorded, and the recording is kept if the test fails. SITE_TRACE=1 does the same at home.
RECORD = bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("SITE_TRACE"))


def missing(what: str) -> None:
    if os.environ.get("GITHUB_ACTIONS"):
        pytest.fail(f"{what} is missing on GitHub, so the website was not tested")
    pytest.skip(f"{what} is not installed (see requirements-site.txt)")


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.when == "call":
        item.failed = report.failed
    return report


@pytest.fixture(autouse=True)
def evidence(request, monkeypatch):
    """When a test of a page fails: a picture of each open page, and a trace with
    every step before it (playwright show-trace <file>). The test still fails."""
    if not RECORD or "chromium" not in request.fixturenames:
        yield
        return
    browser, contexts = request.getfixturevalue("chromium"), []
    new_context = browser.new_context

    def recorded(**options):
        context = new_context(**options)
        context.tracing.start(screenshots=True, snapshots=True)
        contexts.append(context)
        context.on("close", contexts.remove)
        return context

    monkeypatch.setattr(browser, "new_context", recorded)
    yield
    for i, context in enumerate(list(contexts)):                                         # a test that passed has closed its own
        if getattr(request.node, "failed", False):
            name = re.sub(r"[^\w.-]+", "_", request.node.name) + f"_{i}"
            FAILURES.mkdir(parents=True, exist_ok=True)
            context.tracing.stop(path=FAILURES / f"{name}.zip")                          # first, so that the picture changes nothing in it
            for j, page in enumerate(context.pages):
                page.screenshot(path=FAILURES / f"{name}_{j}.png")
        context.close()


@pytest.fixture(scope="session")
def node() -> str:
    return shutil.which("node") or missing("Node")


@pytest.fixture(scope="session")
def browser_name() -> str:
    return "chromium"


@pytest.fixture(scope="session")
def site(tmp_path_factory) -> str:
    """The finished website under the folder it will have on GitHub Pages."""
    base = "/african-firm-adaptation-lab/"
    web = server(build(tmp_path_factory.mktemp("built") / "site", base=base), base=base)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{web.server_port}{base}"
    web.shutdown()
    web.server_close()


@pytest.fixture(scope="session")
def chromium():
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        missing("Playwright")
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Error:
            missing("Playwright's browser")
        yield browser
        browser.close()
