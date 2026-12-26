"""The second look: head office, the units and the manager check their own pick
twice. Plan Amendment 5, section 14 (its Part A; the runs for the first
prediction tools, its Part B, are in `prediction_tools_first_experiments.py`).

Part A1 (architectures, `noisy_architectures`; seeds 10109 and 10110)
    A  the Part A grid of the who-searches runs with CR, DR and M1cap added (52 designs)
    R  r = 0.5, 0.8, 0.95 at K 2, 4, 6, sigma 0.05, 0.10
    E  the eight country profiles with CR, DR and M1cap added
Part A2 (human-AI, `hybrid_coupling`)
    H      set L and the eight profiles at K 2, 4, 6, nine designs, r = 0
    H_r08  the two recheck designs at r = 0.8 (seed 10109 only)

Results go to `outputs/second_look/<seed>/<part>.npz` with a conditions CSV
(landscape means, not per-firm values).

    python -m src.simulation.second_look_experiments time-A time-H
    python -m src.simulation.second_look_experiments A R E      # both seeds
    python -m src.simulation.second_look_experiments H H_r08
"""

from __future__ import annotations

import argparse
import os
import time
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

from src.simulation.noisy_architectures import (
    RHO_LEVELS, NoiseParams, build_landscapes, central_recheck, centralized, decentral_recheck,
    decentralized, landscape_streams, modular, rho_label, simulate, turn_taking)
from src.simulation.workers import worker_pool

SEED_MAIN, SEED_REP = 10109, 10110
ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = ROOT / "outputs" / "second_look"
N = 12
N_LANDSCAPES, N_STARTS, CHUNK = 200, 20, 25
RHO_MAIN = (1.0, 1 / np.sqrt(3))
STRUCTURES = ("block", "random")
A_SIGMA = (0.0, 0.02, 0.05, 0.10, 0.15)
A_K = (0, 2, 4, 6, 8)
A_ATTENTION = (12, 6, 4, 2)
MAIN_K = (2, 4, 6)
R_VALUES = (0.5, 0.8, 0.95)
R_SIGMA = (0.05, 0.10)
TURB = 0.05
DEFAULT_WORKERS = 8      # 14 workers exhausted memory on this machine (24 Dec 2026)


# ===================================================================== Part A1

@dataclass
class Condition:
    part: str
    structure: str
    k: int
    params: NoiseParams
    designs: tuple
    labels: tuple
    info: dict = field(default_factory=dict)


def designs_a() -> list:
    """The 32 Part A designs of the who-searches runs, then CR(A), DR and M1cap(A) (14.4)."""
    from src.simulation.who_searches_experiments import designs_a as who_searches_designs
    out = who_searches_designs()
    out += [central_recheck(a) for a in A_ATTENTION]
    out += [decentral_recheck(rho) for rho in RHO_LEVELS]
    out += [modular(1, rho, cap=c) for rho in RHO_LEVELS for c in (6, 4, 2)]
    return out


def designs_r() -> list:
    out = [centralized(12), centralized(4), central_recheck(12), central_recheck(4)]
    for rho in RHO_MAIN:
        out += [decentralized(rho), decentral_recheck(rho), modular(1, rho), modular(1, rho, cap=4)]
    return out


def _cond(part, structure, k, params, designs, info) -> Condition:
    return Condition(part, structure, k, params, tuple(designs), tuple(d.name for d in designs),
                     info)


def part_conditions(part: str) -> list[Condition]:
    out = []
    for structure in STRUCTURES:
        if part == "A":
            for k in A_K:
                for s in A_SIGMA:
                    out.append(_cond("A", structure, k, NoiseParams(sigma=s, turb=TURB),
                                     designs_a(), {"sigma": s, "r": 0.0}))
        elif part == "R":
            for k in MAIN_K:
                for s in R_SIGMA:
                    for r in R_VALUES:
                        out.append(_cond("R", structure, k,
                                         NoiseParams(sigma=s, turb=TURB, recheck_r=r),
                                         designs_r(), {"sigma": s, "r": r}))
        elif part == "E":
            out += country_conditions(structure)
        else:
            raise ValueError(part)
    return out


E_LABELS = ("C", "CR") + tuple(f"{x}@{rho_label(r)}" for r in RHO_MAIN
                               for x in ("D", "DR", "M4", "M4cap", "M1", "M1cap", "TT"))


def country_conditions(structure: str) -> list[Condition]:
    """Part E of the who-searches runs (13.5) plus CR(A), DR and, with budget attention,
    M1cap(A). With full attention M4cap and M1cap are M4 and M1 and are
    filled in after the run."""
    from src.data.calibration import calibrate
    from src.simulation.supply_and_countries_experiments import load_index

    out = []
    index = load_index()
    for k in MAIN_K:
        for _, row in index.iterrows():
            cp = calibrate(row)
            for case in ("full", "budget"):
                a = 12 if case == "full" else int(cp.budget)
                params = NoiseParams(sigma=cp.sigma_h, turb=cp.turb, move_cost=cp.move_cost,
                                     unit_attention=min(a, 4))
                designs, labels = [centralized(a), central_recheck(a)], ["C", "CR"]
                for rho in RHO_MAIN:
                    r = rho_label(rho)
                    designs += [decentralized(rho), decentral_recheck(rho), modular(4, rho)]
                    labels += [f"D@{r}", f"DR@{r}", f"M4@{r}"]
                    if a < 7:
                        designs.append(modular(4, rho, cap=a))
                        labels.append(f"M4cap@{r}")
                    designs.append(modular(1, rho))
                    labels.append(f"M1@{r}")
                    if a < 7:
                        designs.append(modular(1, rho, cap=a))
                        labels.append(f"M1cap@{r}")
                    designs.append(turn_taking(rho))
                    labels.append(f"TT@{r}")
                out.append(Condition("E", structure, k, params, tuple(designs), tuple(labels),
                                     {"country": row["country_iso3"], "attention": case,
                                      "budget": int(cp.budget), "A": a, "sigma": cp.sigma_h,
                                      "turb": cp.turb, "move_cost": cp.move_cost}))
    return out


def _run_chunk(job):
    """Every condition of one (structure, K) on landscapes lo..hi: landscape
    means of level, head-office looks and unit looks per design."""
    seed, structure, k, lo, hi, conds = job
    seqs = landscape_streams(seed, structure, k, N_LANDSCAPES)[lo:hi]
    lands, starts = build_landscapes(seqs, N, k, structure, N_STARTS)
    firm = [s[2] for s in seqs]
    out = []
    for ci, cond in conds:
        run = simulate(lands, starts, list(cond.designs), cond.params, firm)
        res = {}
        for d, label in zip(cond.designs, cond.labels):
            res[label] = np.stack([
                run.level(d.name, cond.params.measure_from).reshape(hi - lo, N_STARTS).mean(axis=1),
                run.mean_head_looks[d.name].reshape(hi - lo, N_STARTS).mean(axis=1),
                run.mean_unit_looks[d.name].reshape(hi - lo, N_STARTS).mean(axis=1)])
        out.append((ci, lo, res))
    return out


def _label_order(label: str):
    base = label.split("@")[0]
    rho = -float(label.split("@")[1]) if "@" in label else 0.0
    order = ["C", "CR", "D", "DR", "M4", "M4cap", "M1", "M1cap", "TT"]
    head = next(h for h in ("M4cap", "M1cap", "CR", "DR", "TT", "M4", "M1", "C", "D")
                if base.startswith(h))
    num = base[len(head):]
    return (order.index(head), -int(num) if num else 0, rho)


def run_part(part: str, seed: int, workers: int | None = None) -> None:
    conds = part_conditions(part)
    groups: dict = {}
    for ci, c in enumerate(conds):
        groups.setdefault((c.structure, c.k), []).append((ci, c))
    jobs = [(seed, s, k, lo, min(lo + CHUNK, N_LANDSCAPES), cs)
            for (s, k), cs in groups.items() for lo in range(0, N_LANDSCAPES, CHUNK)]
    labels = sorted({lab for c in conds for lab in c.labels}, key=_label_order)
    data = np.full((len(conds), len(labels), 3, N_LANDSCAPES), np.nan)
    t0 = time.time()
    with worker_pool(workers or DEFAULT_WORKERS) as pool:
        for done, chunk in enumerate(pool.map(_run_chunk, jobs), 1):
            for ci, lo, res in chunk:
                for label, arr in res.items():
                    data[ci, labels.index(label), :, lo:lo + arr.shape[1]] = arr
            if done % max(1, len(jobs) // 10) == 0:
                _log(f"  part {part} seed {seed}: {done}/{len(jobs)} chunks, "
                     f"{time.time() - t0:.0f}s")
    if part == "E":      # with full attention the capped head offices are M4 and M1
        for ci, c in enumerate(conds):
            for r in RHO_MAIN:
                for cap, full in (("M4cap", "M4"), ("M1cap", "M1")):
                    i, j = labels.index(f"{cap}@{rho_label(r)}"), labels.index(f"{full}@{rho_label(r)}")
                    if np.isnan(data[ci, i]).all():
                        data[ci, i] = data[ci, j]
    save_part(part, seed, conds, labels, data)
    _log(f"part {part} seed {seed}: {len(conds)} conditions in {time.time() - t0:.0f}s")


def conditions_frame(conds) -> pd.DataFrame:
    rows = []
    for c in conds:
        row = {"part": c.part, "structure": c.structure, "k": c.k}
        row.update({f"p_{key}": v for key, v in asdict(c.params).items()})
        row.update(c.info)
        rows.append(row)
    return pd.DataFrame(rows)


def save_part(part: str, seed: int, conds, labels, data) -> None:
    """data: (C, D, 3, L): level, head-office looks, unit looks."""
    folder = RESULTS_DIR / str(seed)
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / f"{part}.tmp.npz"
    np.savez_compressed(tmp, data=data, labels=np.array(labels), seed=seed)
    conditions_frame(conds).to_csv(folder / f"{part}_conditions.csv", index=False)
    os.replace(tmp, folder / f"{part}.npz")


def load_part(part: str, seed: int):
    """(conditions frame, labels, data (C, D, 3, L))."""
    folder = RESULTS_DIR / str(seed)
    z = np.load(folder / f"{part}.npz")
    return (pd.read_csv(folder / f"{part}_conditions.csv"), [str(x) for x in z["labels"]],
            z["data"])


# ===================================================================== Part A2

def h_designs():
    from src.simulation.hybrid_coupling import (
        DESIGNS, RECHECK_DESIGNS, SHORTLIST_ALWAYS)
    return DESIGNS + (SHORTLIST_ALWAYS,) + RECHECK_DESIGNS


def h_conditions(recheck_r: float = 0.0):
    from src.simulation.decision_rights_experiments import set_l
    from src.simulation.supply_and_countries_experiments import country_conditions as profiles
    from src.simulation.supply_and_countries_experiments import load_index
    conds = set_l() + profiles(load_index(), set_name="P")
    if recheck_r:
        conds = [replace(c, params=replace(c.params, recheck_r=recheck_r)) for c in conds]
    return conds


def run_h(seed: int, recheck_r: float = 0.0, workers: int | None = None) -> None:
    from src.simulation.hybrid_coupling import RECHECK_DESIGNS
    from src.simulation.decision_rights_experiments import run_conditions, save_results
    conds = h_conditions(recheck_r)
    designs = h_designs() if not recheck_r else RECHECK_DESIGNS
    name = "H" if not recheck_r else f"H_r{int(round(recheck_r * 100)):02d}"
    t0 = time.time()
    arrays = run_conditions(conds, seed, designs=designs, workers=workers or DEFAULT_WORKERS)
    save_results(name, seed, conds, arrays, designs=designs, root=RESULTS_DIR)
    _log(f"seed {seed} {name}: {len(conds)} conditions in {time.time() - t0:.0f}s")


def load_h(name: str, seed: int):
    from src.simulation.decision_rights_experiments import load_results
    return load_results(name, seed, RESULTS_DIR)


# ============================================== links between units


def crossing_links(structure, k):
    """Links that cross units per decision: max(K - 3, 0) for block, 8K/11
    for random (blocks of four: three block-mates come first)."""
    k = np.asarray(k, dtype=float)
    return np.where(np.asarray(structure) == "block", np.maximum(k - 3, 0), 8 * k / 11)


# ====================================================================== timing

def time_a() -> None:
    """One Part A cell (random K 4, sigma 0.05, all 52 designs, 50 of the 200
    landscapes) in one process, scaled to parts A, R and E on both seeds."""
    cond = _cond("A", "random", 4, NoiseParams(sigma=0.05, turb=TURB), designs_a(), {})
    t0 = time.time()
    _run_chunk((SEED_MAIN, "random", 4, 0, 50, [(0, cond)]))
    per = (time.time() - t0) / (50 * len(cond.designs) * cond.params.periods)
    units = sum(N_LANDSCAPES * len(c.designs) * c.params.periods
                for part in "ARE" for c in part_conditions(part))
    total = 2 * units * per
    _log(f"Part A1: {per * 1e3:.3f} ms per landscape-design-period; parts A, R, E on two seeds "
         f"~ {total / 60:.0f} CPU-min, ~ {total / DEFAULT_WORKERS / 60:.0f} min on "
         f"{DEFAULT_WORKERS} workers (if they scale)")


def time_h() -> None:
    """Three Part A2 conditions (a set L setting at K 2, 4, 6 and Nigeria's
    profile at K 4), 4 landscapes each, one process."""
    from src.simulation.decision_rights_experiments import run_conditions
    conds = h_conditions()
    picks = [c for c in conds if c.set == "L" and c.label == "L00"] + \
        [c for c in conds if c.set == "P" and c.label == "NGA" and c.k == 4]
    t0 = time.time()
    for c in picks:
        run_conditions([c], SEED_MAIN, designs=h_designs(), n_landscapes=4, workers=1, chunk=4)
    per = (time.time() - t0) / (4 * len(picks))
    total = per * N_LANDSCAPES * len(conds) * (2 + 0.6)     # r = 0.8: two designs of nine
    _log(f"Part A2: {per:.2f}s per landscape-condition; H on two seeds plus H_r08 ~ "
         f"{total / 60:.0f} CPU-min, ~ {total / DEFAULT_WORKERS / 60:.0f} min on "
         f"{DEFAULT_WORKERS} workers")


def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time-A", "time-H", "A", "R", "E", "H",
                                                    "H_r08"])
    parser.add_argument("--seed", type=int, nargs="*", default=None)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    for what in args.what:
        if what == "time-A":
            time_a()
        elif what == "time-H":
            time_h()
        elif what in "ARE":
            for seed in args.seed or (SEED_MAIN, SEED_REP):
                run_part(what, seed, args.workers)
        elif what == "H":
            for seed in args.seed or (SEED_MAIN, SEED_REP):
                run_h(seed, 0.0, args.workers)
        elif what == "H_r08":
            run_h(SEED_MAIN, 0.8, args.workers)


if __name__ == "__main__":
    main()
