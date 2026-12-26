"""Compares every number in the texts with its table and writes `outputs/claims_check.md`.

    python -m src.checks.claims_check
"""

from __future__ import annotations

import sys

from src.checks import (
    claims_equal_looks, claims_objections, claims_paper, claims_propositions_dashboard, claims_report_countries_tools,
    claims_report_decide, claims_report_search, claims_report_threshold_checks, claims_report_thresholds,
    claims_report_validation, claims_website, website_sources)
from src.checks.claims import CLAIMS, FILES, ROOT, Claim

SETS = tuple(f for m in (
    claims_report_search, claims_report_decide, claims_report_countries_tools, claims_report_validation,
    claims_report_thresholds, claims_report_threshold_checks, claims_propositions_dashboard, claims_paper,
    claims_objections, claims_equal_looks, claims_website) for f in m.CLAIM_SETS)


def collect() -> list:
    CLAIMS.clear()
    for add in SETS:
        add()
    return list(CLAIMS)


REPORT = ROOT / "outputs" / "claims_check.md"
INTRO = """# Check of the numbers

Every number and result sentence in the paper, its
summary, the README, the dashboard, the website, the propositions file and sections 4 to 8 and 10
of the technical report was compared with the committed tables in `reports/tables/`.

Written by `python -m src.checks.claims_check`; do not edit by hand. The
checks themselves are in `src/checks/`. `tests/test_claims.py` repeats them, so
a number that changes in a table or in a text makes the test suite fail.

**How a claim is checked.** A sentence or table row with numbers is rebuilt
from the source table and must then be in the text word for word. A sentence
without numbers must be in the text, and a condition computed from the source
table must hold. For a corrected or removed sentence, the old wording must be
gone.

**What this does not check.** Descriptions of the model are checked by the
independent version (`independent_check.csv`), not here. That a
sentence matches its table does not show that the table is right, or that the
model says anything about real firms. Numbers the dashboard fills in from its
tables while it runs are tested in `tests/test_dashboard_data.py`. The plan is
a record of what was thought at the time and is not checked here.
"""


def _cell(text: str) -> str:
    return text.replace("**", "").strip().strip("|").replace("|", "\\|").strip()


def _table(head: tuple[str, ...], rows: list[tuple]) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(_cell(str(x)) for x in r) + " |" for r in rows])


def report(found: list[Claim]) -> str:
    def count(claims, status):
        return sum(c.status == status for c in claims)

    states = ("correct", "corrected", "removed")
    rows = [(name, *(count(own, s) for s in states), len(own)) for name in FILES
            if (own := [c for c in found if c.document == name])]
    rows.append(("All", *(count(found, s) for s in states), len(found)))
    fixed = [c for c in found if c.status == "corrected"]
    gone = [c for c in found if c.status == "removed"]
    parts = [INTRO, "## Counts\n", _table(("Where", *states, "claims"), rows),
             "\n## Corrected\n",
             _table(("Where", "Before", "Now", "What was wrong", "Source"),
                    [(c.where, c.was, c.text, c.why, c.source) for c in fixed]),
             "\n## Removed\n",
             _table(("Where", "Removed text", "Why", "Checked against"),
                    [(c.where, c.was, c.why, c.source) for c in gone]),
             "\n## All claims\n"]
    for name in FILES:
        own = [c for c in found if c.document == name and not c.removed]
        parts += [f"### {name}\n",
                  _table(("Claim", "Where", "Source table", "Status"),
                         [(c.text, c.where, c.source, c.status) for c in own]), ""]
    parts += ["## The website, sentence by sentence\n",
              "Every sentence that a visitor can read or hear, in the order of the page, with its source or the reason "
              "why it needs none. {} is a gap that the page fills from `site/data.js` or from the simulation it has just "
              "run. `tests/test_claims.py` fails if the website says something that is not listed here.\n",
              _table(("Sentence", "Source"), website_sources.rows())]
    return "\n".join(parts).rstrip() + "\n"


def main() -> int:
    found = collect()
    wrong = [c for c in found if not c.holds]
    for c in wrong:
        print(f"[{c.where}] found={c.found} true={c.true}: {c.text}")
    print(f"{len(found)} claims, {len(wrong)} wrong")
    if not wrong:
        REPORT.parent.mkdir(exist_ok=True)
        REPORT.write_text(report(found), encoding="utf-8", newline="\n")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
