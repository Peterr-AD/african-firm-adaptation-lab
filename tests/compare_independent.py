"""The independent version of the model against the main
code, on twelve cells (plan 16.6). Writes
reports/tables/independent_check.csv.

The two versions share no random numbers, so each difference is judged
against its standard error. Only this file, outside tests/independent/,
imports both.

    python tests/compare_independent.py            # about 1 minute on 6 workers
"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(var, "1")

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from independent import model  # noqa: E402

LANDSCAPES, STARTS, SEED_OURS, SEED_MAIN = 200, 20, 912, 12009
OUT = ROOT / "reports" / "tables" / "independent_check.csv"
Z_LIMIT = 3.0


def main_code(i: int, lo: int, hi: int) -> np.ndarray:
    """Landscape means of cell i from the main code, on its own draws."""
    cell = model.CELLS[i]
    seqs = np.random.SeedSequence([SEED_MAIN, 7, i]).spawn(LANDSCAPES)[lo:hi]
    if cell["design"] in ("human only", "AI advisory"):
        from src.simulation.hybrid_coupling import HybridParams, simulate
        from src.simulation.nk_landscape import NKLandscape
        design = {"human only": "human_only", "AI advisory": "ai_advisory"}[cell["design"]]
        p = HybridParams(sigma_h=cell["noise"], budget=cell["looks"], turb=cell["turbulence"],
                         n_train=cell.get("cases", 450), train_noise=cell.get("label_noise", 0.02))
        out = []
        for s in seqs:
            a, b, c = s.spawn(3)
            starts = np.random.default_rng(b).integers(4096, size=STARTS)
            run = simulate(NKLandscape(12, cell["k"], cell["structure"], seed=a), starts, p, c,
                           designs=(design,))
            out.append(run.level(design, 21).mean())
        return np.array(out)
    from src.simulation import noisy_architectures as na
    design = {"centralized": lambda: na.centralized(cell["looks"]),
              "centralized, rechecks": lambda: na.central_recheck(cell["looks"]),
              "decentralized": lambda: na.decentralized(cell["rho"])}[cell["design"]]()
    parts = [s.spawn(4) for s in seqs]
    lands, starts = na.build_landscapes(parts, 12, cell["k"], cell["structure"], STARTS)
    p = na.NoiseParams(sigma=cell["noise"], turb=cell["turbulence"], recheck_r=cell.get("r", 0.0))
    run = na.simulate(lands, starts, [design], p, [s[2] for s in parts])
    return run.level(design.name, 21).reshape(len(parts), STARTS).mean(axis=1)


def _job(job):
    kind, i, lo, hi, changes = job
    if kind == "main":
        return main_code(i, lo, hi)
    return model.run_cell(model.CELLS[i] | changes, hi - lo, STARTS, SEED_OURS * 1000 + 40 * i + lo // 50)


def values(pool, kind: str, i: int, changes: dict | None = None):
    return [pool.submit(_job, (kind, i, lo, lo + 50, changes or {}))
            for lo in range(0, LANDSCAPES, 50)]


def label(cell: dict) -> str:
    keep = {k: v for k, v in cell.items() if k not in ("design", "structure", "k", "turbulence")}
    return ", ".join(f"{k} {v:.3g}" for k, v in keep.items())


def compare(a: np.ndarray, b: np.ndarray) -> dict:
    diff = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return dict(independent=a.mean(), main=b.mean(), difference=diff, se=se, z=diff / se)


def main() -> None:
    from scipy.stats import chi2
    # other readings of the unclear points, on the three cells with an AI
    other = {"0/1 coding": {"coding": "zero-one"}, "no extra own option": {"fill": False}}
    with ProcessPoolExecutor(max_workers=6) as pool:
        ours = {(i, "as read"): values(pool, "ours", i) for i in range(len(model.CELLS))}
        for name, changes in other.items():
            for i, c in enumerate(model.CELLS):
                if c["design"] == "AI advisory":
                    ours[i, name] = values(pool, "ours", i, changes)
        main_ = {i: values(pool, "main", i) for i in range(len(model.CELLS))}
        ours = {k: np.concatenate([f.result() for f in v]) for k, v in ours.items()}
        main_ = {k: np.concatenate([f.result() for f in v]) for k, v in main_.items()}
    rows = []
    for (i, reading), v in ours.items():
        c = model.CELLS[i]
        rows.append(dict(cell=i + 1, reading=reading, design=c["design"], structure=c["structure"],
                         k=c["k"], turbulence=c["turbulence"], settings=label(c),
                         **compare(v, main_[i])))
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT, index=False, float_format="%.6f", lineterminator="\n")
    main_rows = frame[frame["reading"] == "as read"]
    total, limit = (main_rows["z"] ** 2).sum(), chi2.ppf(0.99, len(main_rows))
    print(frame.drop(columns=["turbulence"]).round(4).to_string(index=False))
    print(f"largest |z| {main_rows['z'].abs().max():.2f} (limit {Z_LIMIT}); sum of z^2 {total:.1f} "
          f"(limit {limit:.1f}): {'agree' if total < limit and main_rows['z'].abs().max() <= Z_LIMIT else 'DISAGREE'}")


if __name__ == "__main__":
    main()
