"""Tables from the validation runs (plan 16.3-16.5).

    python -m src.simulation.validation_analysis A B C

A  reports/tables/country_stability.csv     country stability, ten designs
B  reports/tables/ai_accuracy.csv   the accuracy dial, the learning AI's
                                           error, the better learning AI
C  reports/tables/other_settings.csv    the head-office findings, changed settings
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from src.simulation import validation_experiments as val
from src.simulation.joint_second_look_experiments import H_DESIGNS
from src.simulation.hybrid_coupling import SECOND_LOOK_DESIGNS

TABLES = val.ROOT / "reports" / "tables"
SMALL = 0.005
STABLE, LEANING = 0.8, 0.6
FAMILIES = {"human_only": "manager_alone", "human_recheck": "manager_alone",
            "ai_advisory": "ai_advises", "advisory_recheck": "ai_advises",
            "hybrid_voting": "joint_decision", "voting_recheck": "joint_decision",
            "shortlist_always": "ai_lists_options", "human_contestation": "manager_approves",
            "ai_only": "ai_decides", "ai_authority": "ai_decides"}
FAMILY_NAMES = tuple(dict.fromkeys(FAMILIES.values()))
FAMILY_OF = np.array([FAMILY_NAMES.index(FAMILIES[d]) for d in H_DESIGNS])
RECHECK_ROWS = [H_DESIGNS.index(d) for d in SECOND_LOOK_DESIGNS]
AI_DECIDES = np.array([FAMILIES[d] == "ai_decides" for d in H_DESIGNS])


def ci(x: np.ndarray) -> tuple[float, float, float]:
    """Mean and 95% t interval over landscapes."""
    from scipy.stats import t
    half = t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return float(x.mean()), float(x.mean() - half), float(x.mean() + half)


def _join(part: str, chunks: list[tuple]) -> dict:
    """Tasks that differ only in their landscapes, joined along the last axis."""
    loaded = [val.load_task(part, c) for c in chunks]
    return {k: np.concatenate([z[k] for z in loaded], axis=-1) for k in loaded[0]}


def _groups(part: str) -> dict[tuple, list[tuple]]:
    """Task arguments without the landscape range -> its tasks, in order."""
    out: dict = {}
    for a in val.part_tasks(part):
        out.setdefault(a[:-2], []).append(a)
    return out


def ten_designs(data: dict, r: float) -> np.ndarray:
    """(conditions, 10, L) at one r: the designs that check twice replaced by
    their values at r = 0.8 where asked."""
    values = data["r0"].copy()
    if r:
        values[:, RECHECK_ROWS] = data["r80"]
    return values


# -------------------------------------------------------------------- Part A

def verdict(share: float) -> str:
    # shares are multiples of 0.01, so rounding only removes float noise
    share = round(share, 6)
    return "stable" if share >= STABLE else "leaning" if share >= LEANING else "open"


def load_stability() -> tuple[dict, dict]:
    """{(spec, k): joined task} and {spec: kind}."""
    from src.simulation.supply_and_countries_experiments import sensitivity_specs
    return ({key: _join("A", tasks) for key, tasks in _groups("A").items()},
            {s.name: s.kind for s in sensitivity_specs()})


def check_against_saved_runs(data: dict) -> float:
    """Largest absolute difference from the saved landscape means of the country runs, over
    the designs both runs have (plan 16.3)."""
    from src.simulation.supply_and_countries_experiments import SENS_DIR
    worst = 0.0
    for spec in dict.fromkeys(s for s, _ in data):
        with np.load(SENS_DIR / f"{spec}.npz") as z:
            names, level = [str(d) for d in z["designs"]], z["level"]
        shared = [d for d in H_DESIGNS if d in names]
        assert len(shared) == 7
        for i, k in enumerate(val.MAIN_K):
            old = level[8 * i:8 * (i + 1)][:, [names.index(d) for d in shared]]
            new = data[spec, k]["r0"][:, [H_DESIGNS.index(d) for d in shared]]
            worst = max(worst, float(np.abs(old - new).max()))
    return worst


def stability_table(data: dict, kinds: dict) -> pd.DataFrame:
    from src.simulation.supply_and_countries_experiments import load_index
    countries = load_index()["country_iso3"].tolist()
    draws = [s for s, kind in kinds.items() if kind == "magnitudes"]
    others = [s for s, kind in kinds.items() if kind != "magnitudes"]
    rows = []
    for r in (0.0, val.R_REPEAT):
        means = {key: ten_designs(d, r).mean(axis=2) for key, d in data.items()}   # (8, 10)
        for c, country in enumerate(countries):
            for k in val.MAIN_K:
                m = np.stack([means[s, k][c] for s in draws])                      # (draws, 10)
                win = m.argmax(axis=1)
                best = m.max(axis=1)
                fam = np.stack([m[:, FAMILY_OF == f].max(axis=1)
                                for f in range(len(FAMILY_NAMES))], axis=1)
                fam_lead = best - np.sort(fam, axis=1)[:, -2]
                lead = best - np.sort(m, axis=1)[:, -2]
                for level, names, winners, led in (
                        ("design", H_DESIGNS, win, lead),
                        ("family", FAMILY_NAMES, FAMILY_OF[win], fam_lead)):
                    share = np.bincount(winners, minlength=len(names)) / len(draws)
                    row = dict(level=level, r=r, country=country, k=k, n_draws=len(draws),
                               top=names[int(share.argmax())], top_share=share.max(),
                               verdict=verdict(share.max()),
                               lead_ge_small_share=(led >= SMALL).mean())
                    for s in others:
                        w = int(means[s, k][c].argmax())
                        row[f"{s}_winner"] = names[w if level == "design" else FAMILY_OF[w]]
                    row.update({f"win_{n}": v for n, v in zip(names, share)})
                    rows.append(row)
    return pd.DataFrame(rows)


def stability_counts(table: pd.DataFrame, earlier: pd.DataFrame) -> pd.DataFrame:
    t = pd.concat([earlier.assign(level="six designs, nobody checks twice", r=0.0), table], ignore_index=True)
    return (t.groupby(["level", "r"], sort=False)["verdict"].value_counts().unstack(fill_value=0)
            .reindex(columns=["stable", "leaning", "open"], fill_value=0).reset_index())


def build_a() -> pd.DataFrame:
    data, kinds = load_stability()
    worst = check_against_saved_runs(data)
    print(f"largest difference from the saved country runs: {worst:.1e}")
    assert worst < 1e-6
    table = stability_table(data, kinds)
    table.to_csv(TABLES / "country_stability.csv", index=False, float_format="%.4f",
                 lineterminator="\n")
    print(stability_counts(table, pd.read_csv(TABLES / "country_sensitivity.csv")).to_string(index=False))
    return table


# -------------------------------------------------------------------- Part B

def compare_ai(values: np.ndarray) -> dict:
    """AI-decides (the better of AI alone and AI authority) against the best of
    the other eight, one cell (10, L)."""
    m = values.mean(axis=1)
    ai = int(np.where(AI_DECIDES, m, -np.inf).argmax())
    rest = int(np.where(AI_DECIDES, -np.inf, m).argmax())
    gap, lo, hi = ci(values[ai] - values[rest])
    return dict(best_ai=H_DESIGNS[ai], best_ai_mean=m[ai], best_rest=H_DESIGNS[rest],
                best_rest_mean=m[rest], ai_minus_rest=gap, lo=lo, hi=hi, ai_best=gap > 0,
                ai_within_small=gap >= -SMALL,
                **{f"mean_{d}": v for d, v in zip(H_DESIGNS, m)})


def dial_table() -> pd.DataFrame:
    rows = []
    for (seed, k), tasks in _groups("B1").items():
        data = _join("B1", tasks)
        for r in (0.0, val.R_REPEAT):
            values = ten_designs(data, r)
            for i, (s, noise) in enumerate((s, m) for s in val.DIAL_S for m in val.MANAGER_NOISE):
                rows.append(dict(seed=seed, r=r, k=k, manager_noise=noise, s=s,
                                 **compare_ai(values[i])))
    return pd.DataFrame(rows)


def crossing(s: np.ndarray, gap: np.ndarray, level: float) -> float:
    """The largest s at which the gap, interpolated linearly, falls through
    `level`. nan if it never is above it; inf if it is above it at the last s."""
    above = gap >= level
    if above[-1]:
        return np.inf
    if not above.any():
        return np.nan
    i = int(np.flatnonzero(above).max())
    return float(s[i] + (s[i + 1] - s[i]) * (gap[i] - level) / (gap[i] - gap[i + 1]))


def break_even(dial: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for key, g in dial.groupby(["seed", "r", "k", "manager_noise"], sort=False):
        g = g.sort_values("s")
        s, gap = g["s"].to_numpy(), g["ai_minus_rest"].to_numpy()
        row = dict(zip(("seed", "r", "k", "manager_noise"), key))
        for name, ok, level in (("best", gap > 0, 0.0), ("within_small", gap >= -SMALL, -SMALL)):
            row[f"{name}_up_to"] = s[ok].max() if ok.any() else np.nan
            row[f"{name}_crossing"] = crossing(s, gap, level)
            row[f"{name}_in_order"] = bool((np.diff(ok.astype(int)) <= 0).all())
        rows.append(row)
    return pd.DataFrame(rows)


def error_table() -> pd.DataFrame:
    """The AI's prediction error per setting and path, root mean squares over
    landscapes, with bootstrap-free 95% intervals for the nearby sd."""
    rows = []
    for (seed, k, ai), tasks in _groups("BE").items():
        e = _join("BE", tasks)["errors"]                             # (paths, columns, L)
        for p, path in enumerate(val.ERROR_PATHS):
            c = dict(zip(val.ERROR_COLUMNS, e[p]))
            near, lo, hi = ci(c["near_var"])
            rows.append(dict(seed=seed, k=k, ai=ai, path=path, near_rms=np.sqrt(c["near_mse"].mean()),
                             near_sd=np.sqrt(near), near_sd_lo=np.sqrt(max(lo, 0)),
                             near_sd_hi=np.sqrt(hi),
                             proposal_mean=np.nanmean(c["proposal_mean"]),
                             proposal_rms=np.sqrt(np.nanmean(c["proposal_mse"])),
                             proposal_share=c["proposal_share"].mean(), level=c["level"].mean()))
    return pd.DataFrame(rows)


def _match(x: float, grid: np.ndarray, values: np.ndarray, rising: bool) -> float:
    """The grid position at which `values` reaches x; inf beyond the grid."""
    if not rising:
        x, values = -x, -values
    if x > values.max():
        return np.inf
    return float(np.interp(x, values, grid))


def place_on_dial(errors: pd.DataFrame) -> pd.DataFrame:
    """The s with the same proposal error, and with the same level of AI alone."""
    dial = errors[errors["ai"].str.startswith("dial")].copy()
    dial["s"] = dial["ai"].str.split().str[1].astype(float)
    out = errors[~errors["ai"].str.startswith("dial")].copy()
    same_proposal, same_level = [], []
    for _, row in out.iterrows():
        g = dial[(dial["seed"] == row["seed"]) & (dial["k"] == row["k"])
                 & (dial["path"] == row["path"])].sort_values("s")
        s = g["s"].to_numpy()
        same_proposal.append(_match(row["proposal_rms"], s, g["proposal_rms"].to_numpy(), True))
        same_level.append(_match(row["level"], s, g["level"].to_numpy(), False)
                          if row["path"] == "ai_only" else np.nan)
    return out.assign(s_same_proposal_error=same_proposal, s_same_level=same_level)


def better_ai_table() -> pd.DataFrame:
    rows = []
    for (seed, k, turb), tasks in _groups("B2").items():
        data = _join("B2", tasks)
        for r in (0.0, val.R_REPEAT):
            values = ten_designs(data, r)
            for i, noise in enumerate(val.MANAGER_NOISE):
                rows.append(dict(seed=seed, r=r, k=k, turb=turb, manager_noise=noise,
                                 **compare_ai(values[i])))
    return pd.DataFrame(rows)


def build_b() -> dict[str, pd.DataFrame]:
    dial = dial_table()
    errors = error_table()
    tables = {"dial": dial, "break_even": break_even(dial), "dial_errors":
              errors[errors["ai"].str.startswith("dial")], "learning_ai_errors": place_on_dial(errors),
              "better_ai": better_ai_table()}
    out = pd.concat([t.assign(table=name) for name, t in tables.items()], ignore_index=True)
    out.insert(0, "table", out.pop("table"))
    out.to_csv(TABLES / "ai_accuracy.csv", index=False, float_format="%.6g",
               lineterminator="\n")
    return tables


# -------------------------------------------------------------------- Part C

def crossing_links(structure: str, k: int, n: int) -> float:
    """Average number of a decision's links that leave its unit (three units)."""
    size = n // 3
    return max(k - (size - 1), 0) if structure == "block" else k * (n - size) / (n - 1)


def robustness_table() -> pd.DataFrame:
    """One row per finding, cell, change and seed. `diff` is oriented so that
    the finding says it is above zero; cells with one crossing link carry no
    direction in finding 2 and keep head office minus units."""
    n_of = {c.name: c.n for c in val.CHANGES}
    rows = []
    for (seed, change, structure, k), tasks in _groups("C").items():
        level = _join("C", tasks)["level"]
        links = crossing_links(structure, k, n_of[change])
        for i, sigma in enumerate(val.C_SIGMA):
            v = dict(zip(val.C_LABELS, level[i]))

            def add(finding, a, first, second, sign=1, direction=True, note=""):
                d, lo, hi = ci(sign * (v[first] - v[second]))
                rows.append(dict(finding=finding, change=change, seed=seed, structure=structure,
                                 k=k, sigma=sigma, A=a, crossing=round(links, 2),
                                 first=first if sign > 0 else second,
                                 second=second if sign > 0 else first, diff=d, lo=lo, hi=hi,
                                 has_direction=direction, keeps=d > 0, clear=lo > 0,
                                 flip=direction and d < -SMALL))

            add("1 units", 0, "DR", "D")
            for a in val.C_ATTENTION:
                add("1a", a, f"CR{a}", f"C{a}")
                add("1b", a, f"CR{a}", f"CR{a} stale")
                head = max((f"C{a}", f"CR{a}"), key=lambda x: v[x].mean())
                units = max(("D", "DR"), key=lambda x: v[x].mean())
                add("2", a, head, units, sign=-1 if links == 0 else 1, direction=links != 1)
    return pd.DataFrame(rows)


def robustness_shares(table: pd.DataFrame) -> pd.DataFrame:
    t = table[table["has_direction"]]
    return (t.groupby(["finding", "change", "seed"], sort=False)
            .agg(cells=("keeps", "size"), keeps=("keeps", "sum"), clear=("clear", "sum"),
                 flips=("flip", "sum"), smallest=("diff", "min")).reset_index())


def build_c() -> pd.DataFrame:
    table = robustness_table()
    table.to_csv(TABLES / "other_settings.csv", index=False, float_format="%.6g",
                 lineterminator="\n")
    return table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("parts", nargs="+", choices=["A", "B", "C"])
    pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 400)
    for part in parser.parse_args().parts:
        if part == "A":
            build_a()
        elif part == "B":
            print(build_b()["break_even"].to_string(index=False))
        else:
            table = build_c()
            print(robustness_shares(table).to_string(index=False))
            print(table[table["flip"]].to_string(index=False))


if __name__ == "__main__":
    main()
