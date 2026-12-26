"""The dashboard in a real browser: every page, light and dark, on a phone and on
a laptop. The numbers on its pages are tested in tests/test_dashboard_*.py."""

import pytest

pytest.importorskip("streamlit")
import look  # noqa: E402
from src.dashboard import pictures  # noqa: E402

# As far as Streamlit allows: its own tables scroll inside their box
LAYOUT = r"""() => {
  const wrong = [], W = document.documentElement.clientWidth, main = document.querySelector('[data-testid=stMain]');
  if (main.scrollWidth > main.clientWidth + 1) wrong.push(`the page scrolls sideways: ${main.scrollWidth} > ${main.clientWidth}`);
  const name = (e) => `${e.dataset.testid || e.tagName} "${(e.textContent || '').trim().slice(0, 40)}"`;
  for (const e of main.querySelectorAll('h1, h2, h3, p, li, label, summary, button, [data-testid=stVegaLiteChart], [data-testid=stAlert], canvas, svg')) {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (!r.width || !r.height || s.visibility === 'hidden' || e.closest('[data-testid=stDataFrame], [data-testid=stTable], [data-testid=stTabs] [role=tablist]')) continue;
    if (r.right > W + 1 || (r.left < -1 && !e.closest('[aria-hidden=true]'))) wrong.push(`outside the page: ${name(e)} ${Math.round(r.left)} to ${Math.round(r.right)}`);
    if (s.display !== 'inline' && e.clientWidth && s.overflowX !== 'visible' && s.position !== 'absolute' && e.scrollWidth > e.clientWidth + 1) wrong.push(`cut off: ${name(e)} ${e.scrollWidth} > ${e.clientWidth}`);
  }
  const shown = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
CHARTS
  for (const c of main.querySelectorAll('[data-testid=stVegaLiteChart]')) {
    const box = c.getBoundingClientRect(), p = c.querySelector('canvas, svg').getBoundingClientRect();
    if (p.width > box.width + 1 || p.height > box.height + 1) wrong.push(`a chart leaves its box: ${Math.round(p.width)} > ${Math.round(box.width)}`);
  }
  return [...new Set(wrong)];
}""".replace("CHARTS", look.CHARTS)


# Charts on each page when it opens; on "Test a firm", in the tab that is open
CHARTS = {"1_overview": 4, "2_test_a_firm": 1, "3_second_check": 5, "4_who_decides": 6, "5_country_profiles": 2, "6_method": 0}


def errors_and_charts(page) -> tuple[list[str], int]:
    """Error boxes of Streamlit, and the charts that were really drawn, with marks and text in them."""
    return (page.locator("[data-testid=stException], [data-testid=stAlertContentError]").all_inner_texts(),
            page.evaluate("""() => [...document.querySelectorAll('[data-testid=stVegaLiteChart] svg')].filter((s) =>
              s.querySelector('.mark-symbol path') && [...s.querySelectorAll('text')].some((t) => t.textContent.trim())).length"""))


@pytest.fixture(scope="module")
def dashboard():
    with pictures.server() as address:
        yield address


@pytest.mark.parametrize("scheme", ("light", "dark"))
@pytest.mark.parametrize("width", (390, 1312))
@pytest.mark.parametrize("name", pictures.PAGES)
def test_layout_and_contrast(chromium, dashboard, name, width, scheme):
    page = pictures.open_page(chromium, dashboard, pictures.PAGES[name], width, scheme)
    fonts = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replaceAll('\"', ''))")
    assert {"Red Hat Display", "Red Hat Text"} <= set(fonts)
    page.evaluate("document.querySelectorAll('[data-testid=stMain] details:not([open]) summary').forEach((e) => e.click())")
    pictures.settle(page)
    if name == "2_test_a_firm":
        page.get_by_role("tab").nth(1).click()
        pictures.settle(page)
    pictures.whole(page)
    assert errors_and_charts(page) == ([], CHARTS[name])
    assert page.evaluate(LAYOUT) == []
    if width > 1000:                                                                     # no page name in the menu is cut off
        cut = "[...document.querySelectorAll('[data-testid=stSidebarNavLink] *')].filter((e) => e.scrollWidth > e.clientWidth + 1 && e.clientWidth).map((e) => e.textContent)"
        assert page.evaluate(cut) == []
    faint = look.contrast(page)
    assert len(faint) > 20 and [x for x in faint if x[0] < 4.5 and x[1] != "Skip to main content"] == []
    if name == "1_overview" and width > 1000:                                            # boxes side by side are equally high
        boxes = page.evaluate("""[...document.querySelectorAll('[data-testid=stMain] h3')].map((h) => {
          let e = h; while (getComputedStyle(e).borderTopWidth === '0px') e = e.parentElement; const r = e.getBoundingClientRect(); return [r.top, r.height]; })""")
        assert len(boxes) == 4 and boxes[0] == pytest.approx(boxes[1], abs=1) and boxes[2] == pytest.approx(boxes[3], abs=1)
    assert not page.problems, page.problems
    page.context.close()


@pytest.mark.parametrize("scheme", ("light", "dark"))
def test_the_button_can_be_read_under_the_mouse(chromium, dashboard, scheme):
    page = pictures.open_page(chromium, dashboard, "test_a_firm", 1312, scheme)
    button = page.get_by_role("button", name="Check this with a fresh simulation")
    for step in (button.scroll_into_view_if_needed, button.hover, page.mouse.down):
        step()
        page.wait_for_timeout(400)                                                       # the color changes slowly
        text, ground = (look._color(c)[0] for c in button.evaluate(
            "(e) => [getComputedStyle(e.querySelector('p')).color, getComputedStyle(e).backgroundColor]"))
        low, high = sorted((float(look._light(text)), float(look._light(ground))))
        assert (high + 0.05) / (low + 0.05) > 4.5, (step, text, ground)
    page.context.close()


def test_a_visitor_can_switch_between_light_and_dark(chromium, dashboard):
    from components import theme
    page = pictures.open_page(chromium, dashboard, "", 1312, "light")
    color = "getComputedStyle(document.querySelector('.disclaimer')).color"
    ground = "getComputedStyle(document.querySelector('[data-testid=stApp]')).backgroundColor"

    def rgb(text):
        return "rgb({}, {}, {})".format(*(int(text[i:i + 2], 16) for i in (1, 3, 5)))
    for choice, colors in (("Dark", theme.DARK), ("Light", theme.LIGHT)):
        page.locator("[data-testid=stMainMenu] button").click()
        page.locator(f"[data-testid=stMainMenuItem-theme-{choice}]").click()
        page.wait_for_function(f"{color} === '{rgb(colors.muted)}'")                      # our own colors follow
        page.wait_for_function(f"""() => [...document.querySelectorAll('[data-testid=stVegaLiteChart] svg')].length === 4
          && [...document.querySelectorAll('[data-testid=stVegaLiteChart] svg')].every((s) => s.innerHTML.includes('{colors.ink}'))""")
        assert page.evaluate(ground) == rgb(colors.page)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
    page.context.close()
