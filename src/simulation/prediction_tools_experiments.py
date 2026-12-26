"""The simulations behind the final version of the two prediction tools. Plan
Amendment 6, section 15 (its Part A2). The first version is in
`prediction_tools_first_experiments.py`.

Seeds 11010 for labels and 11011 for scores.
    ML1    Tool 1, 1,200 new settings; move cost and units' attention added
    ML2    Tool 2, 800 new settings; r, human_recheck and voting_recheck added

Results go to `outputs/prediction_tools/`, with a checkpoint on the way.
`tables` writes `data/processed/ml_architectures_v2.csv` and `ml_human_ai_v2.csv`.

    python -m src.simulation.prediction_tools_experiments time-ML1 time-ML2
    python -m src.simulation.prediction_tools_experiments ML1 ML2 tables
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from src.simulation.hybrid_coupling import RECHECK_DESIGNS, VOTING_RECHECK
from src.simulation.joint_second_look_experiments import _one_thread, print_times
from src.simulation.noisy_architectures import NoiseParams, build_landscapes, simulate
from src.simulation.prediction_tools_first_experiments import (
    ML_CHUNK, ML_LANDSCAPES, TOOL1_DESIGNS, TOOL2_DESIGNS, run_ml_settings, setting_seqs,
    tool1_designs, tool2_params, write_settings_table)
from src.simulation.second_look_experiments import N, N_STARTS, ROOT, _log, crossing_links

SEED_TRAIN, SEED_SCORE = 11010, 11011
LHS_SEED = {1: 11012, 2: 11013}
RESULTS_DIR = ROOT / "outputs" / "prediction_tools"
ML_TABLES = {1: ROOT / "data" / "processed" / "ml_architectures_v2.csv",
             2: ROOT / "data" / "processed" / "ml_human_ai_v2.csv"}
TOOL2_V2_DESIGNS = TOOL2_DESIGNS + (RECHECK_DESIGNS[0], VOTING_RECHECK)  # ten
N_SETTINGS = {1: 1200, 2: 800}


def tool_settings(tool: int) -> pd.DataFrame:
    """The Latin-hypercube settings of 15.4 (columns in the stated order:
    those of 14.8, then the new ones)."""
    from scipy.stats import qmc
    d = 9 if tool == 1 else 8
    u = qmc.LatinHypercube(d=d, seed=LHS_SEED[tool]).random(N_SETTINGS[tool])
    if tool == 1:
        frame = pd.DataFrame({
            "structure": np.where(u[:, 0] < 0.5, "block", "random"),
            "k": np.minimum(np.floor(9 * u[:, 1]), 8).astype(int),
            "sigma": 0.15 * u[:, 2],
            "rho": 0.4 + 0.6 * u[:, 3],
            "A": (2 + np.minimum(np.floor(11 * u[:, 4]), 10)).astype(int),
            "turb": 0.3 * u[:, 5],
            "r": 0.95 * u[:, 6]})
        frame["crossing"] = crossing_links(frame["structure"], frame["k"])
        frame["move_cost"] = 0.04 * u[:, 7]
        frame["unit_attention"] = (2 + np.minimum(np.floor(3 * u[:, 8]), 2)).astype(int)
    else:
        frame = pd.DataFrame({
            "k": (2 + np.minimum(np.floor(7 * u[:, 0]), 6)).astype(int),
            "sigma_h": 0.01 + 0.14 * u[:, 1],
            "label_noise": 0.01 + 0.14 * u[:, 2],
            "budget": (2 + np.minimum(np.floor(5 * u[:, 3]), 4)).astype(int),
            "n_train": np.round(60 + 740 * u[:, 4]).astype(int),
            "turb": 0.3 * u[:, 5],
            "move_cost": 0.04 * u[:, 6],
            "r": 0.95 * u[:, 7]})
    frame.insert(0, "setting", np.arange(len(frame)))
    return frame


def tool1_params(row) -> NoiseParams:
    return NoiseParams(sigma=float(row["sigma"]), turb=float(row["turb"]),
                       recheck_r=float(row["r"]), move_cost=float(row["move_cost"]),
                       unit_attention=int(row["unit_attention"]))


def tool1_levels(row, seqs, n_starts: int = N_STARTS) -> np.ndarray:
    """(6, L) landscape means of the Tool 1 designs at one setting, one
    landscape per seed sequence."""
    seqs = [s.spawn(4) for s in seqs]
    lands, starts = build_landscapes(seqs, N, int(row["k"]), str(row["structure"]), n_starts)
    designs, params = tool1_designs(row), tool1_params(row)
    run = simulate(lands, starts, designs, params, [s[2] for s in seqs])
    return np.stack([run.level(d.name, params.measure_from).reshape(len(seqs), n_starts).mean(axis=1)
                     for d in designs])


def tool2_levels(row, seqs, n_starts: int = N_STARTS) -> np.ndarray:
    """(10, L) landscape means of the Tool 2 designs at one setting."""
    from src.simulation.hybrid_coupling import simulate as hybrid_simulate
    from src.simulation.decision_rights_experiments import _fresh
    from src.simulation.nk_landscape import NKLandscape
    params = replace(tool2_params(row), recheck_r=float(row["r"]))
    vals = np.empty((len(TOOL2_V2_DESIGNS), len(seqs)))
    for j, l_seq in enumerate(seqs):
        land_seq, start_seq, firm_seq = l_seq.spawn(3)
        landscape = NKLandscape(N, int(row["k"]), "random", seed=land_seq)
        starts = np.random.default_rng(start_seq).integers(2 ** N, size=n_starts)
        run = hybrid_simulate(landscape, starts, params, _fresh(firm_seq), designs=TOOL2_V2_DESIGNS)
        for d, design in enumerate(TOOL2_V2_DESIGNS):
            vals[d, j] = run.level(design, params.measure_from).mean()
    return vals


def _ml1_job(job):
    seed, i, row, lo, hi = job
    return i, lo, tool1_levels(row, setting_seqs(seed, 1, i)[lo:hi])


def _ml2_job(job):
    seed, i, row, lo, hi = job
    return i, lo, tool2_levels(row, setting_seqs(seed, 2, i)[lo:hi])


def tool_designs(tool: int) -> tuple:
    return TOOL1_DESIGNS if tool == 1 else TOOL2_V2_DESIGNS


def ml_path(tool: int, seed: int) -> Path:
    return RESULTS_DIR / f"tool{tool}_{seed}.npz"


def run_ml(tool: int, seed: int, workers: int | None = None) -> np.ndarray:
    _one_thread()
    return run_ml_settings(tool, tool_settings(tool), tool_designs(tool),
                           _ml1_job if tool == 1 else _ml2_job, ml_path(tool, seed), seed, workers)


def write_ml_table(tool: int) -> Path:
    return write_settings_table(tool_settings(tool), tool_designs(tool),
                                {s: ml_path(tool, s) for s in (SEED_TRAIN, SEED_SCORE)},
                                ML_TABLES[tool])


def time_ml(tool: int) -> None:
    """Eight jobs at once, one per worker, spread over the settings. Prints
    times only, no results."""
    _one_thread()
    frame = tool_settings(tool)
    picks = np.linspace(0, len(frame) - 1, 8).astype(int)
    fn = _ml1_job if tool == 1 else _ml2_job
    jobs = [(fn, (SEED_TRAIN, int(i), frame.iloc[i].to_dict(), 0, ML_CHUNK[tool])) for i in picks]
    print_times(f"ML{tool}", jobs, 2 * len(frame) * ML_LANDSCAPES / ML_CHUNK[tool])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time-ML1", "time-ML2", "ML1", "ML2", "tables"])
    parser.add_argument("--seed", type=int, nargs="*", default=None)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    for what in args.what:
        if what.startswith("time-"):
            time_ml(int(what[-1]))
        elif what in ("ML1", "ML2"):
            for seed in args.seed or (SEED_TRAIN, SEED_SCORE):
                run_ml(int(what[-1]), seed, args.workers)
        else:
            for tool in (1, 2):
                _log(f"wrote {write_ml_table(tool)}")


if __name__ == "__main__":
    main()
