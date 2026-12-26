"""The independent version of the model stays independent,
passes its own checks, and its committed comparison still holds."""

import ast
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.stats import chi2

from tests.independent import model

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "reports" / "tables" / "independent_check.csv"


def test_it_imports_nothing_from_the_main_code():
    allowed = {"itertools", "math", "numpy"}
    for path in (ROOT / "tests" / "independent").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                assert {a.name.split(".")[0] for a in node.names} <= allowed, path
            if isinstance(node, ast.ImportFrom):
                assert node.level == 0 and node.module.split(".")[0] in allowed, path


def test_its_landscapes_behave_as_the_memo_says():
    """One peak at K = 0; about 161 at K = 8; the height of the best peak
    rises from 0.67 to 0.79 (technical report, section 4)."""
    rng = np.random.default_rng(5)
    flat = [model.Landscape(0, "random", rng) for _ in range(150)]
    rough = [model.Landscape(8, "random", rng) for _ in range(150)]
    assert {land.count_peaks() for land in flat[:20]} == {1}
    assert np.mean([land.count_peaks() for land in rough]) == pytest.approx(161, abs=4)
    assert np.mean([land.best for land in flat]) == pytest.approx(0.67, abs=0.02)
    assert np.mean([land.best for land in rough]) == pytest.approx(0.79, abs=0.01)


def test_block_links_stay_in_the_unit_while_they_can():
    land = model.Landscape(4, "block", np.random.default_rng(1))
    for d, links in enumerate(land.links):
        assert len(set(links)) == 4 and d not in links
        assert sum(j // 4 == d // 4 for j in links) == 3


def test_the_committed_comparison_agrees():
    t = pd.read_csv(TABLE)
    t = t[t["reading"] == "as read"]
    assert len(t) == len(model.CELLS) == 12
    np.testing.assert_allclose(t["difference"], t["independent"] - t["main"], atol=2e-6)
    np.testing.assert_allclose(t["z"], t["difference"] / t["se"], atol=0.02)
    assert t["z"].abs().max() <= 3 and (t["z"] ** 2).sum() < chi2.ppf(0.99, 12)


@pytest.mark.parametrize("cell", [0, 3, 6, 8])
def test_a_small_rerun_is_close_to_the_main_code(cell):
    row = pd.read_csv(TABLE).query("reading == 'as read'").iloc[cell]
    level = model.run_cell(model.CELLS[cell], 30, 6, seed=777)
    se = np.hypot(level.std(ddof=1) / np.sqrt(len(level)), row["se"])
    assert abs(level.mean() - row["main"]) < 4 * se
