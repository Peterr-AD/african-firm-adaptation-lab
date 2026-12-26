"""Decision rights, analysis: the registered tests of P4-P7, the breadth and
information split, the decision-rights map, the country-range check, the
one-factor sweeps and the robustness recomputation.

Every function takes saved `Results` (src/simulation/decision_rights_experiments.py)
and follows the criteria in `reports/experiment_plan.md` (sections
3-6, Amendment 1 and the deviations log). The landscape is the unit of
analysis; mean differences use paired 95% t intervals across landscapes.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.simulation.hybrid_coupling import (
    AI_ADVISORY, AI_AUTHORITY, AI_ONLY, ALL_DESIGNS, DESIGNS, HUMAN_CONTESTATION,
    HUMAN_ONLY, HYBRID_DESIGNS, RANDOM_ADVISORY, SHORT_AI_ADVISORY)
from src.simulation.decision_rights_experiments import (
    MAIN_K, O_LEVELS, ROBUSTNESS, SEED_MAIN, SPLIT_K, SPLIT_U, U_GRID, Results,
    load_main, load_results)
from src.simulation.run_experiments import _cluster_bootstrap_p10, _mean_ci

SUPPORTED, AGAINST, NEITHER = "supported", "not supported", "not distinguished"
SHORT = {HUMAN_ONLY: "HUM", AI_ONLY: "AI", AI_ADVISORY: "ADV", AI_AUTHORITY: "AUT",
         HUMAN_CONTESTATION: "CON", "hybrid_voting": "VOT", RANDOM_ADVISORY: "RND",
         SHORT_AI_ADVISORY: "SHT"}


def ci(x) -> tuple[float, float, float]:
    return _mean_ci(np.asarray(x, dtype=float))


def _verdict(n_support: int, n_against: int, needed: int) -> str:
    if n_support >= needed:
        return SUPPORTED
    if n_against >= needed:
        return AGAINST
    return NEITHER


def _means(res: Results, i: int, designs=DESIGNS) -> dict[str, np.ndarray]:
    return {d: res.landscape(i, d) for d in designs}


def _row(**kw):
    return kw


# ---------------------------------------------------------------------- P4

def test_p4a(res: Results) -> dict:
    rows = []
    for k in MAIN_K:
        cells = (("MB turb 0, n_train 800", res.one(set="MB", k=k, turb=0.0, n_train=800)),
                 ("D u = 0", res.one(set="D", k=k, u=0.0)))
        for name, i in cells:
            lm = _means(res, i)
            fin = {d: res.landscape(i, d, "final") for d in DESIGNS}
            means = {d: lm[d].mean() for d in DESIGNS}
            best = max(means, key=means.get)
            diffs = {d: ci(lm[AI_AUTHORITY] - lm[d]) for d in DESIGNS if d != AI_AUTHORITY}
            fdiffs = {d: ci(fin[AI_AUTHORITY] - fin[d]) for d in DESIGNS if d != AI_AUTHORITY}
            support = best == AI_AUTHORITY and all(v[1] > 0 for v in diffs.values())
            against = any(v[2] < 0 for v in diffs.values())
            closest = max(diffs, key=lambda d: diffs[d][0] * -1)  # strongest rival
            rows.append(_row(k=k, cell=name, best=best, authority=means[AI_AUTHORITY],
                             best_level=means[best], rival=closest,
                             diff=diffs[closest][0], lo=diffs[closest][1],
                             hi=diffs[closest][2], support=support, against=against,
                             final_best=max(DESIGNS, key=lambda d: fin[d].mean()),
                             final_diff_rival=fdiffs[closest][0],
                             **{f"auth_minus_{SHORT[d]}": diffs[d][0] for d in diffs}))
    cells = pd.DataFrame(rows)
    return {"verdict": _verdict(cells.support.sum(), cells.against.sum(), 4), "cells": cells}


def test_p4b(res: Results) -> dict:
    rows = []
    for k in MAIN_K:
        i0 = res.one(set="MB", k=k, turb=0.0, n_train=800)
        i3 = res.one(set="MB", k=k, turb=0.3, n_train=800)
        deg = {d: res.landscape(i0, d) - res.landscape(i3, d) for d in DESIGNS}
        means = {d: deg[d].mean() for d in DESIGNS}
        largest = max(means, key=means.get)
        diffs = {d: ci(deg[AI_AUTHORITY] - deg[d]) for d in DESIGNS if d != AI_AUTHORITY}
        support = largest == AI_AUTHORITY and all(v[1] > 0 for v in diffs.values())
        against = any(v[2] < 0 for v in diffs.values())
        vs_ai = diffs[AI_ONLY]
        rows.append(_row(k=k, largest=largest, authority_deg=means[AI_AUTHORITY],
                         largest_deg=means[largest], ai_only_deg=means[AI_ONLY],
                         human_deg=means[HUMAN_ONLY],
                         auth_minus_ai_only=vs_ai[0], auth_minus_ai_only_lo=vs_ai[1],
                         auth_minus_ai_only_hi=vs_ai[2], support=support, against=against,
                         **{f"deg_{SHORT[d]}": means[d] for d in DESIGNS}))
    cells = pd.DataFrame(rows)
    return {"verdict": _verdict(cells.support.sum(), cells.against.sum(), 2), "cells": cells}


# ---------------------------------------------------------------------- P5

def _p10_cell(res: Results, i: int, rng) -> dict:
    by_firm = {d: res.firms(i, d) for d in DESIGNS}
    return _cluster_bootstrap_p10(by_firm, rng, pairs=[(HUMAN_CONTESTATION, d) for d in DESIGNS
                                                       if d != HUMAN_CONTESTATION])


def test_p5(res: Results, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    rows = []
    for k in MAIN_K:
        i = res.one(set="O", k=k, factor="turb", value=0.3)
        p10 = _p10_cell(res, i, rng)
        vals = {d: p10[d][0] for d in DESIGNS}
        top = max(vals, key=vals.get)
        diffs = {d: p10[(HUMAN_CONTESTATION, d)] for d in DESIGNS if d != HUMAN_CONTESTATION}
        support = top == HUMAN_CONTESTATION and all(v[1] > 0 for v in diffs.values())
        against = any(v[2] < 0 for v in diffs.values())
        # cost to peak performance, at turb = 0
        j = res.one(set="O", k=k, factor="turb", value=0.0)
        lm = _means(res, j)
        others = {d: lm[d].mean() for d in DESIGNS if d != HUMAN_CONTESTATION}
        best = max(others, key=others.get)
        cost = ci(lm[HUMAN_CONTESTATION] - lm[best])
        rows.append(_row(k=k, top_p10=top, contestation_p10=vals[HUMAN_CONTESTATION],
                         top_p10_value=vals[top], human_p10=vals[HUMAN_ONLY],
                         contest_minus_top=diffs.get(top, (0, 0, 0))[0],
                         contest_minus_top_lo=diffs.get(top, (0, 0, 0))[1],
                         contest_minus_top_hi=diffs.get(top, (0, 0, 0))[2],
                         support=support, against=against, cost_vs=best, cost=cost[0],
                         cost_lo=cost[1], cost_hi=cost[2],
                         **{f"p10_{SHORT[d]}": vals[d] for d in DESIGNS}))
    cells = pd.DataFrame(rows)
    verdict = _verdict(cells.support.sum(), cells.against.sum(), 2)
    if verdict == SUPPORTED:
        held = cells[cells.support]
        if not (held.cost_hi < 0).all():
            verdict = "supported without the stated cost"
    # secondary conditions, cell by cell
    sec = []
    for k in MAIN_K:
        idx = [(f"MB turb 0.3, n_train {int(n)}", res.one(set="MB", k=k, turb=0.3, n_train=n))
               for n in O_LEVELS["n_train"] if len(res.select(set="MB", k=k, turb=0.3,
                                                              n_train=n))]
        idx += [(f"D u = {u:g}", res.one(set="D", k=k, u=u)) for u in (0.75, 0.875, 1.0)
                if len(res.select(set="D", k=k, u=u))]
        for name, i in idx:
            p10 = _p10_cell(res, i, rng)
            vals = {d: p10[d][0] for d in DESIGNS}
            top = max(vals, key=vals.get)
            sec.append(_row(k=k, cell=name, top_p10=top, contestation_p10=vals[HUMAN_CONTESTATION],
                            top_p10_value=vals[top],
                            **{f"p10_{SHORT[d]}": vals[d] for d in DESIGNS}))
    return {"verdict": verdict, "cells": cells, "secondary": pd.DataFrame(sec)}


# ---------------------------------------------------------------------- P6

def _average_over(res: Results, idx, designs=DESIGNS) -> dict[str, np.ndarray]:
    return {d: np.mean([res.landscape(i, d) for i in idx], axis=0) for d in designs}


def _p6_on(res: Results, set_name: str) -> pd.DataFrame:
    rows = []
    for k in MAIN_K:
        idx = res.select(set=set_name, k=k).index
        if not len(idx):
            continue
        avg = _average_over(res, idx)
        means = {d: avg[d].mean() for d in DESIGNS}
        best = max(means, key=means.get)
        diffs = {d: ci(avg[AI_ADVISORY] - avg[d]) for d in DESIGNS if d != AI_ADVISORY}
        rival = min(diffs, key=lambda d: diffs[d][0])
        rows.append(_row(set=set_name, k=k, n_settings=len(idx), best=best,
                         advisory=means[AI_ADVISORY], rival=rival, diff=diffs[rival][0],
                         lo=diffs[rival][1], hi=diffs[rival][2],
                         support=best == AI_ADVISORY and all(v[1] > 0 for v in diffs.values()),
                         against=any(v[2] < 0 for v in diffs.values()),
                         **{f"avg_{SHORT[d]}": means[d] for d in DESIGNS}))
    return pd.DataFrame(rows)


def per_setting_winners(res: Results, set_name: str, designs=DESIGNS,
                        focus: str = AI_ADVISORY) -> pd.DataFrame:
    rows = []
    for i, cond in res.select(set=set_name).iterrows():
        lm = _means(res, i, designs)
        means = {d: lm[d].mean() for d in designs}
        order = sorted(means, key=means.get, reverse=True)
        best, second = order[0], order[1]
        gap = ci(lm[best] - lm[second])
        others = {d: means[d] for d in designs if d != focus}
        best_other = max(others, key=others.get)
        f_gap = ci(lm[focus] - lm[best_other])
        rows.append(_row(k=cond.k, label=cond.label, sigma_h=cond.sigma_h, budget=cond.budget,
                         n_train=cond.n_train, turb=cond.turb, winner=best, runner_up=second,
                         margin=gap[0], margin_lo=gap[1], margin_hi=gap[2],
                         distinguishable=gap[1] > 0, focus_best=best == focus,
                         focus_minus_best_other=f_gap[0],
                         focus_sig_worse=f_gap[2] < 0,
                         **{f"lvl_{SHORT[d]}": means[d] for d in designs}))
    return pd.DataFrame(rows)


def test_p6(res: Results) -> dict:
    cells = _p6_on(res, "L")
    settings = per_setting_winners(res, "L")
    share = settings.groupby("k").agg(advisory_best=("focus_best", "mean"),
                                      advisory_sig_worse=("focus_sig_worse", "mean"))
    checks = pd.concat([_p6_on(res, s) for s in ("D", "O")], ignore_index=True)
    return {"verdict": _verdict(cells.support.sum(), cells.against.sum(), 2), "cells": cells,
            "settings": settings, "share": share.reset_index(), "checks": checks,
            "losses": settings[settings.focus_sig_worse]}


# ---------------------------------------------------------------------- P7

def _gap_matrix(res: Results, idx, mask=None) -> tuple[np.ndarray, list]:
    """Per-landscape synergy gap of the best hybrid in each condition of idx,
    with the best hybrid and better single agent chosen by the cell means of
    the landscapes in mask. Returns (len(idx), n_masked) and the choices."""
    out, choices = [], []
    for i in idx:
        lm = _means(res, i)
        if mask is not None:
            lm = {d: v[mask] for d, v in lm.items()}
        h = max(HYBRID_DESIGNS, key=lambda d: lm[d].mean())
        s = max((HUMAN_ONLY, AI_ONLY), key=lambda d: lm[d].mean())
        out.append(lm[h] - lm[s])
        choices.append((h, s))
    return np.array(out), choices


def best_hybrid_gap(res: Results, i: int, gap: str = "synergy", n_boot: int = 2000,
                    rng=None) -> tuple[float, float, float, str]:
    """Gap of the best hybrid with a bootstrap CI that redoes the choice of
    hybrid (and, for synergy, of the better single agent) in each resample."""
    rng = rng or np.random.default_rng(0)
    lm = _means(res, i)
    hyb = np.stack([lm[d] for d in HYBRID_DESIGNS], axis=1)
    single = np.stack([lm[HUMAN_ONLY], lm[AI_ONLY]], axis=1)
    b = int(hyb.mean(axis=0).argmax())
    idx = rng.integers(len(hyb), size=(n_boot, len(hyb)))
    bh, bs = hyb[idx].mean(axis=1).max(axis=1), single[idx].mean(axis=1)
    if gap == "synergy":
        point = hyb[:, b].mean() - single.mean(axis=0).max()
        boot = bh - bs.max(axis=1)
    else:
        point = hyb[:, b].mean() - single[:, 0].mean()
        boot = bh - bs[:, 0]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(point), float(lo), float(hi), HYBRID_DESIGNS[b]


def test_p7(res: Results, seed: int, k_values=(0, 2, 4, 6, 8)) -> dict:
    rng = np.random.default_rng(seed)
    curve, shape = [], []
    for k in k_values:
        cond = res.select(set="D", k=k)
        if not len(cond):
            continue
        cond = cond.sort_values("u")
        idx, us = list(cond.index), cond.u.to_numpy()
        for i, u in zip(idx, us):
            syn = best_hybrid_gap(res, i, "synergy", rng=rng)
            aug = best_hybrid_gap(res, i, "augmentation", rng=rng)
            lm = _means(res, i, ALL_DESIGNS)
            curve.append(_row(k=k, u=u, best_hybrid=syn[3], synergy=syn[0], synergy_lo=syn[1],
                              synergy_hi=syn[2], augmentation=aug[0], augmentation_lo=aug[1],
                              augmentation_hi=aug[2],
                              **{f"lvl_{SHORT[d]}": lm[d].mean() for d in ALL_DESIGNS}))
        if len(us) < 9 or k not in MAIN_K:
            continue
        n_land = res.level.shape[2]
        even = np.arange(n_land) % 2 == 0
        g_even, _ = _gap_matrix(res, idx, even)
        g_odd, _ = _gap_matrix(res, idx, ~even)
        interior = np.arange(1, len(us) - 1)
        star = int(interior[g_even.mean(axis=1)[interior].argmax()])
        d0, d1 = ci(g_odd[star] - g_odd[0]), ci(g_odd[star] - g_odd[-1])
        odd_max = int(g_odd.mean(axis=1).argmax())
        support = d0[1] > 0 and d1[1] > 0
        against = odd_max in (0, len(us) - 1) or (d0[1] <= 0 and d1[1] <= 0)
        # secondary: quadratic fit on the full sample, landscape bootstrap
        g_full, _ = _gap_matrix(res, idx)
        X = np.column_stack([np.ones_like(us), us, us ** 2])
        coef = np.linalg.lstsq(X, g_full.mean(axis=1), rcond=None)[0]
        boot_idx = rng.integers(n_land, size=(2000, n_land))
        bc = np.linalg.lstsq(X, g_full[:, boot_idx].mean(axis=2), rcond=None)[0]  # (3, B)
        vertex = -bc[1] / (2 * bc[2])
        shape.append(_row(k=k, u_star=us[star], gap_star_minus_u0=d0[0], lo0=d0[1], hi0=d0[2],
                          gap_star_minus_u1=d1[0], lo1=d1[1], hi1=d1[2],
                          odd_max_u=us[odd_max], support=support, against=against,
                          quad=coef[2], quad_lo=np.percentile(bc[2], 2.5),
                          quad_hi=np.percentile(bc[2], 97.5),
                          share_peak_inside=float(((bc[2] < 0) & (vertex > 0)
                                                   & (vertex < 1)).mean())))
    shape = pd.DataFrame(shape)
    verdict = _verdict(shape.support.sum(), shape.against.sum(), 2) if len(shape) else None
    return {"verdict": verdict, "shape": shape, "curve": pd.DataFrame(curve)}


def p7_mechanism(res: Results) -> dict:
    rows = []
    for k in MAIN_K:
        cells = res.select(set="MA", k=k)
        if not len(cells):
            continue
        g, _ = _gap_matrix(res, cells.index)
        cell_means = pd.Series(g.mean(axis=1), index=cells.index)
        pick = lambda s, n: list(cells.index).index(  # noqa: E731
            res.one(set="MA", k=k, sigma_h=s, n_train=n))
        corner, a, b = pick(0.12, 100), pick(0.12, 800), pick(0.02, 100)
        diff = ci(g[corner] - 0.5 * (g[a] + g[b]))
        rows.append(_row(k=k, corner_gap=g[corner].mean(), noisy_human_good_ai=g[a].mean(),
                         good_human_poor_ai=g[b].mean(), both_good=g[pick(0.02, 800)].mean(),
                         corner_minus_adjacent=diff[0], lo=diff[1], hi=diff[2],
                         corner_is_min=int(cell_means.values.argmin()) == corner))
    channels = []
    for k in MAIN_K:
        for factor in O_LEVELS:
            cells = res.select(set="O", k=k, factor=factor).sort_values("step")
            if not len(cells):
                continue
            g, _ = _gap_matrix(res, cells.index)
            end = ci(g[-1] - g[0])
            peak = int(g.mean(axis=1).argmax())
            channels.append(_row(k=k, factor=factor, **{f"step{s}": g[s].mean()
                                                        for s in range(len(g))},
                                 bad_minus_good=end[0], lo=end[1], hi=end[2], peak_step=peak))
    return {"corner": pd.DataFrame(rows), "channels": pd.DataFrame(channels)}


# ------------------------------------------------- breadth and information

def split_table(res: Results, k_values=SPLIT_K, u_values=SPLIT_U) -> pd.DataFrame:
    rows = []
    for k in k_values:
        for u in u_values:
            sel = res.select(set="D", k=k, u=u)
            if not len(sel):
                continue
            lm = _means(res, int(sel.index[0]), ALL_DESIGNS)
            info = lm[AI_ADVISORY] - lm[RANDOM_ADVISORY]
            breadth = lm[RANDOM_ADVISORY] - lm[HUMAN_ONLY]
            row = _row(k=k, u=u, **{SHORT[d]: lm[d].mean() for d in
                                    (HUMAN_ONLY, AI_ADVISORY, SHORT_AI_ADVISORY,
                                     RANDOM_ADVISORY)})
            for name, x in (("information", info), ("breadth", breadth),
                            ("reach", lm[AI_ADVISORY] - lm[SHORT_AI_ADVISORY]),
                            ("info_minus_breadth", info - breadth)):
                m, lo, hi = ci(x)
                row.update({name: m, f"{name}_lo": lo, f"{name}_hi": hi})
            rows.append(row)
    return pd.DataFrame(rows)


def prototype_checks(split: pd.DataFrame) -> pd.DataFrame:
    """C1-C3 of Amendment 1 on one seed's split table."""
    low = split[split.k.isin([2, 4])]
    c1 = int((low.info_minus_breadth_lo > 0).sum())
    k8 = split[(split.k == 8) & (split.u == 0)]
    c2 = bool(len(k8)) and bool((k8.breadth_lo > 0).all() and (k8.information_lo <= 0).all())
    c3_cells = split[(split.k.isin([6, 8])) & (split.u == 1)]
    c3 = bool(len(c3_cells) == 2 and (c3_cells.information_hi < 0).all())
    return pd.DataFrame([
        _row(check="C1", holds=c1 >= 8, detail=f"{c1} of {len(low)} cells: information > breadth"),
        _row(check="C2", holds=c2, detail="K=8, u=0: breadth > 0 and information not > 0"),
        _row(check="C3", holds=c3, detail="K=6 and K=8 at u=1: information < 0 (CI)"
             + "".join(f"; K={r.k}: {r.information:+.4f} [{r.information_lo:+.4f}, "
                       f"{r.information_hi:+.4f}]" for r in c3_cells.itertuples())),
    ])


# --------------------------------------------------------- map and country

def decision_map(res: Results) -> pd.DataFrame:
    return per_setting_winners(res, "MA").assign(
        sigma_h=lambda f: f.sigma_h.round(3))


def country_range(res: Results) -> dict:
    rows = []
    settings = per_setting_winners(res, "LC")
    for subset, keep in (("all 40", None), ("B >= 2", 2)):
        for k in MAIN_K:
            sel = res.select(set="LC", k=k)
            if keep:
                sel = sel[sel.budget >= keep]
            avg = _average_over(res, sel.index, ALL_DESIGNS)
            means = {d: avg[d].mean() for d in DESIGNS}
            order = sorted(means, key=means.get, reverse=True)
            gap = ci(avg[order[0]] - avg[order[1]])
            s = settings[(settings.k == k) & (settings.budget >= (keep or 1))]
            wins = s.winner.value_counts(normalize=True)
            rows.append(_row(subset=subset, k=k, n_settings=len(sel), winner=order[0],
                             runner_up=order[1], margin=gap[0], lo=gap[1], hi=gap[2],
                             distinguishable=gap[1] > 0,
                             wins=", ".join(f"{SHORT[d]} {v:.0%}" for d, v in wins.items()),
                             **{f"avg_{SHORT[d]}": avg[d].mean() for d in ALL_DESIGNS}))
    return {"summary": pd.DataFrame(rows), "settings": settings}


def one_factor(res: Results, set_name: str = "OB") -> pd.DataFrame:
    rows = []
    for i, cond in res.select(set=set_name).iterrows():
        lm = _means(res, i, ALL_DESIGNS)
        syn = best_hybrid_gap(res, i, "synergy")
        info = ci(lm[AI_ADVISORY] - lm[RANDOM_ADVISORY])
        breadth = ci(lm[RANDOM_ADVISORY] - lm[HUMAN_ONLY])
        means = {d: lm[d].mean() for d in DESIGNS}
        rows.append(_row(set=set_name, k=cond.k, factor=cond.factor, step=cond.step,
                         value=cond.value, winner=max(means, key=means.get),
                         best_hybrid=syn[3], synergy=syn[0], synergy_lo=syn[1],
                         synergy_hi=syn[2], information=info[0], information_lo=info[1],
                         information_hi=info[2], breadth=breadth[0], breadth_lo=breadth[1],
                         breadth_hi=breadth[2],
                         **{f"lvl_{SHORT[d]}": lm[d].mean() for d in ALL_DESIGNS}))
    return pd.DataFrame(rows)


# --------------------------------------------------------------- robustness

def verdicts(res: Results, seed: int) -> dict:
    out = {"P4a": test_p4a(res), "P4b": test_p4b(res), "P5": test_p5(res, seed),
           "P6": test_p6(res), "P7": test_p7(res, seed, k_values=MAIN_K)}
    split = split_table(res)
    out["split"] = split
    out["checks"] = prototype_checks(split)
    return out


def robustness_results(name: str, main: Results, seed: int = SEED_MAIN) -> Results:
    """The robustness run `name`. Flag runs re-ran only authority; their
    other designs are taken from the main run's matching conditions."""
    rob = load_results(f"robust_{name}", seed)
    if rob.designs == tuple(ALL_DESIGNS):
        return rob
    key = ["set", "k", "label"]
    m = main.conditions.reset_index(drop=True)
    pos = {tuple(r): i for i, r in enumerate(m[key].itertuples(index=False))}
    rows = [pos[tuple(r)] for r in rob.conditions[key].itertuples(index=False)]
    base = Results(rob.conditions, main.designs, main.level[rows], main.final[rows],
                   main.proposal_rate[rows])
    return base.with_design(rob, AI_AUTHORITY)


def robustness_table(main: Results, seed: int = SEED_MAIN,
                     names=tuple(ROBUSTNESS)) -> pd.DataFrame:
    rows = []
    for name in names:
        res = robustness_results(name, main, seed)
        v = verdicts(res, seed)
        checks = dict(zip(v["checks"].check, v["checks"].holds))
        split = v["split"]
        rows.append(_row(variant=name, P4a=v["P4a"]["verdict"], P4b=v["P4b"]["verdict"],
                         P5=v["P5"]["verdict"], P6=v["P6"]["verdict"], P7=v["P7"]["verdict"],
                         C1=checks["C1"], C2=checks["C2"], C3=checks["C3"],
                         p6_best=", ".join(f"K{r.k}:{SHORT[r.best]}"
                                           for r in v["P6"]["cells"].itertuples()),
                         info_k2_u05=_cell(split, 2, 0.5, "information"),
                         info_k6_u1=_cell(split, 6, 1.0, "information"),
                         info_k8_u1=_cell(split, 8, 1.0, "information"),
                         breadth_k8_u0=_cell(split, 8, 0.0, "breadth")))
    return pd.DataFrame(rows)


def _cell(split: pd.DataFrame, k, u, col):
    r = split[(split.k == k) & np.isclose(split.u, u)]
    return float(r[col].iloc[0]) if len(r) else np.nan


__all__ = ["load_main", "verdicts", "robustness_table", "split_table", "decision_map",
           "country_range", "one_factor", "p7_mechanism", "test_p4a", "test_p4b", "test_p5",
           "test_p6", "test_p7", "U_GRID"]
