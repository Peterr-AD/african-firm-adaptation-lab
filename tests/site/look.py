"""What the browser tests measure: text that is cut off, covers other text or
leaves its box, and the contrast of every text with the pixels behind it."""

import io

import numpy as np
from PIL import Image

# Text in a chart that leaves the chart or lies over another text
CHARTS = r"""  for (const svg of document.querySelectorAll("svg")) {
    if (!shown(svg)) continue;
    const box = svg.getBoundingClientRect(), texts = [...svg.querySelectorAll("text")].filter((t) => t.textContent.trim() && shown(t) && getComputedStyle(t).opacity !== "0").map((t) => [t, t.getBoundingClientRect()]);
    for (const [t, r] of texts) if (r.left < box.left - 1 || r.right > box.right + 1 || r.top < box.top - 1 || r.bottom > box.bottom + 1) wrong.push(`leaves the chart #${svg.id}: ${name(t)} by ${[box.left - r.left, r.right - box.right, box.top - r.top, r.bottom - box.bottom].map((v) => Math.max(0, Math.round(v)))}`);
    texts.forEach(([a, r], i) => texts.slice(i + 1).forEach(([b, q]) => {
      const x = Math.min(r.right, q.right) - Math.max(r.left, q.left), y = Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top);
      if (x > 1 && y > 4) wrong.push(`one over the other in #${svg.id}: ${name(a)} and ${name(b)}`);   // 4: empty space above and below the letters
    }));
  }
"""

LAYOUT = r"""() => {
  const wrong = [], W = document.documentElement.clientWidth;
  const name = (e) => `${e.tagName.toLowerCase()}${e.id ? "#" + e.id : ""}${typeof e.className === "string" && e.className ? "." + e.className : ""} "${(e.textContent || "").trim().slice(0, 40)}"`;
  const shown = (e) => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return s.visibility !== "hidden" && s.display !== "none" && r.width > 0 && r.height > 0; };
  if (document.scrollingElement.scrollWidth > W) wrong.push(`the page scrolls sideways: ${document.scrollingElement.scrollWidth} > ${W}`);
CHARTS  const skip = "svg *, canvas, .unseen, .skip, #side:not([open]), #side:not([open]) *, noscript, script";
  for (const e of document.body.querySelectorAll("*")) {
    if (e.matches(skip) || !shown(e)) continue;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e), back = e.closest(".face");
    if (!back && (r.right > W + 1 || r.left < -1)) wrong.push(`outside the page: ${name(e)} ${Math.round(r.left)} to ${Math.round(r.right)}`);
    if (s.display !== "inline" && e.clientWidth && e.scrollWidth > e.clientWidth + 1 && !e.matches(".hero, .stage")) wrong.push(`wider than its box: ${name(e)} ${e.scrollWidth} > ${e.clientWidth}`);
    if (e.matches(".face, button, .button, .pick span, #g-dots li, .links a, .tag") && e.scrollHeight > e.clientHeight + 1) wrong.push(`higher than its box: ${name(e)} ${e.scrollHeight} > ${e.clientHeight}`);
  }
  return [...new Set(wrong)];
}""".replace("CHARTS", CHARTS)

TEXTS = r"""(area) => {
  const out = [], walk = document.createTreeWalker(document.querySelector(area), NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const n = walk.currentNode, e = n.parentElement;
    if (!n.data.trim() || e.closest("script, style, noscript, .unseen, .skip, dialog:not([open]), [aria-hidden=true], button:disabled, [aria-disabled=true], details:not([open]) > :not(summary)")) continue;
    const s = getComputedStyle(e); if (s.visibility === "hidden" || s.display === "none") continue;
    let o = 1; for (let p = e; p; p = p.parentElement) o *= +getComputedStyle(p).opacity;
    if (!o) continue;
    const range = document.createRange(); range.selectNodeContents(n);
    for (const r of range.getClientRects()) if (r.width > 1 && r.height > 1)
      out.push({ text: n.data.trim().slice(0, 50), x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height, color: e instanceof SVGElement ? s.fill : s.color, o });
  }
  return out;
}"""

HIDE = "*, *::before, *::after { color: transparent !important } svg text { fill: transparent !important }"


def layout(page) -> list[str]:
    return page.evaluate(LAYOUT)


def _light(c: np.ndarray) -> np.ndarray:
    c = c / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ np.array([0.2126, 0.7152, 0.0722])


def _color(text: str) -> tuple[np.ndarray, float]:
    v = [float(x) for x in text[text.index("(") + 1:-1].replace(",", " ").replace("/", " ").split()]
    return np.array(v[:3]), v[3] if len(v) > 3 else 1.0


def contrast(page, area: str = "body") -> list[tuple[float, str, str]]:
    """(contrast, text, color) of every visible text, lowest first. The picture
    behind the letters is taken with the letters made transparent. Where the
    ground changes under a text, as on the city, the lowest 2% of its pixels count."""
    page.evaluate("window.scrollTo(0, 0)")                  # the header stays at the top
    texts = page.evaluate(TEXTS, area)
    style = page.add_style_tag(content=HIDE)
    if area == "body":
        x0, y0, shot = 0, 0, page.screenshot(full_page=True)
    else:
        box = page.locator(area).bounding_box()
        x0, y0 = int(box["x"]), int(box["y"])
        shot = page.screenshot(full_page=True, clip={"x": x0, "y": y0, "width": box["width"], "height": box["height"]})
    picture = np.asarray(Image.open(io.BytesIO(shot)).convert("RGB")).astype(float)
    style.evaluate("e => e.remove()")
    out = []
    for t in texts:
        x, y = t["x"] - x0, t["y"] - y0
        if x + t["w"] <= 0:                                 # a closed menu, beside the page
            continue
        ground = picture[max(0, int(y)):int(y + t["h"]) + 1, max(0, int(x)):int(x + t["w"]) + 1]
        if not ground.size:
            continue
        ground = ground.reshape(-1, 3)
        color, alpha = _color(t["color"])
        alpha *= t["o"]
        a, b = _light(alpha * color + (1 - alpha) * ground), _light(ground)
        ratio = (np.maximum(a, b) + 0.05) / (np.minimum(a, b) + 0.05)
        out.append((round(float(np.quantile(ratio, 0.02)), 2), t["text"], t["color"]))
    return sorted(out)


# "Run it yourself": each question, its sliders, and some of their positions with the ends
RUNS = (("sure", ("fog", "k", "a", "r"), ((2, 0, 2, 8), (15, 8, 12, 0), (10, 4, 4, 0))),
        ("search", ("fog", "links", "looks", "own"), ((2, 0, 6, 3), (15, 2, 12, 0))),
        ("decide", ("fog", "k", "cases", "turb"), ((2, 2, 100, 0), (15, 8, 800, 30))))


def use(page, seen=lambda state: None) -> None:
    """Uses everything on the page. `seen` is called after each step."""
    page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
    page.locator("#g-check").click()
    seen("after a second check")
    for i in range(10):
        page.locator("#g-yes" if i % 2 == 0 else "#g-no").click()
        seen(f"card {i + 1} turned")
        page.locator("#g-next").click()
    seen("game over")
    choices = page.locator(".find .pick label")
    for i in range(choices.count()):
        choices.nth(i).click()
        seen(f"choice {i + 1}")
    for i in range(page.locator("#chips button").count()):
        page.locator("#chips button").nth(i).click()
    seen("profiles")
    for question, names, settings in RUNS:
        page.locator(f"[name=question][value={question}] + span").click()
        for values in settings:
            for name, value in zip(names, values):
                page.locator(f"#r-{name}").fill(str(value))
            run_simulation(page)
            seen(f"simulation {question} {values}")
        if question != "sure":
            for rule in (0, 1, 2):
                page.locator(f"[name=rule][value='{rule}'] + span").click()
                if question == "search":
                    page.locator("#r-links").fill("1")                                    # its caption
                seen(f"simulation {question}, rule {rule}")


def run_simulation(page) -> None:
    page.locator("#r-go").click()
    wait_for_run(page)
    page.wait_for_timeout(50)


def wait_for_run(page) -> None:
    page.wait_for_function("document.getElementById('r-say').textContent && !document.getElementById('r-go').getAttribute('aria-disabled')")
