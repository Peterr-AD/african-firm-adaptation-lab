"""A wider bar for the units and the country profiles with a bar
(plan Amendment 9, 18.4), written before any run."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from src.simulation import noisy_architectures as na
from src.simulation import validation_experiments as val
from src.simulation import thresholds_experiments as wb
from src.simulation import threshold_checks_analysis as chk_a
from src.simulation import threshold_checks_experiments as chk
from src.simulation.hybrid_coupling import simulate
from src.simulation.decision_rights_experiments import _fresh


# 1. the wider bars ------------------------------------------------------------

def test_wider_bars_equal_separate_runs_and_the_part_2_code():
    args = (77, "random", 4, 0.05, 0, 3)
    wide = chk.task_w(*args)["level"]
    seqs = na.landscape_streams(77, "random", 4, 200)[:3]
    lands, starts = na.build_landscapes(seqs, 12, 4, "random", 20)
    for i, d in ((0, na.decentralized(1.0)), (7, na.decentral_recheck(0.4))):
        d = replace(d, bar=3.5)
        run = na.simulate(lands, starts, [d], na.NoiseParams(sigma=0.05, turb=0.05),
                          [s[2] for s in seqs])
        assert np.array_equal(wide[i, 1], run.level(d.name, 21).reshape(3, 20).mean(axis=1))
    labels = [wb.p2_labels().index(d.name) for d in chk.wide_designs()]
    assert len(labels) == 8 and labels == list(range(8, 16))
    old = wb.task_p2(*args)["level"][labels]
    assert np.array_equal(chk.task_w(*args, bars=wb.BARS)["level"], old)
    assert set(chk.WIDE_BARS).isdisjoint(wb.BARS)


# 2. the profiles with every bar ------------------------------------------------

def test_profiles_without_a_bar_equal_the_validation_code():
    params = chk.profile_params("baseline", 4)
    assert len(params) == chk.N_PROFILES
    new = chk.task_ca(77, 5, 4, 0, 2)
    old = val._hybrid_levels(77, 4, 0, 2, [params[5]])
    assert np.array_equal(new["r0"][:, 0], old["r0"][0])
    assert np.array_equal(new["r80"][:, 0], old["r80"][0])


def test_each_bar_of_a_profile_equals_a_separate_run():
    p = chk.profile_params("baseline", 2)[0]
    new = chk.task_ca(77, 0, 2, 0, 1)
    (landscape, starts, seq), = val._hybrid_landscapes(77, 2, 0, 1)
    for r, key in zip(chk.R_VALUES, ("r0", "r80")):
        run = simulate(landscape, starts, replace(p, bar=1.5, recheck_r=r), _fresh(seq),
                       designs=chk.designs_at(r))
        got = [run.level(d, 21).mean() for d in chk.designs_at(r)]
        assert np.array_equal(new[key][:, wb.BARS.index(1.5), 0], got)


# 3. every design with its own bar ------------------------------------------------

def test_every_design_runs_with_its_own_bar(monkeypatch):
    tuned = {0.0: (0.0, 0.5, 1.0, 1.0, 1.5, 2.0, 2.5, 0.5, 1.0, 1.5), 0.8: (2.0, 0.5, 1.0)}
    monkeypatch.setattr(chk, "chosen_bars", lambda profile, k: tuned)
    monkeypatch.setattr(chk, "N_PROFILES", 2)
    monkeypatch.setattr(chk, "profile_params", lambda name, k, _f=chk.profile_params: _f(name, k)[:2])
    got = chk.task_cb(3, 2, 0, 1)
    (landscape, starts, seq), = val._hybrid_landscapes(9009, 2, 0, 1)
    p = chk.profile_params("draw003", 2)[1]
    for r, key in zip(chk.R_VALUES, ("r0", "r80")):
        for v, bars in enumerate(((1.0,) * len(tuned[r]), tuned[r])):
            for d, (design, m) in enumerate(zip(chk.designs_at(r), bars, strict=True)):
                run = simulate(landscape, starts, replace(p, bar=m, recheck_r=r), _fresh(seq),
                               designs=(design,))
                assert got[key][1, v, d, 0] == run.level(design, 21).mean(), (r, v, design)


def test_with_no_bar_the_stability_runner_gives_the_validation_values():
    params = chk.profile_params("draw007", 6)[2]
    (landscape, starts, seq), = val._hybrid_landscapes(9009, 6, 0, 1)
    zero = {r: ((0.0,) * len(chk.designs_at(r)),) for r in chk.R_VALUES}
    new = chk.levels_with_bars(landscape, starts, params, seq, zero)
    old = val._hybrid_levels(9009, 6, 0, 1, [params])
    assert np.array_equal(new[0.0][0], old["r0"][0, :, 0])
    assert np.array_equal(new[0.8][0], old["r80"][0, :, 0])


# 4. choosing and scoring apart ------------------------------------------------------

def test_no_earlier_part_of_the_project_uses_the_seeds():
    assert chk.SEEDS == (13109, 13110, 13111)
    for path in (chk.ROOT / "src" / "simulation").rglob("*.py"):
        if not path.name.startswith("threshold_checks"):
            text = path.read_text(encoding="utf-8")
            assert not any(str(s) in text for s in chk.SEEDS), path


def test_the_bar_is_chosen_on_the_choosing_seed(monkeypatch):
    rng = np.random.default_rng(0)
    data = {s: {"r0": rng.normal(0.8, 0.001, (10, 6, 40)), "r80": rng.normal(0.8, 0.001, (3, 6, 40))}
            for s in chk.SEEDS}
    data[13109]["r0"][:, 2] += 0.1
    data[13109]["r80"][:] = 0.5                                     # all equal: the smallest bar
    for s in chk.SCORE_SEEDS:
        data[s]["r0"][:, 5] += 0.2
    monkeypatch.setattr(chk, "load_ca", lambda seed, profile, k: data[seed])
    chk.chosen_bars.cache_clear()
    try:
        assert chk.chosen_bars(0, 2) == {0.0: (1.0,) * 10, 0.8: (0.0,) * 3}
    finally:
        chk.chosen_bars.cache_clear()


def test_tasks_are_complete_and_named_apart():
    for part, n in {"W": 960, "CA": 3 * 24 * 4, "CB": 100 * 3 * 10}.items():
        tasks = chk.part_tasks(part)
        assert len(set(tasks)) == n == len({chk.task_path(part, t) for t in tasks})
    assert chk.MAX_WORKERS == 8
    with pytest.raises(ValueError):
        chk.part_tasks("X")


# 5. the tables ----------------------------------------------------------------------

TABLE = chk_a.TABLE_PATH


def part(name: str) -> pd.DataFrame:
    full = pd.read_csv(TABLE, low_memory=False)
    return full[full["table"] == name].dropna(axis=1, how="all").reset_index(drop=True)


def test_the_best_bar_skips_bars_that_were_not_run_and_prefers_the_smaller():
    level = np.full((2, 9, 3), np.nan)
    level[0, :6] = 0.5                                       # not a units design: six bars, all equal
    level[1] = np.arange(9)[:, None]                         # better and better
    assert chk_a.best_bar(level, 9).tolist() == [0, 8] and chk_a.best_bar(level, 6).tolist() == [0, 5]


def test_only_designs_that_check_twice_depend_on_r():
    r0, r80 = np.zeros((10, 6, 2)), np.ones((3, 6, 2))
    assert chk_a.ten(r0, r80, 0.0).sum() == 0
    changed = np.flatnonzero(chk_a.ten(r0, r80, 0.8).any(axis=(1, 2)))
    assert [chk_a.H_DESIGNS[i] for i in changed] == list(chk.designs_at(0.8))


def test_the_old_grid_gives_the_counts_of_the_threshold_runs():
    old = pd.read_csv(wb.ROOT / "reports" / "tables" / "thresholds.csv", low_memory=False)
    old = old[(old["table"] == "p2_counts") & (old["version"] == "tuned")]
    old = old.set_index(["seed", "links"])[["head", "units", "neither"]].astype(int)
    new = part("w_counts")
    for grid in ("old", "wide"):
        t = new[new["grid"] == grid].set_index(["seed", "links"])
        assert (t["head"] + t["units"] + t["neither"] == t["conditions"]).all()
        assert t["conditions"].sum() == 2 * 640
        if grid == "old":
            assert t.loc[old.index, old.columns].astype(int).equals(old)


def test_a_wider_grid_changes_the_units_only():
    cells = part("w_cells")
    key = ["seed", "structure", "k", "sigma", "rho", "A"]
    a, b = (cells[cells["grid"] == g].set_index(key) for g in ("old", "wide"))
    assert len(a) == len(b) == 2 * 640
    for d in ("C", "CR", "M1cap"):
        assert (a[f"mean_{d}"] == b[f"mean_{d}"]).all()
    assert (a["mean_D"] != b["mean_D"]).any()


def test_country_counts_follow_from_the_country_results():
    t, counts = part("ca_results"), part("ca_changes")
    assert len(t) == 2 * 3 * 24
    means = t[[f"mean_{d}" for d in chk_a.H_DESIGNS]]
    assert (means.idxmax(axis=1).str.removeprefix("mean_") == t["best"]).all()
    none = t[t["version"] == "none"].set_index(["r", "country", "k"])["best"]
    for _, row in counts.iterrows():
        g = t[(t["r"] == row["r"]) & (t["version"] == row["version"])]
        old = none.loc[list(zip(g["r"], g["country"], g["k"]))].to_numpy()
        assert int(row["cells"]) == 24 and int(row["changed"]) == (g["best"].to_numpy() != old).sum()


def test_stability_uses_all_draws_and_the_rule_of_the_validation():
    t = part("cb_stability")
    assert len(t) == 2 * 2 * 2 * 24 and set(t["n_draws"]) == {chk.N_DRAWS}
    limits = np.where(t["top_share"] > 0.7999, "stable", np.where(t["top_share"] > 0.5999, "leaning", "open"))
    assert (limits == t["verdict"]).all()
    counts = part("cb_counts")
    assert (counts[["stable", "leaning", "open"]].sum(axis=1) == 24).all() and len(counts) == 2 * 2 * 3
