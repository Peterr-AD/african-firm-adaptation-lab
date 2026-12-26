"""Voting with a second look, analysis (plan Amendment 6, 15.3): when both get a second
look, is it better for the manager to decide with the AI's advice, or for the
two to vote? Writes `reports/tables/joint_second_look.csv`.

Every comparison is a paired difference across the 200 landscapes (firm
results averaged over each landscape's 20 starts) with a 95% t interval. A
lead below 0.005 is reported as small.

    python -m src.simulation.joint_second_look_analysis
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.simulation.hybrid_coupling import SECOND_LOOK_DESIGNS
from src.simulation.decision_rights_experiments import load_results
from src.simulation.run_experiments import ROOT, _mean_ci
from src.simulation.second_look_analysis import (
    REGISTERED, SINGLE_PERSON, SMALL, _choose, diff_row)
from src.simulation.joint_second_look_experiments import R_REPEAT, RESULTS_DIR, SEED_MAIN, SEED_REP, h_name

SEEDS = (SEED_MAIN, SEED_REP)
TABLE_PATH = ROOT / "reports" / "tables" / "joint_second_look.csv"
ADVISORY, VOTING = "advisory_recheck", "voting_recheck"
GAINS = (("human_recheck", "human_only"), ("advisory_recheck", "ai_advisory"),
         ("voting_recheck", "hybrid_voting"))
MAIN_K = (2, 4, 6)


class H11:
    """A1 results of one seed at r = 0 or 0.8 (the three recheck designs are
    swapped in; no other design depends on r)."""

    def __init__(self, seed: int, r: float = 0.0):
        self.seed, self.r = seed, r
        self.res = load_results(h_name(0.0), seed, RESULTS_DIR)
        self.looks = np.load(RESULTS_DIR / str(seed) / "H.npz")["looks"].copy()     # (C, D, L)
        if r:
            if r != R_REPEAT:
                raise ValueError(f"r = {r} was not run")
            other = load_results(h_name(r), seed, RESULTS_DIR)
            looks = np.load(RESULTS_DIR / str(seed) / f"{h_name(r)}.npz")["looks"]
            for d in SECOND_LOOK_DESIGNS:
                self.res = self.res.with_design(other, d)
                self.looks[:, self.res.designs.index(d)] = looks[:, other.designs.index(d)]
        self.conds, self.designs = self.res.conditions, self.res.designs

    def values(self, i: int, design: str) -> np.ndarray:
        return self.res.landscape(i, design)

    def all(self, i: int) -> dict:
        return {d: self.values(i, d) for d in self.designs}

    def set_l(self, k: int, group: str = "all") -> tuple[dict, pd.Index]:
        """Each design's average over the set L settings at K, per landscape."""
        c = self.conds
        sel = (c.set == "L") & (c.k == k)
        if group != "all":
            sel &= (c.budget == 2) if group == "B=2" else (c.budget >= 3)
        idx = c.index[sel]
        return {d: np.mean([self.values(i, d) for i in idx], axis=0) for d in self.designs}, idx


def outcome(row: dict) -> str:
    """The 15.3 rule for advisory minus voting."""
    return "advisory" if row["lo"] > 0 else "voting" if row["hi"] < 0 else "not told apart"


def head_to_head(h: H11) -> pd.DataFrame:
    """advisory_recheck - voting_recheck for the 24 profile cells and set L."""
    rows = []

    def add(scope, name, k, budget, vals):
        d = diff_row(vals[ADVISORY], vals[VOTING])
        rows.append({"seed": h.seed, "r": h.r, "scope": scope, "country": name, "k": k,
                     "budget": budget, **d, "outcome": outcome(d),
                     "small": abs(d["diff"]) < SMALL,
                     "advisory_level": float(vals[ADVISORY].mean()),
                     "voting_level": float(vals[VOTING].mean())})

    for i, c in h.conds[h.conds.set == "P"].iterrows():
        add("profile", c.label, int(c.k), int(c.budget), h.all(i))
    for group in ("all", "B=2", "B>=3"):
        for k in MAIN_K:
            add("set L" if group == "all" else f"set L, {group}", "", k, np.nan,
                h.set_l(k, group)[0])
    return pd.DataFrame(rows)


def head_counts(heads: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (seed, r), g in heads[heads.scope == "profile"].groupby(["seed", "r"], sort=False):
        for group, s in (("all 24 cells", g), ("without B = 2", g[g.budget > 2]),
                         ("Nigeria", g[g.country == "NGA"])):
            rows.append({"seed": seed, "r": r, "cells_group": group, "cells": len(s),
                         "advisory_wins": int((s.outcome == "advisory").sum()),
                         "voting_wins": int((s.outcome == "voting").sum()),
                         "not_told_apart": int((s.outcome == "not told apart").sum()),
                         "small": int(s.small.sum()),
                         "advisory_wins_not_small": int(((s.outcome == "advisory") & ~s.small).sum()),
                         "voting_wins_not_small": int(((s.outcome == "voting") & ~s.small).sum()),
                         "mean_diff": float(s["diff"].mean())})
    return pd.DataFrame(rows)


def profile_table(h: H11) -> pd.DataFrame:
    """Every profile and K: the best of the ten designs and of the six
    registered (12.4 rule), each vote against the best single-person design,
    and what each second look adds."""
    rows = []
    for i, c in h.conds[h.conds.set == "P"].iterrows():
        vals = h.all(i)
        ten, six = _choose(vals), _choose({d: vals[d] for d in REGISTERED})
        best = max(SINGLE_PERSON, key=lambda d: vals[d].mean())
        row = {"seed": h.seed, "r": h.r, "country": c.label, "k": int(c.k), "budget": int(c.budget),
               "winner10": ten["winner"], "runner_up10": ten["runner_up"], "lead10": ten["lead"],
               "lead10_lo": ten["lead_lo"], "lead10_hi": ten["lead_hi"], "tied10": ten["tied_with"],
               "winner6": six["winner"], "lead6": six["lead"], "best_single": best}
        for name, d in (("vote", "hybrid_voting"), ("vote_recheck", VOTING)):
            x = diff_row(vals[d], vals[best])
            row.update({f"{name}_minus_best_single": x["diff"], f"{name}_mbs_lo": x["lo"],
                        f"{name}_mbs_hi": x["hi"]})
        rows.append(row)
    return pd.DataFrame(rows)


def gain_table(h: H11) -> pd.DataFrame:
    """Each recheck design minus its one-look version."""
    rows = []

    def add(scope, name, k, vals):
        for a, b in GAINS:
            rows.append({"seed": h.seed, "r": h.r, "scope": scope, "country": name, "k": k,
                         "comparison": f"{a} - {b}", **diff_row(vals[a], vals[b])})

    for i, c in h.conds[h.conds.set == "P"].iterrows():
        add("profile", c.label, int(c.k), h.all(i))
    for k in MAIN_K:
        add("set L", "", k, h.set_l(k)[0])
    return pd.DataFrame(rows)


def level_table(h: H11) -> pd.DataFrame:
    """Every design's level and its loss against the best design of the cell,
    both with 95% intervals, and the manager's looks per period."""
    rows = []

    def add(scope, name, k, budget, vals, looks):
        best = max(vals, key=lambda d: vals[d].mean())
        for d, v in vals.items():
            mean, lo, hi = _mean_ci(v)
            loss = {"diff": 0.0, "lo": 0.0, "hi": 0.0} if d == best else diff_row(vals[best], v)
            rows.append({"seed": h.seed, "r": h.r, "scope": scope, "country": name, "k": k,
                         "budget": budget, "design": d, "level": mean, "lo": lo, "hi": hi,
                         "best": best, "loss": loss["diff"], "loss_lo": loss["lo"],
                         "loss_hi": loss["hi"], "looks": looks[d]})

    for i, c in h.conds[h.conds.set == "P"].iterrows():
        add("profile", c.label, int(c.k), int(c.budget), h.all(i),
            {d: float(h.looks[i, j].mean()) for j, d in enumerate(h.designs)})
    for group in ("all", "B=2", "B>=3"):
        for k in MAIN_K:
            vals, idx = h.set_l(k, group)
            add("set L" if group == "all" else f"set L, {group}", "", k, np.nan, vals,
                {d: float(h.looks[idx, j].mean()) for j, d in enumerate(h.designs)})
    return pd.DataFrame(rows)


def build_summary() -> dict[str, pd.DataFrame]:
    hs = [H11(s, r) for r in (0.0, R_REPEAT) for s in SEEDS]
    heads = pd.concat([head_to_head(h) for h in hs], ignore_index=True)
    return {"head_to_head": heads, "counts": head_counts(heads),
            "profiles": pd.concat([profile_table(h) for h in hs], ignore_index=True),
            "gains": pd.concat([gain_table(h) for h in hs], ignore_index=True),
            "levels": pd.concat([level_table(h) for h in hs], ignore_index=True)}


def save_summary(tables: dict[str, pd.DataFrame]) -> None:
    frames = []
    for name, t in tables.items():
        t = t.copy()
        t.insert(0, "table", name)
        frames.append(t)
    TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(frames, ignore_index=True).to_csv(TABLE_PATH, index=False, float_format="%.6f")


def load_summary() -> dict[str, pd.DataFrame]:
    full = pd.read_csv(TABLE_PATH, low_memory=False)
    return {name: g.dropna(axis=1, how="all").drop(columns="table")
            for name, g in full.groupby("table", sort=False)}


def main() -> None:
    tables = build_summary()
    save_summary(tables)
    with pd.option_context("display.width", 200, "display.max_columns", 30,
                           "display.max_rows", 200):
        print(tables["counts"].round(4).to_string(index=False))
        h = tables["head_to_head"]
        print(h[(h.country == "NGA") | (h.scope != "profile")].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
