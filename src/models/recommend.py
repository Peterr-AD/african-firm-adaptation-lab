"""`recommend(setting)`: an instant answer for the dashboard.

Uses the final version of the tools (plan 15.4); `version=1` gives
the first version. Trains the gradient boosting picker from the
committed training table, on the training-seed levels of every setting, and
returns the design the
simulation favours for `setting`, the predicted level of every design, the
near-ties (within 0.005 of the predicted best) and an out-of-range flag. It
reports **what the simulation favours, not what real firms should do**.

    >>> recommend({"structure": "random", "k": 4, "sigma": 0.08, "rho": 1.0, "A": 4,
    ...            "turb": 0.05, "r": 0.0, "move_cost": 0.01, "unit_attention": 4},
    ...           tool=1)["pick"]

No model is stored: the first call per tool trains it (a few seconds) and
keeps it in memory.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.models.train_predictor import (
    FINAL, NEAR_TIE, TOOLS, features, fit_picker, load_table, train_values)

ROOT = Path(__file__).resolve().parents[2]
HYPERPARAMETERS = ROOT / "data" / "processed" / "ml_hyperparameters.json"            # first
HYPERPARAMETERS_V2 = ROOT / "data" / "processed" / "ml_hyperparameters_v2.json"      # final
DEFAULT_BOOSTING = {"n_estimators": 500, "num_leaves": 15, "min_child_samples": 10}
_CACHE: dict = {}


def boosting_params(tool) -> dict:
    """The hyperparameters chosen by cross-validation (written by
    `src.models.prediction_tools_first` and `prediction_tools`), or a default if that has not
    been run. `tool` is a key of TOOLS."""
    path = HYPERPARAMETERS if TOOLS[tool]["version"] == 1 else HYPERPARAMETERS_V2
    if path.exists():
        chosen = json.loads(path.read_text())
        return chosen[str(TOOLS[tool]["tool"])]["boosting"]
    return dict(DEFAULT_BOOSTING)


def _model(tool, frame: pd.DataFrame | None, params: dict | None):
    key = (tool, id(frame) if frame is not None else None)
    if key not in _CACHE:
        frame = load_table(tool) if frame is None else frame
        x = features(frame, tool)
        picker = fit_picker("boosting", tool, x, train_values(frame, tool),
                            params or boosting_params(tool))
        # flag against the sampled design's ranges, widened to the data if a
        # table reaches beyond them
        ranges = TOOLS[tool]["ranges"]
        low = pd.Series({n: min(ranges[n][0], x[n].min()) if n in ranges else x[n].min()
                         for n in x.columns})
        high = pd.Series({n: max(ranges[n][1], x[n].max()) if n in ranges else x[n].max()
                          for n in x.columns})
        _CACHE[key] = (picker, low, high)
    return _CACHE[key]


def check_range(setting: dict, tool, low: pd.Series, high: pd.Series) -> list[str]:
    """Names of the features outside the training ranges (or invalid)."""
    bad = []
    if TOOLS[tool]["tool"] == 1 and setting.get("structure") not in ("block", "random"):
        bad.append("structure")
    for name in TOOLS[tool]["features"]:
        if name == "structure":
            continue
        value = float(setting[name])
        if not low[name] - 1e-12 <= value <= high[name] + 1e-12:
            bad.append(name)
        elif name in TOOLS[tool]["integer"] and value != round(value):
            bad.append(name)
    return bad


def recommend(setting: dict, tool: int = 1, frame: pd.DataFrame | None = None,
              params: dict | None = None, version: int = 2) -> dict:
    """setting: Tool 1 structure, k, sigma, rho, A, turb, r, move_cost,
    unit_attention (crossing links are computed); Tool 2 k, sigma_h,
    label_noise, budget, n_train, turb, move_cost, r. The first version has
    no move_cost and unit_attention in Tool 1 and no r in Tool 2."""
    setting = dict(setting)
    key = FINAL[tool] if version == 2 else tool
    if tool == 1 and "crossing" not in setting:
        from src.simulation.second_look_experiments import crossing_links
        setting["crossing"] = float(crossing_links(setting.get("structure", "random"),
                                                   setting["k"]))
    picker, low, high = _model(key, frame, params)
    designs = TOOLS[key]["designs"]
    row = pd.DataFrame([{k: setting[k] for k in TOOLS[key]["features"]}])
    if tool == 1:
        row["structure"] = row["structure"].astype(str)
    x = features(row, key) if tool != 1 or setting.get("structure") in ("block", "random") \
        else features(row.assign(structure="random"), key)
    predicted = picker.predict_values(x)[0]
    best = int(np.argmax(predicted))
    bad = check_range(setting, key, low, high)
    return {"pick": designs[best],
            "predicted": dict(zip(designs, map(float, predicted))),
            "near_ties": [d for d, v in zip(designs, predicted)
                          if d != designs[best] and predicted[best] - v <= NEAR_TIE],
            "out_of_range": bool(bad), "out_of_range_features": bad,
            "note": "What the simulation favours, not advice to real firms."}
