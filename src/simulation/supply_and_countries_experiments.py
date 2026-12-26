"""Who supplies the options, and the eight country profiles
(plan Amendment 3, section 12).

Part A  option-supply designs on the 20 split cells of set D and set L,
        both seeds, then the three-way AI and retraining every 5 periods on
        the main seed.
Part C  the eight country profiles (repaired calibration) at K = 2, 4, 6,
        both seeds, plus the channel decomposition (one channel at a time
        set to the eight-country median).
Part D  sensitivity: 100 Latin-hypercube draws of the mapping endpoints,
        convex and concave maps, three index variants. Saved after every
        draw; a rerun skips draws already saved.

Per-firm results go to `outputs/supply_and_countries/<seed>/<name>.npz` (+ conditions CSV),
sensitivity draws to `outputs/supply_and_countries/sensitivity/<draw>.npz`.

    python -m src.simulation.supply_and_countries_experiments A          # both seeds
    python -m src.simulation.supply_and_countries_experiments A-variants
    python -m src.simulation.supply_and_countries_experiments C
    python -m src.simulation.supply_and_countries_experiments time-D     # time one draw
    python -m src.simulation.supply_and_countries_experiments D
"""

from __future__ import annotations

import argparse
import os
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.build_index import INDICATORS_PATH, build_index
from src.data.calibration import (
    CHANNELS, INDEX_PATH, CountryParameters, Magnitudes, calibrate, sensitivity_draws)
from src.simulation.hybrid_coupling import (
    ALWAYS_ON_DESIGNS, DESIGNS, RANDOM_ADVISORY, DESIGNS_WITH_SUPPLY, HybridParams)
from src.simulation.decision_rights_experiments import (
    SPLIT_K, SPLIT_U, Condition, conditions_frame, load_results, run_conditions,
    save_results, set_d, set_l)
from src.simulation.run_experiments import ROOT

SEED_MAIN, SEED_REP = 9009, 9010
RESULTS_DIR = ROOT / "outputs" / "supply_and_countries"
SENS_DIR = RESULTS_DIR / "sensitivity"
COUNTRY_K = (2, 4, 6)
COUNTRY_DESIGNS = DESIGNS + (RANDOM_ADVISORY,) + ALWAYS_ON_DESIGNS   # nine (plan 12.4)
N_LANDSCAPES, N_STARTS, N_SENS_LANDSCAPES = 200, 20, 100
PART_A_VARIANTS = {"order3": {"ai_order": 3}, "retrain5": {"retrain_every": 5}}
COUNTRY_NAMES = {"NGA": "Nigeria", "KEN": "Kenya", "GHA": "Ghana", "ZAF": "South Africa",
                 "RWA": "Rwanda", "ETH": "Ethiopia", "SEN": "Senegal", "TZA": "Tanzania"}


# ------------------------------------------------------------------ Part A

def part_a_conditions(overrides: dict | None = None) -> list[Condition]:
    """The 20 split cells of set D and the 40 settings of set L (K 2, 4, 6),
    move cost 0 and label noise 0.02 as in the decision-rights runs."""
    conds = set_d(SPLIT_K, SPLIT_U) + set_l()
    if overrides:
        conds = [replace(c, params=replace(c.params, **overrides)) for c in conds]
    return conds


def run_part_a(seed: int, variant: str | None = None, workers: int | None = None) -> None:
    conds = part_a_conditions(PART_A_VARIANTS[variant] if variant else None)
    name = f"A_{variant}" if variant else "A"
    t0 = time.time()
    arrays = run_conditions(conds, seed, designs=DESIGNS_WITH_SUPPLY, workers=workers)
    save_results(name, seed, conds, arrays, designs=DESIGNS_WITH_SUPPLY, root=RESULTS_DIR)
    _log(f"seed {seed} {name}: {len(conds)} conditions in {time.time() - t0:.0f}s")


# ------------------------------------------------------------------ Part C

def load_index(variant: str = "default") -> pd.DataFrame:
    """The institutional index: the saved one by default, or rebuilt under a
    sensitivity variant (plan 12.5)."""
    if variant == "default":
        return pd.read_csv(INDEX_PATH)
    return build_index(pd.read_csv(INDICATORS_PATH), variant)


def hybrid_params(cp: CountryParameters, base: HybridParams = HybridParams()) -> HybridParams:
    """A country profile as human-AI model parameters. The structural
    settings (radius, retraining, flag, voting weight, tuned AI) stay as in
    the decision-rights runs; the AI's label noise equals sigma_h (one channel, plan 12.3)."""
    return replace(base, sigma_h=cp.sigma_h, train_noise=cp.train_noise, budget=cp.budget,
                   n_train=cp.n_train, move_cost=cp.move_cost, turb=cp.turb)


def country_conditions(index: pd.DataFrame, m: Magnitudes = Magnitudes(),
                       shape: str = "linear", k_values=COUNTRY_K,
                       set_name: str = "C") -> list[Condition]:
    out = []
    for k in k_values:
        for _, row in index.iterrows():
            cp = calibrate(row, m, shape)
            out.append(Condition(set_name, k, row["country_iso3"], hybrid_params(cp),
                                 {"country": row["country_iso3"], "channel": "none"}))
    return out


def channel_conditions(index: pd.DataFrame, k_values=COUNTRY_K) -> list[Condition]:
    """Each country with one channel's sub-index replaced by the eight-country
    median, mapped through the same calibration (plan 12.4)."""
    medians = index[list(CHANNELS)].median()
    out = []
    for k in k_values:
        for _, row in index.iterrows():
            for channel in CHANNELS:
                moved = row.copy()
                moved[channel] = medians[channel]
                out.append(Condition("CH", k, f"{row['country_iso3']}:{channel}",
                                     hybrid_params(calibrate(moved)),
                                     {"country": row["country_iso3"], "channel": channel}))
    return out


def run_part_c(seed: int, workers: int | None = None) -> None:
    index = load_index()
    conds = country_conditions(index) + channel_conditions(index)
    t0 = time.time()
    arrays = run_conditions(conds, seed, designs=COUNTRY_DESIGNS, workers=workers)
    save_results("countries", seed, conds, arrays, designs=COUNTRY_DESIGNS, root=RESULTS_DIR)
    _log(f"seed {seed} countries: {len(conds)} conditions in {time.time() - t0:.0f}s")


# ------------------------------------------------------------------ Part D

@dataclass(frozen=True)
class SensitivitySpec:
    name: str
    kind: str                 # baseline, magnitudes, shape, index
    magnitudes: Magnitudes = Magnitudes()
    shape: str = "linear"
    index_variant: str = "default"


def sensitivity_specs(n_draws: int = 100) -> list[SensitivitySpec]:
    specs = [SensitivitySpec("baseline", "baseline")]
    specs += [SensitivitySpec(f"draw{i:03d}", "magnitudes", m)
              for i, m in enumerate(sensitivity_draws(n_draws))]
    specs += [SensitivitySpec(f"shape_{s}", "shape", shape=s) for s in ("convex", "concave")]
    specs += [SensitivitySpec(f"index_{v}", "index", index_variant=v)
              for v in ("no_log", "zscore", "generator")]
    return specs


def run_spec(spec: SensitivitySpec, seed: int = SEED_MAIN, workers: int | None = None,
             folder: Path = SENS_DIR, n_landscapes: int = N_SENS_LANDSCAPES) -> Path:
    """Run one sensitivity draw and save it at once (atomic write)."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{spec.name}.npz"
    conds = country_conditions(load_index(spec.index_variant), spec.magnitudes, spec.shape)
    arrays = run_conditions(conds, seed, designs=COUNTRY_DESIGNS, n_landscapes=n_landscapes,
                            workers=workers, chunk=5)
    frame = conditions_frame(conds)
    for key, value in asdict(spec.magnitudes).items():
        frame[f"m_{key}"] = value
    frame["spec"], frame["kind"], frame["shape"] = spec.name, spec.kind, spec.shape
    frame["index_variant"] = spec.index_variant
    tmp = folder / f"{spec.name}.tmp.npz"
    np.savez_compressed(tmp, designs=np.array(COUNTRY_DESIGNS), seed=seed,
                        level=arrays["level"].mean(axis=3),       # (C, D, L) landscape means
                        silent=arrays["silent"])
    frame.to_csv(folder / f"{spec.name}_conditions.csv", index=False)
    os.replace(tmp, path)
    return path


def run_sensitivity(seed: int = SEED_MAIN, workers: int | None = None,
                    names: list[str] | None = None) -> None:
    for spec in sensitivity_specs():
        if names and spec.name not in names:
            continue
        if (SENS_DIR / f"{spec.name}.npz").exists():
            continue
        t0 = time.time()
        run_spec(spec, seed, workers)
        _log(f"sensitivity {spec.name} in {time.time() - t0:.0f}s")


def load_sensitivity(folder: Path = SENS_DIR) -> pd.DataFrame:
    """Long table: spec, kind, country, k, design, landscape mean level over
    the 100 landscapes (mean), for every saved draw."""
    rows = []
    for path in sorted(folder.glob("*.npz")):
        if path.name.endswith(".tmp.npz"):
            continue
        data = np.load(path)
        conds = pd.read_csv(folder / f"{path.stem}_conditions.csv")
        designs = [str(d) for d in data["designs"]]
        means = data["level"].mean(axis=2)                       # (C, D)
        for i, c in conds.iterrows():
            for j, d in enumerate(designs):
                rows.append(dict(spec=c["spec"], kind=c["kind"], country=c["country"],
                                 k=int(c["k"]), design=d, level=float(means[i, j])))
    return pd.DataFrame(rows)


def load_part(name: str, seed: int):
    return load_results(name, seed, RESULTS_DIR)


# ----------------------------------------------------------------------- CLI

def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", choices=["A", "A-variants", "C", "time-D", "D"])
    parser.add_argument("--seed", type=int, nargs="*", default=[SEED_MAIN, SEED_REP])
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    if args.what == "A":
        for seed in args.seed:
            run_part_a(seed, workers=args.workers)
    elif args.what == "A-variants":
        for variant in PART_A_VARIANTS:
            run_part_a(SEED_MAIN, variant, workers=args.workers)
    elif args.what == "C":
        for seed in args.seed:
            run_part_c(seed, workers=args.workers)
    elif args.what == "time-D":
        spec = sensitivity_specs()[0]
        t0 = time.time()
        run_spec(spec, SEED_MAIN, args.workers)
        took = time.time() - t0
        _log(f"one draw ({spec.name}): {took:.0f}s; 106 draws ~ {106 * took / 60:.0f} min")
    else:
        run_sensitivity(SEED_MAIN, args.workers)


if __name__ == "__main__":
    main()
