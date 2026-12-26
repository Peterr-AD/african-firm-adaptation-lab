"""The check of the numbers: what the paper, its summary, the README, the dashboard, the website, the
propositions file and the technical report say, checked against the committed tables.

Two kinds of check:

- `text`: a sentence or table row with gaps. The gaps are filled with values
  computed from the source table, and the result must be in the document word
  for word.
- `fact`: a sentence without numbers that can be filled in. It must be in the
  document, and a condition computed from the source table must be true.

`python -m src.checks.claims_check` runs all of them and writes
`outputs/claims_check.md`. `tests/test_claims.py` fails if one stops holding.
"""

from __future__ import annotations

import html
import re
import subprocess
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "reports" / "tables"
FILES = {"README": ("README.md",),
         "Paper": ("reports/paper.md",),
         "Summary": ("reports/summary.md",),
         "Report": ("reports/technical_report.md",),
         "Propositions": ("reports/model_design_and_propositions.md",),
         "Literature": ("reports/literature_check.md",),
         "Dashboard": ("app/views/overview.py", "app/views/test_a_firm.py",
                       "app/views/second_check.py", "app/views/who_decides.py",
                       "app/views/country_profiles.py", "app/views/method.py",
                       "app/components/findings.py", "app/components/propositions.py",
                       "app/components/settings.py", "app/components/designs.py",
                       "app/components/page.py"),
         "Website": ("site/index.html",)}


@dataclass
class Claim:
    where: str              # "Report 4", "README", "Dashboard, Overview", ...
    text: str               # what the document must say
    source: str
    true: bool = True       # the condition of a `fact`
    was: str = ""           # an earlier wording, if it was corrected
    why: str = ""           # what was wrong with it
    removed: bool = False

    @property
    def document(self) -> str:
        return re.split(r"[ ,]", self.where)[0]

    @property
    def found(self) -> bool:
        """Bold marks are ignored."""
        return flat(self.text).replace("**", "") in document(self.document).replace("**", "")

    @property
    def holds(self) -> bool:
        gone = not self.was or \
            flat(self.was).replace("**", "") not in document(self.document).replace("**", "")
        if self.removed:
            return gone
        return bool(self.found and self.true and gone)

    @property
    def status(self) -> str:
        if not self.holds:
            return "WRONG"
        return "removed" if self.removed else "corrected" if self.was else "correct"


CLAIMS: list[Claim] = []


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@lru_cache(maxsize=None)
def document(name: str) -> str:
    """The text of a document on one line. In the dashboard's code, adjacent
    string literals are joined, so sentences can be searched for."""
    parts = [(ROOT / f).read_text(encoding="utf-8") for f in FILES[name]]
    text = "\n".join(parts)
    if name == "Dashboard":
        text = re.sub(r'"\s*\n\s*f?"', "", text).replace('\\"', '"') + "\n" + rendered_findings()
    if name == "Website":
        text = html.unescape(re.sub(r"<!--.*?-->|<script.*?</script>|</?(?:b|a|output)\b[^>]*>", "", text, flags=re.S))
        from src.checks.website_text import of_script
        text = re.sub(r"<[^>]*>", " ", text) + "\n" + " ".join(of_script("site/app.js"))
    return flat(text)


def rendered_findings() -> str:
    """The four findings in full, then in short, numbers filled in.
    Run in a process of its own, with a stand-in for Streamlit's cache, so that
    the check also works where Streamlit is not installed."""
    code = ("import sys, types; st = types.ModuleType('streamlit');"
            "st.cache_data = st.cache_resource = lambda *a, **k: a[0] if a else (lambda f: f);"
            "sys.modules['streamlit'] = st; sys.path[:0] = ['app', '.'];"
            "from components import findings;"
            "every = findings.all_findings();"
            "print('\\n'.join([f['text'] for f in every] + [f['short'] for f in every]"
            " + [findings.better_ai_sentence()] + [f['plain'] for f in every]))")
    return subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout


def text(where: str, template: str, source: str, was: str = "", why: str = "", **values) -> None:
    CLAIMS.append(Claim(where, template.format(**values), source, True, was, why))


def fact(where: str, sentence: str, source: str, true, was: str = "", why: str = "") -> None:
    CLAIMS.append(Claim(where, sentence, source, bool(true), was, why))


def removed(where: str, sentence: str, source: str, why: str) -> None:
    CLAIMS.append(Claim(where, "", source, True, sentence, why, True))


# ------------------------------------------------------------- tables, numbers

def table(name: str, part: str | None = None) -> pd.DataFrame:
    """A fresh copy each time, so that no check can change a table for the next."""
    return _table(name, part).copy()


@lru_cache(maxsize=None)
def _table(name: str, part: str | None) -> pd.DataFrame:
    t = pd.read_csv(TABLES / f"{name}.csv", low_memory=False)
    if part is not None:
        t = t[t["table"] == part].dropna(axis=1, how="all").reset_index(drop=True)
    return t


def pick(t: pd.DataFrame, **where) -> pd.DataFrame:
    for column, value in where.items():
        t = t[t[column].isin(value) if isinstance(value, (tuple, list, set)) else t[column] == value]
    return t


def one(t: pd.DataFrame, **where) -> pd.Series:
    t = pick(t, **where)
    assert len(t) == 1, (where, len(t))
    return t.iloc[0]


def n(x: float, digits: int = 3, sign: bool = False) -> str:
    """0.0125 -> '0.013'; with sign '+0.013'; a true minus sign."""
    out = f"{x + (1e-9 if x >= 0 else -1e-9):{'+' if sign else ''}.{digits}f}"
    return out.replace("-", "\u2212")


def s(x: float, digits: int = 3) -> str:
    return n(x, digits, True)


def ci(row, a: str = "lo", b: str = "hi", digits: int = 3, sign: bool = False) -> str:
    return f"({n(row[a], digits, sign)} to {n(row[b], digits, sign)})"


def both(a: str, b: str, always: bool = False) -> str:
    """The main seed, and the other in brackets where it differs (or always)."""
    return a if a == b and not always else f"{a} [{b}]"


def rng(x, digits: int = 3, sign: bool = False) -> str:
    return f"{n(min(x), digits, sign)} to {n(max(x), digits, sign)}"
