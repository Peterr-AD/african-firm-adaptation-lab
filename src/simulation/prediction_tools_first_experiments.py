"""The simulations behind the first version of the two prediction tools. Plan
Amendment 5, section 14 (its Part B). The final version, with more settings
and features, is in `prediction_tools_experiments.py`.

Seeds 10010 for labels and 10011 for scores.
    ML1  Tool 1, 1,200 Latin-hypercube settings, six architecture designs
    ML2  Tool 2, 600 settings, eight human-AI designs

Results go to `outputs/prediction_tools_first/`. A checkpoint is saved on the
way, so an interrupted run resumes without loss. `tables` writes the committed
tables `data/processed/ml_architectures.csv` and `ml_human_ai.csv`.

    python -m src.simulation.prediction_tools_first_experiments time-ML1 time-ML2
    python -m src.simulation.prediction_tools_first_experiments ML1 ML2 tables
"""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.simulation.noisy_architectures import (
    NoiseParams, build_landscapes, central_recheck, centralized, decentral_recheck,
    decentralized, modular, simulate)
from src.simulation.second_look_experiments import (
    DEFAULT_WORKERS, N, N_STARTS, ROOT, _log, crossing_links)
from src.simulation.workers import worker_pool

SEED_TRAIN, SEED_SCORE = 10010, 10011
LHS_SEED = {1: 10012, 2: 10013}
RESULTS_DIR = ROOT / "outputs" / "prediction_tools_first"
ML_TABLES = {1: ROOT / "data" / "processed" / "ml_architectures.csv",
             2: ROOT / "data" / "processed" / "ml_human_ai.csv"}
ML_LANDSCAPES = 100
ML_CHUNK = {1: 50, 2: 10}
TOOL1_DESIGNS = ("C", "CR", "D", "DR", "M4cap", "M1cap")
TOOL2_DESIGNS = ("human_only", "ai_only", "ai_advisory", "ai_authority", "human_contestation",
                 "hybrid_voting", "shortlist_always", "advisory_recheck")
N_SETTINGS = {1: 1200, 2: 600}
TOOL1_FEATURES = ("structure", "k", "sigma", "rho", "A", "turb", "r", "crossing")
TOOL2_FEATURES = ("k", "sigma_h", "label_noise", "budget", "n_train", "turb", "move_cost")


def tool_settings(tool: int) -> pd.DataFrame:
    """The Latin-hypercube settings of 14.8 (columns in the stated order)."""
    from scipy.stats import qmc
    u = qmc.LatinHypercube(d=7, seed=LHS_SEED[tool]).random(N_SETTINGS[tool])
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
    else:
        frame = pd.DataFrame({
            "k": (2 + np.minimum(np.floor(7 * u[:, 0]), 6)).astype(int),
            "sigma_h": 0.01 + 0.14 * u[:, 1],
            "label_noise": 0.01 + 0.14 * u[:, 2],
            "budget": (2 + np.minimum(np.floor(5 * u[:, 3]), 4)).astype(int),
            "n_train": np.round(60 + 740 * u[:, 4]).astype(int),
            "turb": 0.3 * u[:, 5],
            "move_cost": 0.04 * u[:, 6]})
    frame.insert(0, "setting", np.arange(len(frame)))
    return frame


def setting_seqs(seed: int, tool: int, i: int):
    return np.random.SeedSequence([seed, 6, tool, i]).spawn(ML_LANDSCAPES)


def tool1_designs(row) -> list:
    a, rho = int(row["A"]), float(row["rho"])
    return [centralized(a), central_recheck(a), decentralized(rho), decentral_recheck(rho),
            modular(4, rho, cap=a), modular(1, rho, cap=a)]


def _ml1_job(job):
    seed, i, row, lo, hi = job
    seqs = [s.spawn(4) for s in setting_seqs(seed, 1, i)[lo:hi]]
    k, structure = int(row["k"]), str(row["structure"])
    lands, starts = build_landscapes(seqs, N, k, structure, N_STARTS)
    designs = tool1_designs(row)
    params = NoiseParams(sigma=float(row["sigma"]), turb=float(row["turb"]),
                         recheck_r=float(row["r"]))
    run = simulate(lands, starts, designs, params, [s[2] for s in seqs])
    vals = np.stack([run.level(d.name, params.measure_from).reshape(hi - lo, N_STARTS).mean(axis=1)
                     for d in designs])
    return i, lo, vals


def tool2_params(row):
    from src.simulation.hybrid_coupling import HybridParams
    return HybridParams(sigma_h=float(row["sigma_h"]), train_noise=float(row["label_noise"]),
                        budget=int(row["budget"]), n_train=int(row["n_train"]),
                        turb=float(row["turb"]), move_cost=float(row["move_cost"]))


def _ml2_job(job):
    from src.simulation.hybrid_coupling import simulate as hybrid_simulate
    from src.simulation.decision_rights_experiments import _fresh
    from src.simulation.nk_landscape import NKLandscape
    seed, i, row, lo, hi = job
    k = int(row["k"])
    params = tool2_params(row)
    vals = np.empty((len(TOOL2_DESIGNS), hi - lo))
    for j, l_seq in enumerate(setting_seqs(seed, 2, i)[lo:hi]):
        land_seq, start_seq, firm_seq = l_seq.spawn(3)
        landscape = NKLandscape(N, k, "random", seed=land_seq)
        starts = np.random.default_rng(start_seq).integers(2 ** N, size=N_STARTS)
        run = hybrid_simulate(landscape, starts, params, _fresh(firm_seq), designs=TOOL2_DESIGNS)
        for d, design in enumerate(TOOL2_DESIGNS):
            vals[d, j] = run.level(design, params.measure_from).mean()
    return i, lo, vals


def ml_path(tool: int, seed: int) -> Path:
    return RESULTS_DIR / f"tool{tool}_{seed}.npz"


def run_ml(tool: int, seed: int, workers: int | None = None, settings: list[int] | None = None,
           save: bool = True) -> np.ndarray:
    """Every setting's landscape means (S, D, 100) on `seed`."""
    return run_ml_settings(tool, tool_settings(tool), TOOL1_DESIGNS if tool == 1 else TOOL2_DESIGNS,
                           _ml1_job if tool == 1 else _ml2_job, ml_path(tool, seed), seed,
                           workers, settings, save)


def run_ml_settings(tool: int, frame: pd.DataFrame, designs, fn, path: Path, seed: int,
                    workers: int | None = None, settings: list[int] | None = None,
                    save: bool = True) -> np.ndarray:
    """Run `fn` on every setting of `frame` (first and final version of the
    tools). Resumes from the checkpoint: chunks already done are skipped."""
    chunk = ML_CHUNK[tool]
    n_chunks = ML_LANDSCAPES // chunk
    data = np.full((len(frame), len(designs), ML_LANDSCAPES), np.nan)
    done = np.zeros((len(frame), n_chunks), dtype=bool)
    if save and path.exists():
        z = np.load(path)
        data, done = z["data"], z["done"]
    todo = settings if settings is not None else range(len(frame))
    jobs = [(seed, i, frame.iloc[i].to_dict(), c * chunk, (c + 1) * chunk)
            for i in todo for c in range(n_chunks) if not done[i, c]]
    t0 = last = time.time()
    if tool == 2:
        for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ[var] = "1"
    with worker_pool(workers or DEFAULT_WORKERS) as pool:
        for n, (i, lo, vals) in enumerate(pool.map(fn, jobs, chunksize=1), 1):
            data[i, :, lo:lo + vals.shape[1]] = vals
            done[i, lo // chunk] = True
            if save and time.time() - last > 120:
                _save_ml(path, data, done, seed)
                last = time.time()
            if n % max(1, len(jobs) // 20) == 0:
                el = time.time() - t0
                _log(f"  tool {tool} seed {seed}: {n}/{len(jobs)} chunks, {el:.0f}s, "
                     f"about {el / n * (len(jobs) - n) / 60:.0f} min left")
    if save:
        _save_ml(path, data, done, seed)
    _log(f"tool {tool} seed {seed}: {len(jobs)} chunks in {time.time() - t0:.0f}s")
    return data


def _save_ml(path: Path, data, done, seed) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, data=data, done=done, seed=seed)
    os.replace(tmp, path)


def write_ml_table(tool: int) -> Path:
    """features + each design's mean level on both seeds (the committed CSV)."""
    return write_settings_table(tool_settings(tool), TOOL1_DESIGNS if tool == 1 else TOOL2_DESIGNS,
                                {s: ml_path(tool, s) for s in (SEED_TRAIN, SEED_SCORE)},
                                ML_TABLES[tool])


def write_settings_table(frame: pd.DataFrame, designs, paths: dict, out: Path) -> Path:
    for seed, path in paths.items():
        z = np.load(path)
        if not z["done"].all():
            raise RuntimeError(f"{path.name} is not complete")
        means = z["data"].mean(axis=2)
        for d, name in enumerate(designs):
            frame[f"{name}_{seed}"] = means[:, d]
    out.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out, index=False, float_format="%.6f")
    return out


def time_ml(tool: int, n: int = 6) -> None:
    """n settings spread over the hypercube, one chunk each, one process."""
    frame = tool_settings(tool)
    picks = np.linspace(0, len(frame) - 1, n).astype(int)
    fn = _ml1_job if tool == 1 else _ml2_job
    chunk = ML_CHUNK[tool]
    took = []
    for i in picks:
        t0 = time.time()
        fn((SEED_TRAIN, int(i), frame.iloc[i].to_dict(), 0, chunk))
        took.append(time.time() - t0)
    per_setting = np.mean(took) * ML_LANDSCAPES / chunk
    total = per_setting * len(frame) * 2
    _log(f"Tool {tool}: chunks of {chunk} landscapes took "
         f"{', '.join(f'{t:.1f}' for t in took)}s; ~ {per_setting:.1f}s per setting; both seeds "
         f"~ {total / 60:.0f} CPU-min, ~ {total / DEFAULT_WORKERS / 60:.0f} min on "
         f"{DEFAULT_WORKERS} workers")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time-ML1", "time-ML2", "ML1", "ML2", "tables"])
    parser.add_argument("--seed", type=int, nargs="*", default=None)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    for what in args.what:
        if what in ("time-ML1", "time-ML2"):
            time_ml(int(what[-1]))
        elif what in ("ML1", "ML2"):
            for seed in args.seed or (SEED_TRAIN, SEED_SCORE):
                run_ml(int(what[-1]), seed, args.workers)
        elif what == "tables":
            for tool in (1, 2):
                _log(f"wrote {write_ml_table(tool)}")


if __name__ == "__main__":
    main()
