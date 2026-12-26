"""Two checks left open by the threshold runs (plan Amendment 9, section 18), and
a head office that remembers (Amendment 10, section 19). No new design.

W   wider bars (m = 3, 3.5, 4) for the units in the Part 2 cells of the threshold runs
CA  the eight country profiles with every bar: choosing and scoring seeds
CB  stability of the country results with a bar: the landscapes of the validation and
    all 100 draws, m = 1 and the m chosen in CA. Needs CA.
M   head office with and without a memory of its looks, at every bar, and as a
    learner with a prior, on seeds of its own

Each task is saved in `outputs/threshold_checks/tasks/` when it is done, so an
interrupted run resumes. At most 8 workers.

    python -m src.simulation.threshold_checks_experiments time W CA     # one batch, seconds only
    python -m src.simulation.threshold_checks_experiments W CA CB
    python -m src.simulation.threshold_checks_experiments M
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import as_completed
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import numpy as np

from src.simulation import thresholds_experiments as thr
from src.simulation.validation_experiments import (
    MAIN_K, N_LANDSCAPES, N_STARTS, R_REPEAT, _hybrid_landscapes, spec_conditions)
from src.simulation.workers import worker_pool

ROOT = Path(__file__).resolve().parents[2]
TASK_DIR = ROOT / "outputs" / "threshold_checks" / "tasks"
MAX_WORKERS = 8
WIDE_BARS = (3.0, 3.5, 4.0)
BARS = thr.BARS
SIMPLE_BAR = 1.0
SEED_CHOOSE, SEED_MAIN, SEED_REP = 13109, 13110, 13111
SCORE_SEEDS = (SEED_MAIN, SEED_REP)
SEEDS = (SEED_CHOOSE,) + SCORE_SEEDS
N_PROFILES, N_DRAWS, N_STABILITY = 8, 100, 100
R_VALUES = (0.0, R_REPEAT)

# part M, plan 19.3
MEM_CHOOSE, MEM_MAIN, MEM_REP = 13209, 13210, 13211
MEM_SCORE = (MEM_MAIN, MEM_REP)
MEM_SEEDS = (MEM_CHOOSE,) + MEM_SCORE
MEM_BARS = (0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 2.5)
MEM_ALPHAS = (0.25, 0.5, 1.0, 2.0, 4.0)
MEM_SIGMAS, MEM_TURB = (0.05, 0.10, 0.15), (0.0, 0.05)
MEM_K, MEM_ATTENTION = (2, 4, 6), (4, 12)
WINDOWS = {"late": (21, 60), "early": (1, 20)}
MEM_GROUP = 5          # landscapes held in memory at once


# ------------------------------------------------------------------- workers

def wide_designs() -> list:
    """D and DR at the four rho, in the order of thresholds_analysis p2_labels()."""
    return [d for d in thr.p2_designs() if d.kind in ("decentralized", "decentral_recheck")]


def task_w(seed: int, structure: str, k: int, sigma: float, lo: int, hi: int,
           bars=WIDE_BARS) -> dict:
    """level: (design, bar, L), as thresholds_experiments task_p2 but for the units only."""
    from src.simulation.noisy_architectures import (
        NoiseParams, build_landscapes, landscape_streams, simulate)
    seqs = landscape_streams(seed, structure, k, N_LANDSCAPES)[lo:hi]
    lands, starts = build_landscapes(seqs, thr.N, k, structure, N_STARTS)
    designs = [replace(d, bar=m) for d in wide_designs() for m in bars]
    p = NoiseParams(sigma=sigma, turb=thr.TURB)
    run = simulate(lands, starts, designs, p, [s[2] for s in seqs])
    return {"level": thr._levels(run, designs, lo, hi, p.measure_from)
            .reshape(-1, len(bars), hi - lo)}


def profile_params(spec_name: str, k: int) -> list:
    """The eight profiles at one K under one calibration, in index order."""
    from src.simulation.supply_and_countries_experiments import sensitivity_specs
    spec = next(s for s in sensitivity_specs() if s.name == spec_name)
    return [c.params for c in spec_conditions(spec) if c.k == k]


def designs_at(r: float) -> tuple:
    from src.simulation.hybrid_coupling import SECOND_LOOK_DESIGNS
    from src.simulation.joint_second_look_experiments import H_DESIGNS
    return SECOND_LOOK_DESIGNS if r else H_DESIGNS


def task_ca(seed: int, profile: int, k: int, lo: int, hi: int, spec: str = "baseline") -> dict:
    """r0: (10 designs, bar, L), r80: (3 designs, bar, L)."""
    from src.simulation.hybrid_coupling import simulate
    from src.simulation.decision_rights_experiments import _fresh
    params = profile_params(spec, k)[profile]
    out = {r: np.empty((len(designs_at(r)), len(BARS), hi - lo)) for r in R_VALUES}
    for j, (landscape, starts, firm_seq) in enumerate(_hybrid_landscapes(seed, k, lo, hi)):
        cache: dict = {}
        for r in R_VALUES:
            run = simulate(landscape, starts, replace(params, recheck_r=r), _fresh(firm_seq),
                           designs=designs_at(r), ai_cache=cache, bars=BARS)
            for d, design in enumerate(designs_at(r)):
                out[r][d, :, j] = run.level(design, params.measure_from) \
                    .reshape(len(BARS), -1).mean(axis=1)
    return {"r0": out[0.0], "r80": out[R_REPEAT]}


@lru_cache(maxsize=None)
def chosen_bars(profile: int, k: int) -> dict:
    """{r: m of every design}: the highest mean on the choosing seed, ties to
    the smaller bar (plan 18.3)."""
    return {r: tuple(BARS[i] for i in load_ca(SEED_CHOOSE, profile, k)[key]
                     .mean(axis=-1).argmax(axis=-1))
            for r, key in zip(R_VALUES, ("r0", "r80"))}


def levels_with_bars(landscape, starts, params, firm_seq, wanted: dict) -> dict:
    """{r: (version, design)} landscape means. wanted[r]: a tuple of versions,
    each the bar of every design. Designs that need the same bar run
    together, and all share the trained AIs."""
    from src.simulation.hybrid_coupling import simulate
    from src.simulation.decision_rights_experiments import _fresh
    cache: dict = {}
    out = {}
    for r, versions in wanted.items():
        names = designs_at(r)
        value = {}
        for m in sorted({m for bars in versions for m in bars}):
            need = tuple(d for i, d in enumerate(names) if any(bars[i] == m for bars in versions))
            run = simulate(landscape, starts, replace(params, recheck_r=r, bar=m), _fresh(firm_seq),
                           designs=need, ai_cache=cache)
            value.update({(d, m): run.level(d, params.measure_from).mean() for d in need})
        out[r] = [[value[d, m] for d, m in zip(names, bars)] for bars in versions]
    return out


def task_cb(draw: int, k: int, lo: int, hi: int) -> dict:
    """r0: (profile, version, 10, L), r80: (profile, version, 3, L), versions
    simple rule and tuned bar."""
    from src.simulation.supply_and_countries_experiments import SEED_MAIN as SEED9
    params = profile_params(f"draw{draw:03d}", k)
    lands = list(_hybrid_landscapes(SEED9, k, lo, hi))
    out = {r: np.empty((N_PROFILES, 2, len(designs_at(r)), hi - lo)) for r in R_VALUES}
    for i, p in enumerate(params):
        wanted = {r: ((SIMPLE_BAR,) * len(designs_at(r)), chosen_bars(i, k)[r]) for r in R_VALUES}
        for j, (landscape, starts, firm_seq) in enumerate(lands):
            for r, x in levels_with_bars(landscape, starts, p, firm_seq, wanted).items():
                out[r][i, :, :, j] = x
    return {"r0": out[0.0], "r80": out[R_REPEAT]}


def memory_designs() -> list:
    """C(A) and CR(A): without and with memory at every bar, then the learner
    at every alpha. Order: (A, one look or two, version)."""
    from src.simulation.noisy_architectures import central_recheck, centralized
    out = []
    for a in MEM_ATTENTION:
        for d in (centralized(a), central_recheck(a)):
            out += [replace(d, memory=mem, bar=m) for mem in (False, True) for m in MEM_BARS]
            out += [replace(d, memory=True, learner=alpha) for alpha in MEM_ALPHAS]
    return out


def task_m(seed: int, structure: str, k: int, sigma: float, turb: float, lo: int, hi: int) -> dict:
    """level: (window, design, L), designs as memory_designs()."""
    from src.simulation.noisy_architectures import (
        NoiseParams, build_landscapes, landscape_streams, simulate)
    streams = landscape_streams(seed, structure, k, N_LANDSCAPES)
    designs, p = memory_designs(), NoiseParams(sigma=sigma, turb=turb)
    parts = []
    for a, b in ((x, min(x + MEM_GROUP, hi)) for x in range(lo, hi, MEM_GROUP)):
        lands, starts = build_landscapes(streams[a:b], thr.N, k, structure, N_STARTS)
        run = simulate(lands, starts, designs, p, [s[2] for s in streams[a:b]])
        parts.append([[run.performance[d.name][:, first:last + 1].mean(axis=1)
                       .reshape(b - a, N_STARTS).mean(axis=1) for d in designs]
                      for first, last in WINDOWS.values()])
    return {"level": np.concatenate(parts, axis=-1)}


WORKERS = {"W": task_w, "CA": task_ca, "CB": task_cb, "M": task_m}


# --------------------------------------------------------------- tasks, runner

def _chunks(size: int, n: int = N_LANDSCAPES) -> list[tuple[int, int]]:
    return [(lo, min(lo + size, n)) for lo in range(0, n, size)]


def part_tasks(part: str) -> list[tuple]:
    if part == "W":
        return thr.part_tasks("P2")
    if part == "CA":
        return [(s, i, k, *c) for s in SEEDS for c in _chunks(50) for i in range(N_PROFILES)
                for k in MAIN_K]
    if part == "CB":
        return [(d, k, *c) for d in range(N_DRAWS) for c in _chunks(10, N_STABILITY)
                for k in MAIN_K]
    if part == "M":
        return [(s, g, k, sigma, turb, *c) for s in MEM_SEEDS for c in thr._chunks(25)
                for g in thr.STRUCTURES for k in MEM_K for sigma in MEM_SIGMAS for turb in MEM_TURB]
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


def _join(paths: list[Path]) -> dict:
    parts = []
    for path in paths:
        with np.load(path) as z:
            parts.append({k: z[k] for k in z.files})
    return {k: np.concatenate([p[k] for p in parts], axis=-1) for k in parts[0]}


def load_w(seed: int, structure: str, k: int, sigma: float) -> np.ndarray:
    return _join([task_path("W", (seed, structure, k, sigma, *c)) for c in thr._chunks(25)])["level"]


def load_ca(seed: int, profile: int, k: int) -> dict:
    return _join([task_path("CA", (seed, profile, k, *c)) for c in _chunks(50)])


def load_cb(draw: int, k: int) -> dict:
    return _join([task_path("CB", (draw, k, *c)) for c in _chunks(10, N_STABILITY)])


def load_m(seed: int, structure: str, k: int, sigma: float, turb: float) -> np.ndarray:
    return _join([task_path("M", (seed, structure, k, sigma, turb, *c))
                  for c in thr._chunks(25)])["level"]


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


def time_parts(parts, workers: int = MAX_WORKERS) -> None:
    """One batch per part, one task per worker at the same time. Seconds only."""
    thr._one_thread()
    for part in parts:
        tasks = part_tasks(part)
        step = max(1, len(tasks) // workers)
        batch = tasks[step // 2::step][:workers]
        with worker_pool(workers) as pool:
            took = list(pool.map(run_task, [part] * len(batch), batch))
        thr._log(f"part {part}: {len(batch)} tasks side by side took {min(took):.0f} to "
                  f"{max(took):.0f}s; {len(tasks)} tasks: about "
                  f"{np.mean(took) * len(tasks) / workers / 60:.0f} min on {workers} workers")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time", *WORKERS])
    parser.add_argument("--workers", type=int, default=MAX_WORKERS)
    args = parser.parse_args()
    if args.what[0] == "time":
        time_parts(args.what[1:], args.workers)
        return
    for part in args.what:
        run_part(part, args.workers)


if __name__ == "__main__":
    main()
