"""The paper and its summary: the abstract, sources, wording and form. The numbers
are compared with their tables in `tests/test_claims.py`."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = (ROOT / "reports" / "paper.md").read_text(encoding="utf-8")
SUMMARY = (ROOT / "reports" / "summary.md").read_text(encoding="utf-8")
CHECK = (ROOT / "reports" / "literature_check.md").read_text(encoding="utf-8")
BODY, REFERENCES = PAPER.split("## References\n")
# Known from the abstract only, so not cited. Two more are cited for no more than
# their abstracts say (Kauffman and Weinberger, 1989; Levitan and Kauffman, 1995).
ABSTRACT_ONLY = ("De Toni", "Straitouri", "Wall (")


def entries(text: str) -> dict[tuple[str, str], str]:
    """(first author, year) -> reference; Csaszar has two of 2013."""
    found = re.findall(r"^- (([^,]+),.*?\((\d{4})\)\. (.+))$", text, re.MULTILINE)
    return {(author, year, title[:20]): line for line, author, year, title in found}


def cited(text: str) -> set[tuple[str, str]]:
    """(first author, year) of every citation, such as 'Sah and Stiglitz (1986)'
    or '(Azevedo and colleagues, 2020; Sudijono and colleagues, 2024)'."""
    name = r"[A-Z][\w'\u2019-]+"
    pattern = rf"({name})(?:, {name})*(?: and (?:{name}|colleagues))?,? \(?((?:19|20)\d\d)\b"
    return {(a, y) for a, y in re.findall(pattern, text)}


def words(text: str) -> int:
    """Prose words: without tables and pictures."""
    lines = [x for x in text.splitlines() if not x.startswith(("|", "!"))]
    return len(re.sub(r"[*#>]", " ", " ".join(lines)).split())


def test_every_citation_is_a_checked_reference():
    listed = {(a, y) for a, y, _ in entries(REFERENCES)}
    checked = {(a, y) for a, y, _ in entries(CHECK)}
    assert cited(BODY) == listed
    assert cited(SUMMARY) <= listed <= checked


def test_references_repeat_the_checked_list():
    checked = entries(CHECK)
    for key, line in entries(REFERENCES).items():
        assert checked[key].startswith(line[:-1]) or line in checked[key], key


def test_nothing_rests_on_an_abstract():
    assert not [a for a in ABSTRACT_ONLY if a in PAPER + SUMMARY]
    assert "working paper version" in REFERENCES                      # Athey and colleagues (2020)
    assert "Kauffman and Weinberger (1989) and Levitan and Kauffman (1995) only in the abstract" in BODY


def test_the_abstract_fits_the_first_page():
    abstract = BODY.split("## Abstract\n")[1].split("## 1.")[0]
    assert words(abstract) <= 250


def test_wording():
    for text in (BODY, SUMMARY):
        assert not re.search(r"\b(?:we|our|us|novel|weeks? \d+\w?)\b", text, re.IGNORECASE)
        assert not re.search(r"\b(?:first to show|for the first time|bars?)\b(?! are)", text, re.IGNORECASE)
    first_result = BODY.index("### 5.1")
    for author in ("Rasmusen (1992)", "Sah and Stiglitz (1986)", "Baumann and Martignoni (2011)", "Albert (2025)"):
        assert BODY.index(author) < first_result


def test_figures_exist_and_are_at_most_six():
    pictures = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", PAPER)
    assert len(pictures) <= 6 and all((ROOT / "reports" / x).is_file() for x in pictures)
    captions = re.findall(r"^\*Figure \d\..*$", PAPER, re.MULTILINE)
    assert len(captions) == len(pictures) and not any("Takeaway" in c for c in captions)


def test_the_fourteen_predictions_are_stated_and_every_failure_is_shown():
    said = "wrote the predictions for the last fourteen tests before they were run; six held and eight failed."
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert f"and he {said}" in BODY and f"and I {said}" in readme
    rows = [x for x in PAPER.split("**Table 6.")[1].split("\n\n*B1 and")[0].splitlines() if "| **no** |" in x]
    failed = [x.split("|")[1].strip() for x in rows if re.search(r"\*\*(Fails|Both fail)\.\*\*", x)]
    assert failed == ["A1", "B1a", "B1d", "B2a, B2b", "B3b", "E2, E3"]
    assert [x.split("|")[1].strip() for x in rows if "Supported" in x] == ["A2, A3", "B1b, B1c", "B3a", "E1"]


def test_the_pdfs_are_there():
    for name in ("paper", "summary"):
        assert (ROOT / "reports" / f"{name}.pdf").read_bytes().startswith(b"%PDF")


def test_the_readme_says_how_it_was_made():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "## How this was made" in text and "## Statement on the use of AI tools" in PAPER
    links = [x for x in re.findall(r"\]\(([^)]+)\)", text) if not x.startswith("http")]
    assert links and all((ROOT / x).is_file() for x in links)
