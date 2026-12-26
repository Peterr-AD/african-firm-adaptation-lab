"""Three objections (plan Amendment 12, section 21). No new design.

B1  a firm that does not know its noise and finds its own bar
B2  head office, units, and units that propose, all at 12 looks per period
B3  a learner with a bar, and one whose prior view is wrong

One seed chooses the bars and versions, two score them (`objections_analysis`).
Each task is saved in `outputs/objections/tasks/` when it is done, so an interrupted
run resumes. At most 8 workers.

    python -m src.simulation.objections_experiments time          # seed 77, seconds only
    python -m src.simulation.objections_experiments B1 B2 B3
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import as_completed
from dataclasses import replace
from pathlib import Path

import numpy as np

from src.simulation import thresholds_experiments as thr
from src.simulation.threshold_checks_experiments import (
    MEM_ATTENTION, MEM_BARS, MEM_GROUP, MEM_K, MEM_SIGMAS, WIDE_BARS, WINDOWS, _join)
from src.simulation.workers import worker_pool

ROOT = Path(__file__).resolve().parents[2]
TASK_DIR = ROOT / "outputs" / "objections" / "tasks"
MAX_WORKERS = 8
SEED_CHOOSE, SEED_MAIN, SEED_REP = 14109, 14110, 14111
SCORE_SEEDS = (SEED_MAIN, SEED_REP)
SEEDS = (SEED_CHOOSE,) + SCORE_SEEDS
TIMING_SEED = 77
N, N_LANDSCAPES, N_STARTS, PERIODS = thr.N, thr.N_LANDSCAPES, thr.N_STARTS, 60
STRUCTURES, SIGMAS, TURB = thr.STRUCTURES, thr.SIGMAS, thr.TURB
BARS, UNIT_BARS = thr.BARS, thr.BARS + WIDE_BARS
CHUNK = 25

B1_K, B1_ATTENTION = (2, 4, 6), (4, 6, 12)
OWN = ("disappointment", "test")
B1_VERSIONS = tuple(f"m{m:g}" for m in BARS) + ("second look",) + OWN

B2_K, LIMIT = (0, 2, 4, 6, 8), 12
# arrangement -> its two versions
ARRANGEMENTS = {"head": ("one look", "second look"), "units": ("one look", "second look"),
                "propose": ("more for units", "more for head office")}

LEARNERS = (0.5, 1.0)
SHIFTS = {"too hopeful": 1.0, "too gloomy": -1.0}
B3_VERSIONS = ("one look",) + tuple(f"{f} m{m:g}" for f in ("memory", "learner 0.5", "learner 1")
                                    for m in MEM_BARS) + tuple(SHIFTS)


# ----------------------------------------------------------------- designs

def b1_designs() -> list:
    """(A, version), versions as B1_VERSIONS."""
    from src.simulation.noisy_architectures import central_recheck, centralized
    out = []
    for a in B1_ATTENTION:
        out += [replace(centralized(a), bar=m) for m in BARS] + [central_recheck(a)]
        out += [replace(centralized(a), own_bar=o) for o in OWN]
    return out


# limit -> options per unit: one look, second look, (options, head office's looks)
# for more looks for units, the same for more looks for head office
UNIT_LOOKS = {12: (4, 3, (3, 3), (2, 6)), 9: (3, 2, (2, 3), (1, 6)), 6: (2, 1, (1, 3), None)}


def b2_versions(rho: float, limit: int = LIMIT) -> dict[tuple[str, str], tuple]:
    """{(arrangement, version): (design without a bar, its bars)}, plan 21.4 and
    22.2. With 6 looks units that propose have one version."""
    from src.simulation.noisy_architectures import (
        central_recheck, centralized, decentral_recheck, decentralized, modular)
    one, second, *propose = UNIT_LOOKS[limit]
    out = {
        ("head", "one look"): (centralized(limit), BARS),
        ("head", "second look"): (central_recheck(limit), BARS),
        ("units", "one look"): (replace(decentralized(rho), unit_options=one), UNIT_BARS),
        ("units", "second look"): (replace(decentral_recheck(rho), unit_options=second), UNIT_BARS),
    }
    for version, looks in zip(ARRANGEMENTS["propose"], propose):
        if looks:
            out["propose", version] = (replace(modular(1, rho, cap=looks[1]), unit_options=looks[0]), BARS)
    return out


def b2_designs(limit: int = LIMIT) -> list:
    """Every design of the task once: head office's do not depend on rho."""
    from src.simulation.noisy_architectures import RHO_LEVELS
    out: dict = {}
    for rho in RHO_LEVELS:
        for design, bars in b2_versions(rho, limit).values():
            for m in bars:
                d = replace(design, bar=m)
                out[d.name] = d
    return list(out.values())


def b3_designs() -> list:
    """(A, version), versions as B3_VERSIONS."""
    from src.simulation.noisy_architectures import centralized
    out = []
    for a in MEM_ATTENTION:
        c = centralized(a)
        out += [c] + [replace(c, memory=True, bar=m) for m in MEM_BARS]
        out += [replace(c, memory=True, learner=x, bar=m) for x in LEARNERS for m in MEM_BARS]
        out += [replace(c, memory=True, learner=1.0, prior_shift=s) for s in SHIFTS.values()]
    return out


# ----------------------------------------------------------------- workers

def _run(designs, seed: int, structure: str, k: int, sigma: float, lo: int, hi: int):
    from src.simulation.noisy_architectures import (
        NoiseParams, build_landscapes, landscape_streams, simulate)
    seqs = landscape_streams(seed, structure, k, N_LANDSCAPES)[lo:hi]
    lands, starts = build_landscapes(seqs, N, k, structure, N_STARTS)
    return simulate(lands, starts, designs, NoiseParams(sigma=sigma, turb=TURB), [s[2] for s in seqs])


def _per_landscape(x: np.ndarray) -> np.ndarray:
    """(F, ...) -> (L, ...) means over the firms of a landscape."""
    return x.reshape(-1, N_STARTS, *x.shape[1:]).mean(axis=1)


def _windows(run, designs) -> np.ndarray:
    """(window, design, L) landscape means, windows as WINDOWS."""
    return np.stack([[_per_landscape(run.performance[d.name][:, a:b + 1].mean(axis=1))
                      for d in designs] for a, b in WINDOWS.values()])


def task_b1(seed: int, structure: str, k: int, sigma: float, lo: int, hi: int) -> dict:
    """level: (window, A, version, L). bar: (A, own rule, period, L), in F units."""
    designs = b1_designs()
    run = _run(designs, seed, structure, k, sigma, lo, hi)
    level = _windows(run, designs).reshape(len(WINDOWS), len(B1_ATTENTION), len(B1_VERSIONS), hi - lo)
    bar = np.stack([_per_landscape(run.own_bars[d.name]).T for d in designs if d.own_bar])
    return {"level": level, "bar": bar.reshape(len(B1_ATTENTION), len(OWN), PERIODS, hi - lo)}


def task_b2(seed: int, structure: str, k: int, sigma: float, lo: int, hi: int,
            limit: int = LIMIT) -> dict:
    """level: (window, design, L), looks: (design, L) per period, all actors
    together, designs as b2_designs(limit)."""
    designs = b2_designs(limit)
    run = _run(designs, seed, structure, k, sigma, lo, hi)
    looks = np.stack([_per_landscape(run.mean_head_looks[d.name] + run.mean_unit_looks[d.name])
                      for d in designs])
    return {"level": _windows(run, designs), "looks": looks}


def task_b3(seed: int, structure: str, k: int, sigma: float, lo: int, hi: int) -> dict:
    """level: (window, A, version, L). A few landscapes at a time: a memory holds
    4,096 values per firm."""
    designs, parts = b3_designs(), []
    for a in range(lo, hi, MEM_GROUP):
        b = min(a + MEM_GROUP, hi)
        parts.append(_windows(_run(designs, seed, structure, k, sigma, a, b), designs))
    level = np.concatenate(parts, axis=-1)
    return {"level": level.reshape(len(WINDOWS), len(MEM_ATTENTION), len(B3_VERSIONS), hi - lo)}


WORKERS = {"B1": task_b1, "B2": task_b2, "B3": task_b3}
GRID = {"B1": (B1_K, SIGMAS), "B2": (B2_K, SIGMAS), "B3": (MEM_K, MEM_SIGMAS)}


# ------------------------------------------------------------ tasks, runner

def cells(part: str) -> list[tuple]:
    """(structure, K, sigma) of a part."""
    ks, sigmas = GRID[part]
    return [(g, k, s) for g in STRUCTURES for k in ks for s in sigmas]


def part_tasks(part: str) -> list[tuple]:
    return [(seed, *cell, *c) for seed in SEEDS for cell in cells(part) for c in thr._chunks(CHUNK)]


def task_path(part: str, args: tuple) -> Path:
    return TASK_DIR / part / ("_".join(str(a) for a in args) + ".npz")


def run_task(part: str, args: tuple) -> None:
    """Runs one task and saves it (atomic write)."""
    out = WORKERS[part](*args)
    path = task_path(part, args)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp.npz")
    np.savez(tmp, **out)
    os.replace(tmp, path)


def load(part: str, seed: int, structure: str, k: int, sigma: float) -> dict[str, np.ndarray]:
    """A cell on one seed, its landscapes joined on the last axis."""
    return _join([task_path(part, (seed, structure, k, sigma, *c)) for c in thr._chunks(CHUNK)])


def run_part(part: str, workers: int = MAX_WORKERS) -> None:
    todo = [a for a in part_tasks(part) if not task_path(part, a).exists()]
    workers = min(workers, MAX_WORKERS)
    thr._log(f"part {part}: {len(todo)} tasks to run on {workers} workers")
    if not todo:
        return
    thr._one_thread()
    t0 = time.time()
    with worker_pool(workers) as pool:
        jobs = [pool.submit(run_task, part, a) for a in todo]
        for done, job in enumerate(as_completed(jobs), 1):
            job.result()
            if done % max(1, len(todo) // 20) == 0:
                el = time.time() - t0
                thr._log(f"  part {part}: {done}/{len(todo)}, {el / 60:.0f} min, about "
                          f"{el / done * (len(todo) - done) / 60:.0f} min left")
    thr._log(f"part {part} done in {(time.time() - t0) / 60:.1f} min")


def time_parts() -> None:
    """Five landscapes of each part on TIMING_SEED, in this process. Prints
    seconds, keeps nothing."""
    for part, worker in WORKERS.items():
        t0 = time.time()
        worker(TIMING_SEED, "random", 4, 0.10, 0, 5)
        took = (time.time() - t0) * CHUNK / 5
        n = len(part_tasks(part))
        thr._log(f"part {part}: about {took:.0f}s per task alone, {n} tasks, "
                  f"{took * n / MAX_WORKERS / 60:.0f} min on {MAX_WORKERS} workers or somewhat more")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time", *WORKERS])
    parser.add_argument("--workers", type=int, default=MAX_WORKERS)
    args = parser.parse_args()
    if args.what[0] == "time":
        time_parts()
        return
    for part in args.what:
        run_part(part, args.workers)


if __name__ == "__main__":
    main()
