"""Voting with a second look: when both the manager and the joint decision may
check twice. Plan Amendment 6, section 15 (its Part A1; the runs for the final
prediction tools, its Part A2, are in `prediction_tools_experiments.py`).

Seeds 11109 and 11110.
    H      set L and the eight profiles at K 2, 4, 6 (144 conditions): ten
           designs at r = 0, and the three recheck designs at r = 0.8. The
           two values of r share the trained AIs, which do not depend on r.

Results go to `outputs/joint_second_look/`.

    python -m src.simulation.joint_second_look_experiments time-H
    python -m src.simulation.joint_second_look_experiments H
"""

from __future__ import annotations

import argparse
import os
import time
from dataclasses import replace

import numpy as np

from src.simulation.hybrid_coupling import (
    DESIGNS, SECOND_LOOK_DESIGNS, SHORTLIST_ALWAYS)
from src.simulation.second_look_experiments import (
    DEFAULT_WORKERS, N, N_LANDSCAPES, N_STARTS, ROOT, _log, h_conditions)
from src.simulation.workers import worker_pool

SEED_MAIN, SEED_REP = 11109, 11110
RESULTS_DIR = ROOT / "outputs" / "joint_second_look"
R_REPEAT = 0.8
H_DESIGNS = DESIGNS + (SHORTLIST_ALWAYS,) + SECOND_LOOK_DESIGNS          # ten
H_CHUNK = 5


# ===================================================================== Part A1

def _h_chunk(task):
    """Worker: every condition of one K on landscapes lo..hi - 1, as
    decision_rights_experiments._run_chunk, at r = 0 (ten designs) and r = 0.8 (the
    three recheck designs)."""
    from src.simulation.hybrid_coupling import simulate as hybrid_simulate
    from src.simulation.decision_rights_experiments import _fresh
    from src.simulation.nk_landscape import NKLandscape
    from src.simulation.run_experiments import _cell_seed
    seed, k, params_list, lo, hi = task
    seqs = _cell_seed(seed, 2, "random", k).spawn(N_LANDSCAPES)
    parts = {0.0: H_DESIGNS, R_REPEAT: SECOND_LOOK_DESIGNS}
    names = ("level", "final", "proposal_rate", "silent", "looks")
    out = {r: {n: np.empty((len(params_list), len(ds), hi - lo)
                           + ((N_STARTS,) if n in ("level", "final") else ()), dtype=np.float32)
               for n in names} for r, ds in parts.items()}
    for j, li in enumerate(range(lo, hi)):
        land_seq, start_seq, firm_seq = seqs[li].spawn(3)
        landscape = NKLandscape(N, k, "random", seed=land_seq)
        starts = np.random.default_rng(start_seq).integers(2 ** N, size=N_STARTS)
        for c, params in enumerate(params_list):
            cache: dict = {}
            for r, designs in parts.items():
                p = replace(params, recheck_r=r)
                run = hybrid_simulate(landscape, starts, p, _fresh(firm_seq), designs=designs,
                                      ai_cache=cache)
                res = out[r]
                for d, design in enumerate(designs):
                    res["level"][c, d, j] = run.level(design, p.measure_from)
                    res["final"][c, d, j] = run.performance[design][:, -1]
                    res["proposal_rate"][c, d, j] = run.proposals[design].mean()
                    res["silent"][c, d, j] = \
                        1.0 - run.proposals[design][:, p.measure_from - 1:].mean()
                    res["looks"][c, d, j] = run.looks[design].mean()
    return k, lo, hi, out


def h_name(r: float) -> str:
    return "H" if not r else f"H_r{int(round(r * 100)):02d}"


def _h_chunk_saved(task):
    """_h_chunk with a checkpoint: a chunk already on disk is not rerun."""
    seed, k, _, lo, hi = task
    path = RESULTS_DIR / str(seed) / "chunks" / f"k{k}_{lo:03d}_{hi:03d}.npz"
    if not path.exists():
        _, _, _, out = _h_chunk(task)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp.npz")
        np.savez(tmp, **{f"{name}|{r}": a for r, res in out.items() for name, a in res.items()})
        os.replace(tmp, path)
    z = np.load(path)
    out = {}
    for key in z.files:
        name, r = key.split("|")
        out.setdefault(float(r), {})[name] = z[key]
    return k, lo, hi, out


def run_h(seed: int, workers: int | None = None, n_landscapes: int = N_LANDSCAPES) -> dict:
    """Both values of r on one seed; saved as H and H_r80 when complete.
    Resumes from the saved chunks."""
    from src.simulation.decision_rights_experiments import save_results
    conds = h_conditions()
    by_k: dict[int, list[int]] = {}
    for i, c in enumerate(conds):
        by_k.setdefault(c.k, []).append(i)
    tasks = [(seed, k, [conds[i].params for i in idx], lo, min(lo + H_CHUNK, n_landscapes))
             for lo in range(0, n_landscapes, H_CHUNK) for k, idx in by_k.items()]
    _one_thread()
    data: dict = {}
    t0 = time.time()
    with worker_pool(workers or DEFAULT_WORKERS) as pool:
        for done, (k, lo, hi, out) in enumerate(pool.map(_h_chunk_saved, tasks), 1):
            for r, res in out.items():
                for name, arr in res.items():
                    full = data.setdefault(r, {}).setdefault(name, np.full(
                        (len(conds), arr.shape[1], n_landscapes) + arr.shape[3:], np.nan,
                        dtype=np.float32))
                    full[by_k[k], :, lo:hi] = arr
            if done % 12 == 0:
                el = time.time() - t0
                _log(f"  H seed {seed}: {done}/{len(tasks)} chunks, {el:.0f}s, "
                     f"about {el / done * (len(tasks) - done) / 60:.0f} min left")
    if n_landscapes == N_LANDSCAPES:
        for r, arrays in data.items():
            kept = [replace(c, params=replace(c.params, recheck_r=r)) for c in conds]
            save_results(h_name(r), seed, kept, arrays,
                         designs=H_DESIGNS if not r else SECOND_LOOK_DESIGNS, root=RESULTS_DIR)
    _log(f"H seed {seed}: {len(conds)} conditions, r 0 and {R_REPEAT}, in {time.time() - t0:.0f}s")
    return data



# ====================================================================== timing

def _one_thread() -> None:
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[var] = "1"


def _timed(job):
    fn, args = job
    t0 = time.perf_counter()
    fn(args)
    return time.perf_counter() - t0


def time_h() -> None:
    """Eight jobs at once, one per worker, spread over the settings, so the
    estimate includes the slowdown of running eight processes. Prints times
    only, no results."""
    _one_thread()
    conds = h_conditions()
    picks = np.linspace(0, len(conds) - 1, 8).astype(int)
    jobs = [(_h_chunk, (SEED_MAIN, conds[i].k, [conds[i].params], 0, 4)) for i in picks]
    print_times("H", jobs, 2 * len(conds) * N_LANDSCAPES / 4)


def print_times(what: str, jobs: list, units: float) -> None:
    with worker_pool(DEFAULT_WORKERS) as pool:
        took = list(pool.map(_timed, jobs))
    _log(f"{what}: chunks took {', '.join(f'{t:.1f}' for t in took)}s; both seeds ~ "
         f"{np.mean(took) * units / DEFAULT_WORKERS / 60:.0f} min on {DEFAULT_WORKERS} workers")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time-H", "H"])
    parser.add_argument("--seed", type=int, nargs="*", default=None)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    for what in args.what:
        if what == "time-H":
            time_h()
        else:
            for seed in args.seed or (SEED_MAIN, SEED_REP):
                run_h(seed, args.workers)


if __name__ == "__main__":
    main()
