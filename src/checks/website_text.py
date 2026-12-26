"""Every sentence that a visitor of the website can read or hear, taken from its
files: the text and the spoken labels of the HTML pages, and the texts in the
scripts. A gap that a script fills is shown as {}."""

from __future__ import annotations

import html
import re

from src.checks.claims import ROOT, flat

PAGES = ("site/index.html", "site/404.html")
SCRIPTS = ("site/app.js", "site/runs.js", "site/city.js")
SENTENCE = re.compile(r'(?<=[.?!])\s+(?=[A-Z"])')
# What is no text for a reader: selectors, styles, drawing commands.
CODE = re.compile(r"[<>{}\[\]=;]|^[#.]|\b(?:var|solid|sans-serif|prefers-|min-width|max-width|rgba?)\b|/>|^M\d|\.js")


def sentences(text: str) -> list[str]:
    return [s for s in SENTENCE.split(flat(html.unescape(text))) if re.search(r"[A-Za-z]{2}", s)]


def of_page(name: str) -> list[str]:
    raw = (ROOT / name).read_text(encoding="utf-8")
    raw = re.sub(r"<!--.*?-->|<script.*?</script>", "", raw, flags=re.S)
    spoken = re.findall(r'(?:aria-label|alt)="([^"]+)"', raw)
    spoken += re.findall(r'<meta (?:name="description"|property="og:(?:title|description|image:alt)") content="([^"]+)"', raw)
    raw = re.sub(r"<svg.*?</svg>", "", raw, flags=re.S)
    raw = re.sub(r"</a>\s*<a\b", "</a><p><a", raw)            # links side by side are separate texts
    raw = re.sub(r"</?(?:b|a|output)\b[^>]*>|<span id=\"g-left\">(\d)</span>", lambda m: m[1] or "", raw)
    parts = re.split(r"<[^>]*>", raw)
    return [s for part in parts + spoken for s in sentences(part)]


def of_script(name: str) -> list[str]:
    raw = (ROOT / name).read_text(encoding="utf-8")
    raw = re.sub(r"^\s*//.*$|\s// .*$", "", raw, flags=re.M)
    raw = re.sub(r"""(?:querySelector(?:All)?|matches|closest|addEventListener|getContext)\(["`][^"`]*["`]""", "(", raw)
    return of_code(raw)


GAP = re.compile(r"\$\{((?:[^{}`]|\{[^{}]*\}|`(?:[^`$]|\$\{[^{}]*\})*`)*)\}")       # ${...} in a text, with one text inside


def of_code(raw: str) -> list[str]:
    """The texts among the strings of some JavaScript, those inside ${...} included."""
    out = []
    for m in re.finditer(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`$\\]|\\.|\$\{(?:[^{}`]|\{[^{}]*\}|`(?:[^`$]|\$\{[^{}]*\})*`)*\}|\$(?!\{))*)`', raw):
        text = next(x for x in m.groups() if x is not None).replace("\\'", "'")
        for inside in GAP.findall(text):
            out += of_code(inside)
        text = GAP.sub("" if "<" in text else "{}", text)
        text = "\n".join(re.split(r"<[^>]*>", text))          # a piece of page: its text only
        for line in text.split("\n"):
            line = line.strip()
            if re.search(r"[A-Za-z]{2}", line) and not CODE.search(line.replace("{}", "")) \
                    and (" " in line.strip() or line[:1].isupper()):
                out += sentences(line)
    return out


def every_sentence() -> dict[str, list[str]]:
    """File -> its sentences, each once."""
    out = {name: of_page(name) for name in PAGES} | {name: of_script(name) for name in SCRIPTS}
    return {name: list(dict.fromkeys(found)) for name, found in out.items()}


if __name__ == "__main__":
    for file, found in every_sentence().items():
        print(f"== {file} ({len(found)})", *found, sep="\n")
