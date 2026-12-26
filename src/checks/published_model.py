"""A benchmark against a published model of imperfect judgment.

Knudsen and Levinthal (2007), "Two Faces of Search", Organization Science
18(1), 39-54, study firms that search an NK landscape one random change at a
time. A decision maker accepts a change with a chance that rises in a straight
line with its true gain: f = 0.5 + alpha x gain, limited to 0 to 1. Six people
are then combined in a hierarchy (all must agree), a polyarchy (one is enough)
or one of four mixed forms.

This module rebuilds that setting from the paper's text and adds one thing the
paper does not have: a second look by the same person, either free or paid for
with the next period. It shares no code with the main model.

Run: python -m src.checks.published_model   (about a minute)
Writes reports/tables/published_model.csv.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 13009
N, K = 10, 3
LANDSCAPES, FIRMS, PERIODS = 100, 100, 250
ALPHAS = (1.0, 2.0, 3.0, 5.0, 10.0, 20.0, np.inf)
WORKERS = 4
TABLE = Path(__file__).resolve().parents[2] / "reports/tables/published_model.csv"

# Read by eye from the paper's Figure 8 (period 250), so good to about 0.01.
PAPER = {
    "one": (0.64, 0.80, 0.89, 0.91, 0.88, 0.85, 0.83),
    "hierarchy": (0.78, 0.81, 0.82, 0.82, 0.83, 0.83, 0.83),
    "polyarchy": (0.54, 0.68, 0.82, 0.91, 0.89, 0.86, 0.83),
}

# Chance that the group accepts, given the chance f that one member accepts.
# The four mixed forms are the polynomials in the paper's appendix.
FORMS = {
    "one": lambda f: f,
    "hierarchy": lambda f: f**6,
    "hybrid_1": lambda f: f**6 - 3 * f**5 + 2 * f**4 + f**2,
    "hybrid_2": lambda f: -(f**6) + 6 * f**5 - 12 * f**4 + 8 * f**3,
    "hybrid_3": lambda f: f**6 - 6 * f**5 + 15 * f**4 - 18 * f**3 + 9 * f**2,
    "hybrid_4": lambda f: -(f**6) + 4 * f**5 - 5 * f**4 + 2 * f**3 - f**2 + 2 * f,
    "polyarchy": lambda f: 1 - (1 - f) ** 6,
    "two_looks_free": lambda f: f**2,
    "two_looks_paid": lambda f: f**2,
}


def landscape(rng: np.random.Generator, n: int = N, k: int = K) -> np.ndarray:
    """Performance of all 2^n choices, scaled to mean 0.5 and maximum 1."""
    states = np.arange(2**n)
    bits = (states[:, None] >> np.arange(n)) & 1
    total = np.zeros(2**n)
    for i in range(n):
        others = rng.choice(np.delete(np.arange(n), i), size=k, replace=False)
        key = bits[:, i].copy()
        for j in others:
            key = 2 * key + bits[:, j]
        total += rng.random(2 ** (k + 1))[key]
    return 0.5 + 0.5 * (total - total.mean()) / (total.max() - total.mean())


def accept_chance(gain: np.ndarray, alpha: float) -> np.ndarray:
    """Chance that one person accepts a change with this true gain."""
    if np.isinf(alpha):
        return (gain > 0).astype(float)
    return np.clip(0.5 + alpha * gain, 0.0, 1.0)


def search(value: np.ndarray, form: str, alpha: float, rng: np.random.Generator,
           firms: int = FIRMS, periods: int = PERIODS, n: int = N) -> float:
    """Mean true performance of the firms in the last period.

    A paid second look uses up the next period: a change that passes the first
    look in one period is judged again, and made or dropped, in the next.
    """
    state = rng.integers(2**n, size=firms)
    if form != "two_looks_paid":
        for _ in range(periods):
            new = state ^ (1 << rng.integers(n, size=firms))
            chance = FORMS[form](accept_chance(value[new] - value[state], alpha))
            state = np.where(rng.random(firms) < chance, new, state)
        return float(value[state].mean())
    waiting = np.zeros(firms, dtype=bool)
    candidate = state.copy()
    for _ in range(periods):
        fresh = state ^ (1 << rng.integers(n, size=firms))
        candidate = np.where(waiting, candidate, fresh)
        chance = accept_chance(value[candidate] - value[state], alpha)
        yes = rng.random(firms) < chance
        state = np.where(waiting & yes, candidate, state)
        waiting = ~waiting & yes
    return float(value[state].mean())


def one_landscape(index: int, seed: int = SEED) -> np.ndarray:
    """Results of every form and alpha on one landscape: forms x alphas."""
    value = landscape(np.random.default_rng([seed, index]))
    return np.array([[search(value, form, alpha, np.random.default_rng([seed, index, f, a]))
                      for a, alpha in enumerate(ALPHAS)]
                     for f, form in enumerate(FORMS)])


def table(runs: np.ndarray) -> pd.DataFrame:
    """One row per form and alpha, with the mean, its interval and the paper."""
    half = 1.96 / np.sqrt(len(runs))
    rows = []
    names = list(FORMS)
    for f, form in enumerate(names):
        for a, alpha in enumerate(ALPHAS):
            x = runs[:, f, a]
            gap = x - runs[:, names.index("one"), a]
            rows.append({
                "form": form, "alpha": "perfect" if np.isinf(alpha) else f"{alpha:g}",
                "mean": x.mean(), "ci": half * x.std(ddof=1),
                "paper_figure_8": PAPER[form][a] if form in PAPER else np.nan,
                "minus_one_look": gap.mean(), "minus_one_look_ci": half * gap.std(ddof=1),
            })
    return pd.DataFrame(rows)


def main() -> None:
    with ProcessPoolExecutor(WORKERS) as pool:
        runs = np.array(list(pool.map(one_landscape, range(LANDSCAPES), chunksize=5)))
    out = table(runs)
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(TABLE, index=False, float_format="%.6f")
    print(out.pivot(index="form", columns="alpha", values="mean").round(3).to_string())


if __name__ == "__main__":
    main()
