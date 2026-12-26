"""Equal looks at smaller limits (plan Amendment 13, section 22). The
test B2 of the objection runs with at most 9 and at most 6 looks per period. No new design.

One seed chooses the bars and versions, two score them (`equal_looks_analysis`).
Each task is saved in `outputs/equal_looks/tasks/` when it is done, so an interrupted
run resumes. At most 8 workers.

    python -m src.simulation.equal_looks_experiments time       # seed 77, seconds only
    python -m src.simulation.equal_looks_experiments E9 E6
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import as_completed
from pathlib import Path

import numpy as np

from src.simulation import thresholds_experiments as thr
from src.simulation import objections_experiments as obj
from src.simulation.threshold_checks_experiments import _join
from src.simulation.objections_experiments import b2_designs, b2_versions  # noqa: F401 (used by the analysis)
from src.simulation.workers import worker_pool

TASK_DIR = Path(__file__).resolve().parents[2] / "outputs" / "equal_looks" / "tasks"
SEED_CHOOSE, SEED_MAIN, SEED_REP = 15109, 15110, 15111
SCORE_SEEDS = (SEED_MAIN, SEED_REP)
SEEDS = (SEED_CHOOSE,) + SCORE_SEEDS
LIMITS = {"E9": 9, "E6": 6}
MAX_WORKERS = obj.MAX_WORKERS


def part_tasks() -> list[tuple]:
    """The same for both limits."""
    return [(seed, *cell, *c) for seed in SEEDS for cell in obj.cells("B2")
            for c in thr._chunks(obj.CHUNK)]


def task_path(part: str, args: tuple) -> Path:
    return TASK_DIR / part / ("_".join(str(a) for a in args) + ".npz")


def run_task(part: str, args: tuple) -> None:
    """Runs one task and saves it (atomic write)."""
    out = obj.task_b2(*args, limit=LIMITS[part])
    path = task_path(part, args)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp.npz")
    np.savez(tmp, **out)
    os.replace(tmp, path)


def load(part: str, seed: int, structure: str, k: int, sigma: float) -> dict[str, np.ndarray]:
    """A cell on one seed, its landscapes joined on the last axis."""
    return _join([task_path(part, (seed, structure, k, sigma, *c)) for c in thr._chunks(obj.CHUNK)])


def run_part(part: str, workers: int = MAX_WORKERS) -> None:
    todo = [a for a in part_tasks() if not task_path(part, a).exists()]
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
    """Five landscapes of each part on the timing seed, in this process. Prints
    seconds, keeps nothing."""
    n = len(part_tasks())
    for part, limit in LIMITS.items():
        t0 = time.time()
        obj.task_b2(obj.TIMING_SEED, "random", 4, 0.10, 0, 5, limit=limit)
        took = (time.time() - t0) * obj.CHUNK / 5
        thr._log(f"part {part}: about {took:.0f}s per task alone, {n} tasks, "
                  f"{took * n / MAX_WORKERS / 60:.0f} min on {MAX_WORKERS} workers or somewhat more")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time", *LIMITS])
    parser.add_argument("--workers", type=int, default=MAX_WORKERS)
    args = parser.parse_args()
    if args.what[0] == "time":
        time_parts()
        return
    for part in args.what:
        run_part(part, args.workers)


if __name__ == "__main__":
    main()
