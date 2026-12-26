"""A quick check of the committed results: `make quick`.

Reruns one or two cells of every main experiment, with the full
number of landscapes, and refits both prediction tools. Each value must equal
the one in `reports/tables/`. The streams of random numbers are fixed, so the
only differences allowed are the last digits, which can change with the
processor or the library versions.

    python -m src.simulation.quick_check          # a few minutes
"""

from __future__ import annotations

import os
import sys
import time
from dataclasses import replace

import numpy as np
import pandas as pd

from src.simulation import validation_experiments as val
from src.simulation import thresholds_experiments as thr
from src.simulation.workers import worker_pool

TABLES = val.ROOT / "reports" / "tables"
ALLOWED = 0.0005          # a tenth of the project's "too small to matter" limit
N_LANDSCAPES, HYBRID_CHUNK, ARCH_CHUNK = 200, 10, 50


# --------------------------------------------------------------- the reruns

def _hybrid(job):
    """Landscape means (designs, landscapes) of one human-AI condition."""
    from src.simulation.decision_rights_experiments import _run_chunk
    seed, k, params, designs, lo, hi = job
    level = _run_chunk((seed, "random", k, [params], designs, lo, hi, N_LANDSCAPES, 20))[3]
    return level[0].mean(axis=2)


def _architectures(job):
    """Landscape means (designs, landscapes) of one who-searches condition."""
    from src.simulation.noisy_architectures import build_landscapes, landscape_streams, simulate
    seed, structure, k, params, designs, lo, hi = job
    seqs = landscape_streams(seed, structure, k, N_LANDSCAPES)[lo:hi]
    lands, starts = build_landscapes(seqs, 12, k, structure, 20)
    run = simulate(lands, starts, list(designs), params, [s[2] for s in seqs])
    return np.stack([run.level(d.name, params.measure_from).reshape(hi - lo, 20).mean(axis=1)
                     for d in designs])


def _run(pool, fn, args: tuple, chunk: int):
    return [pool.submit(fn, (*args, lo, lo + chunk)) for lo in range(0, N_LANDSCAPES, chunk)]


def _levels(jobs) -> np.ndarray:
    return np.concatenate([j.result() for j in jobs], axis=1).mean(axis=1)


# ------------------------------------------- what is rerun, and the old value

def _table(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / f"{name}.csv", low_memory=False)


def hybrid_checks() -> list[tuple]:
    """(experiment, seed, k, params, designs, {label: old value}, how)."""
    from src.simulation.decision_rights_experiments import set_ma
    from src.simulation.second_look_experiments import h_conditions
    from src.simulation.joint_second_look_experiments import H_DESIGNS
    from src.simulation.supply_and_countries_experiments import COUNTRY_DESIGNS, country_conditions, load_index
    out = []

    pair = ("ai_advisory", "hybrid_voting")
    cond = next(c for c in set_ma() if c.k == 2 and c.params.sigma_h == 0.02
                and c.params.n_train == 800)
    t = _table("decision_rights")
    old = t[(t["section"] == "map MA") & (t["seed"] == 8010) & (t["k"] == 2)
            & (t["cell"] == "sigma_h=0.02, n_train=800")]["value"].item()
    out.append(("Who decides", 8010, 2, cond.params, pair,
                {"advice minus vote": old}, lambda m: [m[0] - m[1]]))

    cond = next(c for c in country_conditions(load_index()) if c.k == 4 and c.label == "NGA")
    t = _table("country_profiles")
    t = t[(t["table"] == "country") & (t["seed"] == 9009) & (t["k"] == 4) & (t["country"] == "NGA")]
    out.append(("Nigeria's profile, nobody checks twice", 9009, 4, cond.params, COUNTRY_DESIGNS,
                {d: t[f"mean_{d}"].item() for d in COUNTRY_DESIGNS}, None))

    t = _table("joint_second_look")
    t = t[(t["table"] == "levels") & (t["scope"] == "profile") & (t["seed"] == 11109)
          & (t["k"] == 4) & (t["country"] == "NGA")]
    for r in (0.0, 0.8):
        cond = next(c for c in h_conditions(r) if c.set == "P" and c.k == 4 and c.label == "NGA")
        old = t[t["r"] == r].set_index("design")["level"]
        designs = H_DESIGNS if r == 0 else H_DESIGNS[-3:]
        out.append((f"Nigeria's profile, second look, r = {r}", 11109, 4, cond.params, designs,
                    {d: old[d] for d in designs}, None))

    t = _table("ai_accuracy")
    t = t[(t["table"] == "dial") & (t["seed"] == val.SEED_MAIN) & (t["r"] == 0) & (t["k"] == 4)
          & (t["manager_noise"] == 0.05) & (t["s"] == 0.03)]
    out.append(("AI accuracy dial", val.SEED_MAIN, 4, val.dial_params(0.03, 0.05),
                H_DESIGNS, {d: t[f"mean_{d}"].item() for d in H_DESIGNS}, None))
    return out


def architecture_checks() -> list[tuple]:
    from src.simulation import second_look_experiments as look
    from src.simulation import who_searches_experiments as search
    from src.simulation.noisy_architectures import NoiseParams, central_recheck, centralized
    out = []
    for name, module, part, table, seed in (
            ("Who searches", search, "A", "who_searches", 9109),
            ("The second look", look, "A", "second_look", 10109)):
        cond = next(c for c in module.part_conditions(part)
                    if (c.structure, c.k, c.params.sigma) == ("random", 4, 0.10))
        t = _table(table)
        t = t[(t["table"] == "levels") & (t["part"] == part) & (t["seed"] == seed)
              & (t["structure"] == "random") & (t["k"] == 4) & (t["sigma"] == 0.10)]
        old = t.set_index("design")["level"]
        out.append((name, seed, "random", 4, cond.params, cond.designs,
                    {lab: old[lab] for lab in cond.labels}, None))

    t = _table("other_settings")
    t = t[(t["change"] == "heavy-tailed errors") & (t["seed"] == val.SEED_MAIN)
          & (t["structure"] == "block") & (t["k"] == 4) & (t["sigma"] == 0.10)]
    gain = t[t["finding"] == "1a"].set_index("A")["diff"]
    fresh, _ = val.c_designs()                               # C4, C12, CR4, CR12, D, DR
    out.append(("Heavy-tailed errors", val.SEED_MAIN, "block", 4,
                replace(NoiseParams(sigma=0.10, turb=0.05), errors="t3"), tuple(fresh),
                {f"second look, {a} options": gain[a] for a in val.C_ATTENTION},
                lambda m: [m[2] - m[0], m[3] - m[1]]))

    t = _table("thresholds")
    t = t[(t["table"] == "p1_gains") & (t["seed"] == thr.SEED_MAIN) & (t["structure"] == "random")
          & (t["k"] == 4) & (t["A"] == 4) & (t["sigma"] == 0.10) & (t["r"] == 0)].set_index("firm")
    one, two = centralized(4), central_recheck(4)
    out.append(("Thresholds", thr.SEED_MAIN, "random", 4,
                NoiseParams(sigma=0.10, turb=thr.TURB),
                (one, two, replace(one, bar=t.loc["tuned bar", "bar"]),
                 replace(two, bar=t.loc["second look, tuned bar", "bar"])),
                {f: t.loc[f, "diff"] for f in ("second look", "tuned bar", "second look, tuned bar")},
                lambda m: [m[i] - m[0] for i in (1, 2, 3)]))
    return out


def tool_checks() -> list[tuple]:
    """(experiment, label, value, old value): both tools refitted."""
    from src.models.recommend import boosting_params
    from src.models.train_predictor import ToolData, evaluate, fit_picker
    old = _table("prediction_tools")
    old = old[(old["table"] == "test") & (old["picker"] == "boosting")].set_index("tool")
    out = []
    for number, tool in ((1, "1v2"), (2, "2v2")):
        data = ToolData.load(tool)
        model = fit_picker("boosting", tool, data.x.iloc[data.dev], data.y[data.dev],
                           boosting_params(tool))
        lost = evaluate({"boosting": model}, data, data.test)[0]["mean_loss"].item()
        out.append((f"Prediction tool {number}", "mean performance lost, test settings",
                    lost, old.loc[number, "mean_loss"]))
    return out


def run(workers: int | None = None) -> pd.DataFrame:
    val._one_thread()
    rows = []
    with worker_pool(workers or min(8, os.cpu_count() or 1)) as pool:
        waiting = [(name, _run(pool, _hybrid, (seed, k, p, tuple(ds)), HYBRID_CHUNK), old, how)
                   for name, seed, k, p, ds, old, how in hybrid_checks()]
        waiting += [(name, _run(pool, _architectures, (seed, s, k, p, tuple(ds)), ARCH_CHUNK),
                     old, how) for name, seed, s, k, p, ds, old, how in architecture_checks()]
        for name, jobs, old, how in waiting:
            means = _levels(jobs)
            for value, (label, was) in zip(how(means) if how else means, old.items(), strict=True):
                rows.append((name, label, float(value), was))
    rows += tool_checks()
    out = pd.DataFrame(rows, columns=["experiment", "quantity", "now", "committed"])
    out["difference"] = out["now"] - out["committed"]
    return out


def main() -> int:
    t0 = time.time()
    table = run()
    worst = table["difference"].abs().groupby(table["experiment"], sort=False).agg(["size", "max"])
    for name, row in worst.iterrows():
        print(f"{'ok  ' if row['max'] <= ALLOWED else 'FAIL'} {name}: {int(row['size'])} values, "
              f"largest difference {row['max']:.6f}")
    bad = table[~(table["difference"].abs() <= ALLOWED)]
    if len(bad):
        print(bad.to_string(index=False))
    print(f"{len(table) - len(bad)} of {len(table)} values equal the committed tables to within "
          f"{ALLOWED} ({(time.time() - t0) / 60:.1f} min)")
    return int(len(bad) > 0)


if __name__ == "__main__":
    sys.exit(main())
