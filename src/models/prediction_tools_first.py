"""The first version of the prediction tools (plan Amendment 5, 14.8-14.9): cross-validation on
the development settings, one evaluation on the final test set, L1-L4,
the range tests, the learning curve, permutation importance, exact SHAP
values, the depth-3 trees as rules, and the country check. Writes
`reports/tables/prediction_tools_first.csv`, `data/processed/ml_hyperparameters.json`
and two figures.

The models learn what the simulation favours, not what real firms should do.

    python -m src.models.prediction_tools_first
"""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from src.models.explainability import exact_shapley, permutation_importance_loss, tree_rule
from src.models.recommend import HYPERPARAMETERS
from src.models.train_predictor import (
    GRIDS, PICKERS, TOOLS, ToolData, cross_validate, evaluate, fit_all,
    lead_function, learning_curve, paired_bootstrap, performance_lost, range_test, score_values)
from src.simulation.run_experiments import REPORT_FIGURES_DIR, ROOT

TABLE_PATH = ROOT / "reports" / "tables" / "prediction_tools_first.csv"
TOOL_TITLES = {1: "Tool 1: who searches", 2: "Tool 2: who decides, human or AI"}


def _log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ------------------------------------------------------------ country check

def country_features(tool: int) -> tuple[pd.DataFrame, dict]:
    """Profile cells as model inputs, and their simulated design levels per
    seed (Tool 1: Part A1 E; Tool 2: Part A2 profiles)."""
    from src.simulation.second_look_analysis import SEEDS, HPart, Part
    from src.simulation.second_look_experiments import crossing_links
    designs = TOOLS[tool]["designs"]
    rows, values = [], {s: [] for s in SEEDS}
    if tool == 1:
        parts = {s: Part("E", s) for s in SEEDS}
        e = parts[SEEDS[0]]
        for ci, c in e.conds.iterrows():
            for rho, lab in ((1.0, "1"), (1 / np.sqrt(3), "0.577")):
                rows.append({"country": c.country, "attention": c.attention, "structure": c.structure,
                             "k": int(c.k), "sigma": float(c.sigma), "rho": rho, "A": int(c.A),
                             "turb": float(c.turb), "r": 0.0,
                             "crossing": float(crossing_links(c.structure, c.k)),
                             "move_cost": float(c.move_cost)})
                names = {"C": "C", "CR": "CR", "D": f"D@{lab}", "DR": f"DR@{lab}",
                         "M4cap": f"M4cap@{lab}", "M1cap": f"M1cap@{lab}"}
                for s, p in parts.items():
                    values[s].append([p.values[ci, p.labels.index(names[d])].mean() for d in designs])
    else:
        hs = {s: HPart(s) for s in SEEDS}
        h = hs[SEEDS[0]]
        prof = h.conds[h.conds.set == "P"]
        for i, c in prof.iterrows():
            rows.append({"country": c.label, "k": int(c.k), "sigma_h": float(c.sigma_h),
                         "label_noise": float(c.train_noise), "budget": int(c.budget),
                         "n_train": int(c.n_train), "turb": float(c.turb),
                         "move_cost": float(c.move_cost)})
            for s, hp in hs.items():
                values[s].append([hp.values(i, d).mean() for d in designs])
    return pd.DataFrame(rows), {s: np.array(v) for s, v in values.items()}


def country_check(pickers: dict, tool, cells=None) -> pd.DataFrame:
    """cells: (features frame, {seed: (cells, designs) levels}); default the
    first version's."""
    from src.models.train_predictor import features
    frame, values = cells or country_features(tool)
    x = features(frame, tool)
    designs = TOOLS[tool]["designs"]
    out = []
    for kind, p in pickers.items():
        if kind == "oracle":
            continue
        picks = p.pick(x)
        for seed, v in values.items():
            loss = performance_lost(v, picks)
            row = {"tool": TOOLS[tool]["tool"], "picker": kind, "seed": seed, "cells": len(loss),
                   "mean_loss": float(loss.mean()), "max_loss": float(loss.max()),
                   "near_best": float((loss <= 0.005).mean()),
                   "accuracy": float((picks == v.argmax(axis=1)).mean()),
                   "picks": ";".join(f"{designs[d]}:{n}" for d, n in
                                     zip(*np.unique(picks, return_counts=True)))}
            if TOOLS[tool]["tool"] == 1:
                for att in ("full", "budget"):
                    sel = (frame.attention == att).to_numpy()
                    row[f"mean_loss_{att}"] = float(loss[sel].mean())
            out.append(row)
    return pd.DataFrame(out), frame, values


def country_detail(pickers: dict, tool, cells=None) -> pd.DataFrame:
    """Per profile cell: boosting's pick, the simulated best, and the loss."""
    from src.models.train_predictor import features
    frame, values = cells or country_features(tool)
    x = features(frame, tool)
    designs = TOOLS[tool]["designs"]
    picks = pickers["boosting"].pick(x)
    seed = next(iter(values))
    v = values[seed]
    out = frame.copy()
    out["tool"] = TOOLS[tool]["tool"]
    out["boosting_pick"] = [designs[d] for d in picks]
    out["hand_pick"] = [designs[d] for d in pickers["hand_rule"].pick(x)]
    out["simulated_best"] = [designs[d] for d in v.argmax(axis=1)]
    out["boosting_loss"] = performance_lost(v, picks)
    out["seed"] = seed
    return out


# --------------------------------------------------------------- predictions

def l_predictions(test_losses: dict, importance: pd.DataFrame, rng_table: pd.DataFrame,
                  test_table: pd.DataFrame) -> pd.DataFrame:
    """L1-L4 under the rules of 14.9 (Tool 1)."""
    gb = test_losses["boosting"]
    rows = []
    d1 = paired_bootstrap(test_losses["best_single"], gb)
    d2 = paired_bootstrap(test_losses["hand_rule"], gb)
    ok1 = d1[0] >= 0.005 and d1[1] > 0 and d2[1] > 0
    rows.append({"prediction": "L1", "verdict": "supported" if ok1 else "not supported",
                 "detail": f"best single - boosting {d1[0]:+.4f} ({d1[1]:+.4f} to {d1[2]:+.4f}); "
                           f"hand rule - boosting {d2[0]:+.4f} ({d2[1]:+.4f} to {d2[2]:+.4f})"})
    d = paired_bootstrap(test_losses["logistic"], gb)
    if -0.002 < d[1] and d[2] < 0.002:
        v = "supported"
    elif d[1] >= 0.002 or d[2] <= -0.002:
        v = "fails"
    else:
        v = "not distinguished"
    rows.append({"prediction": "L2", "verdict": v,
                 "detail": f"logistic - boosting {d[0]:+.4f} ({d[1]:+.4f} to {d[2]:+.4f})"})
    top2 = list(importance["feature"].iloc[:2])
    ok3 = set(top2) == {"crossing", "sigma"}
    rows.append({"prediction": "L3", "verdict": "supported" if ok3 else "not supported",
                 "detail": "ranking: " + ", ".join(f"{f} {v:.4f}" for f, v in
                                                   zip(importance.feature, importance.importance))})
    left = rng_table[(rng_table.left_out == "A <= 3") & (rng_table.picker == "forest")]["mean_loss"].iloc[0]
    test = test_table.set_index("picker").loc["forest", "mean_loss"]
    ratio = left / test if test > 0 else np.inf
    rows.append({"prediction": "L4", "verdict": "supported" if ratio >= 3 else "not supported",
                 "detail": f"forest: loss with A <= 3 left out {left:.4f}, test-set loss "
                           f"{test:.4f}, ratio {ratio:.2f}"})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------- run

def run_tool(tool, cells=None, workers: int = 1) -> dict:
    """The whole pipeline for one key of TOOLS. cells: the country check's
    features and simulated levels (default: the first version's). `workers`
    changes only the time."""
    data = ToolData.load(tool)
    aux = TOOLS[tool]["seeds"]["aux"]
    _log(f"tool {tool}: {len(data.dev)} development, {len(data.test)} test settings")
    # 1. hyperparameters by 5-fold CV inside the development set (training seed only)
    chosen, cv = {}, []
    x, y = data.x.iloc[data.dev], data.y[data.dev]
    for kind in PICKERS:
        if kind in GRIDS:
            chosen[kind], table = cross_validate(kind, tool, x, y, workers=workers)
        else:
            chosen[kind] = {}
            table = cross_validate(kind, tool, x, y)[1]
        table["chosen"] = table["params"] == repr(chosen[kind])
        cv.append(table)
        _log(f"  cv {kind}: {chosen[kind]}")
    cv = pd.concat(cv, ignore_index=True)
    pickers = fit_all(data, params=chosen)
    # 2. the final test set, once
    test_table, test_losses = evaluate(pickers, data, data.test)
    _log("  test set:\n" + test_table[["picker", "mean_loss", "loss_lo", "loss_hi", "p95_loss",
                                        "near_best", "accuracy"]].round(4).to_string(index=False))
    paired = []
    for kind in PICKERS:
        if kind != "boosting":
            d = paired_bootstrap(test_losses[kind], test_losses["boosting"], seed=aux)
            paired.append({"picker": kind, "minus_boosting": d[0], "lo": d[1], "hi": d[2]})
    paired = pd.DataFrame(paired)
    # 3. explanations on the test set
    score = score_values(data.frame, tool)[data.test]
    xt = data.x.iloc[data.test]
    imp = []
    for kind in ("boosting", "tree3"):
        t = permutation_importance_loss(pickers[kind], xt, score, seed=aux)
        t.insert(0, "picker", kind)
        imp.append(t)
    imp = pd.concat(imp, ignore_index=True)
    rng = np.random.default_rng(aux)
    background = data.x.iloc[rng.choice(data.dev, size=100, replace=False)].to_numpy()
    phi = exact_shapley(lead_function(pickers["boosting"], tool), xt.to_numpy(), background,
                        workers=workers)
    shap = pd.DataFrame({"feature": data.x.columns, "mean_abs_shap": np.abs(phi).mean(axis=0),
                         "corr_with_value": [np.corrcoef(xt.iloc[:, j], phi[:, j])[0, 1]
                                             if np.std(phi[:, j]) > 0 else 0.0
                                             for j in range(phi.shape[1])]})
    shap = shap.sort_values("mean_abs_shap", ascending=False, ignore_index=True)
    rule = tree_rule(pickers["tree3"], data.x.columns, TOOLS[tool]["designs"])
    _log("  depth-3 tree:\n" + rule)
    # 4. after the test-set evaluation: range tests, learning curve, countries
    rng_table = range_test(data, chosen)
    _log("  range tests done")
    curve = learning_curve(data, chosen)
    _log("  learning curve done")
    cells = cells or country_features(tool)
    countries, _, _ = country_check(pickers, tool, cells)
    detail = country_detail(pickers, tool, cells)
    out = {"cv": cv, "test": test_table, "paired": paired, "importance": imp, "shap": shap,
           "range": rng_table, "learning_curve": curve, "countries": countries,
           "country_detail": detail,
           "tree_rule": pd.DataFrame({"line": rule.splitlines()}),
           "_phi": phi, "_xt": xt, "_chosen": chosen, "_losses": test_losses,
           "_pickers": pickers}
    if tool == 1:
        out["predictions"] = l_predictions(test_losses, imp[imp.picker == "boosting"],
                                           rng_table, test_table)
        _log("  L1-L4:\n" + out["predictions"].to_string(index=False))
    return out


def save(results: dict, table_path=TABLE_PATH, hyperparameters=HYPERPARAMETERS) -> None:
    """results: {1: ..., 2: ...} from run_tool."""
    frames = []
    for tool, res in results.items():
        for name, t in res.items():
            if name.startswith("_"):
                continue
            t = t.copy()
            t.insert(0, "table", name)
            if "tool" not in t:
                t.insert(1, "tool", tool)
            frames.append(t)
    table_path.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(frames, ignore_index=True).to_csv(table_path, index=False, float_format="%.6f")
    hyperparameters.write_text(json.dumps(
        {str(tool): {k: v for k, v in res["_chosen"].items()} for tool, res in results.items()},
        indent=2))


def load(table_path=TABLE_PATH) -> dict[str, pd.DataFrame]:
    full = pd.read_csv(table_path, low_memory=False)
    return {name: g.dropna(axis=1, how="all").drop(columns="table")
            for name, g in full.groupby("table", sort=False)}


def draw(results: dict, suffix: str = "") -> None:
    import matplotlib
    matplotlib.use("Agg")
    from src.visualization.second_look_plots import plot_loss_by_model, plot_shap_summary
    # the first version's figures are not shown in any text
    folder = REPORT_FIGURES_DIR if suffix else REPORT_FIGURES_DIR.parents[1] / "outputs" / "figures"
    folder.mkdir(parents=True, exist_ok=True)
    fig = plot_loss_by_model({TOOL_TITLES[t]: r["test"] for t, r in results.items()})
    fig.savefig(folder / f"ml_loss_by_model{suffix}.png", dpi=150, bbox_inches="tight")
    titles = {1: "Tool 1: lead of best head office (C, CR) over best units-only (D, DR)",
              2: "Tool 2: lead of voting over advisory"}
    fig = plot_shap_summary({titles[t]: (r["_phi"], r["_xt"]) for t, r in results.items()})
    fig.savefig(folder / f"ml_shap_summary{suffix}.png", dpi=150, bbox_inches="tight")


def main() -> None:
    results = {tool: run_tool(tool) for tool in (1, 2)}
    save(results)
    draw(results)
    _log(f"wrote {TABLE_PATH}")


if __name__ == "__main__":
    main()
