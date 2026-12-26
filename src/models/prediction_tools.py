"""The final prediction tools (plan Amendment 6, 15.4-15.5): the final version
of the two tools. The pipeline of `prediction_tools_first.run_tool` on the new
settings, features and seeds, the country check on the second-look architecture
runs (Tool 1) and the A1 runs (Tool 2), prediction W1, and how often each
design wins. Writes `reports/tables/prediction_tools.csv`,
`data/processed/ml_hyperparameters_v2.json` and two figures.

The models learn what the simulation favours, not what real firms should do.

    python -m src.models.prediction_tools
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.models.recommend import HYPERPARAMETERS_V2
from src.models.train_predictor import (
    FINAL, NEAR_TIE, TOOLS, load_table, paired_bootstrap, performance_lost, score_values,
    train_values)
from src.models.prediction_tools_first import _log, country_features as first_country_features
from src.models.prediction_tools_first import draw, load as load_table_file, run_tool, save
from src.simulation.run_experiments import ROOT

TABLE_PATH = ROOT / "reports" / "tables" / "prediction_tools.csv"
WORKERS = 8
R_SPLIT = 0.5


# ------------------------------------------------------------ country check

def country_features(tool: int, r: float = 0.0) -> tuple[pd.DataFrame, dict]:
    """Profile cells as inputs of the final tools, and their simulated levels
    per seed. Tool 1: the 192 cells of the first version with the profile's
    move cost and the units' attention (4, or min(budget, 4) with budget
    attention). Tool 2: the 24 cells of A1 at the given r."""
    if tool == 1:
        frame, values = first_country_features(1)
        budget = frame["A"].where(frame["attention"] == "budget", 4)
        return frame.assign(unit_attention=np.minimum(budget, 4).astype(int)), values
    from src.simulation.joint_second_look_analysis import SEEDS, H11
    designs = TOOLS["2v2"]["designs"]
    hs = {s: H11(s, r) for s in SEEDS}
    prof = hs[SEEDS[0]].conds
    prof = prof[prof.set == "P"]
    frame = pd.DataFrame([{
        "country": c.label, "k": int(c.k), "sigma_h": float(c.sigma_h),
        "label_noise": float(c.train_noise), "budget": int(c.budget), "n_train": int(c.n_train),
        "turb": float(c.turb), "move_cost": float(c.move_cost), "r": r}
        for _, c in prof.iterrows()])
    values = {s: np.array([[h.values(i, d).mean() for d in designs] for i in prof.index])
              for s, h in hs.items()}
    return frame, values


# ----------------------------------------------------------------------- W1

def w1(cells: tuple, pickers: dict) -> pd.DataFrame:
    """The new Tool 1's boosting against the first version's on the 192
    profile cells (15.5). First version: its picks in prediction_tools_first.csv, scored
    on the same simulated levels."""
    from src.models.train_predictor import features
    frame, values = cells
    designs = list(TOOLS["1v2"]["designs"])
    old = load_table_file()
    old_detail = old["country_detail"]
    old_detail = old_detail[old_detail.tool == 1].reset_index(drop=True)
    names, numbers = ["country", "attention", "structure"], ["k", "A", "rho", "sigma"]
    if not (old_detail[names] == frame[names]).all(axis=None) \
            or not np.allclose(old_detail[numbers], frame[numbers], atol=1e-6):
        raise RuntimeError("the profile cells are not in the same order")
    old_picks = np.array([designs.index(d) for d in old_detail["boosting_pick"]])
    new_picks = pickers["boosting"].pick(features(frame, "1v2"))
    rows = []
    for seed, v in values.items():
        a, b = performance_lost(v, old_picks), performance_lost(v, new_picks)
        table = old["countries"]
        stated = table[(table.tool == 1) & (table.picker == "boosting") & (table.seed == seed)]
        if abs(a.mean() - stated["mean_loss"].iloc[0]) > 1e-6:
            raise RuntimeError("the first version's loss is not reproduced")
        d = paired_bootstrap(a, b, seed=TOOLS["1v2"]["seeds"]["aux"])
        rows.append({"prediction": "W1", "seed": seed, "cells": len(a), "first_version": a.mean(),
                     "final_version": b.mean(), "first_minus_final": d[0], "lo": d[1], "hi": d[2],
                     "first_max": a.max(), "final_max": b.max(),
                     "first_near_best": (a <= NEAR_TIE).mean(),
                     "final_near_best": (b <= NEAR_TIE).mean(),
                     "in_verdict": seed == next(iter(values)),
                     "verdict": "supported" if b.mean() < a.mean() else "not supported"})
    return pd.DataFrame(rows)


# ----------------------------------------------------------- how often each wins

def win_counts(tool: int, version: int = 2, frame: pd.DataFrame | None = None) -> pd.DataFrame:
    """How many settings each design wins (highest mean), per seed, over all
    settings and, where `r` is a feature, for r below and at least 0.5; and
    in how many it is within 0.005 of the best design."""
    key = FINAL[tool] if version == 2 else tool
    frame = load_table(key) if frame is None else frame
    groups = {"all": np.ones(len(frame), dtype=bool)}
    if "r" in frame:
        low = (frame["r"] < R_SPLIT).to_numpy()
        groups.update({"r < 0.5": low, "r >= 0.5": ~low})
    rows = []
    for name, values in (("train", train_values(frame, key)),
                         ("score", score_values(frame, key))):
        for group, sel in groups.items():
            v = values[sel]
            best = v.argmax(axis=1)
            for d, design in enumerate(TOOLS[key]["designs"]):
                rows.append({"tool": tool, "version": version, "seed": TOOLS[key]["seeds"][name],
                             "group": group, "settings": int(sel.sum()), "design": design,
                             "wins": int((best == d).sum()),
                             "within_0.005": int((v.max(axis=1) - v[:, d] <= NEAR_TIE).sum()),
                             "mean_loss": float((v.max(axis=1) - v[:, d]).mean())})
    return pd.DataFrame(rows)


def second_look_by_r(frame: pd.DataFrame | None = None) -> pd.DataFrame:
    """Tool 2 sample, scoring seed: advisory with a recheck minus voting with
    a recheck, and each against its one-look version, in five bands of r."""
    frame = load_table("2v2") if frame is None else frame
    seed = TOOLS["2v2"]["seeds"]["score"]
    band = np.minimum((frame["r"] / 0.19).astype(int), 4)
    rows = []
    for a, b in (("advisory_recheck", "voting_recheck"), ("advisory_recheck", "ai_advisory"),
                 ("voting_recheck", "hybrid_voting"), ("human_recheck", "human_only")):
        d = (frame[f"{a}_{seed}"] - frame[f"{b}_{seed}"]).to_numpy()
        for i in range(5):
            sel = (band == i).to_numpy()
            m, se = d[sel].mean(), d[sel].std(ddof=1) / np.sqrt(sel.sum())
            rows.append({"comparison": f"{a} - {b}", "r_low": 0.19 * i, "r_high": 0.19 * (i + 1),
                         "n": int(sel.sum()), "diff": m, "lo": m - 1.96 * se, "hi": m + 1.96 * se})
    return pd.DataFrame(rows)


def second_look_by_noise(frame: pd.DataFrame | None = None) -> pd.DataFrame:
    """Tool 2 sample, both seeds: advisory with a recheck minus voting with a
    recheck in bands of the manager's noise, for r below and at least 0.5,
    and how often each is the best of the ten designs. Exploratory, added
    after the runs to explain why voting with a recheck wins most settings
    here but not among the profiles (whose noise is 0.03 to 0.09)."""
    frame = load_table("2v2") if frame is None else frame
    a, b = "advisory_recheck", "voting_recheck"
    edges = (0.01, 0.04, 0.06, 0.08, 0.10, 0.15)
    designs = list(TOOLS["2v2"]["designs"])
    low = (frame["r"] < R_SPLIT).to_numpy()
    rows = []
    for values, seed in ((train_values(frame, "2v2"), TOOLS["2v2"]["seeds"]["train"]),
                         (score_values(frame, "2v2"), TOOLS["2v2"]["seeds"]["score"])):
        best = values.argmax(axis=1)
        diff = values[:, designs.index(a)] - values[:, designs.index(b)]
        for lo, hi in zip(edges[:-1], edges[1:]):
            band = ((frame["sigma_h"] > lo) & (frame["sigma_h"] <= hi)).to_numpy()
            for group, part in (("all", np.ones(len(frame), bool)), ("r < 0.5", low),
                                ("r >= 0.5", ~low)):
                sel = band & part
                if sel.sum() < 2:
                    continue
                m, se = diff[sel].mean(), diff[sel].std(ddof=1) / np.sqrt(sel.sum())
                rows.append({"comparison": f"{a} - {b}", "seed": seed, "group": group,
                             "noise_low": lo, "noise_high": hi, "n": int(sel.sum()),
                             "diff": m, "lo": m - 1.96 * se, "hi": m + 1.96 * se,
                             "advisory_recheck_wins": int((best[sel] == designs.index(a)).sum()),
                             "voting_recheck_wins": int((best[sel] == designs.index(b)).sum())})
    return pd.DataFrame(rows)


def main() -> None:
    cells1 = country_features(1)
    results = {1: run_tool("1v2", cells1, WORKERS), 2: run_tool("2v2", country_features(2), WORKERS)}
    pred = w1(cells1, results[1]["_pickers"])
    results[1]["w1"] = pred
    _log("  W1:\n" + pred.T.to_string(header=False))
    from src.models.prediction_tools_first import country_check
    repeat = country_check(results[2]["_pickers"], "2v2", country_features(2, 0.8))[0]
    results[2]["countries_r08"] = repeat
    results[1]["wins"] = win_counts(1)
    results[2]["wins"] = win_counts(2)
    results[2]["second_look_by_r"] = second_look_by_r()
    results[2]["second_look_by_noise"] = second_look_by_noise()
    wins = results[2]["wins"]
    _log("  Tool 2 wins, training seed:\n" + wins[wins.seed == TOOLS["2v2"]["seeds"]["train"]]
         .pivot(index="design", columns="group", values="wins").to_string())
    save(results, TABLE_PATH, HYPERPARAMETERS_V2)
    draw(results, "_v2")
    _log(f"wrote {TABLE_PATH}")


if __name__ == "__main__":
    main()
