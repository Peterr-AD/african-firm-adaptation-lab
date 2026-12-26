"""Who should search, head office or the units, when feedback is
poor (plan Amendment 4, section 13).

Part A  noise: sigma x K x structure, every rho and A (the main part)
Part B  delay d 0, 1, 3
Part C  turbulence 0, 0.05, 0.15, 0.30
Part D  the shock (P3), 100 periods
Part E  the eight country profiles, two attention cases

Landscapes, starts and firm streams depend on (seed, structure, K) only
(`landscape_streams`), so every condition with the same seed, structure and
K shares them, across parts. Work is split into chunks of landscapes and run
in parallel; each part is saved to `outputs/who_searches/<seed>/<part>.npz` with a
sidecar `<part>_conditions.csv`.

    python -m src.simulation.who_searches_experiments time         # time one Part A cell
    python -m src.simulation.who_searches_experiments A B C D E    # both seeds
"""

from __future__ import annotations

import argparse
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from src.simulation.noisy_architectures import (
    RHO_LEVELS, ArchDesign, NoiseParams, build_landscapes, centralized, decentralized,
    landscape_streams, modular, rho_label, simulate, turn_taking)
from src.simulation.workers import worker_pool

SEED_MAIN, SEED_REP = 9109, 9110
ROOT = Path(__file__).resolve().parents[2]   # as run_experiments.ROOT, without its scipy import
RESULTS_DIR = ROOT / "outputs" / "who_searches"
N = 12
N_LANDSCAPES, N_STARTS, CHUNK = 200, 20, 25
RHO_MAIN = (1.0, 1 / np.sqrt(3))
STRUCTURES = ("block", "random")

A_SIGMA = (0.0, 0.02, 0.05, 0.10, 0.15)
A_K = (0, 2, 4, 6, 8)
A_ATTENTION = (12, 6, 4, 2)
MAIN_K = (2, 4, 6)
B_DELAY, B_SIGMA = (0, 1, 3), (0.0, 0.05, 0.10)
C_TURB, C_SIGMA = (0.0, 0.05, 0.15, 0.30), (0.05, 0.10)
D_SIGMA = (0.0, 0.02, 0.05, 0.10)
TURB = 0.05
DEFAULT_WORKERS = 8      # 14 workers exhausted memory on this machine (24 Dec 2026)


@dataclass
class Condition:
    part: str
    structure: str
    k: int
    params: NoiseParams
    designs: tuple            # ArchDesign
    labels: tuple             # name saved for each design (Part E: generic)
    info: dict = field(default_factory=dict)


def _unit_designs(rho: float, caps) -> list[ArchDesign]:
    return ([decentralized(rho), modular(4, rho)] + [modular(4, rho, cap=c) for c in caps]
            + [modular(1, rho), turn_taking(rho)])


def designs_a() -> list[ArchDesign]:
    out = [centralized(a) for a in A_ATTENTION]
    for rho in RHO_LEVELS:
        out += _unit_designs(rho, caps=(6, 4, 2))
    return out


def designs_bcd() -> list[ArchDesign]:
    out = [centralized(12), centralized(4)]
    for rho in RHO_MAIN:
        out += _unit_designs(rho, caps=(4,))
    return out


def _cond(part, structure, k, params, designs, info) -> Condition:
    return Condition(part, structure, k, params, tuple(designs),
                     tuple(d.name for d in designs), info)


def part_conditions(part: str) -> list[Condition]:
    out = []
    for structure in STRUCTURES:
        if part == "A":
            for k in A_K:
                for s in A_SIGMA:
                    out.append(_cond("A", structure, k, NoiseParams(sigma=s, turb=TURB),
                                     designs_a(), {"sigma": s}))
        elif part == "B":
            for k in MAIN_K:
                for d in B_DELAY:
                    for s in B_SIGMA:
                        out.append(_cond("B", structure, k,
                                         NoiseParams(sigma=s, turb=TURB, delay=d),
                                         designs_bcd(), {"sigma": s, "delay": d}))
        elif part == "C":
            for k in MAIN_K:
                for tb in C_TURB:
                    for s in C_SIGMA:
                        out.append(_cond("C", structure, k, NoiseParams(sigma=s, turb=tb),
                                         designs_bcd(), {"sigma": s, "turb": tb}))
        elif part == "D":
            for k in MAIN_K:
                for s in D_SIGMA:
                    out.append(_cond("D", structure, k,
                                     NoiseParams(sigma=s, turb=0.0, periods=100, shock_after=50),
                                     designs_bcd(), {"sigma": s}))
        elif part == "E":
            out += country_conditions(structure)
        elif part == "A_M1cap":
            # Post hoc, exploratory (added after seeing Part A; deviations log):
            # modular tau 1 with its head office capped at A looks, as M4cap,
            # on Part A's landscapes and draws.
            designs = [modular(1, rho, cap=c) for rho in RHO_LEVELS for c in (6, 4, 2)]
            for k in A_K:
                for s in A_SIGMA:
                    out.append(_cond("A_M1cap", structure, k, NoiseParams(sigma=s, turb=TURB),
                                     designs, {"sigma": s}))
        elif part == "E_M1cap":
            # Post hoc, exploratory: the "budget" country cells with modular
            # tau 1's head office capped at the budget (A < 7 for every profile).
            for c in country_conditions(structure):
                if c.info["attention"] != "budget":
                    continue
                a = c.info["A"]
                designs = [modular(1, rho, cap=a) for rho in RHO_MAIN]
                out.append(Condition("E_M1cap", structure, c.k, c.params, tuple(designs),
                                     tuple(f"M1cap@{rho_label(r)}" for r in RHO_MAIN), c.info))
        else:
            raise ValueError(part)
    return out


E_LABELS = ("C",) + tuple(f"{x}@{rho_label(r)}" for r in RHO_MAIN
                          for x in ("D", "M4", "M4cap", "M1", "TT"))


def country_conditions(structure: str) -> list[Condition]:
    """Part E: each profile's sigma_h, turb, move cost and budget (country
    calibration, default magnitudes, linear maps). Attention "full": A = 12,
    units study all four own options; "budget": A = budget for head office
    and the capped modular head office, units study min(budget, 4)."""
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
                designs, labels = [centralized(a)], ["C"]
                for rho in RHO_MAIN:
                    r = rho_label(rho)
                    designs += [decentralized(rho), modular(4, rho)]
                    labels += [f"D@{r}", f"M4@{r}"]
                    if a < 7:     # at a >= 7 the capped head office is M4 itself
                        designs.append(modular(4, rho, cap=a))
                        labels.append(f"M4cap@{r}")
                    designs += [modular(1, rho), turn_taking(rho)]
                    labels += [f"M1@{r}", f"TT@{r}"]
                out.append(Condition("E", structure, k, params, tuple(designs), tuple(labels),
                                     {"country": row["country_iso3"], "attention": case,
                                      "budget": int(cp.budget), "A": a, "sigma": cp.sigma_h,
                                      "turb": cp.turb, "move_cost": cp.move_cost}))
    return out


# ------------------------------------------------------------------ running

def _run_chunk(job):
    """Run every condition of one (structure, K) on landscapes lo..hi."""
    seed, structure, k, lo, hi, conds = job
    seqs = landscape_streams(seed, structure, k, N_LANDSCAPES)[lo:hi]
    lands, starts = build_landscapes(seqs, N, k, structure, N_STARTS)
    firm = [s[2] for s in seqs]
    shock = [s[3] for s in seqs]
    out = []
    for ci, cond in conds:
        run = simulate(lands, starts, list(cond.designs), cond.params, firm, shock_seqs=shock)
        n_l = hi - lo
        res = {}
        for d, label in zip(cond.designs, cond.labels):
            perf = run.performance[d.name]
            if cond.part == "D":
                res[label] = perf.reshape(n_l, N_STARTS, -1).mean(axis=1)      # (L, T + 1)
            else:
                res[label] = run.level(d.name, cond.params.measure_from).reshape(n_l, N_STARTS)
        out.append((ci, lo, res))
    return out


def run_part(part: str, seed: int, workers: int | None = None) -> None:
    conds = part_conditions(part)
    groups: dict = {}
    for ci, c in enumerate(conds):
        groups.setdefault((c.structure, c.k), []).append((ci, c))
    jobs = [(seed, s, k, lo, min(lo + CHUNK, N_LANDSCAPES), cs)
            for (s, k), cs in groups.items() for lo in range(0, N_LANDSCAPES, CHUNK)]
    labels = sorted({lab for c in conds for lab in c.labels}, key=_label_order)
    periods = conds[0].params.periods
    shape = (len(conds), len(labels), N_LANDSCAPES) + ((periods + 1,) if part == "D"
                                                       else (N_STARTS,))
    data = np.full(shape, np.nan)
    t0 = time.time()
    workers = workers or DEFAULT_WORKERS
    with worker_pool(workers) as pool:
        for done, chunk in enumerate(pool.map(_run_chunk, jobs), 1):
            for ci, lo, res in chunk:
                for label, arr in res.items():
                    data[ci, labels.index(label), lo:lo + len(arr)] = arr
            if done % max(1, len(jobs) // 10) == 0:
                _log(f"  part {part} seed {seed}: {done}/{len(jobs)} chunks, "
                     f"{time.time() - t0:.0f}s")
    if part == "E":    # the capped head office at A >= 7 is M4 itself
        for ci, c in enumerate(conds):
            for r in RHO_MAIN:
                cap, full = labels.index(f"M4cap@{rho_label(r)}"), labels.index(f"M4@{rho_label(r)}")
                if np.isnan(data[ci, cap]).all():
                    data[ci, cap] = data[ci, full]
    save_part(part, seed, conds, labels, data)
    _log(f"part {part} seed {seed}: {len(conds)} conditions in {time.time() - t0:.0f}s")


def _label_order(label: str):
    base = label.split("@")[0]
    rho = float(label.split("@")[1]) if "@" in label else 9.0
    rank = {"C": 0, "D": 2, "M4": 3, "M4cap": 4, "M1": 6, "M1cap": 6.5, "TT": 7}
    if base.startswith("C") and base != "C":
        return (0, -int(base[1:]), 0.0)
    if base.startswith("M4cap") and base != "M4cap":
        return (5, -int(base[5:]), -rho)
    if base.startswith("M1cap") and base != "M1cap":
        return (6.5, -int(base[5:]), -rho)
    return (rank[base], 0, -rho)


def conditions_frame(conds: list[Condition]) -> pd.DataFrame:
    rows = []
    for c in conds:
        row = {"part": c.part, "structure": c.structure, "k": c.k}
        row.update({f"p_{key}": v for key, v in asdict(c.params).items()})
        row.update(c.info)
        rows.append(row)
    return pd.DataFrame(rows)


def save_part(part: str, seed: int, conds, labels, data) -> None:
    folder = RESULTS_DIR / str(seed)
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / f"{part}.tmp.npz"
    np.savez_compressed(tmp, data=data, labels=np.array(labels), seed=seed)
    conditions_frame(conds).to_csv(folder / f"{part}_conditions.csv", index=False)
    os.replace(tmp, folder / f"{part}.npz")


def load_part(part: str, seed: int):
    """(conditions frame, labels, data)."""
    folder = RESULTS_DIR / str(seed)
    z = np.load(folder / f"{part}.npz")
    return (pd.read_csv(folder / f"{part}_conditions.csv"), [str(x) for x in z["labels"]],
            z["data"])


def time_one_cell() -> float:
    """One Part A cell (random, K = 4, sigma 0.05, all 32 designs, 200
    landscapes) in one process, and the estimated total on this machine."""
    cond = _cond("A", "random", 4, NoiseParams(sigma=0.05, turb=TURB), designs_a(),
                 {"sigma": 0.05})
    t0 = time.time()
    for lo in range(0, N_LANDSCAPES, CHUNK):
        _run_chunk((SEED_MAIN, "random", 4, lo, lo + CHUNK, [(0, cond)]))
    took = time.time() - t0
    units = 0     # design-periods per 200 landscapes, summed over every condition
    for part in "ABCDE":
        for c in part_conditions(part):
            units += len(c.designs) * c.params.periods
    per_unit = took / (len(cond.designs) * cond.params.periods)
    workers = max(1, (os.cpu_count() or 2) - 2)
    total = 2 * units * per_unit
    _log(f"one cell: {took:.1f}s single process; all parts, both seeds: "
         f"{total / 60:.0f} CPU-min, about {total / workers / 60:.0f} min on {workers} workers")
    return took


def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", nargs="+", choices=["time", "A", "B", "C", "D", "E", "A_M1cap", "E_M1cap"])
    parser.add_argument("--seed", type=int, nargs="*", default=[SEED_MAIN, SEED_REP])
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    for what in args.what:
        if what == "time":
            time_one_cell()
            continue
        for seed in args.seed:
            run_part(what, seed, args.workers)


if __name__ == "__main__":
    main()
