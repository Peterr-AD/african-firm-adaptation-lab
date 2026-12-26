"""PDF versions of the paper and the summary, from their Markdown files.

    python -m src.visualization.build_pdf            # both
    python -m src.visualization.build_pdf paper      # one

mistune reads the Markdown and Typst sets the pages (`pip install typst`; no
browser and no LaTeX). Page size, columns, type sizes and rules follow the
layout common to management journals, with the free TeX Gyre fonts in
`assets/fonts`. It is a working paper and says so: no journal's name, logo,
volume, ISSN or DOI may appear on it.

The Markdown stays plain. This file turns `Name, 2005` and `Name (2005)` into
author-year citations with a link on the year, sets the reference list in the
short journal style, and splits a caption into a title and a note.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import mistune
import typst

ROOT = Path(__file__).resolve().parents[2]
REPORTS, FONTS = ROOT / "reports", ROOT / "assets" / "fonts"
NAMES = ("paper", "summary")

# ------------------------------------------------------- what the front page says

REPOSITORY = "https://github.com/Peterr-AD/african-firm-adaptation-lab"
AFFILIATION = "Department of Computer Engineering, Hali\u00e7 University, 34060 Istanbul, T\u00fcrkiye"
EMAIL = "peteradepoju07@gmail.com"
ORCID = "https://orcid.org/0009-0007-6233-8292"
MASTHEAD = ("WORKING PAPER", "Version of December 26, 2026", "Not peer reviewed, not yet published")
BESIDE_ABSTRACT = (("Status:", "Working paper"), ("Copyright:", "\u00a9 2026 Peter Adepoju"))
SUPPLEMENT = "Technical report, data, and code:"
KEYWORDS = ("organizational search", "noisy evaluation", "decision thresholds",
            "organization design", "human\u2013AI decision making", "NK simulation")
RUNNING = "How Much Evidence Before a Change?"
RUNNING_2 = "Working paper, December 2026, \u00a9 2026 Peter Adepoju"
BIOGRAPHY = ("is a final-year student of computer engineering at Hali\u00e7 University, Istanbul. His research "
             "applies machine learning and simulation to networks, organization design, and decisions shared "
             "between people and AI.")

COLUMN = ("fig3",)                                 # figures drawn for one column (237 pt wide)
ABBREVIATIONS = {
    "Academy of Management Journal": "Acad. Management J.", "AEA Papers and Proceedings": "AEA Papers Proc.",
    "American Economic Review": "Amer. Econom. Rev.",
    "Journal of Economics & Management Strategy": "J. Econom. Management Strategy",
    "Journal of Management": "J. Management", "Journal of Political Economy": "J. Political Econom.",
    "Journal of Theoretical Biology": "J. Theoret. Biol.", "Management Science": "Management Sci.",
    "Molecular Diversity": "Molecular Diversity", "Nature Human Behaviour": "Nature Human Behav.",
    "Organization Science": "Organ. Sci.", "Psychological Science": "Psych. Sci.",
    "Schmalenbach Business Review": "Schmalenbach Bus. Rev.",
    "Strategic Management Journal": "Strategic Management J.", "Strategy Science": "Strategy Sci."}

# --------------------------------------------------------------------- the layout

STYLE = r"""
#let blue = rgb("#194081")
#let ink = rgb("#231f20")
#let heros = "TeX Gyre Heros"
#set document(title: "@TITLE@", author: "@AUTHOR@")
#set text(font: ("TeX Gyre Pagella", "TeX Gyre Heros"), size: 10pt, fill: ink, lang: "en", region: "us", hyphenate: true,
  top-edge: .7em, bottom-edge: -.3em)
#set par(justify: true, leading: 2pt, spacing: 2pt, first-line-indent: 10pt)
#set page(width: 584.67pt, height: 782.87pt, columns: @COLUMNS@,
  margin: (left: @SIDE@, right: @SIDE@, top: 69.4pt, bottom: 53.4pt),
  background: context {
    let n = counter(page).get().first()
    let line-at(y, body, side) = place(top + side, dx: if side == left { 46pt } else { -45.7pt }, dy: y, body)
    if n > 1 {
      let where = if calc.even(n) { right } else { left }
      let other = if calc.even(n) { left } else { right }
      line-at(35.9pt, text(font: heros, size: 7.5pt)[*@SHORT@:* _@RUNNING@_], where)
      line-at(45.6pt, text(font: heros, size: 6.5pt)[@RUNNING2@], where)
      line-at(44.4pt, text(size: 10pt)[#n], other)
      place(top + left, dx: 46pt, dy: 55.4pt, line(length: 492.97pt, stroke: .5pt))
    } else {
      place(top + center, dy: 748pt, text(size: 8pt)[1])
    }
  })
#set columns(gutter: 18pt)
#set list(indent: 0pt, body-indent: 5pt, spacing: 2pt, marker: text(size: 8pt, sym.bullet))
#set enum(indent: 0pt, body-indent: 5pt, spacing: 2pt)
#show list: set block(above: 6pt, below: 6pt)
#show enum: set block(above: 6pt, below: 6pt)
#set super(typographic: false, size: .7em, baseline: -.35em)
#set sub(typographic: false, size: .7em, baseline: .2em)
#show heading: set text(font: heros, weight: "bold", fill: blue, hyphenate: false)
#show heading: set par(justify: false, first-line-indent: 0pt)
#show heading: it => {
  let (size, above, below) = (@HEADS@).at(it.level - 1)
  block(above: above, below: below, sticky: true, text(size: size, it.body))
}
#let numbered(number, title) = grid(columns: (auto, 1fr), column-gutter: .45em, number, title)
#let run-in(body) = text(font: heros, size: 9.5pt, weight: "bold", fill: blue, body)
#let caption(label, title) = block(width: 100%, sticky: true, below: 6pt, par(first-line-indent: 0pt, justify: false, leading: 2pt,
  text(size: 9pt, hyphenate: false)[#text(font: heros, weight: "bold", fill: blue, label)#h(.6em)#title]))
#let notes(word, body) = block(width: 100%, above: 7pt, par(first-line-indent: 0pt, leading: 1.8pt, text(size: 8pt, hyphenate: false)[_#(word)._#h(.5em)#body]))
#let wide(body) = @WIDE@
#let narrow(body) = place(auto, float: true, clearance: 16pt, block(width: 100%, align(left, body)))
#let data(cols, aligns, head, ..cells) = {
  let last = calc.quo(cells.pos().len(), cols.len())
  set text(size: 8pt, hyphenate: false)
  set par(justify: false, leading: 1.6pt, first-line-indent: 0pt)
  table(columns: cols, align: (x, y) => aligns.at(x) + (if y == 0 { bottom } else { top }), stroke: none,
    inset: (x, y) => (left: if x == 0 { 0pt } else { 5pt }, right: if x == cols.len() - 1 { 0pt } else { 5pt },
                      top: if y == 1 { 4.5pt } else if y == 0 { 4pt } else { 1.5pt }, bottom: if y == 0 or y == last { 4pt } else { 1.5pt }),
    table.hline(stroke: .5pt), table.header(..head), table.hline(stroke: .5pt),
    ..cells, table.hline(stroke: .5pt))
}
#let gap(body) = block(width: 100%, fill: rgb("#fff2a8"), stroke: .6pt + rgb("#c9a800"), inset: 6pt, above: 8pt, below: 8pt, par(first-line-indent: 0pt, body))
#let equation(number, body) = block(width: 100%, above: 8pt, below: 8pt, grid(columns: (1fr, auto, 1fr), [], body, align(right, number)))
#let back(body) = { set text(size: 9pt); set par(first-line-indent: 9pt); body }
#let entry(body) = block(breakable: false, width: 100%, spacing: 2pt, par(first-line-indent: 0pt, hanging-indent: 16pt, leading: 2pt, text(size: 8pt, body)))
#let orcid = box(baseline: .3pt, circle(radius: 3.9pt, fill: rgb("#a6ce39"), inset: 0pt, align(center + horizon,
  text(font: heros, size: 4.6pt, weight: "bold", fill: white, top-edge: "cap-height", bottom-edge: "baseline")[iD])))
"""

SMALL = set("a an and as at but by for from in into nor of on or per the to versus via with".split())


def title_case(text: str) -> str:
    """Every word but the small ones gets a capital; a word that has one stays."""
    words = text.split(" ")
    out = []
    for i, word in enumerate(words):
        bare = word.strip("\"'(),.?:\u201c\u201d")
        first = i == 0 or i == len(words) - 1 or words[i - 1].endswith((".", ":", "?"))
        if bare and (first or bare not in SMALL) and bare[0].islower():
            at = word.index(bare[0])
            word = word[:at] + word[at].upper() + word[at + 1:]
        out.append(word)
    return " ".join(out)


def quoted(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def esc(text: str) -> str:
    """Text that Typst prints as it stands: ranges get an en dash, and Greek
    letters are set in italics like the other symbols."""
    text = re.sub(r"(?<![\w./])(\d+)-(\d+)(?![\w/]|\.\d)", "\\1\u2013\\2", text)
    text = re.sub(r"([\\#$*_`<>@=\-+/\[\]~;()])", r"\\\1", text)
    text = re.sub(r"^\.", r"\\.", text)
    text = re.sub("([\u2080-\u2089]+)", lambda m: f"#sub[{''.join(str(ord(c) - 0x2080) for c in m[1])}]", text)
    return re.sub("([\u03c3\u03c1])", r"#emph[\1]", text)


def plain(node) -> str:
    if isinstance(node, list):
        return "".join(map(plain, node))
    return node.get("raw", "") if "children" not in node else plain(node["children"])


class Reference:
    """One entry of the reference list, as written in the Markdown file."""
    SHAPE = re.compile(r"(?P<who>.+?) \((?P<year>\d{4})\)\. (?P<rest>.+)", re.S)

    def __init__(self, node: dict, number: int):
        self.label = f"ref-{number}"
        self.text = plain(node)
        parts = self.SHAPE.match(self.text)
        self.year = parts["year"]
        self.people = [(name.removeprefix("and ").strip(), "".join(re.findall(r"[^\W\d_]", initials)))
                       for name, initials in re.findall(r"([^,]+), ((?:[^\W\d_]\.[ -]?)+)(?:, |$)", parts["who"])]
        if not self.people:
            raise ValueError(f"no author found in: {self.text[:80]}")
        self.rest = parts["rest"]
        names = [n for n, _ in self.people]
        self.short = names[0] if len(names) == 1 else f"{names[0]} and {names[1]}" if len(names) == 2 else f"{names[0]} et al."
        forms = [f"{names[0]} and colleagues", f"{names[0]} et al."]
        forms += [names[0]] if len(names) == 1 else [", ".join(names[:-1]) + " and " + names[-1]]
        self.pattern = re.compile(rf"(?<!\w)(?<!and )(?:{'|'.join(map(re.escape, forms))})(, | \(| ){self.year}(?!\d)")

    def cite(self, match: re.Match) -> str:
        return f"{self.short}{' (' if '(' in match[1] else ' '}\x01{self.label}|{self.year}\x02"

    def typst(self) -> str:
        who = ", ".join(f"{name} {initials}" for name, initials in self.people)
        rest = self.rest
        doi = re.search(r"\.? ?doi (10\.\S+?)(?=\.?(?:\s|$))\.?", rest)
        link = f"https://doi.org/{doi[1]}" if doi else None
        if doi:
            rest = rest[:doi.start()] + "." + rest[doi.end():]
        arxiv = re.search(r"arXiv (\d{4}\.\d{5})", rest)
        if arxiv:
            link, rest = f"https://arxiv.org/abs/{arxiv[1]}", rest.replace(arxiv[0], f"Preprint, arXiv:{arxiv[1]}.")
        out = esc(rest.strip())
        for full, short in sorted(ABBREVIATIONS.items(), key=lambda kv: -len(kv[0])):
            shape = re.compile(rf"([.?]) {re.escape(esc(full))} (\d+)(\\\([^)]*\\\))?, (?=\d)")
            if shape.search(out):
                out = shape.sub(lambda m: f"{m[1]} #emph[{esc(short)}] {m[2]}{m[3] or ''}:", out, count=1)
                break
        else:
            if not arxiv:
                raise ValueError(f"journal not in ABBREVIATIONS: {self.text[:90]}")
        out = re.sub("(?<=\\d)\u2013(?=\\d)", "\u2060\u2013\u2060", out)             # a page range stays on one line
        out += "" if out.endswith(".") else "."
        body = f"{esc(who)} \\({self.year}\\) {out}"
        return f'#entry[{f"""#link("{link}")[{body}]""" if link else body}] <{self.label}>'


class Typesetter:
    def __init__(self, name: str):
        self.paper = name == "paper"
        self.source = (REPORTS / f"{name}.md").read_text(encoding="utf-8")
        read = mistune.create_markdown(renderer="ast", plugins=["table"])
        self.tree = [n for n in read(self.source) if n["type"] != "blank_line"]
        self.references, inside = [], False
        self.targets = set(re.findall(r"^(?:\*|\*\*)((?:Figure|Table) \d+)\.", self.source, re.M))
        for node in self.tree:
            if node["type"] == "heading":
                inside = plain(node) == "References"
            elif node["type"] == "list" and inside:
                self.references = [Reference(item, i) for i, item in enumerate(node["children"])]
        self.equations = 0

    # ---------------------------------------------------------- inline text

    def text(self, raw: str) -> str:
        for ref in self.references:
            raw = ref.pattern.sub(ref.cite, raw)
        raw = raw.replace("\x02; ", "\x02, ")
        raw = re.sub(r"\b[Ss]ection(s?) (?=\d)", "Section\\1\u00a0", raw)

        def pointer(m):
            key = f"{m[1]} {m[2]}"
            return f"{m[1]}\u00a0\x01{key.lower().replace(' ', '-')}|{m[2]}\x02" if key in self.targets else m[0]
        raw = re.sub(r"\b(Figure|Table) (\d+)\b(?! of that)", pointer, raw)
        out = []
        for piece in re.split(r"(\x01[^\x02]+\x02|https?://[^\s,]+[^\s,.])", raw):
            if piece.startswith("\x01"):
                label, words = piece[1:-1].split("|")
                out.append(f"#link(<{label}>, text(fill: blue)[{words}])" if self.paper else esc(words))
            elif piece.startswith("http"):
                out.append(f'#link("{piece}", text(fill: blue)[{esc(piece)}])')
            elif piece:
                out.append(esc(piece))
        return "".join(out)

    def note(self, raw: str) -> str:
        """A note is italic as a whole in the Markdown file, so its symbols are
        set in italics here: K of 2, r = 0."""
        return re.sub(r"(?<!\w)([KNmr])(?= (?:\\=|of \d))", r"#emph[\1]", self.text(raw))

    def inline(self, nodes: list) -> str:
        out = []
        for n in nodes:
            kind = n["type"]
            if kind == "text":
                out.append(self.text(n["raw"]))
            elif kind in ("emphasis", "strong"):
                out.append(f"#{'emph' if kind == 'emphasis' else 'strong'}[{self.inline(n['children'])}]")
            elif kind == "codespan":
                out.append(f'#raw("{quoted(n["raw"])}")')
            elif kind == "link":
                out.append(f'#link("{n["attrs"]["url"]}", text(fill: blue)[{self.inline(n["children"])}])')
            elif kind in ("softbreak", "linebreak"):
                out.append(" ")
            else:
                raise ValueError(f"inline {kind}")
        return "".join(out)

    # --------------------------------------------------------------- blocks

    def table(self, node: dict) -> str:
        head, body = node["children"]
        heads = [c["children"] for c in head["children"]]
        rows = [[c["children"] for c in r["children"]] for r in body["children"]]
        columns, aligns = [], []
        for j, h in enumerate(heads):
            texts = [plain(r[j]) for r in rows]
            number = all(re.match(r"[+\u2212\-]?\d", x) and len(x) < 16 for x in texts)
            longest = max(map(len, texts + [max(plain(h).split() or [""], key=len)]))
            columns.append("1fr" if number and j else "auto" if longest <= 15 else f"{min(longest, 95) ** .62 / 4:.2f}fr")
            aligns.append("center" if number and j else "left")
        cells = ", ".join(f"[{self.inline(c)}]" for r in rows for c in r)
        return (f"#data(({', '.join(columns)},), ({', '.join(aligns)},), "
                f"({', '.join(f'[{self.inline(h)}]' for h in heads)},), {cells})")

    def items(self, node: dict) -> str:
        mark = "+" if node["attrs"].get("ordered") else "-"
        return "\n".join(f"{mark} " + " ".join(self.inline(b["children"]) for b in item["children"] if "children" in b)
                         for item in node["children"])

    def figure(self, image: dict, caption: dict) -> str:
        path = Path(image["attrs"]["url"])
        drawn = path.with_suffix(".svg")
        path = drawn if (REPORTS / drawn).exists() else path
        slim = any(k in path.name for k in COLUMN) and not self.paper
        picture = f'#align(center, image("{path.as_posix()}", width: {"206pt" if slim else "100%"}))'
        words = plain(caption)
        parts = re.match(r"(Figure \d+)\. (.+?[.?])(?: (.+))?$", words, re.S)
        if not parts:
            return f"#wide[\n{picture}\n#notes(\"Note\", [{self.note(words)}])\n]"
        label, title, rest = parts.groups()
        rest = re.sub(r"Takeaway: (\w)", lambda m: m[1].upper(), rest or "")
        note = f'\n#notes("{"Notes" if len(re.findall(r"[.?](?: |$)", rest)) > 1 else "Note"}", [{self.note(rest)}])' if rest else ""
        box = "narrow" if self.paper and any(k in path.name for k in COLUMN) else "wide"
        return (f"#{box}[\n#caption[{label}.][{self.text(title_case(title.rstrip('.')))}] #metadata(none) "
                f"<{label.lower().replace(' ', '-')}>\n{picture}{note}\n]")

    def front(self, title: str, author: str, abstract: str | None) -> str:
        left = "#linebreak()".join(f"#text(weight: \"bold\")[{esc(a)}] {esc(b)}" for a, b in BESIDE_ABSTRACT)
        top = [f'#place(top + left, dy: -10.4pt, text(font: heros, size: 7pt, weight: "bold", fill: blue)[#link("{REPOSITORY}")[{esc(REPOSITORY)}]])',
               *(f'#place(top + right, dy: {dy}pt, text(font: heros, size: {size}pt, weight: "bold", fill: blue)[{esc(words)}])'
                 for words, dy, size in zip(MASTHEAD, (-33.6, -20.2, -10.4), (11.5, 7, 7))),
               "#v(35pt)" if abstract else "#v(20pt)",
               f'#block(below: 11pt, par(first-line-indent: 0pt, justify: false, leading: 3pt, text(font: heros, size: 16pt, '
               f'weight: "bold", fill: blue, hyphenate: false)[{esc(title)}]))',
               f'#block(below: 5.5pt, text(font: heros, size: 8.5pt, weight: "bold")[{author}#super[a]])',
               f'#block(below: 4pt, text(size: 8pt)[#text(font: heros, weight: "bold")[#super[a]]#h(1.5pt){esc(AFFILIATION)}])',
               f'#block(below: 4pt, text(size: 8pt)[#text(font: heros, stretch: 75%, size: 7.5pt, weight: "bold")[Contact:] '
               f'#link("mailto:{EMAIL}", text(fill: blue)[{esc(EMAIL)}]), #box[#orcid#h(1.5pt)#link("{ORCID}", text(fill: blue, "{ORCID}"))] '
               f'\\({"".join(w[0] for w in author.split())}\\)])',
               "#block(spacing: 5pt, line(length: 100%, stroke: 1pt))"]
        if abstract:
            top += [f'#grid(columns: (132pt, 1fr), column-gutter: 12.4pt, '
                    f'par(first-line-indent: 0pt, justify: false, leading: 2.4pt, text(font: heros, stretch: 75%, size: 7.5pt)[{left}]), '
                    f'[#par(first-line-indent: 0pt, leading: 1.45pt, text(size: 9pt)[#text(font: heros, size: 8.5pt, weight: "bold")[Abstract.]#h(.5em){abstract}])'
                    f'#block(above: 5pt, below: 4pt, line(length: 100%, stroke: .5pt))'
                    f'#par(first-line-indent: 0pt, justify: false, text(size: 8pt)[#text(font: heros, stretch: 75%, size: 7.5pt, weight: "bold")[Supplemental Material:] '
                    f'{esc(SUPPLEMENT)} #link("{REPOSITORY}", text(fill: blue)[{esc(REPOSITORY)}]).])])',
                    "#block(above: 6pt, below: 4pt, line(length: 100%, stroke: .5pt))",
                    '#par(first-line-indent: 0pt, justify: false)[#text(font: heros, size: 8.5pt, weight: "bold")[Keywords:]#h(8pt)#text(font: heros, stretch: 75%, size: 8.5pt, '
                    f'weight: "bold", fill: blue)[{" #h(1pt)#sym.bullet#h(1pt) ".join(map(esc, KEYWORDS))}]]',
                    "#block(above: 4pt, below: 0pt, line(length: 100%, stroke: 1pt))"]
        return "\n".join(top)

    # ------------------------------------------------------------- the file

    def sections(self) -> dict:
        """Heading index -> True if its paragraphs with a bold lead become
        numbered subsections (a section that has no subsections of its own)."""
        heads = [i for i, n in enumerate(self.tree) if n["type"] == "heading"] + [len(self.tree)]
        out = {}
        for a, b in zip(heads, heads[1:]):
            if self.tree[a]["attrs"]["level"] == 2 and re.match(r"\d", plain(self.tree[a])):
                leads = sum(is_lead(n) for n in self.tree[a + 1:b])
                deeper = b < len(self.tree) and self.tree[b]["attrs"]["level"] == 3
                out[a] = leads >= 3 and not deeper
        return out

    def typst(self) -> str:
        tree, paper = self.tree, self.paper
        title, author = plain(tree[0]), plain(tree[1])
        style = STYLE
        for key, value in {"TITLE": quoted(title), "AUTHOR": author, "SHORT": author.split()[-1], "RUNNING2": esc(RUNNING_2),
                           "RUNNING": esc(RUNNING), "COLUMNS": "2" if paper else "1", "SIDE": "45.85pt" if paper else "64pt",
                           "HEADS": "(12pt, 24pt, 2.5pt), (10pt, 15pt, 2pt), (10pt, 15pt, 2pt)" if paper else "(11pt, 11pt, 2pt), (10pt, 9pt, 2pt), (10pt, 9pt, 2pt)",
                           "WIDE": 'place(auto, float: true, scope: "parent", clearance: 18pt, block(width: 100%, align(left, body)))' if paper
                           else "block(width: 100%, above: 8pt, below: 8pt, body)"}.items():
            style = style.replace(f"@{key}@", value)
        out = [style]
        if paper:
            head = self.front(title, author, self.inline(tree[3]["children"]))
            out.append(f'#place(top, float: true, scope: "parent", clearance: 18pt, block(width: 100%)[\n{head}\n])')
        else:
            out.append(self.front(title, author, None))
        promote = self.sections()
        i, fresh, split, section, sub, back = 4 if paper else 2, True, False, 0, 0, False
        while i < len(tree):
            n, kind = tree[i], tree[i]["type"]
            if kind == "heading":
                words, level = plain(n), n["attrs"]["level"] - 1
                number = re.match(r"([\d.]+?)\.? (.+)", words)
                if number and level == 1:
                    section, sub, split = number[1], 0, promote.get(i, False)
                if paper and not number and not back:
                    back = True
                if number:
                    out.append(f"{'=' * level} #numbered[{number[1]}.][{self.text(title_case(number[2]))}]")
                else:
                    out.append(f"{'==' if paper else '='} {self.text(title_case(words))}")
                fresh = True
            elif kind == "paragraph" and n["children"][0]["type"] == "image":
                out.append(self.figure(n["children"][0], tree[i + 1]))
                i += 1
            elif kind == "paragraph" and is_lead(n) and re.match(r"Table \d", plain(n)) and tree[i + 1]["type"] == "table":
                label, words = re.match(r"(Table \d+)\. (.+)", plain(n)).groups()
                body = (f"#caption[{label}.][{self.text(title_case(words))}] #metadata(none) <{label.lower().replace(' ', '-')}>\n"
                        f"{self.table(tree[i + 1])}")
                i += 1
                after = tree[i + 1] if i + 1 < len(tree) else {}
                if after.get("type") == "paragraph" and [c["type"] for c in after["children"]] == ["emphasis"]:
                    text = plain(after)
                    body += f'\n#notes("{"Notes" if text.count(". ") else "Note"}", [{self.note(text)}])'
                    i += 1
                out.append(f"#wide[\n{body}\n]")
            elif kind == "table":
                out.append(f"#wide[\n{self.table(n)}\n]")
            elif kind == "paragraph":
                children = n["children"]
                if paper and is_lead(n) and len(children) > 1:
                    lead = plain(children[0]).rstrip()
                    after = self.inline([{**children[1], "raw": children[1].get("raw", "").lstrip()}, *children[2:]]) \
                        if children[1]["type"] == "text" else self.inline(children[1:])
                    if split:
                        sub += 1
                        out += [f"== #numbered[{section}.{sub}.][{self.text(title_case(lead.rstrip('.')))}]",
                                f"#par(first-line-indent: 0pt)[{after}]"]
                    else:
                        out.append(f"{'' if fresh else '#v(12pt, weak: true)'}#par(first-line-indent: 0pt)[#run-in[{self.text(lead)}]#h(.45em){after}]")
                else:
                    words = self.inline(children)
                    words = f"#par(first-line-indent: 0pt)[{words}]" if fresh or is_lead(n) else words
                    if not paper and is_lead(n):
                        words = "#v(6pt, weak: true)" + words
                    out.append(f"#back[{words}]" if back else words)
                fresh = False
            elif kind == "list" and back and self.references:
                out += [ref.typst() for ref in self.references]
            elif kind == "list":
                out.append(self.items(n))
                fresh = True
            elif kind == "block_quote":
                words = " ".join(self.inline(c["children"]) for c in n["children"] if "children" in c)
                if "GAP" in words:
                    out.append(f"#gap[{words}]")
                else:
                    self.equations += 1
                    out.append(f"#equation[\\({self.equations}\\)][{words}.]")
                fresh = True
            else:
                raise ValueError(f"block {kind}")
            i += 1
        if paper:
            out.append("#block(above: 8pt, below: 5pt, line(length: 100%, stroke: .5pt))\n"
                       f"#par(first-line-indent: 10pt, leading: 2pt, text(size: 8pt)[#h(10pt)*{author}* {esc(BIOGRAPHY)}])")
        return "\n\n".join(out)


def is_lead(node: dict) -> bool:
    """A paragraph that opens with bold words."""
    return node["type"] == "paragraph" and node["children"][0]["type"] == "strong"


def build(name: str) -> Path:
    out = REPORTS / f"{name}.pdf"
    page = REPORTS / f"_{name}.typ"                      # beside the figures, removed below
    try:
        page.write_text(Typesetter(name).typst(), encoding="utf-8")
        typst.compile(str(page), output=str(out), root=str(REPORTS), font_paths=[str(FONTS)], ignore_system_fonts=True)
    finally:
        page.unlink(missing_ok=True)
    return out


if __name__ == "__main__":
    for wanted in sys.argv[1:] or NAMES:
        print(build(wanted))
