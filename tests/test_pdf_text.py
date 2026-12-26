"""Every sentence, table cell and reference of the paper and the summary is in
the text of its PDF, so the PDF is complete and was built from this version."""

import re
import unicodedata
from functools import cache
from pathlib import Path

import pytest

pytest.importorskip("typst")
pypdf = pytest.importorskip("pypdf")
from src.visualization.build_pdf import RUNNING, RUNNING_2, Typesetter  # noqa: E402

REPORTS = Path(__file__).resolve().parents[1] / "reports"


def bare(text: str) -> str:
    """Letters and digits only: hyphens at line ends, spaces, signs and case do
    not count."""
    return "".join(c for c in unicodedata.normalize("NFKC", text).lower() if c.isalnum())


HEADER = bare(f"Adepoju: {RUNNING} {RUNNING_2}")


@cache
def printed(name: str) -> str:
    pages = [bare(p.extract_text()) for p in pypdf.PdfReader(REPORTS / f"{name}.pdf").pages]
    return "".join(page.replace(HEADER, "", 1).removeprefix(str(i)) for i, page in enumerate(pages, 1))


def is_printed(words: str, text: str, pieces: int = 3) -> bool:
    """In one piece, or in at most three: a figure or a table may
    stand between two parts of a sentence."""
    if words in text:
        return True
    if pieces == 1:
        return False
    low, high = 0, len(words)
    while low < high:                                          # the longest opening part that is there
        middle = (low + high + 1) // 2
        low, high = (middle, high) if words[:middle] in text else (low, middle - 1)
    return low >= 8 and is_printed(words[low:], text, pieces - 1)


def sentences(name: str) -> list[str]:
    """The Markdown file cut into sentences and table cells, citations in the
    style of the PDF."""
    setter = Typesetter(name)
    out = []
    for block in re.split(r"\n\s*\n", setter.source.split("## References")[0]):
        if block.startswith("!["):
            continue
        if block.startswith("|"):
            rows = [r for r in block.splitlines() if not re.fullmatch(r"[|\-: ]+", r)]
            out += [cell for r in rows for cell in r.strip("|").split(" | ")]
            continue
        block = re.sub(r"^(?:#+ |> |- |\d\. )", "", block, flags=re.M).replace("\n", " ")
        block = re.sub(r"\]\([^)]*\)", "]", block)
        for ref in setter.references:
            block = ref.pattern.sub(lambda m, r=ref: f"{r.short} {r.year}", block)
        out += re.split(r"(?<=[.?!:])[*]*\s+(?=[*(]*[A-Z])", block)
    return [x for x in out if bare(x)]


@pytest.mark.parametrize("name, least", [("paper", 500), ("summary", 60)])
def test_every_sentence_is_in_the_pdf(name, least):
    found = sentences(name)
    assert len(found) >= least
    assert not [x for x in found if not is_printed(bare(x), printed(name))]


def test_every_reference_is_in_the_pdf():
    setter = Typesetter("paper")
    assert len(setter.references) >= 25
    for ref in setter.references:
        title = re.match(r".+?[.?](?= )", ref.rest)[0]
        who = "".join(name + initials for name, initials in ref.people)
        assert is_printed(bare(f"{who}{ref.year}{title}"), printed("paper")), ref.text[:80]


def test_a_missing_sentence_would_be_found():
    assert not is_printed(bare("This sentence was never written in the paper."), printed("paper"))


def test_the_summary_has_two_pages():
    assert len(pypdf.PdfReader(REPORTS / "summary.pdf").pages) == 2
