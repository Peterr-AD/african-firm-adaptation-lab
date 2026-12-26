"""How the page behaves: menu, keyboard, screen reader, without 3D, without
JavaScript, with reduced motion, out of sight, printed, and what is in its files."""

import json
import re

import pytest
from PIL import Image

import look
from src.site.build import ADDRESSES, PDFS, SITE, build
from test_layout import open_page

NO_3D = """const get = HTMLCanvasElement.prototype.getContext;
HTMLCanvasElement.prototype.getContext = function (kind, ...a) { return /webgl/.test(kind) ? null : get.call(this, kind, ...a); };"""


def press(page, selector):
    """A click of the mouse at the middle of an element, without any scrolling."""
    box = page.locator(selector).bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)


# ---------------------------------------------------------------------- the menu

def test_the_side_menu(chromium, site):
    page = open_page(chromium, site, 390, 844)
    is_open = lambda: page.evaluate("document.getElementById('side').open")              # noqa: E731

    def open_menu():
        press(page, "#menu")
        page.wait_for_function("document.getElementById('side').getBoundingClientRect().x === 0")   # it slides in
        assert is_open()

    page.wait_for_timeout(300)
    open_menu()
    assert page.locator("#side a.here").all_inner_texts() == ["Start"]
    press(page, "#side-close")
    assert not is_open()
    open_menu()
    page.keyboard.press("Escape")
    assert not is_open()
    page.wait_for_timeout(400)
    open_menu()
    page.mouse.click(375, 500)                                                           # beside it
    assert not is_open()
    page.wait_for_timeout(400)
    open_menu()
    press(page, "#side a[href='#africa']")
    assert not is_open()
    page.wait_for_function("Math.abs(document.getElementById('africa').getBoundingClientRect().top - 60) < 40")
    open_menu()
    assert page.locator("#side a[aria-current]").all_inner_texts() == ["Why Africa"]
    assert not page.problems
    page.set_viewport_size({"width": 1024, "height": 800})
    page.wait_for_function("!document.getElementById('side').open")
    assert page.locator("nav").is_visible() and not page.locator("#menu").is_visible()
    page.context.close()


# ----------------------------------------------------- keyboard, screen reader

def test_everything_with_the_keyboard_alone(chromium, site):
    page = open_page(chromium, site, reduced_motion="reduce")
    active = "(() => { const e = document.activeElement; return e.id || e.name || e.getAttribute('href') || e.textContent.trim().slice(0, 30); })()"
    heard = lambda: page.locator("#g-live").inner_text()                                 # noqa: E731
    reached, faint = [], []
    for _ in range(60):
        page.keyboard.press("Tab")
        name = page.evaluate(active)
        if reached and page.evaluate("document.activeElement.matches('.skip, body')"):
            break
        reached.append(name)
        faint += page.evaluate("""() => { const e = document.activeElement, t = e.matches('.pick input') ? e.nextElementSibling : e, s = getComputedStyle(t);
          return s.outlineStyle === 'none' || parseFloat(s.outlineWidth) < 2 ? [e.outerHTML.slice(0, 80)] : []; }""")
    for name in ("#top", "theme", "city", "fog", "market", "pause", "g-yes", "g-no", "g-check", "who", "links", "rule3", "question",
                 "r-fog", "r-k", "r-a", "r-r", "r-go", "summary.pdf", "paper.pdf"):
        assert name in reached, (name, reached)
    assert sum(name == "The exact numbers" for name in reached) == 4
    assert not faint, faint
    page.locator("#g-yes").focus()
    for i in range(10):
        assert page.evaluate(active) == "g-yes"
        page.keyboard.press("Enter")
        assert heard().startswith("You changed it. In truth the change was worth") and "Your company is at" in heard()
        assert page.evaluate(active) == "g-next"
        assert page.locator("#g-front").get_attribute("aria-hidden") == "true"
        page.keyboard.press("Enter")
    assert page.evaluate(active) == "g-again"
    assert heard().startswith(page.locator("#g-title").inner_text()) and "Asks for a clear gain:" in heard()
    page.keyboard.press("Enter")
    assert heard().startswith("Decision 1 of 10. The report says this change is worth")
    page.locator("#g-check").focus()
    page.keyboard.press("Enter")
    assert "points on the second check" in heard() and page.evaluate(active) == "g-yes"
    page.locator("[name=links]:checked").focus()
    page.keyboard.press("ArrowLeft")
    assert page.locator("#k-h").inner_text() == "24"
    page.locator("#r-fog").focus()
    page.keyboard.press("ArrowRight")
    page.locator("#r-go").focus()
    page.keyboard.press("Enter")
    page.wait_for_function("document.getElementById('r-say').textContent.startsWith('When the information')")
    assert page.locator("#r-say").get_attribute("aria-live") == "polite" and page.evaluate(active) == "r-go"
    page.context.close()


def test_the_three_questions(chromium, site):
    page = open_page(chromium, site, reduced_motion="reduce")
    say, key = (lambda: page.locator("#r-say").inner_text()), (lambda: page.locator("#r-key span").all_inner_texts())
    numbers = lambda: page.locator("#r-key b").all_inner_texts()                         # noqa: E731
    page.locator("[name=question]:checked").focus()
    look.wait_for_run(page)
    assert len(key()) == 3 and not page.locator("#r-rule").is_visible()
    page.evaluate("""window.slowest = 0; new PerformanceObserver((l) => l.getEntries().forEach((e) => { window.slowest = Math.max(window.slowest, e.duration); })).observe({ type: 'longtask' })""")
    for ways, name in ((3, "The mix: departments propose, head office picks"), (4, "AI decides alone")):
        page.keyboard.press("ArrowRight")                                                # the choice starts a run
        assert page.locator("#r-go").inner_text().startswith("Simulating") and not say()
        look.wait_for_run(page)
        assert len(key()) == ways and key()[-1] == name
        assert say().startswith("When the information is foggy") and ("first place goes to" in say() or "too close to call" in say())
        assert page.locator("[name=rule]:checked + span").inner_text() == "Only for a clear gain"
        at_first, seen = (say(), numbers()), [numbers()]
        for rule in "021":                                                               # the same companies, at once
            page.locator(f"[name=rule][value='{rule}'] + span").click()
            assert not page.locator("#r-go").get_attribute("aria-disabled")
            seen.append(numbers())
        assert (say(), numbers()) == at_first and len({tuple(x) for x in seen}) == 3
        assert seen[1][-1] == seen[2][-1] and seen[1][:-1] != seen[2][:-1]               # "Checks twice" leaves the mix and the AI alone as they are
        page.locator("[name=question]:checked").focus()
    assert page.evaluate("window.slowest") < 200                                          # the page never waits for the simulation
    page.locator("#r-go").click()                                                        # another question stops this run
    page.locator("[name=question][value=sure] + span").click()
    page.wait_for_timeout(1500)
    assert len(key()) == 3 and "adds" in say() and page.locator("#r-go").inner_text() == "Simulate 800 companies"
    assert not page.problems
    page.context.close()


def test_a_caption_shows_only_when_it_applies(chromium, site):
    """The words before the first colon or comma of each caption, by question, rule and slider."""
    page = open_page(chromium, site, reduced_motion="reduce")
    always = ["Average performance"]
    starts = lambda: [re.split("[,.]", t)[0] for t in page.locator("#run .cap:visible").all_inner_texts()]  # noqa: E731

    def choose(question, rule):
        page.locator(f"[name=question][value={question}] + span").click()
        page.locator(f"[name=rule][value='{rule}'] + span").click()

    assert starts() == always + ["Conditions change now and then"]
    loose, fog = "With loose connections", "The fog is in the manager's reports and also in the past cases that the AI learned from"
    for rule, own in enumerate(("The mix often comes first here", None, "Head office and the departments check twice here")):
        choose("search", rule)
        own = [own] if own else []
        for links, more in (("2", []), ("1", [loose]), ("0", [])):
            page.locator("#r-links").fill(links)
            assert starts() == always + own + more
    for rule, own in enumerate(("In rare situations the AI alone can come first here: few connections", None, "The manager checks twice here")):
        choose("decide", rule)
        assert starts() == always + [fog] + ([own] if own else [])
    page.context.close()


def test_when_the_simulation_cannot_start(chromium, site):
    context = chromium.new_context()
    page = context.new_page()
    page.route("**/worker.js", lambda r: r.abort())
    page.goto(site)
    page.locator("#run").scroll_into_view_if_needed()
    page.wait_for_function("document.getElementById('r-say').textContent === 'The simulation cannot run in this browser.'")
    assert not page.locator("#r-go").get_attribute("aria-disabled")
    context.close()


@pytest.mark.parametrize("scheme", ("light", "dark"))
def test_the_focus_ring_stands_out(chromium, site, scheme):
    page = open_page(chromium, site, scheme=scheme, reduced_motion="reduce")
    ring = page.evaluate("""() => ['#theme', '.go .button', '#market', '#g-yes', '[name=who]', 'summary', '#r-go', '#chips button', '.links a'].map((q) => {
      const e = document.querySelector(q); let p = e, back = 'rgba(0, 0, 0, 0)';
      while (p && back === 'rgba(0, 0, 0, 0)') { p = p.parentElement; back = p ? getComputedStyle(p).backgroundColor : 'rgb(255, 255, 255)'; }
      const probe = document.createElement('i'); probe.style.color = 'var(--focus)'; e.parentElement.append(probe);
      const color = getComputedStyle(probe).color; probe.remove(); return [q, color, back]; })""")
    for q, color, back in ring:
        (a, _), (b, alpha) = look._color(color), look._color(back)
        if alpha < 1:
            continue                                                                     # the panel over the city, dark mode
        a, b = sorted((float(look._light(a)), float(look._light(b))))
        assert (b + 0.05) / (a + 0.05) > 3, (q, color, back)
    page.context.close()


def test_names_and_roles(chromium, site):
    page = open_page(chromium, site)
    unnamed = page.evaluate("""() => [...document.querySelectorAll('button, a, input, canvas, [role=img], dialog')].filter((e) =>
      !(e.getAttribute('aria-label') || e.textContent.trim() || (e.labels && e.labels[0] && e.labels[0].textContent.trim()))).map((e) => e.outerHTML.slice(0, 80))""")
    assert unnamed == []
    assert page.evaluate("[...document.querySelectorAll('h1,h2,h3')].map(e => +e.tagName[1]).every((v, i, a) => !i || v - a[i - 1] <= 1)")
    assert "0.9 points behind" in page.locator("#lines4").get_attribute("aria-label")
    page.context.close()


# ----------------------------------------------------------- what a device lacks

@pytest.mark.parametrize("lack", ("no WebGL", "three.js does not arrive"))
def test_without_3d_the_scores_go_on(chromium, site, lack):
    context = chromium.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    if lack == "no WebGL":
        page.add_init_script(NO_3D)
    else:
        page.route("**/three.min.js", lambda r: r.abort())
    page.goto(site)
    assert page.locator("#tag-best").inner_text() == "This device cannot show the 3D city, but the scores below are live."
    page.evaluate("document.getElementById('s-any').textContent = 'x'")
    page.wait_for_function("document.getElementById('s-any').textContent !== 'x'")
    page.locator("#market").click()
    page.locator("#g-yes").click()
    assert not errors
    assert look.layout(page) == []
    context.close()


def test_without_javascript_the_text_can_be_read(chromium, site):
    context = chromium.new_context(viewport={"width": 390, "height": 844}, java_script_enabled=False)
    page = context.new_page()
    page.goto(site)
    for text in ("How sure should a company be", "Being harder to convince", "The AI was never the best one", "Why Africa",
                 "8 of 14 predictions failed."):
        assert page.get_by_text(text).first.is_visible(), text
    assert "need JavaScript" in page.locator("noscript p").inner_text()
    for link in ("summary.pdf", "paper.pdf", "#findings"):
        assert page.locator(f"a[href='{link}']").first.is_visible(), link
    page.locator("summary").first.click()
    assert page.get_by_text("At a noise of 0.10, over 12 cases").is_visible()
    for gone in ("#g-yes", "#r-go", "#menu", "#theme", "#market"):
        assert not page.locator(gone).is_visible(), gone
    context.close()


def test_reduced_motion(chromium, site):
    page = open_page(chromium, site, reduced_motion="reduce")
    page.wait_for_timeout(600)
    still = page.evaluate("window.cityFrames")
    page.wait_for_timeout(700)
    assert page.evaluate("window.cityFrames") == still                                   # the city stands still
    assert page.locator("#pause").inner_text() == "Play"
    page.locator("#market").click()                                                      # and still shows a new market
    page.wait_for_timeout(300)
    assert still < page.evaluate("window.cityFrames") < still + 4
    page.locator("#g-yes").click()
    page.locator("#menu").evaluate("e => e.click()")
    assert page.evaluate("document.getAnimations().filter(a => a.playState === 'running').length") == 0
    assert page.evaluate("getComputedStyle(document.documentElement).scrollBehavior") == "auto"
    page.context.close()


def test_the_city_rests_when_nobody_sees_it(chromium, site):
    page = open_page(chromium, site)
    frames = lambda: page.evaluate("window.cityFrames || 0")                             # noqa: E731
    page.wait_for_function("window.cityFrames > 5")
    page.evaluate("document.getElementById('africa').scrollIntoView({ behavior: 'instant' })")
    page.wait_for_timeout(500)
    before = frames()
    page.wait_for_timeout(700)
    assert frames() == before
    page.evaluate("scrollTo({ top: 0, behavior: 'instant' })")
    page.wait_for_function(f"window.cityFrames > {before + 3}")
    page.locator("#pause").click()
    page.wait_for_function("(() => { const n = window.cityFrames; return new Promise(r => setTimeout(() => r(n === window.cityFrames), 700)); })()")
    page.context.close()


def test_the_mode_is_kept_in_the_browser_only(chromium, site):
    page = open_page(chromium, site)
    ground = lambda: page.evaluate("getComputedStyle(document.body).backgroundColor")    # noqa: E731
    assert ground() == "rgb(255, 255, 255)" and page.locator("#theme").inner_text() == "Dark mode"
    page.locator("#theme").click()
    dark = ground()
    page.reload()
    assert ground() == dark == "rgb(12, 16, 34)"
    assert page.evaluate("[document.cookie, Object.keys(localStorage).join(), Object.keys(sessionStorage).length]") == ["", "lab-theme", 0]
    page.goto(site + "404.html")
    assert ground() == "rgb(10, 14, 32)"
    page.context.close()


def test_print(chromium, site):
    page = open_page(chromium, site, scheme="dark")
    page.locator("#theme").click()
    page.locator("#theme").click()
    page.emulate_media(media="print")
    for gone in ("header", "#city", "#g-yes", "#r-go"):
        assert not page.locator(gone).is_visible(), gone
    assert page.evaluate("getComputedStyle(document.querySelector('h1')).color") == "rgb(17, 22, 43)"
    assert page.evaluate("getComputedStyle(document.querySelector('article p')).color") == "rgb(17, 22, 43)"
    page.context.close()


# ------------------------------------------------------- addresses and the files

def test_links_work_in_a_subfolder(chromium, site):
    page = open_page(chromium, site)
    links = page.evaluate("[...document.querySelectorAll('a[href], link[href], script[src]')].map(e => [e.href || e.src, e.getAttribute('href') || e.getAttribute('src')])")
    a = json.loads(ADDRESSES.read_text(encoding="utf-8"))
    for full, written in links:
        if written.startswith("#"):
            assert page.locator(written).count() == 1, written
        elif not full.startswith(site):
            assert full in (a["repository"], a["website"]["address"], a["dashboard"]["address"]), full
        else:
            assert page.request.get(full).status == 200, full
    for name in PDFS:
        assert page.request.get(f"{site}{name}.pdf").headers["content-type"] == "application/pdf"
    lost = page.goto(site + "some/old/address")
    assert lost.status == 404
    page.locator(".button").click()
    page.wait_for_url(site)
    assert "%" not in re.sub(r"\d%|: *100%", "", page.content().split("<main")[0])
    page.context.close()


def test_only_the_cards_open_a_new_tab(chromium, site):
    page = open_page(chromium, site)
    a = json.loads(ADDRESSES.read_text(encoding="utf-8"))
    cards = ["summary.pdf", "paper.pdf", a["repository"]] + [a["dashboard"]["address"]] * a["dashboard"]["online"]
    assert page.evaluate("[...document.querySelectorAll('.links a')].map((e) => e.getAttribute('href'))") == cards
    assert page.evaluate("[...document.querySelectorAll('.links a')].map((e) => [e.target, e.rel])") == [["_blank", "noopener"]] * len(cards)
    assert page.locator("a[target]").count() == len(cards)                               # the menu and the links inside the page stay in this tab
    for i in range(len(cards)):
        card = page.locator(".links a").nth(i)
        assert card.text_content().endswith(", opens in a new tab")
        assert card.locator(".unseen").evaluate("(e) => e.offsetWidth * e.offsetHeight") == 1   # for screen readers, not for the eye
    with page.context.expect_page():
        page.locator(".links a").first.click()
    assert page.url == site
    page.context.close()


@pytest.mark.parametrize("width, in_a_row", ((1920, 4), (1312, 4), (1101, 4), (1100, 2), (900, 2), (761, 2), (760, 1), (390, 1)))
def test_the_rows_of_cards(chromium, site, width, in_a_row):
    page = open_page(chromium, site, width)
    boxes = page.locator(".links a").evaluate_all("(all) => all.map((e) => { const r = e.getBoundingClientRect(); return [r.top, r.width, r.height]; })")
    rows = [boxes[i:i + in_a_row] for i in range(0, len(boxes), in_a_row)]
    assert all(box == pytest.approx(row[0], abs=0.5) for row in rows for box in row)     # beside each other, equally wide and high
    assert all(b[0][0] >= a[0][0] + a[0][2] for a, b in zip(rows, rows[1:]))             # and each row below the one before
    assert [x for x in look.layout(page) if "outside" in x or "than its box" in x] == []
    page.context.close()


def test_the_card_of_the_dashboard(tmp_path):
    away = (build(tmp_path / "a", base="/") / "index.html").read_text(encoding="utf-8")
    here = (build(tmp_path / "b", base="/", as_if_online=True) / "index.html").read_text(encoding="utf-8")
    online = json.loads(ADDRESSES.read_text(encoding="utf-8"))["dashboard"]["online"]
    assert ("Full research dashboard" in away) == online and "Full research dashboard" in here
    assert not re.search(r"%(website|dashboard|repository|base)%", away + here)


def test_plain_css_for_older_browsers():
    css = (SITE / "style.css").read_text(encoding="utf-8")
    for new in ("light-dark(", ":has("):
        assert new not in css + (SITE / "app.js").read_text(encoding="utf-8")
    once, twice = re.findall(r"color-scheme:dark;\n(.*?)\}", css, re.S)
    assert once == twice                                                                 # the dark colors, written twice
    names = lambda text: set(re.findall(r"(--[\w]+):", text))                            # noqa: E731
    light = re.search(r":root\{color-scheme:light;\n(.*?)\}", css, re.S)[1]
    assert names(light) == names(once)
    assert set(re.findall(r"var\((--\w+)", css)) <= names(css)


def test_no_other_server_and_licenses():
    for file in SITE.rglob("*"):
        if file.suffix in (".html", ".css", ".js", ".svg") and file.parent.name != "vendor":
            text = file.read_text(encoding="utf-8").replace("http://www.w3.org/2000/svg", "")
            assert not re.search(r"https?://", text), file
    assert "MIT License" in (SITE / "vendor" / "three.LICENSE.txt").read_text(encoding="utf-8")
    assert "SIL OPEN FONT LICENSE Version 1.1" in (SITE / "fonts" / "OFL.txt").read_text(encoding="utf-8")
    css = (SITE / "style.css").read_text(encoding="utf-8")
    assert {f.name for f in (SITE / "fonts").glob("*.woff2")} == set(re.findall(r"fonts/([\w-]+\.woff2)", css))


def test_pictures():
    assert Image.open(SITE / "preview.png").size == (1200, 630)
    assert Image.open(SITE / "icon.png").size == (180, 180)
