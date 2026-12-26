"""Tables for the threshold checks: a wider bar for the units, and the country profiles with a
bar (plan Amendment 9, section 18). Writes `reports/tables/threshold_checks.csv`.

The bar is chosen on the choosing seed only. The results of the country cells
come from both scoring seeds together, and each seed is reported too.

    python -m src.simulation.threshold_checks_analysis
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.simulation import thresholds_analysis as thr_a
from src.simulation import thresholds_experiments as thr
from src.simulation import threshold_checks_experiments as w
from src.simulation.validation_analysis import (
    FAMILY_NAMES, FAMILY_OF, H_DESIGNS, RECHECK_ROWS, TABLES, ci, verdict)

TABLE_PATH = TABLES / "threshold_checks.csv"
SMALL = 0.005
ALL_BARS = w.BARS + w.WIDE_BARS
VERSIONS = ("none", "simple", "tuned")
SIMPLE = w.BARS.index(w.SIMPLE_BAR)


# --------------------------------------------- check 1, a wider bar for units

def nine_bars(seed: int, structure: str, k: int, sigma: float) -> np.ndarray:
    """The Part 2 levels of the threshold runs with the three wider bars added for the
    units: (design, 9 bars, L). Other designs have NaN there."""
    old = thr.load_level("P2", seed, structure, k, sigma)
    out = np.full((old.shape[0], len(ALL_BARS), old.shape[2]), np.nan)
    out[:, :len(w.BARS)] = old
    labels = thr.p2_labels()
    rows = [labels.index(label_of(d)) for d in w.wide_designs()]
    out[rows, len(w.BARS):] = w.load_w(seed, structure, k, sigma)
    return out


def label_of(design) -> str:
    """The label that the threshold runs give a design."""
    return thr.p2_labels()[thr.p2_designs().index(design)]


def best_bar(level: np.ndarray, bars: int) -> np.ndarray:
    """Index of the best of the first `bars` bars; ties go to the smaller."""
    mean = level[:, :bars].mean(axis=-1)
    return np.where(np.isnan(mean), -np.inf, mean).argmax(axis=1)


def check1() -> dict[str, pd.DataFrame]:
    from src.simulation.noisy_architectures import RHO_LEVELS, modular, rho_label
    labels, rows, edges = thr.p2_labels(), [], []
    grids = {"old": len(w.BARS), "wide": len(ALL_BARS)}
    for structure in thr.STRUCTURES:
        for k in thr.P2_K:
            for sigma in thr.SIGMAS:
                chooser = nine_bars(thr.SEED_CHOOSE, structure, k, sigma)
                chosen = {g: best_bar(chooser, size) for g, size in grids.items()}
                for g, picks in chosen.items():
                    edges += [{"grid": g, "design": name, "structure": structure, "k": k,
                               "sigma": sigma, "bar": ALL_BARS[i]} for name, i in zip(labels, picks)]
                for seed in thr.SCORE_SEEDS:
                    level = nine_bars(seed, structure, k, sigma)
                    for g, picks in chosen.items():
                        tuned = level[np.arange(len(labels)), picks]
                        for rho in RHO_LEVELS:
                            q = rho_label(rho)
                            for a in thr.P2_ATTENTION:
                                at = {"C": f"C{a}", "CR": f"CR{a}", "D": f"D@{q}", "DR": f"DR@{q}",
                                      "M1cap": modular(1, rho, cap=a).name}
                                x = {d: tuned[labels.index(n)] for d, n in at.items()}
                                mean = {d: float(y.mean()) for d, y in x.items()}
                                head = max(("C", "CR"), key=mean.get)
                                units = max(("D", "DR"), key=mean.get)
                                gap, lo, hi = ci(x[units] - x[head])
                                others = max(v for d, v in mean.items() if d != "M1cap")
                                rows.append({
                                    "seed": seed, "grid": g, "structure": structure, "k": k,
                                    "links": thr_a.links(structure, k), "sigma": sigma, "rho": q,
                                    "A": a, "units_minus_head": gap, "lo": lo, "hi": hi,
                                    "best": max(mean, key=mean.get),
                                    "m1cap_lead": mean["M1cap"] - others,
                                    **{f"mean_{d}": v for d, v in mean.items()}})
    cells = pd.DataFrame(rows)
    counts = cells.assign(head=cells["hi"] < 0, units=cells["lo"] > 0,
                          propose=cells["best"] == "M1cap", ahead=cells["m1cap_lead"] >= SMALL,
                          behind=cells["m1cap_lead"] <= -SMALL)
    counts = counts.groupby(["seed", "grid", "links"], sort=False).agg(
        conditions=("k", "size"), head=("head", "sum"), units=("units", "sum"),
        propose_best=("propose", "sum"), propose_ahead_0005=("ahead", "sum"),
        propose_behind_0005=("behind", "sum")).reset_index()
    counts.insert(6, "neither", counts["conditions"] - counts["head"] - counts["units"])
    best = cells.groupby(["seed", "grid", "links", "best"]).size().rename("cells").reset_index()
    edges = pd.DataFrame(edges)
    edges["kind"] = edges["design"].str.split("@").str[0].where(
        edges["design"].str.contains("@") & edges["design"].str.startswith("D"),
        edges["design"].str.replace(r"[\d@].*", "", regex=True))
    top = {g: ALL_BARS[size - 1] for g, size in grids.items()}
    largest = edges["design"].str.startswith("D") & (edges["grid"] == "wide")
    limit = np.where(largest, top["wide"], top["old"])
    at_edge = edges.assign(at_edge=edges["bar"] == limit).groupby(["grid", "kind"]).agg(
        choices=("bar", "size"), at_edge=("at_edge", "sum")).reset_index()
    return {"w_counts": counts, "w_best": best, "w_edges": at_edge, "w_cells": cells}


# ------------------------------------------- check 2, the country profiles

def countries() -> list[str]:
    from src.simulation.supply_and_countries_experiments import load_index
    return load_index()["country_iso3"].tolist()


def ten(r0: np.ndarray, r80: np.ndarray, r: float) -> np.ndarray:
    """All ten designs at `r`: only the three that check twice depend on it."""
    out = r0.copy()
    if r:
        out[RECHECK_ROWS] = r80
    return out


def country_levels(profile: int, k: int, r: float) -> dict:
    """{(version, seed): (10, L)} and the chosen bars, for one country cell."""
    picks = w.chosen_bars(profile, k)
    bars = np.array(picks[0.0])
    if r:
        bars[RECHECK_ROWS] = picks[r]
    index = [w.BARS.index(b) for b in bars]
    out = {}
    for seed in w.SCORE_SEEDS:
        data = w.load_ca(seed, profile, k)
        level = ten(data["r0"], data["r80"], r)                      # (10, bar, L)
        out["none", seed] = level[:, 0]
        out["simple", seed] = level[:, SIMPLE]
        out["tuned", seed] = level[np.arange(len(level)), index]
    return {"levels": out, "bars": bars}


def family_means(mean: np.ndarray) -> np.ndarray:
    return np.array([mean[FAMILY_OF == f].max() for f in range(len(FAMILY_NAMES))])


def check2a() -> dict[str, pd.DataFrame]:
    rows = []
    for i, country in enumerate(countries()):
        for k in w.MAIN_K:
            for r in w.R_VALUES:
                cell = country_levels(i, k, r)
                pooled = {v: np.concatenate([cell["levels"][v, s] for s in w.SCORE_SEEDS], axis=1)
                          for v in VERSIONS}
                old = int(pooled["none"].mean(axis=1).argmax())
                old_family = int(family_means(pooled["none"].mean(axis=1)).argmax())
                for v in VERSIONS:
                    mean = pooled[v].mean(axis=1)
                    order = np.argsort(-mean, kind="stable")
                    first, second = int(order[0]), int(order[1])
                    lead, lo, hi = ci(pooled[v][first] - pooled[v][second])
                    family = family_means(mean)
                    by_seed = {s: int(cell["levels"][v, s].mean(axis=1).argmax())
                               for s in w.SCORE_SEEDS}
                    rows.append({
                        "country": country, "k": k, "r": r, "version": v,
                        "best": H_DESIGNS[first], "second": H_DESIGNS[second],
                        "lead": lead, "lo": lo, "hi": hi,
                        "changed": first != old, "old_best": H_DESIGNS[old],
                        "old_best_behind": mean[first] - mean[old],
                        "family": FAMILY_NAMES[int(family.argmax())],
                        "family_changed": int(family.argmax()) != old_family,
                        "old_family_behind": family.max() - family[old_family],
                        **{f"best_{s}": H_DESIGNS[b] for s, b in by_seed.items()},
                        **{f"family_{s}": FAMILY_NAMES[FAMILY_OF[b]] for s, b in by_seed.items()},
                        **{f"mean_{d}": x for d, x in zip(H_DESIGNS, mean)},
                        **({f"bar_{d}": b for d, b in zip(H_DESIGNS, cell["bars"])}
                           if v == "tuned" else {})})
    results = pd.DataFrame(rows)
    a, b = (f"best_{s}" for s in w.SCORE_SEEDS)
    fa, fb = (f"family_{s}" for s in w.SCORE_SEEDS)
    changes = []
    for (r, v), g in results.groupby(["r", "version"], sort=False):
        changes.append({
            "r": r, "version": v, "cells": len(g), "changed": int(g["changed"].sum()),
            "old_best_behind_0005": int((g["old_best_behind"] >= SMALL).sum()),
            "family_changed": int(g["family_changed"].sum()),
            "old_family_behind_0005": int((g["old_family_behind"] >= SMALL).sum()),
            "lead_ge_0005": int((g["lead"] >= SMALL).sum()),
            "differs_between_seeds": int((g[a] != g[b]).sum()),
            "family_differs_between_seeds": int((g[fa] != g[fb]).sum())})
    return {"ca_results": results, "ca_changes": pd.DataFrame(changes)}


def check2b() -> dict[str, pd.DataFrame]:
    """Stability over the 100 draws, by the rule of 16.3."""
    means = {}
    for draw in range(w.N_DRAWS):
        for k in w.MAIN_K:
            data = w.load_cb(draw, k)
            means[draw, k] = {key: x.mean(axis=-1) for key, x in data.items()}
    rows = []
    for r in w.R_VALUES:
        for c, country in enumerate(countries()):
            for k in w.MAIN_K:
                for v, version in enumerate(("simple", "tuned")):
                    m = np.stack([ten(means[d, k]["r0"][c, v], means[d, k]["r80"][c, v], r)
                                  for d in range(w.N_DRAWS)])         # (draws, 10)
                    win, best = m.argmax(axis=1), m.max(axis=1)
                    family = np.stack([m[:, FAMILY_OF == f].max(axis=1)
                                       for f in range(len(FAMILY_NAMES))], axis=1)
                    for level, names, winners, values in (
                            ("design", H_DESIGNS, win, m),
                            ("family", FAMILY_NAMES, FAMILY_OF[win], family)):
                        share = np.bincount(winners, minlength=len(names)) / len(m)
                        lead = best - np.sort(values, axis=1)[:, -2]
                        rows.append({
                            "level": level, "r": r, "version": version, "country": country, "k": k,
                            "n_draws": len(m), "top": names[int(share.argmax())],
                            "top_share": share.max(), "verdict": verdict(share.max()),
                            "lead_ge_small_share": (lead >= SMALL).mean(),
                            **{f"win_{n}": x for n, x in zip(names, share)}})
    table = pd.DataFrame(rows)
    saved = pd.read_csv(TABLES / "country_stability.csv", low_memory=False)
    saved = saved[saved["level"].isin(("design", "family"))].dropna(axis=1, how="all")
    parts = [saved.assign(version="none")[["level", "r", "version", "country", "k", "top",
                                           "top_share", "verdict"]], table]
    counts = pd.concat(parts, ignore_index=True).groupby(
        ["level", "r", "version", "verdict"]).size().unstack(fill_value=0).reset_index()
    old = saved.set_index(["level", "r", "country", "k"])["top"]
    table["same_top_as_no_bar"] = [
        old[row.level, row.r, row.country, row.k] == row.top for row in table.itertuples()]
    return {"cb_stability": table, "cb_counts": counts}


# --------------------------------------------------------------------- table

def save(tables: dict[str, pd.DataFrame]) -> None:
    frames = [t.assign(table=name)[["table", *t.columns]] for name, t in tables.items()]
    pd.concat(frames, ignore_index=True).to_csv(TABLE_PATH, index=False, float_format="%.6f")


def main() -> None:
    tables = {**check1(), **check2a(), **check2b()}
    save(tables)
    with pd.option_context("display.width", 220, "display.max_columns", 30,
                           "display.max_rows", 200):
        for name in ("w_counts", "w_best", "w_edges", "ca_changes", "cb_counts"):
            print(f"\n{name}\n{tables[name].round(4).to_string(index=False)}")


if __name__ == "__main__":
    main()
