"""Tables for the thresholds: is it the second look, or being harder to convince? (plan
Amendment 8, section 17). Writes `reports/tables/thresholds.csv` and
`reports/figures/gain_by_bar.png`.

Part 3 also runs over all 800 settings (Amendment 11, section 20). Those results
go to a file of their own, `reports/tables/all_settings.csv`, with the 600
added settings on their own and the three verdicts A1 to A3.

Three versions of every design: no bar (m = 0), the simple rule (m = 1) and the
tuned bar (the best m on SEED_CHOOSE). `choose` reads only SEED_CHOOSE and
`scored` refuses it, so no landscape that chose a bar enters a result.

    python -m src.simulation.thresholds_analysis                # the first 200 settings
    python -m src.simulation.thresholds_analysis --settings 800 # the 600 others, then all
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from src.simulation import thresholds_experiments as w
from src.simulation.validation_analysis import ci

TABLE_PATH = w.ROOT / "reports" / "tables" / "thresholds.csv"
ALL_SETTINGS_PATH = w.ROOT / "reports" / "tables" / "all_settings.csv"
FIGURE_PATH = w.ROOT / "reports" / "figures" / "gain_by_bar.png"
VERSIONS = ("none", "simple", "tuned")
SIMPLE = w.BARS.index(1.0)
SMALL = 0.005
AI_DECIDES = ("ai_only", "ai_authority")
NOISE_EDGES = (0.01, 0.04, 0.06, 0.08, 0.10, 0.15)            # the bands of the final prediction tools


# ------------------------------------------------- choosing and scoring apart

def choose(part: str, *cell) -> np.ndarray:
    """Index of the tuned bar for every design of a cell: the highest mean on
    the choosing seed; ties go to the smaller bar. Shape: that of the level
    array without its bar and landscape axes."""
    return w.load_level(part, w.SEED_CHOOSE, *cell).mean(axis=-1).argmax(axis=-1)


def scored(part: str, seed: int, *cell) -> np.ndarray:
    """The levels of a cell on a scoring seed."""
    if seed not in w.SCORE_SEEDS:
        raise ValueError(f"seed {seed} does not score results")
    return w.load_level(part, seed, *cell)


def versions(level: np.ndarray, chosen: np.ndarray) -> dict[str, np.ndarray]:
    """level (..., bar, L) -> {version: (..., L)}."""
    tuned = np.take_along_axis(level, chosen[..., None, None], axis=-2)[..., 0, :]
    return {"none": level[..., 0, :], "simple": level[..., SIMPLE, :], "tuned": tuned}


def diff(a: np.ndarray, b: np.ndarray) -> dict:
    mean, lo, hi = ci(np.asarray(a) - np.asarray(b))
    return {"diff": mean, "lo": lo, "hi": hi}


# ---------------------------------------------------------- Part 1, X1 to X4

def part1() -> dict[str, pd.DataFrame]:
    gains, by_bar, preds = [], [], []
    for structure in w.STRUCTURES:
        for k in w.P1_K:
            chosen = choose("P1", structure, k)                         # (sigma, r, design)
            for seed in w.SCORE_SEEDS:
                level = scored("P1", seed, structure, k)                # (sigma, r, design, bar, L)
                v = versions(level, chosen)
                for i, sigma in enumerate(w.SIGMAS):
                    for j, r in enumerate(w.P1_R):
                        for a, att in enumerate(w.P1_ATTENTION):
                            c, cr = (i, j, a), (i, j, a + len(w.P1_ATTENTION))
                            cell = {"seed": seed, "structure": structure, "k": k, "A": att,
                                    "sigma": sigma, "r": r}
                            base = v["none"][c]
                            for name, x, at in (("second look", v["none"], cr),
                                                ("simple rule", v["simple"], c),
                                                ("tuned bar", v["tuned"], c),
                                                ("second look, simple rule", v["simple"], cr),
                                                ("second look, tuned bar", v["tuned"], cr)):
                                bar = {"none": 0.0, "simple": 1.0}.get(
                                    "none" if name == "second look" else
                                    "simple" if "simple" in name else "tuned",
                                    w.BARS[chosen[at]])
                                gains.append({**cell, "firm": name, "bar": bar, **diff(x[at], base)})
                            for m, bar in enumerate(w.BARS):
                                for name, at in (("one look", c), ("second look", cr)):
                                    by_bar.append({**cell, "firm": name, "bar": bar,
                                                   "gain": float((level[at][m] - base).mean())})
                            if sigma == 0.10 and att in (4, 12):
                                preds += _predictions(cell, r, v, c, cr)
    gains, by_bar = pd.DataFrame(gains), pd.DataFrame(by_bar)
    twelve = gains[gains["A"].isin((4, 12))]
    table = twelve.groupby(["seed", "sigma", "r", "firm"], sort=False)["diff"].agg(
        ["mean", "min", "max", "size"]).reset_index()
    curve = by_bar[by_bar["A"].isin((4, 12))].groupby(
        ["seed", "sigma", "r", "firm", "bar"], sort=False)["gain"].mean().reset_index()
    bars = gains[gains["firm"].isin(("tuned bar", "second look, tuned bar"))
                 & (gains["seed"] == w.SEED_MAIN)]
    bars = bars.groupby(["sigma", "r", "firm", "bar"]).size().rename("cells").reset_index()
    preds = pd.DataFrame(preds)
    return {"p1_gains": gains, "p1_table": table, "p1_by_bar": curve, "p1_chosen": bars,
            "predictions": preds, "verdicts": verdicts(preds)}


def _predictions(cell: dict, r: float, v: dict, c: tuple, cr: tuple) -> list[dict]:
    """The rules of 17.5 for one cell. `margin`: distance from failing."""
    tuned, plain, second = v["tuned"][c], v["none"][c], v["none"][cr]
    out = []

    def add(name, comparison, d, margin, holds, **more):
        out.append({"prediction": name, **cell, "comparison": comparison, **d, "margin": margin,
                    "holds": bool(holds), "small": abs(d["diff"]) < SMALL, **more})

    if r == 0:
        d = diff(tuned, plain)
        add("X1", "tuned C - C", d, min(d["lo"], d["diff"] - 0.02), d["lo"] > 0 and d["diff"] >= 0.02)
        share = float((tuned - plain).mean() / (second - plain).mean())
        beyond = diff(tuned - plain, 0.6 * (second - plain))
        add("X2", "tuned C - C, as a share of CR - C", d, share - 0.6, share >= 0.6 and d["lo"] > 0,
            share=share, beyond_60=beyond["diff"], beyond_60_lo=beyond["lo"],
            beyond_60_hi=beyond["hi"])
        d = diff(v["tuned"][cr], tuned)
        add("X4", "tuned CR - tuned C", d, d["lo"], d["lo"] > 0)
    if r == 0.8:
        d = diff(tuned, second)
        add("X3", "tuned C - CR", d, min(d["lo"], d["diff"] - 0.01), d["lo"] > 0 and d["diff"] >= 0.01)
    return out


def verdicts(preds: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, g in preds.groupby("prediction"):
        close = g.loc[g["margin"].idxmin()]
        row = {"prediction": name, "supported": bool(g["holds"].all())}
        for seed in w.SCORE_SEEDS:
            s = g[g["seed"] == seed]
            row.update({f"holds_{seed}": int(s["holds"].sum()), f"of_{seed}": len(s)})
        rows.append({**row, "closest": f"{close['structure']} K{close['k']} A{close['A']} "
                     f"(seed {close['seed']})", "diff": close["diff"], "lo": close["lo"],
                     "hi": close["hi"], "share": close.get("share", np.nan)})
    return pd.DataFrame(rows)


# --------------------------------------------- Part 2, head office or units

def links(structure: str, k: int) -> str:
    """How many of a decision's links cross units, as the README groups them."""
    from src.simulation.second_look_experiments import crossing_links
    cross = float(crossing_links(structure, k))
    return "none" if cross == 0 else "few" if cross <= 1 else "many"


def part2() -> dict[str, pd.DataFrame]:
    from src.simulation.noisy_architectures import RHO_LEVELS, modular, rho_label
    labels, rows = w.p2_labels(), []
    for structure in w.STRUCTURES:
        for k in w.P2_K:
            for sigma in w.SIGMAS:
                chosen = choose("P2", structure, k, sigma)
                for seed in w.SCORE_SEEDS:
                    vs = versions(scored("P2", seed, structure, k, sigma), chosen)
                    for version, level in vs.items():
                        for rho in RHO_LEVELS:
                            q = rho_label(rho)
                            for a in w.P2_ATTENTION:
                                at = {"C": f"C{a}", "CR": f"CR{a}", "D": f"D@{q}", "DR": f"DR@{q}",
                                      "M1cap": modular(1, rho, cap=a).name}
                                x = {d: level[labels.index(n)] for d, n in at.items()}
                                mean = {d: float(y.mean()) for d, y in x.items()}
                                head = max(("C", "CR"), key=mean.get)
                                units = max(("D", "DR"), key=mean.get)
                                d = diff(x[units], x[head])
                                rows.append({
                                    "seed": seed, "version": version, "structure": structure,
                                    "k": k, "links": links(structure, k), "sigma": sigma, "rho": q,
                                    "A": a, "head_design": head, "units_design": units,
                                    "units_minus_head": d["diff"], "lo": d["lo"], "hi": d["hi"],
                                    "best": max(mean, key=mean.get),
                                    **{f"mean_{n}": m for n, m in mean.items()},
                                    **{f"bar_{n}": {"none": 0.0, "simple": 1.0}.get(
                                        version, w.BARS[chosen[labels.index(l)]])
                                       for n, l in at.items()}})
    cells = pd.DataFrame(rows)
    cells["head_wins"], cells["units_win"] = cells["hi"] < 0, cells["lo"] > 0
    cells["head_ahead"] = cells["units_minus_head"] < 0
    counts = cells.groupby(["seed", "version", "links"], sort=False).agg(
        conditions=("k", "size"), head=("head_wins", "sum"), units=("units_win", "sum"),
        head_ahead=("head_ahead", "sum")).reset_index()
    counts["neither"] = counts["conditions"] - counts["head"] - counts["units"]
    best = cells.groupby(["seed", "version", "links", "best"]).size().rename("cells").reset_index()
    holds = []
    for version in VERSIONS:
        c = counts[counts["version"] == version]
        share = (c["head"] / c["conditions"])[c["links"] == "many"]
        units = (c["units"] / c["conditions"])[c["links"] == "none"]
        holds.append({"finding": 2, "version": version, "head_share_many_min": share.min(),
                      "units_share_none_min": units.min(),
                      "holds": bool(share.min() > 0.95 and units.min() > 0.9)})
    return {"p2_cells": cells, "p2_counts": counts, "p2_best": best,
            "p2_holds": pd.DataFrame(holds)}


# ------------------------------------------------- Part 3, human and AI

def part3_levels(settings: int, first: int = 0) -> tuple[dict, np.ndarray]:
    """({(seed, version): (settings, designs)}, chosen bars (settings, designs))."""
    ids = range(first, first + settings)
    chosen = np.stack([choose("P3", i) for i in ids])
    out: dict = {(s, v): [] for s in w.SCORE_SEEDS for v in VERSIONS}
    for row, i in enumerate(ids):
        for seed in w.SCORE_SEEDS:
            for version, level in versions(scored("P3", seed, i), chosen[row]).items():
                out[seed, version].append(level.mean(axis=-1))
    return {key: np.stack(x) for key, x in out.items()}, chosen


def over_settings(d: np.ndarray) -> dict:
    """Mean and 95% interval over settings."""
    mean, half = d.mean(), 1.96 * d.std(ddof=1) / np.sqrt(len(d))
    return {"n": len(d), "diff": mean, "lo": mean - half, "hi": mean + half}


PAIRS = {"twice": ("advisory_recheck", "voting_recheck", "human_recheck"),
         "once": ("ai_advisory", "hybrid_voting", "human_only")}


def part3(settings: int, first: int = 0, levels: tuple | None = None) -> dict[str, pd.DataFrame]:
    """The tables for `settings` settings, from number `first` on. `levels` is
    what `part3_levels` gives for them, if it was read before."""
    frame = w.p3_settings().iloc[first:first + settings]
    names = list(w.p3_designs())
    level, chosen = levels or part3_levels(settings, first)
    noise = frame["sigma_h"].to_numpy()
    stale = (frame["r"] >= 0.5).to_numpy()
    groups = {"all": np.ones(settings, bool), "r < 0.5": ~stale, "r >= 0.5": stale}
    bands = [((noise > lo) & (noise <= hi), lo, hi) for lo, hi in
             zip(NOISE_EDGES[:-1], NOISE_EDGES[1:])]
    wins, by_noise, joint, changes, per_setting = [], [], [], [], []
    for (seed, version), x in level.items():
        best, top = x.argmax(axis=1), x.max(axis=1, keepdims=True)
        for group, sel in groups.items():
            for d, name in enumerate(names):
                wins.append({"seed": seed, "version": version, "group": group,
                             "settings": int(sel.sum()), "design": name,
                             "wins": int((best[sel] == d).sum()),
                             "within_0.005": int(((top - x)[sel, d] <= SMALL).sum()),
                             "mean_loss": float((top - x)[sel, d].mean()),
                             "mean_level": float(x[sel, d].mean())})
        for looks, (advice, vote, _) in PAIRS.items():
            gap = x[:, names.index(advice)] - x[:, names.index(vote)]
            for group, sel in groups.items():
                for band, lo, hi in bands:
                    if (band & sel).sum() > 1:
                        by_noise.append({"seed": seed, "version": version, "looks": looks,
                                         "group": group, "noise_low": lo, "noise_high": hi,
                                         **over_settings(gap[band & sel])})
        old = level[seed, "none"].argmax(axis=1)
        behind = (top[:, 0] - x[np.arange(settings), old])
        changes.append({"seed": seed, "version": version, "settings": settings,
                        "best_changes": int((best != old).sum()),
                        "old_best_behind_0.005": int((behind >= SMALL).sum()),
                        "mean_loss_of_old_best": float(behind.mean())})
        table = pd.DataFrame(x, columns=[f"mean_{n}" for n in names])
        table.insert(0, "seed", seed), table.insert(1, "version", version)
        table.insert(2, "setting", np.arange(first, first + settings))
        table["best"] = [names[b] for b in best]
        if version == "tuned":
            for d, name in enumerate(names):
                table[f"bar_{name}"] = [w.BARS[c] for c in chosen[:, d]]
        per_setting.append(table)
    for seed in w.SCORE_SEEDS:
        tuned = level[seed, "tuned"]
        for looks, (advice, vote, alone) in PAIRS.items():
            for version in ("none", "tuned"):
                for rival in (advice, alone):
                    gap = level[seed, version][:, names.index(vote)] - tuned[:, names.index(rival)]
                    for group, sel in groups.items():
                        for band, lo, hi in bands:
                            if (band & sel).sum() > 1:
                                joint.append({"seed": seed, "looks": looks, "joint": vote,
                                              "joint_version": version, "rival": rival,
                                              "group": group, "noise_low": lo, "noise_high": hi,
                                              **over_settings(gap[band & sel])})
    a, b = (level[s, "none"].argmax(axis=1) for s in w.SCORE_SEEDS)
    changes.append({"seed": 0, "version": "none, between the two seeds", "settings": settings,
                    "best_changes": int((a != b).sum())})
    wins, by_noise = pd.DataFrame(wins), pd.DataFrame(by_noise)
    holds = []
    for version in VERSIONS:
        ai = wins[(wins["version"] == version) & (wins["group"] == "all")
                  & wins["design"].isin(AI_DECIDES)]
        holds.append({"finding": 3, "version": version, "ai_wins": int(ai["wins"].sum()),
                      "holds": bool(ai["wins"].sum() == 0)})
        b = by_noise[(by_noise["version"] == version) & (by_noise["group"] == "all")
                     & (by_noise["looks"] == "twice")]
        clear, noisy = b[b["noise_high"] < 0.061], b[b["noise_low"] > 0.099]
        holds.append({"finding": 4, "version": version, "clear_lo_min": clear["lo"].min(),
                      "noisy_hi_max": noisy["hi"].max(),
                      "holds": bool((clear["lo"] > 0).all() and (noisy["hi"] < 0).all())})
    return {"p3_wins": wins, "p3_by_noise": by_noise, "p3_joint": pd.DataFrame(joint),
            "p3_changes": pd.DataFrame(changes), "p3_holds": pd.DataFrame(holds),
            "p3_settings": pd.concat(per_setting, ignore_index=True)}


def verdicts_a(added: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """A1 to A3 (plan 20.3), from the tables of the 600 added settings."""
    wins, noise, changes = (added[x] for x in ("p3_wins", "p3_by_noise", "p3_changes"))
    wins = wins[(wins["version"] == "tuned") & (wins["group"] == "all") & wins["design"].isin(AI_DECIDES)]
    noise = noise[(noise["version"] == "tuned") & (noise["looks"] == "twice") & (noise["group"] == "all")
                  & (noise["noise_low"] == NOISE_EDGES[-2])].set_index("seed")
    changes = changes[changes["version"] == "tuned"].set_index("seed")
    first = [int(wins.loc[wins["seed"] == s, "wins"].sum()) for s in w.SCORE_SEEDS]
    lead = [-float(noise.loc[s, "diff"]) for s in w.SCORE_SEEDS]
    moved = [int(changes.loc[s, "best_changes"]) for s in w.SCORE_SEEDS]
    half = changes["settings"].iloc[0] / 2
    rows = [("A1", "settings in which an AI that decides is first", first, max(first) > 0),
            ("A2", "joint decision minus advice, noise above 0.10", lead, max(lead) < SMALL),
            ("A3", "settings whose best design changes", moved, min(moved) > half)]
    return pd.DataFrame([{"prediction": p, "measure": m, "main": v[0], "repeat": v[1], "supported": bool(ok)}
                         for p, m, v, ok in rows])


def all_settings() -> dict[str, pd.DataFrame]:
    """Amendment 11: the 600 added settings on their own, then all 800."""
    level, chosen = part3_levels(w.P3_ALL)
    old = w.P3_SETTINGS
    added = part3(w.P3_ALL - old, old, ({key: x[old:] for key, x in level.items()}, chosen[old:]))
    every = part3(w.P3_ALL, 0, (level, chosen))
    out = {"verdicts": verdicts_a(added)}
    for name in added:
        out[name] = pd.concat([added[name].assign(range="600 added"), every[name].assign(range="all 800")],
                              ignore_index=True)
    out["p3_settings"] = every["p3_settings"]
    return out


# --------------------------------------------------------------------- table

def save(tables: dict[str, pd.DataFrame], path=TABLE_PATH) -> None:
    frames = [t.assign(table=name)[["table", *t.columns]] for name, t in tables.items()]
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(frames, ignore_index=True).to_csv(path, index=False, float_format="%.6f")


def load(name: str) -> pd.DataFrame:
    full = pd.read_csv(TABLE_PATH, low_memory=False)
    return full[full["table"] == name].dropna(axis=1, how="all").drop(columns="table") \
        .reset_index(drop=True)


def draw(curve: pd.DataFrame) -> None:
    import matplotlib
    matplotlib.use("Agg")
    from src.visualization.thresholds_plots import plot_gain_by_bar
    fig = plot_gain_by_bar(curve[curve["seed"] == w.SEED_MAIN])
    fig.savefig(FIGURE_PATH, dpi=150, bbox_inches="tight")


def show(tables: dict[str, pd.DataFrame], names: tuple) -> None:
    with pd.option_context("display.width", 220, "display.max_columns", 30, "display.max_rows", 200):
        for name in names:
            print(f"\n{name}\n{tables[name].round(4).to_string(index=False)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--settings", type=int, choices=(w.P3_SETTINGS, w.P3_ALL), default=w.P3_SETTINGS)
    if parser.parse_args().settings == w.P3_ALL:
        tables = all_settings()
        save(tables, ALL_SETTINGS_PATH)
        show(tables, ("verdicts", "p3_holds", "p3_changes"))
        return
    tables = {**part1(), **part2(), **part3(w.P3_SETTINGS)}
    save(tables)
    draw(tables["p1_by_bar"])
    show(tables, ("verdicts", "p1_table", "p2_counts", "p2_holds", "p3_holds", "p3_changes"))


if __name__ == "__main__":
    main()
