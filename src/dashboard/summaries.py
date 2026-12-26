"""Calculations behind the dashboard's charts, so that its pages hold none."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.models.train_predictor import NEAR_TIE, TOOLS, load_table, score_values
from src.simulation.second_look_experiments import crossing_links

PROFILE_CONDITIONS = ("budget", "sigma_h", "train_noise", "n_train", "move_cost", "turb")
MAX_UNIT_OPTIONS = 4
LINK_GROUPS = ("none", "few", "many")


def predicted_loss(result: dict) -> pd.DataFrame:
    """`recommend()` output as performance lost against the predicted best."""
    top = max(result["predicted"].values())
    return pd.DataFrame([{"design": d, "level": v, "loss": top - v, "best": d == result["pick"]}
                         for d, v in result["predicted"].items()])


def profile_setting(tool: int, profile: dict, base: dict) -> dict:
    """The tool's inputs for a country profile. Values that come from the
    profile's indicators replace those of `base`; the rest stay."""
    setting = dict(base)
    budget = int(profile["budget"])
    setting.update(turb=float(profile["turb"]), move_cost=float(profile["move_cost"]))
    if tool == 1:
        setting.update(sigma=float(profile["sigma_h"]), A=budget,
                       unit_attention=min(budget, MAX_UNIT_OPTIONS))
    else:
        setting.update(sigma_h=float(profile["sigma_h"]), budget=budget,
                       label_noise=float(profile["train_noise"]), n_train=int(profile["n_train"]))
    return setting


def link_share(who: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Share of the map's conditions in which the units alone beat head
    office (interval above zero), head office beats them, or neither, by how
    many of a decision's links cross units: none, one per decision ('few'),
    more ('many')."""
    t = who[who["seed"] == seed].copy()
    cross = crossing_links(t["structure"], t["k"])
    t["links"] = np.select([cross == 0, cross <= 1], ["none", "few"], "many")
    rows = []
    for group in LINK_GROUPS:
        g = t[t["links"] == group]
        units = int((g["units_minus_head_lo"] > 0).sum())
        head = int((g["units_minus_head_hi"] < 0).sum())
        rows.append({"links": group, "conditions": len(g), "units": units, "head": head,
                     "neither": len(g) - units - head, "units_share": units / len(g),
                     "head_share": head / len(g)})
    return pd.DataFrame(rows)


def link_share_with_bar(counts: pd.DataFrame, seed: int, version: str) -> pd.DataFrame:
    """The same shares from the counts of the runs with a bar: `version` is
    'none' (any seen gain is enough), 'simple' or 'tuned'."""
    t = counts[(counts["seed"] == seed) & (counts["version"] == version)]
    t = t.set_index("links").loc[list(LINK_GROUPS)].reset_index()
    whole = ["conditions", "units", "head", "neither"]
    t[whole] = t[whole].astype(int)
    return t.assign(units_share=t["units"] / t["conditions"], head_share=t["head"] / t["conditions"])


def loss_by_noise(r_group: str, noise: tuple[float, float]) -> pd.DataFrame:
    """Mean performance lost by each human-AI design over the Tool 2 settings
    with the manager's noise in the given range (scoring seed), with 95%
    intervals over settings."""
    frame = load_table("2v2")
    keep = frame["sigma_h"].between(*noise)
    if r_group != "all":
        keep &= (frame["r"] < 0.5) if r_group == "r < 0.5" else (frame["r"] >= 0.5)
    values = score_values(frame, "2v2")[keep.to_numpy()]
    lost = values.max(axis=1, keepdims=True) - values
    n = len(lost)
    half = 1.96 * lost.std(axis=0, ddof=1) / np.sqrt(n) if n > 1 else np.zeros(lost.shape[1])
    mean = lost.mean(axis=0)
    return pd.DataFrame({"design": TOOLS["2v2"]["designs"], "loss": mean, "loss_lo": mean - half,
                         "loss_hi": mean + half, "settings": n,
                         "wins": np.bincount(lost.argmin(axis=1), minlength=lost.shape[1]),
                         "best": mean == mean.min()})


def is_close(lead: float, lo: float) -> bool:
    """Too close to call: below 0.005, or the interval includes zero."""
    return lead < NEAR_TIE or lo <= 0
