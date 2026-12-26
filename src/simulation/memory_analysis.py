"""Tables for the memory runs: does a bar still pay when head office remembers its looks?
(plan Amendment 10, section 19). Writes `reports/tables/memory.csv`.

All gains are against one look with no memory and no bar. The tuned bar is
chosen on MEM_CHOOSE over periods 21 to 60 and scored on the other two seeds.

    python -m src.simulation.memory_analysis
"""

from __future__ import annotations

from itertools import product

import numpy as np
import pandas as pd

from src.simulation import threshold_checks_experiments as w
from src.simulation.validation_analysis import TABLES, ci

TABLE_PATH = TABLES / "memory.csv"
SMALL = 0.005
BARS, ALPHAS = w.MEM_BARS, w.MEM_ALPHAS
LATE, EARLY = 0, 1
CELLS = tuple(product(w.thr.STRUCTURES, w.MEM_K))        # independent landscapes
FIRMS = {"one look": (0, 0), "second look": (1, 0), "memory": (0, 1),
         "memory, second look": (1, 1)}                   # (second look, memory)


def by_version(level: np.ndarray) -> dict[str, np.ndarray]:
    """level (window, design, L) as memory_designs() -> {firm: (window, A, bar,
    L)} and {"learner": (window, A, alpha, L)}, also with a second look."""
    nb, na = len(BARS), len(ALPHAS)
    x = level.reshape(level.shape[0], len(w.MEM_ATTENTION), 2, 2 * nb + na, level.shape[-1])
    out = {f: x[:, :, look, mem * nb:(mem + 1) * nb] for f, (look, mem) in FIRMS.items()}
    return {**out, "learner": x[:, :, 0, 2 * nb:], "learner, second look": x[:, :, 1, 2 * nb:]}


def load(seed: int, structure: str, k: int, sigma: float, turb: float) -> dict[str, np.ndarray]:
    return by_version(w.load_m(seed, structure, k, sigma, turb))


def choose(cell: tuple, window: int = LATE) -> dict[str, np.ndarray]:
    """{firm: (A,) index of the best bar}: the highest mean on the choosing
    seed; ties go to the smaller bar."""
    data = load(w.MEM_CHOOSE, *cell)
    return {f: data[f][window].mean(axis=-1).argmax(axis=-1) for f in FIRMS}


def at_bar(x: np.ndarray, pick: np.ndarray) -> np.ndarray:
    """x (window, A, bar, L), pick (A,) -> (window, A, L)."""
    return x[:, np.arange(len(pick)), pick]


def cell_values(seed: int, cell: tuple) -> dict[str, np.ndarray]:
    """{version: (window, A, L)} for one cell on a scoring seed."""
    if seed not in w.MEM_SCORE:
        raise ValueError(f"seed {seed} does not score results")
    data, late, early = load(seed, *cell), choose(cell), choose(cell, EARLY)
    out = {}
    for f in FIRMS:
        out[f] = data[f][:, :, 0]
        out[f"{f}, bar"] = at_bar(data[f], late[f])
        out[f"{f}, early bar"] = at_bar(data[f], early[f])
    for name in ("learner", "learner, second look"):
        out.update({f"{name} {a:g}": data[name][:, :, i] for i, a in enumerate(ALPHAS)})
    return out


# (label, plus, minus): averages reported beside the gains over one look
CONTRASTS = (
    ("bar, no memory", "one look, bar", "one look"),
    ("bar, with memory", "memory, bar", "memory"),
    ("second look, no memory", "second look", "one look"),
    ("second look, with memory", "memory, second look", "memory"),
    ("bar minus second look, no memory", "one look, bar", "second look"),
    ("bar minus second look, with memory", "memory, bar", "memory, second look"),
    ("second look on top of the bar, no memory", "second look, bar", "one look, bar"),
    ("second look on top of the bar, with memory", "memory, second look, bar", "memory, bar"),
    ("learner 0.5 minus 1", "learner 0.5", "learner 1"),
    ("learner 1 minus memory and bar", "learner 1", "memory, bar"),
)


def over_cells(values: list[np.ndarray]) -> dict:
    """Mean and 95% interval over independent groups of landscapes, each group
    with its own variance (19.4). values: one (L,) array per group."""
    mean = np.mean([v.mean() for v in values])
    half = 1.96 * np.sqrt(np.sum([v.var(ddof=1) / len(v) for v in values])) / len(values)
    return {"diff": mean, "lo": mean - half, "hi": mean + half}


def tables() -> dict[str, pd.DataFrame]:
    gains, table, curve, chosen, alphas, preds = [], [], [], [], [], []
    for sigma, turb in product(w.MEM_SIGMAS, w.MEM_TURB):
        frame = {"sigma": sigma, "turb": turb}
        for (structure, k), window in product(CELLS, (LATE, EARLY)):
            for f, pick in choose((structure, k, sigma, turb), window).items():
                chosen += [{**frame, "chosen_on": list(w.WINDOWS)[window], "firm": f,
                            "bar": BARS[i], "structure": structure, "k": k, "A": a}
                           for a, i in zip(w.MEM_ATTENTION, pick)]
        for seed in w.MEM_SCORE:
            values = [cell_values(seed, (*c, sigma, turb)) for c in CELLS]
            raw = [load(seed, *c, sigma, turb) for c in CELLS]
            for wi, window in enumerate(w.WINDOWS):
                at = {"seed": seed, **frame, "window": window}
                for (structure, k), v in zip(CELLS, values):
                    for ai, a in enumerate(w.MEM_ATTENTION):
                        base = v["one look"][wi, ai]
                        for name, x in v.items():
                            if name != "one look":
                                d, lo, hi = ci(x[wi, ai] - base)
                                gains.append({**at, "structure": structure, "k": k, "A": a,
                                              "version": name, "diff": d, "lo": lo, "hi": hi})
                        best = max(ALPHAS, key=lambda s: v[f"learner {s:g}"][wi, ai].mean())
                        alphas.append({**at, "structure": structure, "k": k, "A": a, "alpha": best})
                pairs = [(n, n, "one look") for n in values[0] if n != "one look"]
                for kind, rows in (("gain", pairs), ("contrast", CONTRASTS)):
                    for label, plus, minus in rows:
                        for a in ("all", *w.MEM_ATTENTION):
                            pick = slice(None) if a == "all" else [w.MEM_ATTENTION.index(a)]
                            table.append({**at, "kind": kind, "version": label, "A": str(a), **over_cells(
                                [(v[plus][wi] - v[minus][wi])[pick].mean(axis=0) for v in values])})
                table.append({**at, "kind": "contrast", "version": "bar, with memory minus without",
                              "A": "all", **over_cells([_less(v, wi) for v in values])})
                for f in FIRMS:
                    for i, m in enumerate(BARS):
                        curve.append({**at, "firm": f, "bar": m, "gain": float(np.mean(
                            [(x[f][wi, :, i] - x["one look"][wi, :, 0]).mean() for x in raw]))})
            if turb == 0.05:
                preds += _predictions(seed, sigma, values)
    preds = pd.DataFrame(preds)
    alphas = pd.DataFrame(alphas)
    counts = alphas.groupby(["seed", "sigma", "turb", "window", "k", "alpha"]).size().rename(
        "cells").reset_index()
    return {"m_table": pd.DataFrame(table), "m_gains": pd.DataFrame(gains),
            "m_by_bar": pd.DataFrame(curve), "m_chosen": pd.DataFrame(chosen),
            "m_alpha": counts, "m_predictions": preds, "m_verdicts": verdicts(preds)}


def _less(v: dict, window: int) -> np.ndarray:
    """Per landscape, averaged over A: the bar's gain with memory minus without."""
    return ((v["memory, bar"] - v["memory"]) - (v["one look, bar"] - v["one look"]))[window].mean(axis=0)


def _predictions(seed: int, sigma: float, values: list[dict]) -> list[dict]:
    """The rules of 19.4."""
    out = []
    if sigma == 0.15:
        for (structure, k), v in zip(CELLS, values):
            for ai, a in enumerate(w.MEM_ATTENTION):
                d, lo, hi = ci((v["memory, bar"] - v["memory"])[LATE, ai])
                out.append({"prediction": "Y1", "seed": seed, "cell": f"{structure} K{k} A{a}",
                            "diff": d, "lo": lo, "hi": hi, "margin": min(d - 0.02, lo),
                            "holds": d >= 0.02 and lo > 0})
    if sigma == 0.10:
        d = over_cells([_less(v, LATE) for v in values])
        out.append({"prediction": "Y2", "seed": seed, "cell": "average", **d, "margin": -d["hi"],
                    "holds": d["hi"] < 0})
    return out


def verdicts(preds: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, g in preds.groupby("prediction"):
        close = g.loc[g["margin"].idxmin()]
        rows.append({"prediction": name, "supported": bool(g["holds"].all()),
                     **{f"holds_{s}": int(g.loc[g["seed"] == s, "holds"].sum()) for s in w.MEM_SCORE},
                     "of_each": len(g) // len(w.MEM_SCORE),
                     "closest": f"{close['cell']} (seed {close['seed']})", "diff": close["diff"],
                     "lo": close["lo"], "hi": close["hi"]})
    return pd.DataFrame(rows)


def main() -> None:
    out = tables()
    frames = [t.assign(table=name)[["table", *t.columns]] for name, t in out.items()]
    pd.concat(frames, ignore_index=True).to_csv(TABLE_PATH, index=False, float_format="%.6f")
    t = out["m_table"]
    points = t[t["A"] == "all"].assign(x=lambda d: (100 * d["diff"]).map("{:+.1f}".format))
    with pd.option_context("display.width", 200, "display.max_columns", 30, "display.max_rows", 400):
        print(points.pivot_table(index=["kind", "version"], columns=["window", "turb", "sigma", "seed"],
                                 values="x", aggfunc="first", sort=False).to_string())
        print(out["m_verdicts"].to_string(index=False))


if __name__ == "__main__":
    main()
