"""A small simulation started from the dashboard, to set beside a tool's
prediction. It runs the real model (`joint_second_look_experiments.tool1_levels` and
`tool2_levels`) on new random landscapes until a time budget is spent.

It uses its own seeds, none of the registered ones, and is not used as
evidence anywhere (plan, 15.8). The same seed and number of landscapes give
the same result again.
"""

from __future__ import annotations

import secrets
import time

import numpy as np
import pandas as pd

from src.models.train_predictor import NEAR_TIE

N_STARTS = {1: 20, 2: 10}          # firms per landscape
BATCH = {1: 10, 2: 3}              # landscapes per batch
MAX_LANDSCAPES = {1: 60, 2: 60}
MIN_LANDSCAPES = 6                 # below this an interval means little
STREAM = 1111                      # keeps these draws apart from every registered run


def new_seed() -> int:
    """A random seed of six digits (the registered seeds have four or five)."""
    return 100_000 + secrets.randbelow(900_000)


def simulate_setting(tool: int, setting: dict, seed: int, seconds: float = 7.0,
                     max_landscapes: int | None = None) -> np.ndarray:
    """(designs, landscapes) mean level per landscape. Stops when the next
    batch would pass the time budget, but not before MIN_LANDSCAPES."""
    from src.simulation.prediction_tools_experiments import tool1_levels, tool2_levels
    levels = tool1_levels if tool == 1 else tool2_levels
    limit = max_landscapes or MAX_LANDSCAPES[tool]
    seqs = np.random.SeedSequence([seed, STREAM, tool]).spawn(limit)
    parts, done, t0, slowest = [], 0, time.perf_counter(), 0.0
    while done < limit:
        t1 = time.perf_counter()
        if done >= min(MIN_LANDSCAPES, limit) and t1 - t0 + slowest > seconds:
            break
        batch = seqs[done:done + BATCH[tool]]
        parts.append(levels(setting, batch, N_STARTS[tool]))
        done += len(batch)
        slowest = max(slowest, time.perf_counter() - t1)
    return np.concatenate(parts, axis=1)


def summarise(values: np.ndarray, designs: tuple) -> pd.DataFrame:
    """Performance lost by each design against the one with the highest mean
    in this sample, with paired 95% t intervals across landscapes."""
    from scipy.stats import t as t_dist
    n = values.shape[1]
    best = int(values.mean(axis=1).argmax())
    lost = values[best] - values
    mean, half = lost.mean(axis=1), np.zeros(len(designs))
    if n > 1:
        half = t_dist.ppf(0.975, n - 1) * lost.std(axis=1, ddof=1) / np.sqrt(n)
    return pd.DataFrame({"design": designs, "level": values.mean(axis=1), "loss": mean,
                         "loss_lo": mean - half, "loss_hi": mean + half,
                         "best": np.arange(len(designs)) == best})


def compare(pick: str, table: pd.DataFrame) -> dict:
    """Does the small simulation agree with the tool's pick?
    'same'      the pick is also first here
    'close'     another design is first, but the pick is within 0.005 of it or
                cannot be told apart from it
    'disagree'  another design is first by at least 0.005, interval above 0"""
    row = table.set_index("design").loc[pick]
    first = table.loc[table["best"], "design"].iloc[0]
    if first == pick:
        verdict = "same"
    elif row["loss"] < NEAR_TIE or row["loss_lo"] <= 0:
        verdict = "close"
    else:
        verdict = "disagree"
    return {"verdict": verdict, "first": first, "loss": float(row["loss"]),
            "lo": float(row["loss_lo"]), "hi": float(row["loss_hi"])}


def fresh_check(tool: int, setting: dict, pick: str, seed: int | None = None,
                seconds: float = 7.0, max_landscapes: int | None = None) -> dict:
    from src.simulation.prediction_tools_experiments import tool_designs
    seed = new_seed() if seed is None else seed
    t0 = time.perf_counter()
    values = simulate_setting(tool, setting, seed, seconds, max_landscapes)
    table = summarise(values, tool_designs(tool))
    return {"table": table, "seed": seed, "landscapes": values.shape[1],
            "runs": values.shape[1] * N_STARTS[tool], "seconds": time.perf_counter() - t0,
            **compare(pick, table)}
