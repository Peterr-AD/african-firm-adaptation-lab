"""Option supply and countries, analysis (plan Amendment 3, section 12): predictions S1-S3, the
AI's silent share and the supply share (Part A), the country table and the
channel decomposition (Part C), and the sensitivity verdicts (Part D).

The landscape is the unit of analysis; mean differences use paired 95% t
intervals across landscapes. A lead below 0.005 is called small.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.data.calibration import CHANNELS
from src.simulation.hybrid_coupling import (
    AI_ADVISORY, ALWAYS_ON_DESIGNS, DESIGNS, HUMAN_CONTESTATION, HYBRID_VOTING,
    RANKED_SINGLE, SHORTLIST_ALWAYS, SHORTLIST_STOPS)
from src.simulation.decision_rights_experiments import SPLIT_K, SPLIT_U, Results
from src.simulation.run_experiments import _mean_ci

SMALL = 0.005
SUPPORTED, PARTLY, AGAINST, NOT_SUPPORTED = (
    "supported", "partly supported", "counts against", "not supported")
SHORT = {"human_only": "HUM", "ai_only": "AI", "ai_advisory": "ADV", "ai_authority": "AUT",
         "human_contestation": "CON", "hybrid_voting": "VOT", "random_advisory": "RND",
         "short_ai_advisory": "SHT", "shortlist_stops": "SL-STOP",
         "shortlist_always": "SL-ON", "ranked_single": "RS-ON"}
AI_PROPOSING = ("ai_only", "ai_advisory", "ai_authority", "human_contestation",
                "hybrid_voting", "short_ai_advisory", "shortlist_stops",
                "shortlist_always", "ranked_single")


def ci(x) -> tuple[float, float, float]:
    return _mean_ci(np.asarray(x, dtype=float))


def _fmt(m, lo, hi, digits=3) -> str:
    return f"{m:+.{digits}f} ({lo:+.{digits}f}, {hi:+.{digits}f})"


# ------------------------------------------------------------------ Part A

def _cell(res: Results, k: int, u: float) -> int:
    return res.one(set="D", k=k, u=float(u))


def supply_table(res: Results) -> pd.DataFrame:
    """Every split cell and design: mean level and the AI's silent share
    (periods 21-60; NaN for designs that never use AI proposals)."""
    rows = []
    for k in SPLIT_K:
        for u in SPLIT_U:
            i = _cell(res, k, u)
            for j, d in enumerate(res.designs):
                silent = float(res.silent[i, j].mean()) if d in AI_PROPOSING else np.nan
                rows.append(dict(k=k, u=u, design=d, level=float(res.landscape(i, d).mean()),
                                 silent=silent))
    return pd.DataFrame(rows)


def test_s1(res: Results) -> dict:
    rows, holds, against = [], {}, False
    for k in (4, 6):
        n_pos = n_neg = 0
        for u in SPLIT_U:
            i = _cell(res, k, u)
            m, lo, hi = ci(res.landscape(i, SHORTLIST_ALWAYS) - res.landscape(i, SHORTLIST_STOPS))
            n_pos += lo > 0
            n_neg += hi < 0
            rows.append(dict(k=k, u=u, diff=m, lo=lo, hi=hi))
        holds[k] = n_pos >= 3
        against |= n_neg >= 3
        rows.append(dict(k=k, u="cells CI>0", diff=n_pos, lo=np.nan, hi=np.nan))
    if all(holds.values()):
        verdict = SUPPORTED
    elif against:
        verdict = AGAINST
    elif any(holds.values()):
        verdict = PARTLY
    else:
        verdict = NOT_SUPPORTED
    return dict(verdict=verdict, table=pd.DataFrame(rows), holds=holds)


def _dial_average(res: Results, k: int, design: str) -> np.ndarray:
    return np.mean([res.landscape(_cell(res, k, u), design) for u in SPLIT_U], axis=0)


def test_s2(res: Results, k: int = 4) -> dict:
    adv = _dial_average(res, k, AI_ADVISORY)
    on = {d: _dial_average(res, k, d) for d in ALWAYS_ON_DESIGNS}
    better = max(on, key=lambda d: on[d].mean())
    m, lo, hi = ci(adv - on[better])
    if -0.010 < lo and hi < 0.010:
        verdict = SUPPORTED
    elif lo >= 0.010 or hi <= -0.010:
        verdict = "fails"
    else:
        verdict = "not distinguished"
    return dict(verdict=verdict, better=better, diff=m, lo=lo, hi=hi,
                advisory=float(adv.mean()), always_on={d: float(v.mean()) for d, v in on.items()})


def test_s3(res: Results, k: int = 6, u_values=(0.0, 0.25)) -> dict:
    rows, n_pos, against = [], 0, False
    for u in u_values:
        i = _cell(res, k, u)
        for d in ALWAYS_ON_DESIGNS:
            m, lo, hi = ci(res.landscape(i, AI_ADVISORY) - res.landscape(i, d))
            n_pos += lo > 0
            against |= hi < 0
            rows.append(dict(u=u, versus=d, diff=m, lo=lo, hi=hi, small=abs(m) < SMALL))
    verdict = SUPPORTED if n_pos == 4 else AGAINST if against else NOT_SUPPORTED
    return dict(verdict=verdict, table=pd.DataFrame(rows))


def supply_share(res: Results) -> pd.DataFrame:
    rows = []
    for k in SPLIT_K:
        for u in SPLIT_U:
            i = _cell(res, k, u)
            mean = {d: res.landscape(i, d).mean() for d in res.designs}
            better = max(ALWAYS_ON_DESIGNS, key=lambda d: mean[d])
            gap = mean[AI_ADVISORY] - mean[HUMAN_CONTESTATION]
            share = (mean[better] - mean[HUMAN_CONTESTATION]) / gap if gap >= SMALL else np.nan
            stops = ci(res.landscape(i, SHORTLIST_STOPS) - res.landscape(i, HUMAN_CONTESTATION))
            rows.append(dict(k=k, u=u, advisory_minus_contestation=gap, better_always_on=better,
                             supply_share=share, stops_minus_contestation=stops[0],
                             stops_lo=stops[1], stops_hi=stops[2]))
    return pd.DataFrame(rows)


def l_averages(res: Results, k_values=(2, 4, 6)) -> pd.DataFrame:
    """Set L: each design's average over the 40 settings, and advisory minus
    each always-on design and minus the better of them."""
    rows = []
    for k in k_values:
        idx = res.select(set="L", k=k).index
        avg = {d: np.mean([res.landscape(i, d) for i in idx], axis=0) for d in res.designs}
        better = max(ALWAYS_ON_DESIGNS, key=lambda d: avg[d].mean())
        row = dict(k=k, better_always_on=better,
                   best_registered=max(DESIGNS, key=lambda d: avg[d].mean()),
                   best_overall=max(res.designs, key=lambda d: avg[d].mean()))
        row.update({f"mean_{d}": float(avg[d].mean()) for d in res.designs})
        for name, d in (("vs_shortlist_always", SHORTLIST_ALWAYS),
                        ("vs_ranked_single", RANKED_SINGLE), ("vs_better_always_on", better),
                        ("vs_contestation", HUMAN_CONTESTATION)):
            m, lo, hi = ci(avg[AI_ADVISORY] - avg[d])
            row.update({f"adv_{name}": m, f"adv_{name}_lo": lo, f"adv_{name}_hi": hi})
        rows.append(row)
    return pd.DataFrame(rows)


def own_ideas_claim(s3: dict, l_table: pd.DataFrame) -> str:
    """Plan 12.2: when the text may say the manager must bring their own ideas."""
    ok = {}
    for k in (4, 6):
        r = l_table[l_table.k == k].iloc[0]
        ok[k] = r.adv_vs_better_always_on_lo > 0 and r.adv_vs_better_always_on >= SMALL
    if s3["verdict"] == SUPPORTED and ok[4] and ok[6]:
        return "own ideas needed at K = 4 and 6"
    if s3["verdict"] == SUPPORTED and ok[6]:
        return "own ideas needed at K = 6 only"
    return "not supported: state the result as option supply"


def part_a(res: Results) -> dict:
    s3 = test_s3(res)
    l_table = l_averages(res)
    return dict(S1=test_s1(res), S2=test_s2(res), S3=s3, supply=supply_table(res),
                share=supply_share(res), L=l_table, claim=own_ideas_claim(s3, l_table))


# ------------------------------------------------------------------ Part C

def _best(means: dict, designs=DESIGNS) -> list[str]:
    return sorted(designs, key=lambda d: -means[d])


def country_table(res: Results, seed: int) -> pd.DataFrame:
    rows = []
    for i in res.select(set="C").index:
        c = res.conditions.loc[i]
        land = {d: res.landscape(i, d) for d in res.designs}
        means = {d: float(v.mean()) for d, v in land.items()}
        order = _best(means)
        win, run = order[0], order[1]
        m, lo, hi = ci(land[win] - land[run])
        ties = [d for d in order[1:]
                if means[win] - means[d] < SMALL or ci(land[win] - land[d])[1] <= 0]
        row = dict(seed=seed, country=c["country"], k=int(c["k"]), sigma_h=c["sigma_h"],
                   budget=int(c["budget"]), n_train=int(c["n_train"]),
                   move_cost=c["move_cost"], turb=c["turb"], winner=win, runner_up=run,
                   lead=m, lead_lo=lo, lead_hi=hi, told_apart=lo > 0, small=m < SMALL,
                   tied_with=";".join(ties),
                   vot_minus_adv=means[HYBRID_VOTING] - means[AI_ADVISORY])
        row.update({f"mean_{d}": means[d] for d in res.designs})
        row.update({f"gap_{d}": means[d] - means[win] for d in res.designs})
        row.update({f"silent_{d}": float(res.silent[i, j].mean())
                    for j, d in enumerate(res.designs) if d in AI_PROPOSING})
        rows.append(row)
    return pd.DataFrame(rows)


def channel_table(res: Results, countries: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Plan 12.4: change in voting - advisory, and in the winner's lead over
    advisory, when one channel is set to the eight-country median."""
    rows = []
    conds = res.conditions
    for r in countries.itertuples():
        base = res.one(set="C", k=r.k, country=r.country)
        vg = res.landscape(base, HYBRID_VOTING) - res.landscape(base, AI_ADVISORY)
        lead = res.landscape(base, r.winner) - res.landscape(base, AI_ADVISORY)
        for ch in CHANNELS:
            i = res.one(set="CH", k=r.k, country=r.country, channel=ch)
            vg2 = res.landscape(i, HYBRID_VOTING) - res.landscape(i, AI_ADVISORY)
            lead2 = res.landscape(i, r.winner) - res.landscape(i, AI_ADVISORY)
            m, lo, hi = ci(vg2 - vg)
            ml, lol, hil = ci(lead2 - lead)
            rows.append(dict(seed=seed, country=r.country, k=r.k, winner=r.winner, channel=ch,
                             budget=int(conds.loc[i, "budget"]),
                             vot_minus_adv=float(vg.mean()), vot_minus_adv_moved=float(vg2.mean()),
                             change=m, change_lo=lo, change_hi=hi,
                             winner_lead=float(lead.mean()), winner_lead_change=ml,
                             winner_lead_change_lo=lol, winner_lead_change_hi=hil))
    return pd.DataFrame(rows)


def drivers(channels: pd.DataFrame) -> pd.DataFrame:
    """For each country and K whose winner is not advisory: the channel whose
    replacement reduces the winner's lead over advisory the most."""
    out = []
    for (seed, country, k), g in channels.groupby(["seed", "country", "k"]):
        if g.winner.iloc[0] == AI_ADVISORY:
            continue
        best = g.sort_values("winner_lead_change").iloc[0]
        second = g.sort_values("winner_lead_change").iloc[1]
        out.append(dict(seed=seed, country=country, k=k, winner=best.winner,
                        lead_over_advisory=best.winner_lead, driver=best.channel,
                        lead_change=best.winner_lead_change, second=second.channel,
                        second_change=second.winner_lead_change))
    return pd.DataFrame(out)


# ------------------------------------------------------------------ Part D

def _winner(g: pd.DataFrame, designs) -> tuple[str, float]:
    s = g[g.design.isin(designs)].set_index("design").level.sort_values(ascending=False)
    return s.index[0], float(s.iloc[0] - s.iloc[1])


def sensitivity_table(long: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (country, k), g in long.groupby(["country", "k"]):
        draws = g[g.kind == "magnitudes"]
        wins = [(_winner(d, DESIGNS)) for _, d in draws.groupby("spec")]
        nine = [_winner(d, g.design.unique())[0] for _, d in draws.groupby("spec")]
        n = len(wins)
        row = dict(country=country, k=k, n_draws=n)
        for d in DESIGNS:
            row[f"win_{d}"] = sum(w == d for w, _ in wins) / n if n else np.nan
            row[f"win_clear_{d}"] = sum(w == d and lead >= SMALL for w, lead in wins) / n if n else np.nan
        top = max(DESIGNS, key=lambda d: row[f"win_{d}"])
        share = row[f"win_{top}"]
        row.update(top=top, top_share=share,
                   verdict="stable" if share >= 0.8 else "leaning" if share >= 0.6 else "open",
                   lead_ge_small_share=sum(lead >= SMALL for _, lead in wins) / n if n else np.nan,
                   always_on_best_of_nine=sum(w in ALWAYS_ON_DESIGNS for w in nine) / n if n else np.nan)
        for spec, sub in g[g.kind != "magnitudes"].groupby("spec"):
            w, lead = _winner(sub, DESIGNS)
            row[f"{spec}_winner"], row[f"{spec}_lead"] = w, lead
        rows.append(row)
    out = pd.DataFrame(rows)
    for spec in [c[:-7] for c in out.columns if c.endswith("_winner") and c != "baseline_winner"]:
        out[f"{spec}_matches"] = out[f"{spec}_winner"] == out["baseline_winner"]
    return out
