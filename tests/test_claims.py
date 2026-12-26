"""The check of the numbers: no number in the README, the dashboard,
the propositions file or technical report sections 4 to 7 and 10 may drift from its table."""

import re

from src.checks.claims_check import ROOT, collect, report
from src.checks.website_sources import unlisted_and_gone


def test_every_claim_holds():
    wrong = [f"{c.where}: {c.text or c.was}" for c in collect() if not c.holds]
    assert not wrong, "\n".join(wrong)


def test_the_report_lists_every_claim_and_every_table_it_names_exists():
    found = collect()
    text = report(found)
    assert f"| {len(found)} |" in text and "WRONG" not in text
    for name in {n for c in found for n in re.split(r"[ ,]+", c.source) if re.fullmatch(r"[a-z]+(?:_[a-z]+)+", n)}:
        assert (ROOT / "reports" / "tables" / f"{name}.csv").exists(), name


def test_the_check_can_fail():
    from src.checks.claims import Claim
    c = Claim("README", "this sentence is not in the file", "none")
    assert not c.holds and c.status == "WRONG"


def test_every_sentence_of_the_website_has_a_source():
    """`website_sources.py` lists each one, and nothing that is no longer there."""
    assert unlisted_and_gone() == ([], [])
