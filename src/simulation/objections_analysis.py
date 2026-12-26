"""Tables for the three objections (plan Amendment 12, section 21). Writes
`reports/tables/objections.csv`.

Bars and versions are chosen on SEED_CHOOSE over periods 21 to 60 and scored on
the other two seeds. `scored` refuses the choosing seed.

    python -m src.simulation.objections_analysis
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.simulation import objections_experiments as w
from src.simulation.validation_analysis import TABLES, ci
from src.simulation.thresholds_analysis import links
from src.simulation.memory_analysis import over_cells

TABLE_PATH = TABLES / "objections.csv"
SMALL = 0.005
LATE = list(w.WINDOWS).index("late")
CELLS = tuple((g, k) for g in w.STRUCTURES for k in w.B1_K)       # independent landscapes, B1 and B3


def scored(part: str, seed: int, *cell, run=w) -> dict[str, np.ndarray]:
    """run: the module of the experiment, this one or `equal_looks_experiments`."""
    if seed not in run.SCORE_SEEDS:
        raise ValueError(f"seed {seed} does not score results")
    return run.load(part, seed, *cell)


def chosen_level(part: str, *cell, run=w) -> np.ndarray:
    """Mean level of every design of a cell on the choosing seed, periods 21 to
    60: the level array without its window and landscape axes."""
    return run.load(part, run.SEED_CHOOSE, *cell)["level"][LATE].mean(axis=-1)


def tune(means: np.ndarray, rows: list[int]) -> np.ndarray:
    """(A, version) means -> (A,) the best of `rows`. Ties go to the first, the
    smaller bar."""
    return np.array(rows)[means[:, rows].argmax(axis=1)]


def at(x: np.ndarray, pick) -> np.ndarray:
    """x (window, A, version, L), pick: a version or one per A -> (window, A, L)."""
    n = x.shape[1]
    return x[:, np.arange(n), np.broadcast_to(pick, n)]


# --------------------------------------------------- B1, a firm finds its bar

def b1_firms(cell: tuple) -> dict[str, np.ndarray | int]:
    """{firm: its version(s)} for one cell."""
    v = w.B1_VERSIONS
    return {"no bar": v.index("m0"), "simple rule": v.index("m1"),
            "tuned bar": tune(chosen_level("B1", *cell), list(range(len(w.BARS)))),
            "second look": v.index("second look"),
            "learns from disappointment": v.index("disappointment"),
            "tests its own data": v.index("test")}


OWN_FIRMS = ("learns from disappointment", "tests its own data")


def b1() -> dict[str, pd.DataFrame]:
    table, gains, bars, chosen = [], [], [], []
    for sigma in w.SIGMAS:
        firms = {c: b1_firms((*c, sigma)) for c in CELLS}
        chosen += [{"structure": g, "k": k, "sigma": sigma, "A": a, "bar": w.BARS[i]}
                   for (g, k), f in firms.items() for a, i in zip(w.B1_ATTENTION, f["tuned bar"])]
        for seed in w.SCORE_SEEDS:
            data = {c: scored("B1", seed, *c, sigma) for c in CELLS}
            values = {c: {f: at(data[c]["level"], pick) for f, pick in firms[c].items()} for c in CELLS}
            for wi, window in enumerate(w.WINDOWS):
                frame = {"seed": seed, "sigma": sigma, "window": window}
                gain = {f: over_cells([(v[f] - v["no bar"])[wi].mean(axis=0) for v in values.values()])
                        for f in firms[CELLS[0]]}
                for f in list(gain)[1:]:
                    beyond = over_cells([(v[f] - v["no bar"] - 0.8 * (v["tuned bar"] - v["no bar"]))[wi]
                                         .mean(axis=0) for v in values.values()])
                    lead = over_cells([(v[f] - v["second look"])[wi].mean(axis=0) for v in values.values()])
                    table.append({**frame, "firm": f, **gain[f],
                                  "share_of_tuned": gain[f]["diff"] / gain["tuned bar"]["diff"],
                                  **{f"beyond_80_{n}": x for n, x in beyond.items()},
                                  **{f"minus_second_look_{n}": x for n, x in lead.items()}})
                    for (g, k), v in values.items():
                        for ai, a in enumerate(w.B1_ATTENTION):
                            d, lo, hi = ci((v[f] - v["no bar"])[wi, ai])
                            gains.append({**frame, "structure": g, "k": k, "A": a, "firm": f,
                                          "diff": d, "lo": lo, "hi": hi})
            mean = np.mean([d["bar"].mean(axis=-1) for d in data.values()], axis=0) / sigma  # (A, own, T)
            for ai, a in enumerate((*w.B1_ATTENTION, "all")):
                x = mean.mean(axis=0) if a == "all" else mean[ai]
                bars += [{"seed": seed, "sigma": sigma, "A": str(a), "firm": f, "period": t + 1,
                          "bar_over_noise": x[i, t]} for i, f in enumerate(OWN_FIRMS)
                         for t in range(w.PERIODS)]
    return {"b1_table": pd.DataFrame(table), "b1_cells": pd.DataFrame(gains),
            "b1_bars": pd.DataFrame(bars), "b1_chosen": pd.DataFrame(chosen)}


# ------------------------------------------------ B2, the same limit of looks

def b2_choice(means: np.ndarray, names: list[str], versions: dict, tuned: bool) -> dict[str, dict]:
    """{arrangement: its version, bar and design} on the choosing seed. means:
    (design,), versions: `b2_versions` for one rho. Without bars only the version
    is chosen."""
    from dataclasses import replace
    out: dict = {}
    for (arrangement, version), (design, bars) in versions.items():
        grid = bars if tuned else (0.0,)
        rows = [names.index(replace(design, bar=m).name) for m in grid]
        i = int(np.argmax(means[rows]))
        new = {"version": version, "bar": grid[i], "row": rows[i], "mean": means[rows[i]],
               "at_edge": tuned and grid[i] == bars[-1]}
        out.setdefault(arrangement, {})[version] = new
    return {a: {"best": max(v.values(), key=lambda x: x["mean"]), "all": v} for a, v in out.items()}


def b2(part: str = "B2", limit: int = w.LIMIT, run=w) -> dict[str, pd.DataFrame]:
    from src.simulation.noisy_architectures import RHO_LEVELS, rho_label
    names, rows, edges = [d.name for d in run.b2_designs(limit)], [], []
    for g, k, sigma in w.cells("B2"):
        means = chosen_level(part, g, k, sigma, run=run)
        data = {s: scored(part, s, g, k, sigma, run=run) for s in run.SCORE_SEEDS}
        for rho in RHO_LEVELS:
            for bars in ("tuned", "none"):
                pick = b2_choice(means, names, run.b2_versions(rho, limit), bars == "tuned")
                if bars == "tuned":
                    edges += [{"arrangement": a, "version": v, "at_edge": x["at_edge"], "bar": x["bar"]}
                              for a, p in pick.items() for v, x in p["all"].items()]
                for seed, d in data.items():
                    for wi, window in enumerate(w.WINDOWS):
                        mean = {a: float(d["level"][wi, p["best"]["row"]].mean()) for a, p in pick.items()}
                        order = sorted(mean, key=mean.get, reverse=True)
                        rows.append({
                            "seed": seed, "bars": bars, "window": window, "structure": g, "k": k,
                            "links": links(g, k), "sigma": sigma, "rho": rho_label(rho), "best": order[0],
                            "lead": mean[order[0]] - mean[order[1]],
                            **{f"mean_{a}": x for a, x in mean.items()},
                            **{f"looks_{a}": float(d["looks"][p["best"]["row"]].mean())
                               for a, p in pick.items()},
                            **{f"version_{a}": p["best"]["version"] for a, p in pick.items()},
                            **{f"bar_{a}": p["best"]["bar"] for a, p in pick.items()}})
    cells, edges = pd.DataFrame(rows), pd.DataFrame(edges)
    counts = []
    for key, all_links in cells.groupby(["seed", "bars", "window"], sort=False):
        top = all_links[[f"mean_{a}" for a in w.ARRANGEMENTS]].max(axis=1)
        for group in ("all", "none", "few", "many"):
            x = all_links if group == "all" else all_links[all_links["links"] == group]
            for a in w.ARRANGEMENTS:
                first = x["best"] == a
                counts.append({**dict(zip(("seed", "bars", "window"), key)), "links": group,
                               "conditions": len(x), "arrangement": a, "first": int(first.sum()),
                               "first_by_0.005": int((first & (x["lead"] >= SMALL)).sum()),
                               "mean_loss": float((top[x.index] - x[f"mean_{a}"]).mean()),
                               "looks": float(x[f"looks_{a}"].mean())})
    edges = edges.groupby(["arrangement", "version"], sort=False).agg(
        choices=("bar", "size"), at_edge=("at_edge", "sum"), mean_bar=("bar", "mean")).reset_index()
    return {"b2_counts": pd.DataFrame(counts), "b2_cells": cells, "b2_edge": edges}


# ------------------------------------------------- B3, a prior view and a bar

B3_CONTRASTS = (
    ("bar for the learner 0.5", "learner 0.5, tuned bar", "learner 0.5"),
    ("bar for the learner 1", "learner 1, tuned bar", "learner 1"),
    ("cost of being too hopeful", "learner 1", "too hopeful"),
    ("cost of being too gloomy", "learner 1", "too gloomy"),
    ("too hopeful costs more by", "too gloomy", "too hopeful"),
    ("learner 1 minus memory with bar", "learner 1", "memory, tuned bar"),
    ("learner 1 with bar minus memory with bar", "learner 1, tuned bar", "memory, tuned bar"),
)


def b3_firms(cell: tuple) -> dict[str, np.ndarray | int]:
    v, means = w.B3_VERSIONS, chosen_level("B3", *cell)
    out: dict = {"one look": 0}
    for f in ("memory", "learner 0.5", "learner 1"):
        rows = [v.index(f"{f} m{m:g}") for m in w.MEM_BARS]
        out.update({f: rows[0], f"{f}, tuned bar": tune(means, rows)})
    return {**out, **{s: v.index(s) for s in w.SHIFTS}}


def b3() -> dict[str, pd.DataFrame]:
    table, gains, chosen = [], [], []
    for sigma in w.MEM_SIGMAS:
        firms = {c: b3_firms((*c, sigma)) for c in CELLS}
        for (g, k), f in firms.items():
            for name in [n for n in f if n.endswith("tuned bar")]:
                bar = [float(w.B3_VERSIONS[i].split(" m")[-1]) for i in f[name]]
                chosen += [{"structure": g, "k": k, "sigma": sigma, "A": a, "firm": name, "bar": b}
                           for a, b in zip(w.MEM_ATTENTION, bar)]
        for seed in w.SCORE_SEEDS:
            values = {c: {f: at(scored("B3", seed, *c, sigma)["level"], pick)
                          for f, pick in firms[c].items()} for c in CELLS}
            pairs = [("gain", n, n, "one look") for n in firms[CELLS[0]] if n != "one look"]
            pairs += [("contrast", *c) for c in B3_CONTRASTS]
            for wi, window in enumerate(w.WINDOWS):
                frame = {"seed": seed, "sigma": sigma, "window": window}
                for kind, label, plus, minus in pairs:
                    table.append({**frame, "kind": kind, "version": label, **over_cells(
                        [(v[plus] - v[minus])[wi].mean(axis=0) for v in values.values()])})
                    for (g, k), v in values.items():
                        for ai, a in enumerate(w.MEM_ATTENTION):
                            d, lo, hi = ci((v[plus] - v[minus])[wi, ai])
                            gains.append({**frame, "kind": kind, "version": label, "structure": g,
                                          "k": k, "A": a, "diff": d, "lo": lo, "hi": hi})
    return {"b3_table": pd.DataFrame(table), "b3_cells": pd.DataFrame(gains),
            "b3_chosen": pd.DataFrame(chosen)}


# --------------------------------------------------------- the rules of 21.6

def share_group(share: float) -> str:
    return "Under half" if share < 0.5 else "Half to 80%" if share <= 0.8 else "Over 80%"


def verdicts(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per prediction and scoring seed. `outcome` is the answer the seed
    gives. A prediction is supported if both outcomes equal the author's answer."""
    b1t = t["b1_table"].query("window == 'late'").set_index(["seed", "sigma", "firm"])
    b2t = t["b2_counts"].query("window == 'late' and bars == 'tuned'")
    b3t = t["b3_table"].query("window == 'late' and sigma == 0.10").set_index(["seed", "version"])
    rows = []

    def add(name, answer, outcome, value):
        rows.append({"prediction": name, "seed": seed, "answer": answer, "outcome": outcome,
                     "value": value})

    for seed in w.SCORE_SEEDS:
        for name, firm in zip(("B1a", "B1b"), OWN_FIRMS):
            share = b1t.loc[(seed, 0.10, firm), "share_of_tuned"]
            add(name, "Over 80%", share_group(share), share)
        lead = b1t.loc[(seed, 0.10, OWN_FIRMS[0]), "minus_second_look_diff"]
        add("B1c", "No", "Yes" if lead >= SMALL else "No", lead)
        worst = min(b1t.loc[(seed, 0.02, f), "diff"] for f in OWN_FIRMS)
        add("B1d", "No", "Yes" if worst < -SMALL else "No", worst)
        for name, group in (("B2a", "all"), ("B2b", "many")):
            x = b2t[(b2t["seed"] == seed) & (b2t["links"] == group)].set_index("arrangement")["first"]
            most = x[x == x.max()].index
            label = {"head": "Head office alone", "units": "Units alone", "propose": "Units propose"}
            add(name, "Units propose", label[most[0]] if len(most) == 1 else "Tie", int(x.max()))
        gain = b3t.loc[(seed, "bar for the learner 1"), "diff"]
        add("B3a", "No", "Yes" if gain >= SMALL else "No", gain)
        gap = b3t.loc[(seed, "too hopeful costs more by"), "diff"]
        add("B3b", "About the same", "About the same" if abs(gap) < SMALL else
            "Too hopeful" if gap > 0 else "Too gloomy", gap)
    out = pd.DataFrame(rows)
    out["supported"] = (out["answer"] == out["outcome"]).groupby(out["prediction"]).transform("all")
    return out.sort_values(["prediction", "seed"], ignore_index=True)


# --------------------------------------------------------------------- table

def tables() -> dict[str, pd.DataFrame]:
    out = {**b1(), **b2(), **b3()}
    return {"verdicts": verdicts(out), **out}


def main() -> None:
    out = tables()
    frames = [t.assign(table=name)[["table", *t.columns]] for name, t in out.items()]
    pd.concat(frames, ignore_index=True).to_csv(TABLE_PATH, index=False, float_format="%.6f")
    with pd.option_context("display.width", 230, "display.max_columns", 40, "display.max_rows", 400):
        for name in ("verdicts", "b1_table", "b2_counts", "b2_edge", "b3_table"):
            print(f"\n{name}\n{out[name].round(4).to_string(index=False)}")


if __name__ == "__main__":
    main()
