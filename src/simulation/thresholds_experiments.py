"""Thresholds: is it the second look, or being harder to convince? Plan
Amendment 8, section 17. No new design: the bar m is a setting of the
existing ones.

P1  the second look: C(A) and CR(A) at every bar and r (X1 to X4)
P2  head office or units: the 640 conditions behind finding 2, every bar
P3  the ten human-AI designs in the settings behind finding 3, every bar

Every part runs on three seeds. The bar is chosen on SEED_CHOOSE and scored on
SCORE_SEEDS (`thresholds_analysis`). Each task is saved in
`outputs/thresholds/tasks/` when it is done, so an interrupted run resumes.

    python -m src.simulation.thresholds_experiments time       # one batch of each part
    python -m src.simulation.thresholds_experiments P1 P2 P3
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import as_completed
from dataclasses import replace
from pathlib import Path

import numpy as np

from src.simulation.workers import worker_pool

SEED_CHOOSE, SEED_MAIN, SEED_REP = 12109, 12110, 12111
SCORE_SEEDS = (SEED_MAIN, SEED_REP)
SEEDS = (SEED_CHOOSE,) + SCORE_SEEDS
ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT / "outputs" / "thresholds"
TASK_DIR = RESULTS_DIR / "tasks"
MAX_WORKERS = 8
N, N_LANDSCAPES, N_STARTS = 12, 200, 20
BARS = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5)
STRUCTURES = ("block", "random")
SIGMAS = (0.02, 0.05, 0.10, 0.15)
TURB = 0.05

P1_K, P1_ATTENTION, P1_R = (2, 4, 6), (4, 6, 12), (0.0, 0.5, 0.8)
P1_DESIGNS = tuple(f"{d}{a}" for d in ("C", "CR") for a in P1_ATTENTION)
P2_K, P2_ATTENTION = (0, 2, 4, 6, 8), (12, 6, 4, 2)
P3_SETTINGS, P3_ALL = 200, 800


# ------------------------------------------------------------------- workers

def _levels(run, designs, lo, hi, measure_from) -> np.ndarray:
    """(designs, L) landscape means."""
    return np.stack([run.level(d.name, measure_from).reshape(hi - lo, N_STARTS).mean(axis=1)
                     for d in designs])


def task_p1(seed: int, structure: str, k: int, lo: int, hi: int) -> dict:
    """level: (sigma, r, design, bar, L), designs as P1_DESIGNS. C does not
    depend on r, so it is run once and repeated."""
    from src.simulation.noisy_architectures import (
        NoiseParams, build_landscapes, central_recheck, centralized, landscape_streams, simulate)
    seqs = landscape_streams(seed, structure, k, N_LANDSCAPES)[lo:hi]
    lands, starts = build_landscapes(seqs, N, k, structure, N_STARTS)
    firm = [s[2] for s in seqs]
    plain, twice = ([replace(f(a), bar=m) for a in P1_ATTENTION for m in BARS]
                    for f in (centralized, central_recheck))
    na, nb = len(P1_ATTENTION), len(BARS)
    out = np.empty((len(SIGMAS), len(P1_R), 2 * na, nb, hi - lo))
    for i, sigma in enumerate(SIGMAS):
        for j, r in enumerate(P1_R):
            p = NoiseParams(sigma=sigma, turb=TURB, recheck_r=r)
            designs = (plain if j == 0 else []) + twice
            res = _levels(simulate(lands, starts, designs, p, firm), designs, lo, hi,
                          p.measure_from).reshape(-1, na, nb, hi - lo)
            out[i, j, na:] = res[-1]
            if j == 0:
                out[i, :, :na] = res[0]
    return {"level": out}


def p2_designs() -> list:
    """The designs of finding 2 and M1cap, without a bar."""
    from src.simulation.noisy_architectures import (
        RHO_LEVELS, central_recheck, centralized, decentral_recheck, decentralized, modular)
    out = [f(a) for f in (centralized, central_recheck) for a in P2_ATTENTION]
    out += [f(rho) for f in (decentralized, decentral_recheck) for rho in RHO_LEVELS]
    return out + [modular(1, rho, cap=a) for rho in RHO_LEVELS for a in P2_ATTENTION]


def p2_labels() -> list[str]:
    return [d.name for d in p2_designs()]


def task_p2(seed: int, structure: str, k: int, sigma: float, lo: int, hi: int) -> dict:
    """level: (design, bar, L), designs as p2_labels()."""
    from src.simulation.noisy_architectures import (
        NoiseParams, build_landscapes, landscape_streams, simulate)
    seqs = landscape_streams(seed, structure, k, N_LANDSCAPES)[lo:hi]
    lands, starts = build_landscapes(seqs, N, k, structure, N_STARTS)
    designs = [replace(d, bar=m) for d in p2_designs() for m in BARS]
    p = NoiseParams(sigma=sigma, turb=TURB)
    run = simulate(lands, starts, designs, p, [s[2] for s in seqs])
    return {"level": _levels(run, designs, lo, hi, p.measure_from).reshape(-1, len(BARS), hi - lo)}


def p3_settings():
    """The 800 settings of 15.4, in their stored order."""
    from src.simulation.prediction_tools_experiments import tool_settings
    return tool_settings(2)


def p3_designs() -> tuple:
    from src.simulation.prediction_tools_experiments import TOOL2_V2_DESIGNS
    return TOOL2_V2_DESIGNS


def task_p3(seed: int, setting: int, lo: int, hi: int) -> dict:
    """level: (design, bar, L), designs as p3_designs()."""
    from src.simulation.hybrid_coupling import simulate
    from src.simulation.decision_rights_experiments import _fresh
    from src.simulation.nk_landscape import NKLandscape
    from src.simulation.prediction_tools_first_experiments import tool2_params
    row = p3_settings().iloc[setting]
    params = replace(tool2_params(row), recheck_r=float(row["r"]))
    seqs = np.random.SeedSequence([seed, 6, 2, setting]).spawn(N_LANDSCAPES)[lo:hi]
    designs = p3_designs()
    out = np.empty((len(designs), len(BARS), hi - lo))
    for j, seq in enumerate(seqs):
        land_seq, start_seq, firm_seq = seq.spawn(3)
        landscape = NKLandscape(N, int(row["k"]), "random", seed=land_seq)
        starts = np.random.default_rng(start_seq).integers(2 ** N, size=N_STARTS)
        run = simulate(landscape, starts, params, _fresh(firm_seq), designs=designs, bars=BARS)
        for d, design in enumerate(designs):
            out[d, :, j] = run.level(design, params.measure_from).reshape(len(BARS), -1).mean(axis=1)
    return {"level": out}


WORKERS = {"P1": task_p1, "P2": task_p2, "P3": task_p3}


# --------------------------------------------------------------- tasks, runner

def _chunks(size: int) -> list[tuple[int, int]]:
    return [(lo, min(lo + size, N_LANDSCAPES)) for lo in range(0, N_LANDSCAPES, size)]


def part_tasks(part: str, settings: int = P3_SETTINGS) -> list[tuple]:
    """The arguments of every task of a part (seed first)."""
    if part == "P1":
        return [(s, st, k, *c) for s in SEEDS for st in STRUCTURES for k in P1_K
                for c in _chunks(25)]
    if part == "P2":
        return [(s, st, k, sigma, *c) for s in SEEDS for st in STRUCTURES for k in P2_K
                for sigma in SIGMAS for c in _chunks(25)]
    if part == "P3":
        return [(s, i, *c) for i in range(settings) for s in SEEDS for c in _chunks(40)]
    raise ValueError(part)


def task_path(part: str, args: tuple) -> Path:
    return TASK_DIR / part / ("_".join(str(a) for a in args) + ".npz")


def run_task(part: str, args: tuple) -> float:
    """Runs one task and saves it (atomic write); returns the seconds taken."""
    t0 = time.time()
    out = WORKERS[part](*args)
    path = task_path(part, args)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp.npz")
    np.savez(tmp, **out)
    os.replace(tmp, path)
    return time.time() - t0


def load_level(part: str, seed: int, *args) -> np.ndarray:
    """The level of one cell on one seed, its landscapes joined on the last axis."""
    parts = []
    for lo, hi in _chunks({"P1": 25, "P2": 25, "P3": 40}[part]):
        with np.load(task_path(part, (seed, *args, lo, hi))) as z:
            parts.append(z["level"])
    return np.concatenate(parts, axis=-1)


def _one_thread() -> None:
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[var] = "1"


def run_part(part: str, workers: int = MAX_WORKERS, settings: int = P3_SETTINGS) -> None:
    todo = [a for a in part_tasks(part, settings) if not task_path(part, a).exists()]
    _log(f"part {part}: {len(todo)} tasks to run on {min(workers, MAX_WORKERS)} workers")
    if not todo:
        return
    _one_thread()
    t0 = time.time()
    with worker_pool(min(workers, MAX_WORKERS)) as pool:
        jobs = [pool.submit(run_task, part, a) for a in todo]
        for done, job in enumerate(as_completed(jobs), 1):
            job.result()
            if done % max(1, len(todo) // 20) == 0:
                el = time.time() - t0
                _log(f"  part {part}: {done}/{len(todo)}, {el / 60:.0f} min, about "
                     f"{el / done * (len(todo) - done) / 60:.0f} min left")
    _log(f"part {part} done in {(time.time() - t0) / 60:.1f} min")


def time_parts(parts, workers: int = MAX_WORKERS) -> None:
    """One batch of tasks per part, one per worker at the same time, so the
    estimate includes the slowdown of parallel work. Prints times only."""
    _one_thread()
    for part in parts:
        tasks = part_tasks(part)
        step = max(1, len(tasks) // workers)
        batch = tasks[step // 2::step][:workers]
        with worker_pool(workers) as pool:
            took = list(pool.map(run_task, [part] * len(batch), batch))
        minutes = np.mean(took) * len(tasks) / workers / 60
        more = f"; all {P3_ALL} settings: {minutes * P3_ALL / P3_SETTINGS:.0f} min" \
            if part == "P3" else ""
        _log(f"part {part}: {len(batch)} tasks side by side took {min(took):.0f} to "
             f"{max(took):.0f}s; {len(tasks)} tasks: about {minutes:.0f} min on {workers} "
             f"workers{more}")


def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time", *WORKERS])
    parser.add_argument("--workers", type=int, default=MAX_WORKERS)
    parser.add_argument("--settings", type=int, default=P3_SETTINGS,
                        help="how many of the 800 settings part P3 runs")
    args = parser.parse_args()
    if args.what[0] == "time":
        time_parts(args.what[1:] or list(WORKERS), args.workers)
        return
    for part in args.what:
        run_part(part, args.workers, args.settings)


if __name__ == "__main__":
    main()
