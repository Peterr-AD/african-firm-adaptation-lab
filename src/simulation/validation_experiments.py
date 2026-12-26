"""Validation runs. Plan Amendment 7, section 16. No new design.

A   the sensitivity analysis of the country runs (seed 9009, the same 106 specifications)
    with ten designs at r = 0 and the three that check twice at r = 0.8
B1  the accuracy dial: the AI's rating is true F plus an error of sd s
B2  a better learning AI: three-way terms, retrained every 5 periods, 1,600
    cases, label noise 0.01
BE  the learning AI's prediction error, measured on the dial's scale
C   the two head-office findings under changed settings

Work is split into tasks. Each task is saved in `outputs/validation/tasks/` when
it is done, so an interrupted run resumes without loss. At most 8 workers.

    python -m src.simulation.validation_experiments time          # one task of each part
    python -m src.simulation.validation_experiments A B1 BE C B2
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import as_completed
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from src.simulation.workers import worker_pool

SEED_MAIN, SEED_REP = 12009, 12010
SEEDS = (SEED_MAIN, SEED_REP)
ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT / "outputs" / "validation"
TASK_DIR = RESULTS_DIR / "tasks"
MAX_WORKERS = 8
N, N_LANDSCAPES, N_STARTS = 12, 200, 20
MAIN_K = (2, 4, 6)
R_REPEAT = 0.8

DIAL_S = (0.0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08)
MANAGER_NOISE = (0.02, 0.05, 0.10)
B_BUDGET, B_TURB = 4, 0.05
B2_TURB = (0.0, 0.05)
BETTER_AI = dict(ai_order=3, retrain_every=5, n_train=1600, train_noise=0.01)
ERROR_AIS = {"little, noisy data": dict(n_train=100, train_noise=0.10),
             "middle": dict(n_train=450, train_noise=0.02),
             "rich data": dict(n_train=800, train_noise=0.01),
             "better AI": BETTER_AI}
ERROR_LANDSCAPES = 50

C_SIGMA, C_ATTENTION, C_STALE = (0.05, 0.10), (4, 12), 0.95
STRUCTURES = ("block", "random")


@dataclass(frozen=True)
class Change:
    """One change of setting in Part C, against the frame of the second-look runs."""
    name: str
    n: int = 12
    noise: tuple = ()          # NoiseParams overrides
    chunk: int = 25


CHANGES = (Change("reference"),
           Change("200 periods", noise=(("periods", 200), ("measure_from", 161))),
           Change("turbulence 0", noise=(("turb", 0.0),)),
           Change("turbulence 0.30", noise=(("turb", 0.30),)),
           Change("heavy-tailed errors", noise=(("errors", "t3"),)),
           Change("15 decisions", n=15, noise=(("unit_attention", 5),), chunk=5))


# ------------------------------------------------------------------- workers

def _both_r(landscape, starts, params, firm_seq, cache):
    """Landscape means of the ten designs at r = 0 (10,) and of the three that
    check twice at r = 0.8 (3,), sharing the trained AIs."""
    from src.simulation.hybrid_coupling import SECOND_LOOK_DESIGNS, simulate
    from src.simulation.decision_rights_experiments import _fresh
    from src.simulation.joint_second_look_experiments import H_DESIGNS
    out = []
    for r, designs in ((0.0, H_DESIGNS), (R_REPEAT, SECOND_LOOK_DESIGNS)):
        run = simulate(landscape, starts, replace(params, recheck_r=r), _fresh(firm_seq),
                       designs=designs, ai_cache=cache)
        out.append([run.level(d, params.measure_from).mean() for d in designs])
    return out


def _hybrid_landscapes(seed, k, lo, hi, spawned=N_LANDSCAPES):
    """(landscape, starts, firm sequence) of the human-AI cells, as in
    decision_rights_experiments._run_chunk."""
    from src.simulation.nk_landscape import NKLandscape
    from src.simulation.run_experiments import _cell_seed
    seqs = _cell_seed(seed, 2, "random", k).spawn(spawned)
    for li in range(lo, hi):
        land_seq, start_seq, firm_seq = seqs[li].spawn(3)
        yield (NKLandscape(N, k, "random", seed=land_seq),
               np.random.default_rng(start_seq).integers(2 ** N, size=N_STARTS), firm_seq)


def _hybrid_levels(seed, k, lo, hi, params_list, share_ai=False) -> dict:
    """r0 (C, 10, L) and r80 (C, 3, L). share_ai: the conditions differ only
    in the human's settings, so one set of trained AIs serves them all."""
    r0, r80 = np.empty((len(params_list), 10, hi - lo)), np.empty((len(params_list), 3, hi - lo))
    for j, (landscape, starts, firm_seq) in enumerate(_hybrid_landscapes(seed, k, lo, hi)):
        shared: dict = {}
        for c, params in enumerate(params_list):
            r0[c, :, j], r80[c, :, j] = _both_r(landscape, starts, params, firm_seq,
                                                shared if share_ai else {})
    return {"r0": r0, "r80": r80}


def spec_conditions(spec):
    from src.simulation.supply_and_countries_experiments import country_conditions, load_index
    return country_conditions(load_index(spec.index_variant), spec.magnitudes, spec.shape)


def task_a(name: str, k: int, lo: int, hi: int) -> dict:
    """One specification and one K: eight profiles."""
    from src.simulation.supply_and_countries_experiments import SEED_MAIN as SEED9
    from src.simulation.supply_and_countries_experiments import sensitivity_specs
    spec = next(s for s in sensitivity_specs() if s.name == name)
    conds = [c for c in spec_conditions(spec) if c.k == k]
    # the seed sequence numbers its children, so spawning 200 changes nothing
    return _hybrid_levels(SEED9, k, lo, hi, [c.params for c in conds])


def dial_params(s: float | None, sigma_h: float, turb: float = B_TURB, **ai):
    from src.simulation.hybrid_coupling import HybridParams
    return HybridParams(sigma_h=sigma_h, budget=B_BUDGET, turb=turb, ai_error=s, **ai)


def task_b1(seed: int, k: int, lo: int, hi: int) -> dict:
    """Conditions in the order s, then manager noise."""
    return _hybrid_levels(seed, k, lo, hi,
                          [dial_params(s, m) for s in DIAL_S for m in MANAGER_NOISE])


def task_b2(seed: int, k: int, turb: float, lo: int, hi: int) -> dict:
    return _hybrid_levels(seed, k, lo, hi,
                          [dial_params(None, m, turb, **BETTER_AI) for m in MANAGER_NOISE],
                          share_ai=True)


def error_ai_params(name: str):
    if name.startswith("dial "):
        return dial_params(float(name.split()[1]), MANAGER_NOISE[1])
    return dial_params(None, MANAGER_NOISE[1], **ERROR_AIS[name])


ERROR_COLUMNS = ("near_mse", "near_var", "proposal_mean", "proposal_mse", "proposal_share", "level")
ERROR_PATHS = ("ai_only", "ai_advisory")


def prediction_errors(run, design: str, params) -> list[float]:
    """The AI's error (rating minus true F) along the path of `design` in
    periods measure_from..T (plan 16.4): over the options within 3 flips (mean
    square, and variance around each neighbourhood's mean), and on the option
    it proposes (mean and mean square, periods with a proposal)."""
    from src.simulation.hybrid_coupling import AIState, flip_masks
    masks = flip_masks(N, params.ai_radius)
    rows = np.arange(run.configs[design].shape[0])
    mse, var, prop = [], [], []
    share = 0
    periods = range(params.measure_from, params.periods + 1)
    for t in periods:
        current = run.configs[design][:, t - 1]
        rating, truth = run.trace["ai"][:, t], run.trace["fitness"][:, t]
        near = current[:, None] ^ masks[None, :]
        error = rating[rows[:, None], near] - truth[rows[:, None], near]
        mse.append((error ** 2).mean())
        var.append(error.var(axis=1).mean())
        option, has = AIState(rating, params.ai_radius, N).propose(current)
        prop.append((rating[rows, option] - truth[rows, option])[has])
        share += has.mean()
    prop = np.concatenate(prop)
    return [np.mean(mse), np.mean(var), prop.mean() if len(prop) else np.nan,
            (prop ** 2).mean() if len(prop) else np.nan, share / len(periods),
            run.level(design, params.measure_from).mean()]


def task_be(seed: int, k: int, ai: str, lo: int, hi: int) -> dict:
    """(paths, columns, L)."""
    from src.simulation.hybrid_coupling import simulate
    params = error_ai_params(ai)
    out = np.empty((len(ERROR_PATHS), len(ERROR_COLUMNS), hi - lo))
    for j, (landscape, starts, firm_seq) in enumerate(_hybrid_landscapes(seed, k, lo, hi)):
        run = simulate(landscape, starts, params, firm_seq, designs=ERROR_PATHS, trace=True)
        for d, design in enumerate(ERROR_PATHS):
            out[d, :, j] = prediction_errors(run, design, params)
    return {"errors": out}


def c_designs():
    from src.simulation.noisy_architectures import (
        central_recheck, centralized, decentral_recheck, decentralized)
    fresh = [f(a) for f in (centralized, central_recheck) for a in C_ATTENTION] \
        + [decentralized(1.0), decentral_recheck(1.0)]
    return fresh, [central_recheck(a) for a in C_ATTENTION]


C_LABELS = ("C4", "C12", "CR4", "CR12", "D", "DR", "CR4 stale", "CR12 stale")


def task_c(seed: int, change: str, structure: str, k: int, lo: int, hi: int) -> dict:
    """(sigma, design, L), designs in the order of C_LABELS."""
    from src.simulation.noisy_architectures import (
        NoiseParams, build_landscapes, landscape_streams, simulate)
    ch = next(c for c in CHANGES if c.name == change)
    seqs = landscape_streams(seed, structure, k, N_LANDSCAPES)[lo:hi]
    lands, starts = build_landscapes(seqs, ch.n, k, structure, N_STARTS)
    fresh, stale = c_designs()
    out = np.empty((len(C_SIGMA), len(C_LABELS), hi - lo))
    for i, sigma in enumerate(C_SIGMA):
        base = replace(NoiseParams(sigma=sigma, turb=0.05), **dict(ch.noise))
        row = 0
        for designs, r in ((fresh, 0.0), (stale, C_STALE)):
            p = replace(base, recheck_r=r)
            run = simulate(lands, starts, designs, p, [s[2] for s in seqs])
            for d in designs:
                out[i, row] = run.level(d.name, p.measure_from).reshape(hi - lo, -1).mean(axis=1)
                row += 1
    return {"level": out}


WORKERS = {"A": task_a, "B1": task_b1, "B2": task_b2, "BE": task_be, "C": task_c}


# --------------------------------------------------------------- tasks, runner

def part_tasks(part: str) -> list[tuple]:
    """The arguments of every task of a part."""
    def chunks(n, size):
        return [(lo, min(lo + size, n)) for lo in range(0, n, size)]
    if part == "A":
        from src.simulation.supply_and_countries_experiments import N_SENS_LANDSCAPES, sensitivity_specs
        return [(s.name, k, *c) for s in sensitivity_specs()
                for c in chunks(N_SENS_LANDSCAPES, 20) for k in MAIN_K]
    if part == "B1":
        return [(seed, k, *c) for seed in SEEDS for c in chunks(N_LANDSCAPES, 5) for k in MAIN_K]
    if part == "B2":
        return [(seed, k, turb, *c) for seed in SEEDS for c in chunks(N_LANDSCAPES, 5)
                for turb in B2_TURB for k in MAIN_K]
    if part == "BE":
        names = list(ERROR_AIS) + [f"dial {s}" for s in DIAL_S]
        return [(seed, k, a, *c) for seed in SEEDS for a in names for k in MAIN_K
                for c in chunks(ERROR_LANDSCAPES, 10)]
    if part == "C":
        return [(seed, ch.name, s, k, *c) for seed in SEEDS for ch in CHANGES for s in STRUCTURES
                for k in MAIN_K for c in chunks(N_LANDSCAPES, ch.chunk)]
    raise ValueError(part)


def task_path(part: str, args: tuple) -> Path:
    return TASK_DIR / part / ("_".join(str(a).replace(" ", "-").replace(",", "") for a in args)
                              + ".npz")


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


def load_task(part: str, args: tuple) -> dict:
    with np.load(task_path(part, args)) as z:
        return {k: z[k] for k in z.files}


def _one_thread() -> None:
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[var] = "1"


def run_part(part: str, workers: int = MAX_WORKERS) -> None:
    todo = [a for a in part_tasks(part) if not task_path(part, a).exists()]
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
    """One full batch of tasks per part, one per worker at the same time, so
    the estimate includes the slowdown of parallel work. The results are kept."""
    _one_thread()
    for part in parts:
        tasks = part_tasks(part)
        step = max(1, len(tasks) // workers)
        batch = tasks[step // 2::step][:workers]
        t0 = time.time()
        with worker_pool(workers) as pool:
            took = list(pool.map(run_task, [part] * len(batch), batch))
        _log(f"part {part}: {len(batch)} tasks side by side took {min(took):.0f} to "
             f"{max(took):.0f}s ({time.time() - t0:.0f}s with start-up); {len(tasks)} tasks: about "
             f"{np.mean(took) * len(tasks) / workers / 60:.0f} min on {workers} workers")


def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time", *WORKERS])
    parser.add_argument("--workers", type=int, default=MAX_WORKERS)
    args = parser.parse_args()
    if args.what[0] == "time":
        time_parts(args.what[1:] or list(WORKERS), args.workers)
        return
    for part in args.what:
        run_part(part, args.workers)


if __name__ == "__main__":
    main()
