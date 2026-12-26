"""The benchmark against Knudsen and Levinthal (2007)."""

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.checks import published_model as p

ROOT = Path(__file__).resolve().parents[1]


def committed() -> pd.DataFrame:
    return pd.read_csv(p.TABLE, dtype={"alpha": str})


def test_landscapes_have_the_scale_of_the_paper():
    rng = np.random.default_rng(1)
    for k in (0, 3, 6):
        value = p.landscape(rng, k=k)
        assert value.shape == (1024,)
        assert value.mean() == pytest.approx(0.5) and value.max() == pytest.approx(1.0)


def test_a_decision_depends_on_k_others():
    value = p.landscape(np.random.default_rng(2), n=6, k=0)
    gain = value[np.arange(64) ^ 1] - value                       # flip the first decision
    assert np.allclose(np.abs(gain), np.abs(gain[0]))              # the same everywhere at K = 0


def test_groups_accept_as_their_structure_says():
    f = np.linspace(0, 1, 101)
    everyone = np.random.default_rng(3).random((200_000, 6)) < 0.7
    assert p.FORMS["hierarchy"](0.7) == pytest.approx(everyone.all(axis=1).mean(), abs=0.004)
    assert p.FORMS["polyarchy"](0.7) == pytest.approx(everyone.any(axis=1).mean(), abs=0.004)
    for name, form in p.FORMS.items():
        assert form(0.0) == pytest.approx(0) and form(1.0) == pytest.approx(1), name
        assert (np.diff(form(f)) >= -1e-9).all(), name
        assert (form(f) <= p.FORMS["polyarchy"](f) + 1e-9).all(), name
        assert (form(f) >= p.FORMS["hierarchy"](f) - 1e-9).all(), name


def test_a_perfect_judge_never_gets_worse_and_a_paid_look_takes_time():
    value = p.landscape(np.random.default_rng(4))
    level = [p.search(value, "one", np.inf, np.random.default_rng(5), periods=t) for t in (0, 5, 50, 250)]
    assert level == sorted(level)
    after_one = p.search(value, "two_looks_paid", np.inf, np.random.default_rng(6), periods=1)
    assert after_one == p.search(value, "two_looks_paid", np.inf, np.random.default_rng(6), periods=0)


def test_the_table_is_what_the_code_gives():
    runs = np.array([p.one_landscape(i) for i in range(3)])
    assert runs.shape == (3, len(p.FORMS), len(p.ALPHAS))
    t = committed().pivot(index="form", columns="alpha", values="mean")
    columns = ["perfect" if np.isinf(a) else f"{a:g}" for a in p.ALPHAS]
    gap = runs.mean(axis=0) - t.loc[list(p.FORMS), columns].to_numpy()
    assert np.abs(gap).max() < 0.08                                 # three landscapes of the 100


def test_the_report_shows_the_numbers_of_the_table():
    text = (ROOT / "reports" / "literature_check.md").read_text(encoding="utf-8").replace("\u2212", "-")
    t = committed().set_index(["form", "alpha"])
    for alpha in ("1", "2", "3", "5", "10", "20", "perfect"):
        row = re.search(rf"^\| {alpha} \| \d.*$", text, re.M).group(0)
        paid = t.loc[("two_looks_paid", alpha)]
        cells = [f"{t.loc[(f, alpha), 'mean']:.3f} / {t.loc[(f, alpha), 'paper_figure_8']:.2f}"
                 for f in ("one", "hierarchy", "polyarchy")]
        cells.append(f"{paid['minus_one_look']:+.3f} (\u00b1{paid['minus_one_look_ci']:.3f})")
        assert row == f"| {alpha} | " + " | ".join(cells) + " |"
