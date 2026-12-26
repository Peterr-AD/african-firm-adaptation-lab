"""Map institutional-index values to the parameters of the human-AI model
(plan Amendment 3, section 12.3).

See reports/calibration_protocol.md for the mapping and its justification.
This is illustrative calibration, not estimation: the DIRECTION of each
mapping is theory-justified, the MAGNITUDES are modeling choices. All
magnitudes live in `Magnitudes` so the sensitivity analysis can vary them;
none are inline.

Principle: one institutional channel, one mechanism in the model. Each
sub-index drives exactly one mechanism:

    infrastructure -> noise in performance data: the manager's evaluation
                      noise sigma_h AND the AI's label noise (set equal)
    finance        -> B, options the manager can evaluate per period
    digital        -> n_train, the AI's training configurations
    friction       -> move_cost, cost per changed decision
    turbulence     -> turb, per-period probability that one decision's
                      contribution table is redrawn

Each map is monotonic: parameter = low + (high - low) * g(x), with x the
sub-index in [0, 1] (0 = least constrained of the eight countries, not
frictionless), g(x) = x by default, x**2 ("convex") or sqrt(x) ("concave")
in the sensitivity analysis. Integer parameters are rounded after the map.

The composite score is deliberately not used here. Each sub-index maps to a
different mechanism, so collapsing them would erase the variation the
project studies.

The first mapping (feedback delay, power shocks, payoff delay, AI
information quality, re-shuffle share, local-knowledge weight) is retired;
the calibration protocol keeps it, marked superseded, with the reason for
each retired output.

Run: python -m src.data.calibration
"""

from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
INDEX_PATH = PROCESSED_DIR / "institutional_index.csv"
PARAMETERS_PATH = PROCESSED_DIR / "calibrated_parameters.csv"

CHANNELS = ("infrastructure", "finance", "digital", "friction", "turbulence")
SHAPES = ("linear", "convex", "concave")
MIN_BUDGET = 2


@dataclass(frozen=True)
class Magnitudes:
    """Endpoints of each map: the parameter value at sub-index 0 (least
    constrained country) and at sub-index 1 (most constrained). Fitness on
    the NK landscape lies in [0, 1], which sets the scale of the noise and
    cost parameters."""

    # Infrastructure -> noise in performance data (human evaluations and AI labels)
    noise_sd_low: float = 0.01
    noise_sd_high: float = 0.10
    # Finance -> B, options the manager evaluates per period (falls as constraint rises)
    budget_low: float = 6
    budget_high: float = 2
    # Digital -> n_train, AI training configurations (falls as constraint rises)
    n_train_low: float = 800
    n_train_high: float = 100
    # Institutional friction -> cost per changed decision (raw fitness)
    move_cost_low: float = 0.002
    move_cost_high: float = 0.02
    # Turbulence -> per-period probability that one decision's table is redrawn
    turb_low: float = 0.005
    turb_high: float = 0.05


@dataclass(frozen=True)
class CountryParameters:
    country_iso3: str
    sigma_h: float       # sd of the manager's evaluation noise (raw F)
    train_noise: float   # sd of the AI's label noise; equal to sigma_h (one channel)
    budget: int          # B
    n_train: int
    move_cost: float
    turb: float


def shape_fn(shape: str):
    if shape == "linear":
        return lambda x: x
    if shape == "convex":
        return lambda x: x ** 2
    if shape == "concave":
        return lambda x: float(np.sqrt(x))
    raise ValueError(f"shape must be one of {SHAPES}, got {shape!r}")


def _map(low: float, high: float, x: float, shape: str = "linear") -> float:
    """Monotonic map of x in [0, 1] onto [low, high]; high < low gives a
    decreasing map."""
    if not 0.0 <= x <= 1.0:
        raise ValueError(f"sub-index must lie in [0, 1], got {x}")
    return low + (high - low) * shape_fn(shape)(x)


def _map_int(low: float, high: float, x: float, shape: str = "linear") -> int:
    return int(round(_map(low, high, x, shape)))


def calibrate(row: pd.Series | dict, m: Magnitudes = Magnitudes(),
              shape: str = "linear") -> CountryParameters:
    """Turn one country's index row into its human-AI model parameters."""
    sigma = _map(m.noise_sd_low, m.noise_sd_high, row["infrastructure"], shape)
    budget = _map_int(m.budget_low, m.budget_high, row["finance"], shape)
    if budget < MIN_BUDGET:
        raise ValueError(f"B = {budget} < {MIN_BUDGET}: advisory and voting lose their meaning")
    return CountryParameters(
        country_iso3=row["country_iso3"],
        sigma_h=sigma,
        train_noise=sigma,
        budget=budget,
        n_train=_map_int(m.n_train_low, m.n_train_high, row["digital"], shape),
        move_cost=_map(m.move_cost_low, m.move_cost_high, row["friction"], shape),
        turb=_map(m.turb_low, m.turb_high, row["turbulence"], shape),
    )


def calibrate_all(index: pd.DataFrame, m: Magnitudes = Magnitudes(), shape: str = "linear",
                  **overrides) -> pd.DataFrame:
    """Parameter table for every country. Keyword overrides replace single
    magnitudes, e.g. calibrate_all(index, noise_sd_high=0.2)."""
    m = replace(m, **overrides)
    return pd.DataFrame([asdict(calibrate(r, m, shape)) for _, r in index.iterrows()])


def magnitudes_table(m: Magnitudes = Magnitudes()) -> pd.DataFrame:
    return pd.DataFrame([{"magnitude": f.name, "value": getattr(m, f.name)}
                         for f in fields(m)])


# The ten endpoint ranges of the sensitivity analysis (plan 12.5), in the
# column order of the Latin hypercube.
SENSITIVITY_RANGES = (
    ("noise_sd_low", 0.005, 0.03), ("noise_sd_high", 0.05, 0.15),
    ("budget_low", 4, 8), ("budget_high", 2, 3),
    ("n_train_low", 400, 1600), ("n_train_high", 60, 200),
    ("move_cost_low", 0.0, 0.005), ("move_cost_high", 0.005, 0.04),
    ("turb_low", 0.0, 0.01), ("turb_high", 0.02, 0.30),
)


def sensitivity_draws(n: int = 100, seed: int = 9009) -> list[Magnitudes]:
    """n Latin-hypercube draws of the mapping endpoints (plan 12.5)."""
    from scipy.stats import qmc
    x = qmc.LatinHypercube(d=len(SENSITIVITY_RANGES), seed=seed).random(n)
    return [Magnitudes(**{name: lo + (hi - lo) * v
                          for (name, lo, hi), v in zip(SENSITIVITY_RANGES, row)})
            for row in x]


def main() -> pd.DataFrame:
    params = calibrate_all(pd.read_csv(INDEX_PATH))
    params.to_csv(PARAMETERS_PATH, index=False, float_format="%.4f")
    return params


if __name__ == "__main__":
    main()
