"""Nothing is cut off, covers something else or leaves the page, and every text
stands out from its ground: with the real fonts, in both modes, before and
after everything on the page was used."""

import pytest

import look

WIDTHS = (360, 390, 600, 720, 861, 1024, 1312, 1366, 1920)


def open_page(browser, address, width=1312, height=800, scheme="light", **more):
    context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, **more)
    page = context.new_page()
    page.problems = []
    page.on("pageerror", lambda e: page.problems.append(str(e)))
    page.on("console", lambda m: m.type == "error" and page.problems.append(m.text))
    page.on("request", lambda r: r.url.startswith((address.split("/african")[0], "data:")) or page.problems.append(f"asks another server: {r.url}"))
    page.goto(address)
    page.evaluate("document.fonts.ready")
    return page


@pytest.mark.parametrize("scheme", ("light", "dark"))
@pytest.mark.parametrize("width", WIDTHS)
def test_layout_and_contrast(chromium, site, width, scheme):
    page = open_page(chromium, site, width, scheme=scheme, reduced_motion="reduce")
    assert page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').length") == 5
    page.wait_for_timeout(200)
    wrong = {}

    def seen(state):
        for problem in look.layout(page):
            wrong.setdefault(problem, state)

    seen("start")
    faint = look.contrast(page)
    look.use(page, seen)
    faint += look.contrast(page)
    page.locator("#g-again").click()
    page.locator("#g-yes").click()
    faint += [x for kind in ("up", "down", "") for x in (page.evaluate(f"document.getElementById('g-true').className = '{kind}'"), look.contrast(page, "#card"))[1]]
    assert len(faint) > 300
    assert not wrong, wrong
    assert not page.problems, page.problems
    assert not [x for x in faint if x[0] < 4.5]
    page.context.close()


def test_the_check_can_fail(chromium, site):
    page = open_page(chromium, site, reduced_motion="reduce")
    page.evaluate("""() => { const t = document.querySelector('#org text'); t.setAttribute('x', 5);
      document.querySelector('.lead').style.cssText = 'width:3000px;max-width:none';
      document.querySelector('.key dd').style.color = '#bbb'; }""")
    wrong = " ".join(look.layout(page))
    assert "leaves the chart #org" in wrong and "outside the page" in wrong
    assert look.contrast(page)[0][0] < 3
    page.context.close()
