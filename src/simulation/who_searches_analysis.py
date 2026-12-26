"""Who searches, analysis: predictions U1-U6 and D1, the P2 outputs (best-design
map, crossover table, three-step split), the P3 rule, and the country
profiles, all under the rules fixed in plan Amendment 4 (section 13).

Every comparison is a paired difference across the 200 landscapes (firm
results averaged over the 20 starts of each landscape) with a 95% t
interval. A lead below 0.005 is reported as small.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.simulation.noisy_architectures import RHO_LEVELS, rho_label
from src.simulation.run_experiments import _mean_ci
from src.simulation.who_searches_experiments import SEED_MAIN, SEED_REP, load_part

SEEDS = (SEED_MAIN, SEED_REP)
SMALL = 0.005
R1, R3 = rho_label(1.0), rho_label(1 / np.sqrt(3))
RHO_LABELS = tuple(rho_label(r) for r in RHO_LEVELS)
RHO_VALUES = dict(zip(RHO_LABELS, RHO_LEVELS))


class Part:
    """A loaded part: landscape-level values by condition and design."""

    def __init__(self, part: str, seed: int):
        self.part, self.seed = part, seed
        self.conds, self.labels, data = load_part(part, seed)
        self.curves = data if part == "D" else None
        self.values = data.mean(axis=3) if part != "D" else None     # (C, D, L)

    def index(self, **where) -> int:
        mask = np.ones(len(self.conds), dtype=bool)
        for key, value in where.items():
            col = self.conds[key]
            mask &= np.isclose(col, value) if isinstance(value, float) else (col == value)
        hits = np.flatnonzero(mask)
        if len(hits) != 1:
            raise KeyError(f"{where} matches {len(hits)} conditions")
        return int(hits[0])

    def get(self, label: str, values=None, **where) -> np.ndarray:
        """(L,) landscape values of design `label` in the condition `where`."""
        values = self.values if values is None else values
        return values[self.index(**where), self.labels.index(label)]


def diff_row(a: np.ndarray, b: np.ndarray) -> dict:
    mean, lo, hi = _mean_ci(a - b)
    return {"diff": mean, "lo": lo, "hi": hi}


# ------------------------------------------------------------ predictions

def _comparison(pred, seed, cell, comparison, a, b, need=0.0) -> dict:
    row = {"prediction": pred, "seed": seed, "cell": cell, "comparison": comparison,
           **diff_row(a, b)}
    row["holds"] = bool(row["lo"] > 0 and row["diff"] >= need)
    row["small"] = bool(abs(row["diff"]) < SMALL)
    row["margin"] = min(row["lo"], row["diff"] - need)    # how close to failing
    return row


def predictions_u1_u5(seed: int) -> list[dict]:
    a = Part("A", seed)
    rows = []
    for structure in ("block", "random"):
        for k in (2, 4, 6):
            for s in (0.05, 0.10):
                cell = f"{structure} K{k} sigma {s:g}"
                w = dict(structure=structure, k=k, sigma=s)
                c12, c4 = a.get("C12", **w), a.get("C4", **w)
                for x in ("D", "M4"):
                    rows.append(_comparison("U1", seed, cell, f"C12 - {x}@1",
                                            c12, a.get(f"{x}@{R1}", **w)))
                    lx = a.get(f"{x}@{R3}", **w)
                    if structure == "block" and k == 2:
                        rows.append(_comparison("U2", seed, cell, f"{x}@0.577 - C12", lx, c12,
                                                need=SMALL))
                    if structure == "block" and k == 4:
                        rows.append(_comparison("U3", seed, cell, f"C12 - {x}@0.577", c12, lx))
                        rows.append(_comparison("U3", seed, cell, f"{x}@0.577 - C4", lx, c4))
                    if structure == "random" or k == 6:
                        rows.append(_comparison("U4", seed, cell, f"C4 - {x}@0.577", c4, lx))
            w0, w2 = dict(structure=structure, k=k, sigma=0.0), dict(structure=structure, k=k,
                                                                      sigma=0.02)
            rows.append(_comparison("U5", seed, f"{structure} K{k}", "C12 sigma 0.02 - sigma 0",
                                    a.get("C12", **w2), a.get("C12", **w0)))
    return rows


def prediction_u6(seed: int) -> list[dict]:
    b = Part("B", seed)
    rows = []
    for structure in ("block", "random"):
        for k in (2, 4, 6):
            for s in (0.05, 0.10):
                for r in (R1, R3):
                    gap = {d: diff_row(b.get("C12", structure=structure, k=k, sigma=s, delay=d),
                                       b.get(f"D@{r}", structure=structure, k=k, sigma=s,
                                             delay=d)) for d in (0, 1, 3)}
                    lead0 = gap[0]["diff"]
                    row = {"prediction": "U6", "seed": seed,
                           "cell": f"{structure} K{k} sigma {s:g} rho {r}",
                           "comparison": "C12 - D (d = 0, 1, 3)", "diff": lead0,
                           "lo": gap[0]["lo"], "hi": gap[0]["hi"],
                           "d1": gap[1]["diff"], "d1_lo": gap[1]["lo"], "d1_hi": gap[1]["hi"],
                           "d3": gap[3]["diff"], "d3_lo": gap[3]["lo"], "d3_hi": gap[3]["hi"],
                           "qualifies": abs(lead0) >= 0.01}
                    sign = np.sign(lead0)
                    row["holds"] = bool(sign * gap[1]["diff"] > 0 and sign * gap[3]["diff"] > 0)
                    row["margin"] = float(min(sign * gap[1]["diff"], sign * gap[3]["diff"]))
                    row["small"] = abs(lead0) < SMALL
                    rows.append(row)
    return rows


def shock_metrics(curves: np.ndarray) -> dict[str, np.ndarray]:
    """Per landscape, from the mean curve of its firms (L, 101)."""
    pre = curves[:, 41:51].mean(axis=1)
    post = curves[:, 51:56].mean(axis=1)
    after = curves[:, 51:]
    back = after >= 0.95 * pre[:, None]
    never = ~back.any(axis=1)
    recovery = np.where(never, 51, back.argmax(axis=1) + 1)
    return {"pre": pre, "post": post, "end": curves[:, 91:101].mean(axis=1),
            "drop": pre - post, "hit": curves[:, 51], "recovery": recovery.astype(float),
            "never": never.astype(float)}


def prediction_d1(seed: int) -> list[dict]:
    d = Part("D", seed)
    rows = []
    for k in (4, 6):
        for s in (0.0, 0.02, 0.05, 0.10):
            for r in (R1, R3):
                w = dict(structure="random", k=k, sigma=s)
                m = shock_metrics(d.get(f"M4@{r}", d.curves, **w))["post"]
                dd = shock_metrics(d.get(f"D@{r}", d.curves, **w))["post"]
                rows.append(_comparison("D1", seed, f"random K{k} sigma {s:g} rho {r}",
                                        "M4 - D, periods 51-55", m, dd))
    return rows


def all_predictions() -> pd.DataFrame:
    rows = []
    for seed in SEEDS:
        rows += predictions_u1_u5(seed) + prediction_u6(seed) + prediction_d1(seed)
    return pd.DataFrame(rows)


def prediction_verdicts(preds: pd.DataFrame) -> pd.DataFrame:
    out = []
    for pred, g in preds.groupby("prediction", sort=False):
        if pred == "U6":
            g = g[g["qualifies"]]
        row = {"prediction": pred}
        for seed in SEEDS:
            gs = g[g.seed == seed]
            row[f"holds_{seed}"] = int(gs["holds"].sum())
            row[f"of_{seed}"] = len(gs)
            row[f"small_{seed}"] = int((gs["holds"] & gs["small"]).sum())
        row["supported"] = bool(g["holds"].all())
        closest = g.loc[g["margin"].idxmin()]
        row["closest"] = f"{closest['cell']}: {closest['comparison']} (seed {closest['seed']})"
        row["closest_diff"] = closest["diff"] if pred != "U6" else closest["margin"]
        row["closest_lo"], row["closest_hi"] = closest["lo"], closest["hi"]
        out.append(row)
    return pd.DataFrame(out)


# ---------------------------------------------------------------- P2 map

MAP_DESIGNS = ("C", "D", "M4", "M1")


def best_design_map(seed: int, part: Part | None = None, m1cap: Part | None = None) -> pd.DataFrame:
    """Winner among C(A), D, M4, M1 per structure, K, sigma, rho, A, with the
    13.7 tie rule; M4cap(A) and TT as gaps to the winner. `winner_fair`: the
    same choice with every head office capped at A looks (M4cap(A) for M4 and,
    post hoc, M1cap(A) from part A_M1cap for M1)."""
    a = part or Part("A", seed)
    if m1cap is None:
        try:
            m1cap = Part("A_M1cap", seed)
        except FileNotFoundError:
            m1cap = None
    rows = []
    for ci, c in a.conds.iterrows():
        for r in RHO_LABELS:
            for att in (12, 6, 4, 2):
                cand = {"C": f"C{att}", "D": f"D@{r}", "M4": f"M4@{r}", "M1": f"M1@{r}"}
                vals = {k: a.values[ci, a.labels.index(v)] for k, v in cand.items()}
                means = {k: v.mean() for k, v in vals.items()}
                winner = max(means, key=means.get)
                order = sorted(means, key=means.get, reverse=True)
                runner = order[1]
                lead = diff_row(vals[winner], vals[runner])
                tied = [k for k in order[1:] if means[winner] - means[k] < SMALL
                        or diff_row(vals[winner], vals[k])["lo"] <= 0]
                cap = f"M4cap{att}@{r}" if att < 7 else f"M4@{r}"
                row = {"seed": seed, "structure": c.structure, "k": c.k, "sigma": c.sigma,
                       "rho": r, "A": att, "winner": winner, "runner_up": runner,
                       "lead": lead["diff"], "lead_lo": lead["lo"], "lead_hi": lead["hi"],
                       "tied_with": ";".join(tied), "small": lead["diff"] < SMALL,
                       **{f"mean_{k}": v for k, v in means.items()},
                       "mean_M4cap": a.values[ci, a.labels.index(cap)].mean(),
                       "mean_TT": a.values[ci, a.labels.index(f"TT@{r}")].mean()}
                row["gap_M4cap"] = row["mean_M4cap"] - means[winner]
                row["gap_TT"] = row["mean_TT"] - means[winner]
                # the fair map: every head office capped at A looks
                fair = dict(means, M4=row["mean_M4cap"])
                if m1cap is not None and att < 7:
                    m1 = m1cap.get(f"M1cap{att}@{r}", structure=c.structure, k=c.k,
                                   sigma=float(c.sigma))
                    row["mean_M1cap"] = m1.mean()
                    fair["M1"] = m1.mean()
                else:
                    row["mean_M1cap"] = means["M1"] if att >= 7 else np.nan
                    if att < 7:          # capped tau 1 not available: leave M1 out
                        fair.pop("M1")
                row["winner_fair"] = max(fair, key=fair.get)
                row["lead_fair"] = fair[row["winner_fair"]] - sorted(fair.values())[-2]
                rows.append(row)
    return pd.DataFrame(rows)


def crossover(gaps: dict[str, float]) -> tuple[str, float]:
    """gaps: rho label -> gap (localized - centralized), rho descending.
    Returns (text, value) with value nan if none."""
    labels = list(RHO_LABELS)
    g = [gaps[r] for r in labels]
    if g[0] > 0:
        return "localized at all rho", 1.0
    for i in range(1, len(g)):
        if g[i] > 0:
            r0, r1 = RHO_VALUES[labels[i - 1]], RHO_VALUES[labels[i]]
            x = r0 + (r1 - r0) * (0 - g[i - 1]) / (g[i] - g[i - 1])
            return f"{x:.2f}", float(x)
    return "none in range", float("nan")


def crossover_table(seed: int, part: Part | None = None, localized=("D", "M4"),
                    cap_for_m4: bool = False) -> pd.DataFrame:
    a = part or Part("A", seed)
    rows = []
    for ci, c in a.conds.iterrows():
        if c.sigma == 0:
            continue
        for att in (12, 6, 4, 2):
            central = a.values[ci, a.labels.index(f"C{att}")].mean()
            row = {"seed": seed, "structure": c.structure, "k": c.k, "sigma": c.sigma, "A": att}
            for name, designs in (("best", localized), ("D", ("D",)), ("M4", ("M4",))):
                gaps = {}
                for r in RHO_LABELS:
                    means = []
                    for x in designs:
                        lab = f"{x}@{r}"
                        if x == "M4" and cap_for_m4 and att < 7:
                            lab = f"M4cap{att}@{r}"
                        means.append(a.values[ci, a.labels.index(lab)].mean())
                    gaps[r] = max(means) - central
                text, value = crossover(gaps)
                row[f"cross_{name}"] = text
                row[f"cross_{name}_value"] = value
                if name == "best":
                    row.update({f"gap_rho_{r}": v for r, v in gaps.items()})
            rows.append(row)
    return pd.DataFrame(rows)


def three_step_split(seed: int, part: Part | None = None) -> pd.DataFrame:
    a = part or Part("A", seed)
    rows = []
    for ci, c in a.conds.iterrows():
        v = {lab: a.values[ci, a.labels.index(lab)] for lab in ("C12", "C4", f"TT@{R1}",
                                                                 f"D@{R1}")}
        row = {"seed": seed, "structure": c.structure, "k": c.k, "sigma": c.sigma}
        for name, x, y in (("total", "C12", f"D@{R1}"), ("fewer_options", "C12", "C4"),
                           ("own_payoff", "C4", f"TT@{R1}"),
                           ("simultaneous", f"TT@{R1}", f"D@{R1}")):
            d = diff_row(v[x], v[y])
            row.update({name: d["diff"], f"{name}_lo": d["lo"], f"{name}_hi": d["hi"]})
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------- P3

def p3_table(seed: int, modular_label: str = "M4") -> pd.DataFrame:
    """One row per Part D cell: the shock metrics of C(A), D and M4 (or the
    capped M4 with modular_label='M4cap'), and whether M4 dominates."""
    d = Part("D", seed)
    rows = []
    for ci, c in d.conds.iterrows():
        for r in (R1, R3):
            for att in (12, 4):
                m_lab = f"M4@{r}" if modular_label == "M4" or att >= 7 else f"M4cap{att}@{r}"
                labs = {"C": f"C{att}", "D": f"D@{r}", "M4": m_lab}
                met = {k: shock_metrics(d.curves[ci, d.labels.index(v)])
                       for k, v in labs.items()}
                row = {"seed": seed, "structure": c.structure, "k": c.k, "sigma": c.sigma,
                       "rho": r, "A": att, "modular": modular_label}
                for k, m in met.items():
                    for key in ("pre", "post", "end", "drop", "hit", "recovery", "never"):
                        row[f"{key}_{k}"] = float(m[key].mean())
                best_post = max(met, key=lambda k: met[k]["post"].mean())
                best_rec = min(met, key=lambda k: met[k]["recovery"].mean())
                row["best_post"], row["best_recovery"] = best_post, best_rec
                row["m4_dominates"] = best_post == "M4" and best_rec == "M4"
                for k in ("C", "D"):
                    dr = diff_row(met["M4"]["post"], met[k]["post"])
                    row.update({f"post_M4_minus_{k}": dr["diff"],
                                f"post_M4_minus_{k}_lo": dr["lo"],
                                f"post_M4_minus_{k}_hi": dr["hi"]})
                rows.append(row)
    return pd.DataFrame(rows)


def p3_verdict(tables: dict[int, pd.DataFrame]) -> dict:
    out = {}
    for seed, t in tables.items():
        out[seed] = {"dominates": int(t["m4_dominates"].sum()), "of": len(t),
                     "by_rho_A": t.groupby(["rho", "A"])["m4_dominates"].agg(["sum", "count"])}
    out["supported"] = all(v["dominates"] > v["of"] / 2 for k, v in out.items()
                           if isinstance(k, (int, np.integer)))
    return out


# ------------------------------------------------------------------ Part E

def country_table(seed: int) -> pd.DataFrame:
    """Best of C, D, M4, M1 per profile, K, structure, rho and attention case
    (13.9), and, post hoc, `winner_fair` with every head office capped."""
    e = Part("E", seed)
    try:
        m1cap = Part("E_M1cap", seed)
    except FileNotFoundError:
        m1cap = None
    rows = []
    for ci, c in e.conds.iterrows():
        for r in (R1, R3):
            cand = {"C": "C", "D": f"D@{r}", "M4": f"M4@{r}", "M1": f"M1@{r}"}
            vals = {k: e.values[ci, e.labels.index(v)] for k, v in cand.items()}
            means = {k: v.mean() for k, v in vals.items()}
            order = sorted(means, key=means.get, reverse=True)
            winner, runner = order[0], order[1]
            lead = diff_row(vals[winner], vals[runner])
            tied = [k for k in order[1:] if means[winner] - means[k] < SMALL
                    or diff_row(vals[winner], vals[k])["lo"] <= 0]
            row = {"seed": seed, "country": c.country, "structure": c.structure, "k": c.k,
                   "rho": r, "attention": c.attention, "A": c.A, "budget": c.budget,
                   "sigma": c.sigma, "turb": c.turb, "move_cost": c.move_cost,
                   "winner": winner, "runner_up": runner, "lead": lead["diff"],
                   "lead_lo": lead["lo"], "lead_hi": lead["hi"],
                   "told_apart": lead["lo"] > 0, "small": lead["diff"] < SMALL,
                   "tied_with": ";".join(tied), **{f"mean_{k}": v for k, v in means.items()},
                   "mean_M4cap": e.values[ci, e.labels.index(f"M4cap@{r}")].mean(),
                   "mean_TT": e.values[ci, e.labels.index(f"TT@{r}")].mean()}
            # post hoc, exploratory: every head office capped at A looks
            fair = {k: vals[k] for k in ("C", "D")}
            fair["M4"] = e.values[ci, e.labels.index(f"M4cap@{r}")]
            fair["M1"] = vals["M1"]
            if c.attention == "budget" and m1cap is not None:
                fair["M1"] = m1cap.get(f"M1cap@{r}", structure=c.structure, k=c.k,
                                       country=c.country)
            row["mean_M1cap"] = fair["M1"].mean()
            fo = sorted(fair, key=lambda k: fair[k].mean(), reverse=True)
            fl = diff_row(fair[fo[0]], fair[fo[1]])
            row.update(winner_fair=fo[0], runner_up_fair=fo[1], lead_fair=fl["diff"],
                       lead_fair_lo=fl["lo"], lead_fair_hi=fl["hi"])
            rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ checks

def cross_part_checks(seed: int) -> dict[str, bool]:
    """Part B at d = 0 and Part C at turbulence 0.05 repeat Part A cells on
    the same landscapes and draws; they must agree exactly."""
    a, b, c = Part("A", seed), Part("B", seed), Part("C", seed)
    ok_b = ok_c = True
    for structure in ("block", "random"):
        for k in (2, 4, 6):
            for s in (0.0, 0.05, 0.10):
                for lab in b.labels:
                    x = a.get(lab, structure=structure, k=k, sigma=s)
                    ok_b &= np.array_equal(x, b.get(lab, structure=structure, k=k, sigma=s,
                                                    delay=0))
                    if s > 0:
                        ok_c &= np.array_equal(x, c.get(lab, structure=structure, k=k, sigma=s,
                                                        turb=0.05))
    return {"B_d0_equals_A": bool(ok_b), "C_turb005_equals_A": bool(ok_c)}


def level_table(part_name: str, seed: int) -> pd.DataFrame:
    p = Part(part_name, seed)
    rows = []
    keys = [k for k in ("sigma", "delay", "turb") if k in p.conds]
    for ci, c in p.conds.iterrows():
        for di, lab in enumerate(p.labels):
            v = p.values[ci, di]
            if np.isnan(v).all():
                continue
            mean, lo, hi = _mean_ci(v)
            rows.append({"part": part_name, "seed": seed, "structure": c.structure, "k": c.k,
                         **{key: c[key] for key in keys}, "design": lab, "level": mean,
                         "lo": lo, "hi": hi})
    return pd.DataFrame(rows)
