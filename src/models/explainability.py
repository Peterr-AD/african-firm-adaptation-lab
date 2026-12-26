"""Explaining the pickers (plan Amendment 5, 14.8).

- Permutation importance measured in performance lost: the rise in mean
  test-set loss when one feature's column is shuffled.
- Exact SHAP values: interventional Shapley values computed over every
  coalition of features against a background sample. With seven or eight
  features this is 128 or 256 coalitions (1,024 for the ten features of the
  final Tool 1), so neither an approximation nor the
  `shap` package is needed.
- The depth-3 tree as a plain rule.

Importance shows what the simulation responds to over the ranges sampled.
It is not a causal claim about firms.
"""

from __future__ import annotations

from math import factorial

import numpy as np
import pandas as pd
from src.simulation.workers import worker_pool


def permutation_importance_loss(picker, x: pd.DataFrame, score: np.ndarray,
                                y_train_same: np.ndarray | None = None, repeats: int = 20,
                                seed: int = 10015) -> pd.DataFrame:
    """Rise in mean performance lost (on `score`, seed 10011 levels) when each
    feature is shuffled across the settings of x."""
    from src.models.train_predictor import performance_lost
    rng = np.random.default_rng(seed)
    base = performance_lost(score, picker.pick(x, y_train_same)).mean()
    rows = []
    for col in x.columns:
        rises = []
        for _ in range(repeats):
            xp = x.copy()
            xp[col] = rng.permutation(xp[col].to_numpy())
            rises.append(performance_lost(score, picker.pick(xp, y_train_same)).mean() - base)
        rows.append({"feature": col, "importance": float(np.mean(rises)),
                     "sd": float(np.std(rises, ddof=1)), "base_loss": float(base)})
    return pd.DataFrame(rows).sort_values("importance", ascending=False, ignore_index=True)


def _shapley_part(job):
    f, x, background, batch = job
    return exact_shapley(f, x, background, batch)


def exact_shapley(f, x: np.ndarray, background: np.ndarray, batch: int = 200_000,
                  workers: int = 1) -> np.ndarray:
    """Interventional Shapley values of f at each row of x (n, p) against the
    background (m, p): v(S) = mean over the background of f with the features
    in S taken from x and the rest from the background row. Returns (n, p);
    each row sums to f(x) - mean f(background). Rows are independent, so
    `workers` > 1 (f must then be picklable) changes only the time."""
    x, background = np.asarray(x, float), np.asarray(background, float)
    if workers > 1:
        parts = np.array_split(x, min(len(x), 4 * workers))
        with worker_pool(workers) as pool:
            return np.concatenate(list(pool.map(
                _shapley_part, [(f, part, background, batch) for part in parts])))
    n, p = x.shape
    m = len(background)
    masks = ((np.arange(2 ** p)[:, None] >> np.arange(p)) & 1).astype(bool)    # (2^p, p)
    values = np.empty((n, 2 ** p))
    rows_per = max(1, batch // (m * 2 ** p))
    for start in range(0, n, rows_per):
        xs = x[start:start + rows_per]
        b = len(xs)
        # (b, 2^p, m, p): x where the mask is on, background elsewhere
        grid = np.where(masks[None, :, None, :], xs[:, None, None, :], background[None, None])
        out = f(grid.reshape(-1, p)).reshape(b, 2 ** p, m)
        values[start:start + b] = out.mean(axis=2)
    size = masks.sum(axis=1)
    weight = np.array([factorial(s) * factorial(p - s - 1) / factorial(p) if s < p else 0.0
                       for s in range(p + 1)])
    phi = np.zeros((n, p))
    index = masks @ (1 << np.arange(p))
    lookup = np.empty(2 ** p, dtype=int)
    lookup[index] = np.arange(2 ** p)
    for i in range(p):
        without = ~masks[:, i]
        s_idx = np.flatnonzero(without)
        with_idx = lookup[index[s_idx] | (1 << i)]
        w = weight[size[s_idx]]
        phi[:, i] = ((values[:, with_idx] - values[:, s_idx]) * w).sum(axis=1)
    return phi


def tree_rule(picker, feature_names, design_names) -> str:
    """The fitted depth-3 tree as indented if-then rules."""
    from sklearn.tree import export_text
    tree = picker.model
    names = [design_names[int(c)] for c in tree.classes_]
    text = export_text(tree, feature_names=list(feature_names), class_names=names, decimals=3)
    return text.replace("class: ", "pick ")
