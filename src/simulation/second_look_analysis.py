"""Second look, analysis (plan Amendment 5, 14.5-14.7): predictions V1-V6,
the second-look maps, head office against the units alone, looks, the
country profiles, the gain against r, and the human-AI recheck designs.

Every comparison is a paired difference across the 200 landscapes (firm
results averaged over each landscape's 20 starts) with a 95% t interval. A
lead below 0.005 is reported as small.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.simulation.noisy_architectures import RHO_LEVELS, rho_label
from src.simulation.run_experiments import _mean_ci
from src.simulation.second_look_experiments import SEED_MAIN, SEED_REP, load_h, load_part

SEEDS = (SEED_MAIN, SEED_REP)
SMALL = 0.005
R1, R3 = rho_label(1.0), rho_label(1 / np.sqrt(3))
RHO_LABELS = tuple(rho_label(r) for r in RHO_LEVELS)
ATTENTION = (12, 6, 4, 2)


class Part:
    """A loaded Part A1 part: landscape means by condition and design."""

    def __init__(self, part: str, seed: int):
        self.part, self.seed = part, seed
        self.conds, self.labels, data = load_part(part, seed)
        self.values, self.head, self.unit = data[:, :, 0], data[:, :, 1], data[:, :, 2]

    def index(self, **where) -> int:
        mask = np.ones(len(self.conds), dtype=bool)
        for key, value in where.items():
            col = self.conds[key]
            mask &= np.isclose(col, value) if isinstance(value, float) else (col == value)
        hits = np.flatnonzero(mask)
        if len(hits) != 1:
            raise KeyError(f"{where} matches {len(hits)} conditions")
        return int(hits[0])

    def get(self, label: str, what: str = "values", **where) -> np.ndarray:
        return getattr(self, what)[self.index(**where), self.labels.index(label)]


def diff_row(a, b) -> dict:
    mean, lo, hi = _mean_ci(np.asarray(a) - np.asarray(b))
    return {"diff": mean, "lo": lo, "hi": hi}


# ----------------------------------------------------------------- V1-V6

def _row(pred, seed, cell, comparison, a, b, rule="beats", need=0.0) -> dict:
    row = {"prediction": pred, "seed": seed, "cell": cell, "comparison": comparison,
           **diff_row(a, b)}
    if rule == "beats":
        row["holds"] = bool(row["lo"] > 0 and row["diff"] >= need)
        row["margin"] = min(row["lo"], row["diff"] - need)
    elif rule == "not_lead":            # the CI of a - b does not lie entirely above zero
        row["holds"] = bool(row["lo"] <= 0)
        row["margin"] = -row["lo"]
    elif rule == "below":               # the whole CI of a - b lies below `need`
        row["holds"] = bool(row["hi"] < need)
        row["margin"] = need - row["hi"]
    row["small"] = bool(abs(row["diff"]) < SMALL)
    return row


def predictions(seed: int) -> list[dict]:
    a, r = Part("A", seed), Part("R", seed)
    rows = []
    for structure in ("block", "random"):
        for k in (2, 4, 6):
            cell = dict(structure=structure, k=k, sigma=0.10)
            w02 = dict(structure=structure, k=k, sigma=0.02)
            rows.append(_row("V1", seed, f"{structure} K{k} sigma 0.1", "CR12 - C12",
                             a.get("CR12", **cell), a.get("C12", **cell), need=0.02))
            rows.append(_row("V2", seed, f"{structure} K{k} sigma 0.02", "C12 - CR12",
                             a.get("C12", **w02), a.get("CR12", **w02)))
            for s in (0.05, 0.10):
                w = dict(structure=structure, k=k, sigma=s)
                for rho in (R1, R3):
                    cell = f"{structure} K{k} sigma {s:g} rho {rho}"
                    rows.append(_row("V5", seed, cell, f"DR@{rho} - D@{rho}",
                                     a.get(f"DR@{rho}", **w), a.get(f"D@{rho}", **w)))
                    if structure == "random" or k == 6:
                        rows.append(_row("V3", seed, cell, f"M1@{rho} - CR12",
                                         a.get(f"M1@{rho}", **w), a.get("CR12", **w),
                                         rule="not_lead"))
            if structure == "block" and k in (2, 4):
                w = dict(structure=structure, k=k, sigma=0.05)
                for rho in (R1, R3):
                    rows.append(_row("V4", seed, f"block K{k} sigma 0.05 rho {rho} A 4",
                                     f"M1cap4@{rho} - CR4", a.get(f"M1cap4@{rho}", **w),
                                     a.get("CR4", **w), need=0.01))
            wr = dict(structure=structure, k=k, sigma=0.10, r=0.8)
            rows.append(_row("V6", seed, f"{structure} K{k} sigma 0.1 r 0.8", "CR12 - C12",
                             r.get("CR12", **wr), r.get("C12", **wr), rule="below", need=0.02))
    return rows


def all_predictions() -> pd.DataFrame:
    return pd.DataFrame([row for seed in SEEDS for row in predictions(seed)])


def prediction_verdicts(preds: pd.DataFrame) -> pd.DataFrame:
    out = []
    for pred, g in preds.groupby("prediction", sort=True):
        row = {"prediction": pred}
        for seed in SEEDS:
            gs = g[g.seed == seed]
            row[f"holds_{seed}"] = int(gs["holds"].sum())
            row[f"of_{seed}"] = len(gs)
        row["supported"] = bool(g["holds"].all())
        closest = g.loc[g["margin"].idxmin()]
        row["closest"] = f"{closest['cell']}: {closest['comparison']} (seed {closest['seed']})"
        row["closest_diff"], row["closest_lo"], row["closest_hi"] = (
            closest["diff"], closest["lo"], closest["hi"])
        out.append(row)
    return pd.DataFrame(out)


def r_reference_check(seed: int) -> bool:
    """Part R's reference designs (unaffected by r) equal Part A exactly."""
    a, r = Part("A", seed), Part("R", seed)
    ok = True
    for ci, c in r.conds.iterrows():
        for lab in ("C12", "C4", f"D@{R1}", f"D@{R3}", f"M1@{R1}", f"M1@{R3}", f"M1cap4@{R1}",
                    f"M1cap4@{R3}"):
            x = a.get(lab, structure=c.structure, k=c.k, sigma=float(c.sigma))
            ok &= np.array_equal(x, r.values[ci, r.labels.index(lab)])
    return bool(ok)


# ------------------------------------------------------------------ maps

def _choose(vals: dict) -> dict:
    """Winner by mean, runner-up, lead with CI, and the 13.7 tie rule."""
    means = {k: float(v.mean()) for k, v in vals.items()}
    order = sorted(means, key=means.get, reverse=True)
    winner, runner = order[0], order[1]
    lead = diff_row(vals[winner], vals[runner])
    tied = [k for k in order[1:] if means[winner] - means[k] < SMALL
            or diff_row(vals[winner], vals[k])["lo"] <= 0]
    return {"winner": winner, "runner_up": runner, "lead": lead["diff"], "lead_lo": lead["lo"],
            "lead_hi": lead["hi"], "tied_with": ";".join(tied), "small": lead["diff"] < SMALL,
            "means": means}


def _better(vals: dict, names) -> str:
    return max(names, key=lambda k: vals[k].mean())


def second_look_map(seed: int, part: Part | None = None) -> pd.DataFrame:
    """One row per structure, K, sigma, rho and A (800 cells): the
    second-look map (C, CR, D, DR, M4, M1), its fair version (M4cap, M1cap
    when A < 7), the who-searches map (C, D, M4, M1; columns `who_searches_*`) on the new seeds, and the
    best head-office design (C, CR) against the best units-only design (D, DR)."""
    a = part or Part("A", seed)
    rows = []
    for ci, c in a.conds.iterrows():
        for r in RHO_LABELS:
            for att in ATTENTION:
                lab = {"C": f"C{att}", "CR": f"CR{att}", "D": f"D@{r}", "DR": f"DR@{r}",
                       "M4": f"M4@{r}", "M1": f"M1@{r}",
                       "M4cap": f"M4cap{att}@{r}" if att < 7 else f"M4@{r}",
                       "M1cap": f"M1cap{att}@{r}" if att < 7 else f"M1@{r}",
                       "TT": f"TT@{r}"}
                v = {k: a.values[ci, a.labels.index(x)] for k, x in lab.items()}
                row = {"seed": seed, "structure": c.structure, "k": int(c.k),
                       "sigma": float(c.sigma), "rho": r, "A": att}
                for name, keys in (("", ("C", "CR", "D", "DR", "M4", "M1")),
                                   ("fair_", ("C", "CR", "D", "DR", "M4cap", "M1cap")),
                                   ("who_searches_", ("C", "D", "M4", "M1"))):
                    ch = _choose({k: v[k] for k in keys})
                    ch.pop("means")
                    row.update({f"{name}{key}": val for key, val in ch.items()})
                row.update({f"mean_{k}": float(x.mean()) for k, x in v.items()})
                h, u = _better(v, ("C", "CR")), _better(v, ("D", "DR"))
                d = diff_row(v[u], v[h])
                row.update(head_design=h, units_design=u, units_minus_head=d["diff"],
                           units_minus_head_lo=d["lo"], units_minus_head_hi=d["hi"])
                rows.append(row)
    return pd.DataFrame(rows)


def map_counts(maps: pd.DataFrame, earlier: pd.DataFrame | None = None) -> pd.DataFrame:
    """How often each design wins, per seed and map (and the counts of the who-searches runs)."""
    out = []
    for seed, g in maps.groupby("seed"):
        for col, label in (("winner", "second look"), ("fair_winner", "second look, fair"),
                           ("who_searches_winner", "who-searches designs, new seeds")):
            for design, n in g[col].value_counts().items():
                out.append({"map": label, "seed": seed, "design": design, "cells": int(n)})
            tied = (g[col.replace("winner", "tied_with")].fillna("") != "").sum()
            out.append({"map": label, "seed": seed, "design": "(tied)", "cells": int(tied)})
    if earlier is not None:
        for seed, g in earlier.groupby("seed"):
            for col, label in (("winner", "who-searches runs"), ("winner_fair", "who-searches runs, fair")):
                for design, n in g[col].value_counts().items():
                    out.append({"map": label, "seed": int(seed), "design": design,
                                "cells": int(n)})
    return pd.DataFrame(out)


def crossover_units_head(maps: pd.DataFrame) -> pd.DataFrame:
    """For each structure, K, sigma > 0 and A: gap(rho) = best units-only
    (D, DR) minus best head office (C, CR), and its crossover in rho (13.7
    interpolation); also the who-searches crossover (best of D, M4 against C) on
    the new seeds."""
    from src.simulation.who_searches_analysis import crossover
    out = []
    for (seed, structure, k, sigma, att), g in maps.groupby(["seed", "structure", "k", "sigma", "A"]):
        if sigma == 0:
            continue
        g = g.set_index("rho")
        row = {"seed": seed, "structure": structure, "k": k, "sigma": sigma, "A": att}
        gaps = {r: g.loc[r, ["mean_D", "mean_DR"]].max() - g.loc[r, ["mean_C", "mean_CR"]].max()
                for r in RHO_LABELS}
        old = {r: g.loc[r, ["mean_D", "mean_M4"]].max() - g.loc[r, "mean_C"] for r in RHO_LABELS}
        row["cross"], row["cross_value"] = crossover(gaps)
        row["cross_who_searches"], row["cross_who_searches_value"] = crossover(old)
        row.update({f"gap_rho_{r}": v for r, v in gaps.items()})
        out.append(row)
    return pd.DataFrame(out)


# ---------------------------------------------------------------- levels

def level_table(part_name: str, seed: int) -> pd.DataFrame:
    """Every design's mean level with CI and its looks per period."""
    p = Part(part_name, seed)
    keys = [k for k in ("sigma", "r", "country", "attention", "A", "budget") if k in p.conds]
    rows = []
    for ci, c in p.conds.iterrows():
        for di, lab in enumerate(p.labels):
            v = p.values[ci, di]
            if np.isnan(v).all():
                continue
            mean, lo, hi = _mean_ci(v)
            head, unit = float(p.head[ci, di].mean()), float(p.unit[ci, di].mean())
            rows.append({"part": part_name, "seed": seed, "structure": c.structure, "k": int(c.k),
                         **{key: c[key] for key in keys}, "design": lab, "level": mean,
                         "lo": lo, "hi": hi, "head_looks": head, "unit_looks": unit,
                         "total_looks": head + unit})
    return pd.DataFrame(rows)


def looks_summary(levels: pd.DataFrame) -> pd.DataFrame:
    """Part A: each design's level and looks, averaged over K and structure,
    by sigma (seed 10109)."""
    a = levels[(levels.part == "A") & (levels.seed == SEED_MAIN)]
    return (a.groupby(["design", "sigma"])[["level", "head_looks", "unit_looks", "total_looks"]]
            .mean().reset_index())


# -------------------------------------------------------- gain against r

def gain_against_r(seed: int) -> pd.DataFrame:
    """CR - C (A 12 and 4) and DR - D (rho 1 and 1/sqrt 3) at r = 0 (Part A)
    and r = 0.5, 0.8, 0.95 (Part R)."""
    a, r = Part("A", seed), Part("R", seed)
    pairs = [("CR12", "C12"), ("CR4", "C4"), (f"DR@{R1}", f"D@{R1}"), (f"DR@{R3}", f"D@{R3}")]
    rows = []
    for structure in ("block", "random"):
        for k in (2, 4, 6):
            for s in (0.05, 0.10):
                for rv in (0.0,) + (0.5, 0.8, 0.95):
                    src = a if rv == 0 else r
                    w = dict(structure=structure, k=k, sigma=s)
                    if rv:
                        w["r"] = rv
                    for x, y in pairs:
                        rows.append({"seed": seed, "structure": structure, "k": k, "sigma": s,
                                     "r": rv, "comparison": f"{x} - {y}",
                                     **diff_row(src.get(x, **w), src.get(y, **w))})
    return pd.DataFrame(rows)


def gain_against_sigma(seed: int) -> pd.DataFrame:
    """Part A: CR(A) - C(A) and DR - D at every sigma, K, structure."""
    a = Part("A", seed)
    rows = []
    for ci, c in a.conds.iterrows():
        pairs = [(f"CR{att}", f"C{att}") for att in ATTENTION] + \
            [(f"DR@{r}", f"D@{r}") for r in RHO_LABELS]
        for x, y in pairs:
            rows.append({"seed": seed, "structure": c.structure, "k": int(c.k),
                         "sigma": float(c.sigma), "comparison": f"{x} - {y}",
                         **diff_row(a.values[ci, a.labels.index(x)], a.values[ci, a.labels.index(y)])})
    return pd.DataFrame(rows)


# -------------------------------------------------------------- countries

def country_table(seed: int) -> pd.DataFrame:
    """Part E: per profile, K, structure, rho and attention case, the winner
    of the second-look set (C, CR, D, DR, M4, M1), its fair version (M4cap,
    M1cap), the who-searches set on the new seeds, and best head office against
    best units-only."""
    e = Part("E", seed)
    rows = []
    for ci, c in e.conds.iterrows():
        for r in (R1, R3):
            lab = {"C": "C", "CR": "CR", "D": f"D@{r}", "DR": f"DR@{r}", "M4": f"M4@{r}",
                   "M1": f"M1@{r}", "M4cap": f"M4cap@{r}", "M1cap": f"M1cap@{r}", "TT": f"TT@{r}"}
            v = {k: e.values[ci, e.labels.index(x)] for k, x in lab.items()}
            row = {"seed": seed, "country": c.country, "structure": c.structure, "k": int(c.k),
                   "rho": r, "attention": c.attention, "A": int(c.A), "budget": int(c.budget),
                   "sigma": c.sigma, "turb": c.turb, "move_cost": c.move_cost}
            for name, keys in (("", ("C", "CR", "D", "DR", "M4", "M1")),
                               ("fair_", ("C", "CR", "D", "DR", "M4cap", "M1cap")),
                               ("who_searches_", ("C", "D", "M4", "M1"))):
                ch = _choose({k: v[k] for k in keys})
                ch.pop("means")
                row.update({f"{name}{key}": val for key, val in ch.items()})
            row.update({f"mean_{k}": float(x.mean()) for k, x in v.items()})
            row.update({f"looks_{k}": float(e.head[ci, e.labels.index(x)].mean()
                                            + e.unit[ci, e.labels.index(x)].mean())
                        for k, x in lab.items()})
            rows.append(row)
    return pd.DataFrame(rows)


# ================================================================ Part A2

SINGLE_PERSON = ("human_only", "human_recheck", "ai_advisory", "advisory_recheck",
                 "shortlist_always", "human_contestation")
REGISTERED = ("human_only", "ai_only", "ai_advisory", "ai_authority", "human_contestation",
              "hybrid_voting")


class HPart:
    """Part A2 results with the r = 0.8 recheck designs swapped in if asked."""

    def __init__(self, seed: int, r08: bool = False):
        res = load_h("H", seed)
        self.looks = np.load(_h_path("H", seed))["looks"].copy()        # (C, D, L)
        if r08:
            other = load_h("H_r80", seed)
            other_looks = np.load(_h_path("H_r80", seed))["looks"]
            for d in ("human_recheck", "advisory_recheck"):
                res = res.with_design(other, d)
                self.looks[:, res.designs.index(d)] = other_looks[:, other.designs.index(d)]
        self.res, self.seed, self.r = res, seed, 0.8 if r08 else 0.0
        self.conds = res.conditions

    def values(self, i: int, design: str) -> np.ndarray:
        return self.res.landscape(i, design)


def _h_path(name, seed):
    from src.simulation.second_look_experiments import RESULTS_DIR
    return RESULTS_DIR / str(seed) / f"{name}.npz"


def nigeria_question(h: HPart) -> pd.DataFrame:
    """For Nigeria's profile at K 2, 4, 6: voting against the best
    single-person design (14.7)."""
    rows = []
    for k in (2, 4, 6):
        i = h.res.one(set="P", label="NGA", k=k)
        vals = {d: h.values(i, d) for d in h.res.designs}
        best = max(SINGLE_PERSON, key=lambda d: vals[d].mean())
        d = diff_row(vals["hybrid_voting"], vals[best])
        verdict = "still wins" if d["lo"] > 0 else ("loses" if d["hi"] < 0 else "tied")
        rows.append({"seed": h.seed, "r": h.r, "k": k, "best_single": best,
                     "voting": float(vals["hybrid_voting"].mean()),
                     "best_single_level": float(vals[best].mean()), **d, "verdict": verdict,
                     "small": abs(d["diff"]) < SMALL,
                     "recheck_minus_plain_human": float((vals["human_recheck"]
                                                         - vals["human_only"]).mean()),
                     "recheck_minus_plain_advisory": float((vals["advisory_recheck"]
                                                            - vals["ai_advisory"]).mean())})
    return pd.DataFrame(rows)


def profile_table(h: HPart) -> pd.DataFrame:
    """Every profile and K: the winner of the nine designs and of the six
    registered (12.4 rule), voting against the best single-person design,
    and the recheck gains."""
    rows = []
    for i, c in h.conds[h.conds.set == "P"].iterrows():
        vals = {d: h.values(i, d) for d in h.res.designs}
        nine, six = _choose(vals), _choose({d: vals[d] for d in REGISTERED})
        best = max(SINGLE_PERSON, key=lambda d: vals[d].mean())
        dv = diff_row(vals["hybrid_voting"], vals[best])
        row = {"seed": h.seed, "r": h.r, "country": c.label, "k": int(c.k),
               "budget": int(c.budget), "winner9": nine["winner"], "lead9": nine["lead"],
               "lead9_lo": nine["lead_lo"], "tied9": nine["tied_with"],
               "winner6": six["winner"], "lead6": six["lead"], "best_single": best,
               "voting_minus_best_single": dv["diff"], "vbs_lo": dv["lo"], "vbs_hi": dv["hi"],
               **{f"mean_{d}": float(v.mean()) for d, v in vals.items()},
               **{f"looks_{d}": float(h.looks[i, h.res.designs.index(d)].mean())
                  for d in h.res.designs}}
        for x, y in (("human_recheck", "human_only"), ("advisory_recheck", "ai_advisory")):
            d = diff_row(vals[x], vals[y])
            row.update({f"{x}_gain": d["diff"], f"{x}_gain_lo": d["lo"], f"{x}_gain_hi": d["hi"]})
        rows.append(row)
    return pd.DataFrame(rows)


def set_l_table(h: HPart) -> pd.DataFrame:
    """Set L: each design's average over the settings at each K (all, B = 2,
    B >= 3), paired across landscapes, with voting minus the best
    single-person design."""
    rows = []
    lc = h.conds[h.conds.set == "L"]
    for k in (2, 4, 6):
        for group, sel in (("all", lc.k == k), ("B=2", (lc.k == k) & (lc.budget == 2)),
                           ("B>=3", (lc.k == k) & (lc.budget >= 3))):
            idx = lc.index[sel]
            if not len(idx):
                continue
            vals = {d: np.mean([h.values(i, d) for i in idx], axis=0) for d in h.res.designs}
            best = max(SINGLE_PERSON, key=lambda d: vals[d].mean())
            dv = diff_row(vals["hybrid_voting"], vals[best])
            top = max(vals, key=lambda d: vals[d].mean())
            rows.append({"seed": h.seed, "r": h.r, "k": k, "settings": group, "n": len(idx),
                         "best_overall": top, "best_single": best,
                         "voting_minus_best_single": dv["diff"], "vbs_lo": dv["lo"],
                         "vbs_hi": dv["hi"],
                         **{f"mean_{d}": float(v.mean()) for d, v in vals.items()},
                         **{f"looks_{d}": float(h.looks[idx, h.res.designs.index(d)].mean())
                            for d in h.res.designs}})
    return pd.DataFrame(rows)
