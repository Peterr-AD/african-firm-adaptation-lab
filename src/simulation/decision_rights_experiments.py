"""Who should decide: the human-AI decision-rights experiments.

Builds the condition sets of `reports/experiment_plan.md` (sections 2
and 10), runs the eight designs (the six registered ones and the two
controls) on every condition in parallel, and saves per-firm results to
`outputs/decision_rights/<seed>/<name>.npz` with a sidecar `<name>_conditions.csv`, so
tables and figures can be redrawn without rerunning.

Pairing. Landscapes, starts and firm streams come from
`_cell_seed(seed, 2, structure, k)` exactly as in `run_hybrid_comparison`,
so they depend on (seed, structure, K) only and every condition with the
same K shares them. The six registered designs therefore give here exactly
what `run_hybrid_comparison` gives (a test checks this).

Run everything (several hours on 16 cores; the three-way AI variant is the
slowest):
    python -m src.simulation.decision_rights_experiments all

Seeds (plan Amendment 2): 8010 main and 8011 replication, with the AI's
ridge penalty chosen by leave-one-out cross-validation. The first runs on
8008 and 8009 (penalty fixed at 1) stay in outputs/decision_rights/8008 and 8009 as
the "untuned AI" results; robustness variant `untuned` reruns that AI on
8010.
"""

from __future__ import annotations

import argparse
import os
import time
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

from src.simulation.hybrid_coupling import (
    AI_AUTHORITY, ALL_DESIGNS, HybridParams, UnevennessDial, simulate)
from src.simulation.nk_landscape import NKLandscape
from src.simulation.run_experiments import N, ROOT, _cell_seed
from src.simulation.workers import worker_pool

SEED_MAIN, SEED_REP = 8010, 8011          # Amendment 2 (first runs: 8008, 8009, untuned AI)
SEED_UNTUNED_MAIN, SEED_UNTUNED_REP = 8008, 8009
N_LANDSCAPES, N_STARTS = 200, 20
RESULTS_DIR = ROOT / "outputs" / "decision_rights"

U_GRID = tuple(float(u) for u in np.linspace(0, 1, 9))
SPLIT_K = (2, 4, 6, 8)
SPLIT_U = (0.0, 0.25, 0.5, 0.75, 1.0)
MAIN_K = (2, 4, 6)
D_K = (0, 2, 4, 6, 8)
# Section 2: five evenly spaced points of each parameter's dial range,
# listed from the favourable to the unfavourable end.
O_LEVELS = {
    "sigma_h": (0.02, 0.045, 0.07, 0.095, 0.12),
    "n_train": (800, 625, 450, 275, 100),
    "turb": (0.0, 0.075, 0.15, 0.225, 0.3),
    "budget": (6, 5, 4, 3, 2),
}
MID = UnevennessDial().params(0.5)          # sigma_h 0.07, B 4, n_train 450, turb 0.15
OB_BASE = replace(MID, sigma_h=0.05, n_train=400, turb=0.1, budget=4)   # Amendment 1, 10.4
PARAM_COLUMNS = ("sigma_h", "budget", "n_train", "turb")


@dataclass
class Condition:
    set: str
    k: int
    label: str
    params: HybridParams
    info: dict = field(default_factory=dict)  # set-specific coordinates (u, factor, ...)


# ------------------------------------------------------------ condition sets

def set_d(k_values=D_K, u_values=U_GRID) -> list[Condition]:
    dial = UnevennessDial()
    return [Condition("D", k, f"u={u:g}", dial.params(u), {"u": u})
            for k in k_values for u in u_values]


def set_o(k_values=MAIN_K, base: HybridParams = MID, name: str = "O") -> list[Condition]:
    out = []
    for k in k_values:
        for factor, levels in O_LEVELS.items():
            for step, level in enumerate(levels):
                params = replace(base, **{factor: level})
                out.append(Condition(name, k, f"{factor}={level:g}", params,
                                     {"factor": factor, "step": step, "value": float(level)}))
    return out


def _map(name: str, row: str, col: str, k_values=MAIN_K) -> list[Condition]:
    out = []
    for k in k_values:
        for i, a in enumerate(O_LEVELS[row]):
            for j, b in enumerate(O_LEVELS[col]):
                params = replace(MID, **{row: a, col: b})
                out.append(Condition(name, k, f"{row}={a:g},{col}={b:g}", params,
                                     {row: float(a), col: float(b), "row": i, "col": j}))
    return out


def set_ma(k_values=MAIN_K) -> list[Condition]:
    """Map MA: sigma_h x n_train, turb and B at the midpoint."""
    return _map("MA", "sigma_h", "n_train", k_values)


def set_mb(k_values=MAIN_K) -> list[Condition]:
    """Map MB: turb x n_train, sigma_h and B at the midpoint."""
    return _map("MB", "turb", "n_train", k_values)


def set_mb4(k_values=MAIN_K) -> list[Condition]:
    """The two MB cells P4 needs (turb 0 and 0.3 at n_train 800)."""
    return [c for c in set_mb(k_values) if c.info["n_train"] == 800
            and c.info["turb"] in (0.0, 0.3)]


def _lhs(seed: int, n: int = 40) -> np.ndarray:
    from scipy.stats import qmc
    return qmc.LatinHypercube(d=4, seed=seed).random(n)


def set_l(k_values=MAIN_K) -> list[Condition]:
    """Set L (section 2). Columns in the order the dial lists the parameters
    (sigma_h, n_train, turb, B), each mapped linearly from the low to the
    high end of its dial range; n_train and B rounded."""
    x = _lhs(8008)
    out = []
    for i, (a, b, c, d) in enumerate(x):
        params = replace(MID, sigma_h=0.02 + 0.10 * a, n_train=int(round(100 + 700 * b)),
                         turb=0.3 * c, budget=int(round(2 + 4 * d)))
        out.extend(Condition("L", k, f"L{i:02d}", params, {"setting": i}) for k in k_values)
    return out


def set_lc(k_values=MAIN_K) -> list[Condition]:
    """Set LC, the country-range check (Amendment 1, 10.2)."""
    x = _lhs(8108)
    out = []
    for i, (a, b, c, d) in enumerate(x):
        params = replace(MID, sigma_h=0.03 + 0.06 * a, budget=int(min(1 + np.floor(4 * b), 4)),
                         turb=0.05 * c, n_train=int(round(100 + 700 * d)))
        out.extend(Condition("LC", k, f"LC{i:02d}", params, {"setting": i}) for k in k_values)
    return out


def set_ob() -> list[Condition]:
    """The extra one-factor sweep from the working plan's base case, K = 4."""
    return set_o(k_values=(4,), base=OB_BASE, name="OB")


MAIN_SETS = {"D": set_d, "O": set_o, "MA": set_ma, "MB": set_mb, "L": set_l,
             "LC": set_lc, "OB": set_ob}


def robustness_conditions() -> list[Condition]:
    """Amendment 1, 10.5: D at K 2, 4, 6 plus the split cells at K = 8, O,
    the two P4 cells of MB, and L."""
    d = set_d(MAIN_K) + set_d((8,), SPLIT_U)
    return d + set_o() + set_mb4() + set_l()


# name -> (structure, parameter overrides, designs run)
ROBUSTNESS = {
    "block": ("block", {}, ALL_DESIGNS),
    "retrain5": ("random", {"retrain_every": 5}, ALL_DESIGNS),
    "retrain10": ("random", {"retrain_every": 10}, ALL_DESIGNS),
    "retrain40": ("random", {"retrain_every": 40}, ALL_DESIGNS),
    "retrain_never": ("random", {"retrain_every": 60}, ALL_DESIGNS),
    "flag0.02": ("random", {"flag": 0.02}, (AI_AUTHORITY,)),
    "flag0.05": ("random", {"flag": 0.05}, (AI_AUTHORITY,)),
    "flag0.20": ("random", {"flag": 0.20}, (AI_AUTHORITY,)),
    "radius1": ("random", {"ai_radius": 1}, ALL_DESIGNS),
    "radius2": ("random", {"ai_radius": 2}, ALL_DESIGNS),
    "radius4": ("random", {"ai_radius": 4}, ALL_DESIGNS),
    "ai_order3": ("random", {"ai_order": 3}, ALL_DESIGNS),
    "own_history": ("random", {"training": "own_history"}, ALL_DESIGNS),
    "T120": ("random", {"periods": 120}, ALL_DESIGNS),
    "untuned": ("random", {"tune_ridge": False}, ALL_DESIGNS),   # Amendment 2
}
ROBUSTNESS_LABELS = {"untuned": "untuned AI (penalty fixed at 1)"}


# -------------------------------------------------------------------- runner

def _fresh(seq: np.random.SeedSequence) -> np.random.SeedSequence:
    """A copy of seq with no children spawned yet: simulate spawns from its
    seed, so every condition must get an unspawned copy to see the same
    streams."""
    return np.random.SeedSequence(seq.entropy, spawn_key=seq.spawn_key, pool_size=seq.pool_size)


def _run_chunk(task):
    """Worker: the conditions of one K on landscapes lo..hi - 1."""
    seed, structure, k, params_list, designs, lo, hi, n_landscapes, n_starts = task
    cell = _cell_seed(seed, 2, structure, k)
    seqs = cell.spawn(n_landscapes)
    n_c, n_d, n_l = len(params_list), len(designs), hi - lo
    level = np.empty((n_c, n_d, n_l, n_starts), dtype=np.float32)
    final = np.empty_like(level)
    proposal = np.empty((n_c, n_d, n_l), dtype=np.float32)
    silent = np.empty((n_c, n_d, n_l), dtype=np.float32)
    looks = np.empty((n_c, n_d, n_l), dtype=np.float32)
    for j, li in enumerate(range(lo, hi)):
        land_seq, start_seq, firm_seq = seqs[li].spawn(3)
        landscape = NKLandscape(N, k, structure, seed=land_seq)
        starts = np.random.default_rng(start_seq).integers(2 ** N, size=n_starts)
        for c, params in enumerate(params_list):
            run = simulate(landscape, starts, params, _fresh(firm_seq), designs=designs)
            for d, design in enumerate(designs):
                level[c, d, j] = run.level(design, params.measure_from)
                final[c, d, j] = run.performance[design][:, -1]
                proposal[c, d, j] = run.proposals[design].mean()
                # share of periods measure_from..T with no AI proposal
                silent[c, d, j] = 1.0 - run.proposals[design][:, params.measure_from - 1:].mean()
                # the human's looks per period, all periods
                looks[c, d, j] = run.looks[design].mean()
    return k, lo, hi, level, final, proposal, silent, looks


def run_conditions(conditions: list[Condition], seed: int, structure: str = "random",
                   designs=ALL_DESIGNS, n_landscapes: int = N_LANDSCAPES,
                   n_starts: int = N_STARTS, workers: int | None = None,
                   chunk: int = 10) -> dict[str, np.ndarray]:
    """Run every condition on the same n_landscapes landscapes per K.
    Returns arrays level and final (C, D, L, S) float32, and proposal_rate
    and silent (C, D, L): the share of all periods with an AI proposal and
    the share of periods measure_from..T without one, in the order of
    `conditions` and `designs`."""
    designs = tuple(designs)
    n_c, n_d = len(conditions), len(designs)
    out = {"level": np.empty((n_c, n_d, n_landscapes, n_starts), dtype=np.float32)}
    out["final"] = np.empty_like(out["level"])
    out["proposal_rate"] = np.empty((n_c, n_d, n_landscapes), dtype=np.float32)
    out["silent"] = np.empty_like(out["proposal_rate"])
    out["looks"] = np.empty_like(out["proposal_rate"])
    by_k: dict[int, list[int]] = {}
    for i, c in enumerate(conditions):
        by_k.setdefault(c.k, []).append(i)
    tasks = [(seed, structure, k, [conditions[i].params for i in idx], designs, lo,
              min(lo + chunk, n_landscapes), n_landscapes, n_starts)
             for k, idx in by_k.items() for lo in range(0, n_landscapes, chunk)]
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    if workers == 1:
        results = map(_run_chunk, tasks)
    else:
        for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ[var] = "1"
        pool = worker_pool(workers)
        results = pool.map(_run_chunk, tasks)
    for k, lo, hi, level, final, proposal, silent, looks in results:
        idx = by_k[k]
        out["level"][idx, :, lo:hi] = level
        out["final"][idx, :, lo:hi] = final
        out["proposal_rate"][idx, :, lo:hi] = proposal
        out["silent"][idx, :, lo:hi] = silent
        out["looks"][idx, :, lo:hi] = looks
    if workers != 1:
        pool.shutdown()
    return out


def conditions_frame(conditions: list[Condition]) -> pd.DataFrame:
    rows = []
    for i, c in enumerate(conditions):
        p = asdict(c.params)
        rows.append({"index": i, "set": c.set, "k": c.k, "label": c.label, **c.info, **p})
    return pd.DataFrame(rows)


def save_results(name: str, seed: int, conditions: list[Condition], arrays: dict,
                 designs=ALL_DESIGNS, structure: str = "random",
                 root: Path = RESULTS_DIR) -> Path:
    folder = root / str(seed)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.npz"
    np.savez_compressed(path, designs=np.array(designs), structure=structure, **arrays)
    conditions_frame(conditions).to_csv(folder / f"{name}_conditions.csv", index=False)
    return path


@dataclass
class Results:
    """Saved results of one run: conditions table, design names and arrays
    (C, D, L, S)."""
    conditions: pd.DataFrame
    designs: tuple[str, ...]
    level: np.ndarray
    final: np.ndarray
    proposal_rate: np.ndarray
    silent: np.ndarray | None = None   # (C, D, L), option-supply and country runs only

    def select(self, **match) -> pd.DataFrame:
        frame = self.conditions
        for key, value in match.items():
            if isinstance(value, float):
                frame = frame[np.isclose(frame[key].astype(float), value)]
            else:
                frame = frame[frame[key] == value]
        return frame

    def one(self, **match) -> int:
        rows = self.select(**match)
        if len(rows) != 1:
            raise KeyError(f"{match} matches {len(rows)} conditions")
        return int(rows.index[0])

    def firms(self, i: int, design: str) -> np.ndarray:
        """(L, S) per-firm level."""
        return self.level[i, self.designs.index(design)].astype(float)

    def landscape(self, i: int, design: str, metric: str = "level") -> np.ndarray:
        """(L,) landscape means over starts."""
        arr = self.level if metric == "level" else self.final
        return arr[i, self.designs.index(design)].astype(float).mean(axis=1)

    def with_design(self, other: "Results", design: str) -> "Results":
        """A copy in which `design` is replaced by other's (same conditions)."""
        level, final = self.level.copy(), self.final.copy()
        prop = self.proposal_rate.copy()
        d, o = self.designs.index(design), other.designs.index(design)
        level[:, d], final[:, d], prop[:, d] = other.level[:, o], other.final[:, o], \
            other.proposal_rate[:, o]
        silent = None
        if self.silent is not None and other.silent is not None:
            silent = self.silent.copy()
            silent[:, d] = other.silent[:, o]
        return Results(self.conditions, self.designs, level, final, prop, silent)


def load_results(name: str, seed: int, folder: Path = RESULTS_DIR) -> Results:
    path = folder / str(seed)
    data = np.load(path / f"{name}.npz")
    conds = pd.read_csv(path / f"{name}_conditions.csv").set_index("index", drop=False)
    conds.index.name = None
    return Results(conds, tuple(str(d) for d in data["designs"]), data["level"],
                   data["final"], data["proposal_rate"],
                   data["silent"] if "silent" in data.files else None)


def load_main(seed: int, folder: Path = RESULTS_DIR) -> Results:
    """The main sets of one seed concatenated into one Results."""
    parts = [load_results(name, seed, folder) for name in MAIN_SETS]
    conds = pd.concat([p.conditions for p in parts], ignore_index=True)
    conds["index"] = np.arange(len(conds))
    return Results(conds, parts[0].designs,
                   np.concatenate([p.level for p in parts]),
                   np.concatenate([p.final for p in parts]),
                   np.concatenate([p.proposal_rate for p in parts]))


# ----------------------------------------------------------------------- CLI

def _log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def run_main(seed: int, sets=tuple(MAIN_SETS), workers: int | None = None) -> None:
    for name in sets:
        conds = MAIN_SETS[name]()
        t0 = time.time()
        arrays = run_conditions(conds, seed, workers=workers)
        save_results(name, seed, conds, arrays)
        _log(f"seed {seed} set {name}: {len(conds)} conditions in {time.time() - t0:.0f}s")


def run_robustness(names=tuple(ROBUSTNESS), seed: int = SEED_MAIN,
                   workers: int | None = None) -> None:
    base = robustness_conditions()
    for name in names:
        structure, overrides, designs = ROBUSTNESS[name]
        conds = [replace(c, params=replace(c.params, **overrides)) for c in base]
        t0 = time.time()
        arrays = run_conditions(conds, seed, structure=structure, designs=designs,
                                workers=workers)
        save_results(f"robust_{name}", seed, conds, arrays, designs=designs,
                     structure=structure)
        _log(f"robustness {name}: {len(conds)} conditions in {time.time() - t0:.0f}s")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", choices=["main", "robust", "all"])
    parser.add_argument("--seed", type=int, nargs="*", default=[SEED_MAIN, SEED_REP])
    parser.add_argument("--sets", nargs="*", default=list(MAIN_SETS))
    parser.add_argument("--variants", nargs="*", default=list(ROBUSTNESS))
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    if args.what in ("main", "all"):
        for seed in args.seed:
            run_main(seed, args.sets, args.workers)
    if args.what in ("robust", "all"):
        run_robustness(args.variants, workers=args.workers)


if __name__ == "__main__":
    main()
