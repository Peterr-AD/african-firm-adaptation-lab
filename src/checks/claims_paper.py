"""The paper and its two-page summary: every number against its saved table.

"Points" are hundredths of the best possible performance. Seeds: the main one,
and the repeat in square brackets where it differs after rounding.
"""

from __future__ import annotations

import math

import pandas as pd

from src.checks.claims import both, fact, n, one, pick, rendered_findings, table, text

BAR, SET, MEM, AI, ROB, IND, STAB, CHECK, PUB = (
    "thresholds", "all_settings", "memory", "ai_accuracy", "other_settings", "independent_check",
    "country_stability", "threshold_checks", "published_model")
ARCH, RIGHTS, PROFILES, SEARCH, SECOND, ML = ("architectures", "decision_rights", "option_supply", "who_searches",
                            "second_look", "prediction_tools")
SEEDS, MEMORY_SEEDS = (12110, 12111), (13210, 13211)


def p(x: float, digits: int = 1, sign: bool = False) -> str:
    """A share of the best possible performance, in points."""
    return n(100 * x, digits, sign)


def span(row) -> str:
    return f"({p(row['lo'])} to {p(row['hi'])})"


def pts(values, sign: bool = False) -> str:
    return both(*(p(v, 1, sign) for v in values))


# ---------------------------------------------------------- 5.1, second look

def gains() -> pd.DataFrame:
    t = pick(table(BAR, "p1_table"))
    return t.set_index(["sigma", "r", "firm", "seed"])["mean"]


def cells() -> pd.DataFrame:
    """The twelve cases at noise 0.10, both seeds."""
    t = pick(table(BAR, "p1_gains"), sigma=.10, A=(4, 12))
    return t.pivot(index=["r", "seed", "structure", "k", "A"], columns="firm", values="diff")


def table3() -> None:
    g = gains()
    columns = ("simple rule", "tuned bar", "second look", "second look, tuned bar")
    names = {0: "fresh", .5: "half repeated", .8: "mostly repeated"}
    for sigma, r in ((.02, 0), (.05, 0), (.10, 0), (.10, .5), (.10, .8), (.15, 0), (.15, .8)):
        row = [pts([g[sigma, r, c, s] for s in SEEDS], sign=True).replace("+0.0", "0.0") for c in columns]
        text("Paper, Table 3", "| {a:.2f} | {b} | {c:g} | {d} |", BAR, a=sigma, b=names[r], c=r, d=" | ".join(row))


def second_look() -> None:
    where, g, c = "Paper 5.1", gains(), cells()
    main = lambda sigma, r, firm: p(g[sigma, r, firm, SEEDS[0]])                     # noqa: E731
    bar, look, both_ = c["tuned bar"], c["second look"], c["second look, tuned bar"]
    share = 100 * (bar / look)[0.0]
    values = dict(a=n(share.min(), 0), b=n(share.max(), 0))
    text("Paper, abstract", "gives {a}% to {b}% of the gain of a fresh second look (over both seeds), if the firm knows its noise and the "
         "best multiple of it", BAR, **(values if (bar > look)[.8].all() else {"a": "?", "b": "?"}))
    text(where, "At noise 0.10 a suitable threshold adds {a} points on average, and a fresh second look {b} (Table 3). In "
         "the twelve cases the threshold adds between {c} and {d} points over both seeds. That is {e}% to {f}% of what the "
         "fresh second look adds in the same case ({g}% to {h}% on the main seed), if the firm knows its noise and the best "
         "multiple of it.", BAR,
         g=n(share.xs(SEEDS[0], level="seed").min(), 0), h=n(share.xs(SEEDS[0], level="seed").max(), 0),
         a=main(.1, 0, "tuned bar"), b=main(.1, 0, "second look"), c=p(bar.min()), d=p(bar.max()), e=values["a"],
         f=values["b"])
    lead = (bar - look)[.8]
    text(where, "At *r* = 0.8 the second look adds {a} point. The threshold leads it by {b} to {c} points in every one of "
         "the twelve cases, over both seeds", BAR, a=main(.1, .8, "second look"), b=p(lead.min()), c=p(lead.max()))
    extra = (both_ - bar)[0.0]
    text(where, "it adds {a} to {b} points at noise 0.10, over both seeds.", BAR, a=p(extra.min()), b=p(extra.max()))
    x4 = pick(table(BAR, "predictions"), prediction="X4")
    fact(where, "The gain is clear of zero in every case, although the smallest one is below half a point.", BAR,
         (x4["lo"] > 0).all() and extra.min() < .005)
    text(where, "With nearly clean data (0.02) the best threshold is zero, and asking for more costs {a} points.", BAR,
         a=p(-g[.02, 0, "simple rule", SEEDS[0]]))
    text(where, "A second look with nearly clean data costs {a} points", BAR, a=p(-g[.02, 0, "second look", SEEDS[0]]))
    chosen = pick(table(BAR, "p1_chosen"), firm="tuned bar", r=0).groupby("sigma")["bar"].apply(sorted)
    text(where, "At noise 0.05 the best value is {a} or {b}, at 0.10 it is {c} or {d}, and at 0.15 it is {e} or {f}.", BAR,
         **dict(zip("abcdef", [f"{x:g}" for s in (.05, .10, .15) for x in chosen[s]])))
    fact(where, "adding the simple threshold to a fresh second look lowers its gain at every noise level.", BAR,
         all(g[s, 0, "second look, simple rule", x] < g[s, 0, "second look", x]
             for s in (.02, .05, .10, .15) for x in SEEDS))
    six = pick(table(BAR, "p1_gains"), sigma=.10, A=6, r=0, seed=SEEDS[0]).pivot(
        index=["structure", "k"], columns="firm", values="diff")
    six = 100 * six["tuned bar"] / six["second look"]
    text(where, "the shares reported below lie in the same range ({a}% to {b}% on the main seed)", BAR, a=n(six.min(), 0),
         b=n(six.max(), 0) if share.min() <= six.min() and six.max() <= share.max() else "?")
    b = pick(table(BAR, "p1_by_bar"), firm="one look", r=0).set_index(["sigma", "bar", "seed"])["gain"]
    at = lambda sigma, bar, sign=1: pts([sign * b[sigma, bar, x] for x in SEEDS])    # noqa: E731
    text(where, "At noise 0.10 the simple threshold adds {a} points. It adds only {b} if the firm thinks its noise is half as "
         "large, and {c} if it thinks it is twice as large. At noise 0.05 a firm that takes its noise to be twice as large as "
         "it is loses {d} points.", BAR,
         a=at(.10, 1), b=at(.10, .5), c=at(.10, 2), d=at(.05, 2, -1))
    text("Summary", "On average a suitable threshold adds {a} points at noise 0.10, and a fresh second look {b}. A second "
         "look that mostly repeats the first error adds only {c}. A fresh second look on top of the threshold still adds "
         "{d} to {e} points over both seeds", BAR, a=main(.1, 0, "tuned bar"), b=main(.1, 0, "second look"),
         c=main(.1, .8, "second look"), d=p(extra.min()), e=p(extra.max()))


# ---------------------------------------------------------------- 5.2, memory

def memory() -> None:
    where = "Paper 5.2"
    t = pick(table(MEM, "m_table"), window="late", turb=.05)
    t["A"] = t["A"].astype(str)

    def row(version, sigma, attention="all", seed=MEMORY_SEEDS[0]):
        return one(t, version=version, sigma=sigma, A=attention, seed=seed)

    def avg(version, sigma, attention="all", sign=1):
        return pts([sign * row(version, sigma, attention, x)["diff"] for x in MEMORY_SEEDS])

    text(where, "Memory alone adds {a} points at noise 0.10 and {b} at 0.15.", MEM, a=avg("memory", .10),
         b=avg("memory", .15))
    w, o = "bar, with memory", "bar, no memory"
    text(where, "At noise 0.10 it adds {a} points instead of {b}, and at 0.05 it adds {c} instead of {d}. At noise 0.15 it "
         "adds {e} points with memory and {f} without", MEM, a=avg(w, .10), b=avg(o, .10), c=avg(w, .05), d=avg(o, .05),
         e=avg(w, .15), f=avg(o, .15))
    text(where, "can study all twelve single changes in every period, the threshold adds {a} points at noise 0.10", MEM,
         a=avg(w, .10, "12"))
    no, yes = "bar minus second look, no memory", "bar minus second look, with memory"
    flip = lambda r: {"lo": -r["hi"], "hi": -r["lo"]}                                # noqa: E731
    text(where, "by {a} points at noise 0.10 {b} and by {c} at 0.15 {d}", MEM, a=avg(no, .10, sign=-1), b=span(flip(row(no, .10))),
         c=avg(no, .15, sign=-1), d=span(flip(row(no, .15))))
    text(where, "At noise 0.10 the lead is {a} points {b}, which is too close to call by the cutoff of this study. At noise "
         "0.15 it is {c} points {d}", MEM, a=avg(yes, .10) if row(yes, .10)["diff"] < .005 else "?", b=span(row(yes, .10)),
         c=avg(yes, .15), d=span(row(yes, .15)))
    on = "second look on top of the bar, with memory"
    text(where, "A second look on top of the threshold still adds {a} and {b} points.", MEM, a=avg(on, .10), b=avg(on, .15))
    fact("Paper, Figure 4", "The 95% intervals are smaller than the markers.", MEM, max(
        row(f"{a}, {b} memory", s)["hi"] - row(f"{a}, {b} memory", s)["lo"] for a in ("bar", "second look")
        for b in ("no", "with") for s in (.05, .10, .15)) < .002)
    a = pick(table(MEM, "m_alpha"), window="late", turb=.05)
    best = a.groupby(["sigma", "alpha", "seed"])["cells"].sum()
    count = lambda s, share: both(*(str(int(best.get((s, share, x), 0))) for x in MEMORY_SEEDS))  # noqa: E731
    text("Paper 7", "At noise 0.05 the best firm assumed a quarter of the true noise in {a} of 12 cases and half of it in the "
         "other {b}. At 0.10 it assumed a quarter in {c} cases, half in {d} and the true noise in {e}. At 0.15 the true noise "
         "was best in {f} cases and half of it in {g}. Overestimation was never best.", MEM, a=count(.05, .25),
         b=count(.05, .5), c=count(.10, .25), d=count(.10, .5), e=count(.10, 1), f=count(.15, 1),
         g=count(.15, .5) if a["alpha"].max() <= 1 else "?")
    learner = "learner 1"
    text(where, "At noise 0.10 it gains {a} points over one look without memory. Memory alone gains {b}, and memory with a "
         "suitable threshold {c}. At noise 0.15 it gains {d}, against {e} and {f}. Only at noise 0.05 is it clearly behind the "
         "threshold, with {g} against {h} points.", MEM, a=avg(learner, .10), b=avg("memory", .10), c=avg("memory, bar", .10),
         d=avg(learner, .15), e=avg("memory", .15), f=avg("memory, bar", .15), g=avg(learner, .05),
         h=avg("memory, bar", .05))
    fact("Paper, claim 2", "A firm that starts from a sensible prior view of untried options does about as well with no "
         "threshold", MEM,
         all(row(learner, s, seed=x)["diff"] > row("memory, bar", s, seed=x)["diff"] - .005
             for s in (.10, .15) for x in MEMORY_SEEDS))
    first = pick(table(MEM, "m_table"), window="early", turb=.05)
    first = first[first["A"].astype(str) == "all"].set_index(["version", "sigma", "seed"])["diff"]
    lead = lambda v, s, sign: pts([sign * first[v, s, x] for x in MEMORY_SEEDS])     # noqa: E731
    text(where, "In periods 1 to 20 the second look leads the threshold without memory, by {a} points at noise 0.10 and {b} at "
         "0.15. With memory the two are within {c} points at 0.10, and the threshold leads by {d} at 0.15.", MEM,
         a=lead(no, .10, -1), b=lead(no, .15, -1), c=p(max(abs(first[yes, .10, x]) for x in MEMORY_SEEDS)),
         d=lead(yes, .15, 1))
    early = pick(table(MEM, "m_chosen"), firm="one look", sigma=.15, turb=.05).groupby("chosen_on")["bar"].mean()
    fact("Paper 7", "both find that a threshold set as a multiple of the noise pays in the longer run and that a lower one "
         "suits the early periods better", MEM, early["early"] < early["late"])
    second = "second look, with memory"
    text("Summary", "the threshold adds {a} points and the second look {b}, which is too close to call. At noise 0.15 the "
         "threshold is clearly ahead, with {c} against {d} points.", MEM, a=avg(w, .10), b=avg(second, .10),
         c=avg(w, .15), d=avg(second, .15))


# ------------------------------------------------------- 5.3, who searches

def searches() -> None:
    where = "Paper 5.3"
    c = table(BAR, "p2_counts").set_index(["version", "links", "seed"])[["conditions", "head", "units"]].astype(int)
    won = lambda v, k, side: both(*(str(c.loc[(v, k, x), side]) for x in SEEDS))     # noqa: E731
    total = lambda k: c.loc[("tuned", k, SEEDS[0]), "conditions"]                    # noqa: E731
    text(where, "head office beats the units alone in {a} of the {b} conditions with several links to other units, and the "
         "units win {c}. When the units' problems are separate, the units win {d} of {e} conditions and head office {f}. "
         "With exactly one link the result is mixed: the units win {g} of {h} and head office {i}.", BAR,
         a=won("tuned", "many", "head"), b=total("many"), c=won("tuned", "many", "units"), d=won("tuned", "none", "units"),
         e=total("none"), f={"0": "none"}.get(won("tuned", "none", "head"), "?"),
         g=won("tuned", "few", "units"), h=total("few"), i=won("tuned", "few", "head"))
    text(where, "head office wins {a} of the {b} conditions with several links instead of {c}, and {d} of the {e} with one "
         "link instead of {f}.", BAR, a=won("none", "many", "head"), b=total("many"), c=won("tuned", "many", "head"),
         d=won("none", "few", "head"), e=total("few"), f=won("tuned", "few", "head"))
    share = 100 * c.loc[("tuned", "many", SEEDS[0]), "head"] / total("many")
    text(where, "With thresholds the share is {a}%, so the finding fails that rule", BAR,
         a=n(share, 0) if share < 95 else "?")
    q = pick(table(BAR, "p2_cells"), version="tuned")
    even = pick(q, links="many", rho=1, seed=SEEDS[0])
    text(where, "Where they see no more clearly (ρ = 1), head office wins all {a} conditions with several links.", BAR,
         a=len(even) if (even["hi"] < 0).all() else "?")
    m = q[q["seed"] == SEEDS[0]]
    lead = m["mean_M1cap"] - m[["mean_C", "mean_CR", "mean_D", "mean_DR"]].max(axis=1)
    m1 = pick(table(BAR, "p2_best"), best="M1cap").groupby(["version", "seed"])["cells"].sum().astype(int)
    count = lambda v: both(*(str(m1[v, x]) for x in SEEDS))                          # noqa: E731
    text(where, "In the {b} conditions \"units propose\" has the highest average in {a}, against {c} without thresholds. It leads the best "
         "other design by at least half a point in {d} conditions and trails it by as much in {e}", BAR, a=count("tuned"),
         b=len(m), c=count("none"), d=int((lead >= .005).sum()), e=int((lead <= -.005).sum()))
    looks = table(SECOND, "looks").set_index(["design", "sigma"])["total_looks"]
    text(where, "used {a} looks per period at noise 0.05 and {b} at 0.10. Head office alone never used more than {c}, and "
         "units with a second look used {d} and {e}.", SECOND, a=n(looks["M1@1", .05], 1), b=n(looks["M1@1", .10], 1),
         c=n(max(looks["C12", .10], looks["CR12", .15]), 0), d=n(looks["DR@1", .05], 1), e=n(looks["DR@1", .10], 1))
    key = ["seed", "structure", "k", "A", "sigma", "rho"]
    t = pick(table(BAR, "p2_cells"), links="many", sigma=.10)
    base, own = (pick(t, version=v).set_index(key) for v in ("none", "tuned"))
    mean = lambda x: [100 * x.xs(s, level="seed").mean() for s in SEEDS]             # noqa: E731
    screen, rule, together = (mean(x["mean_M1cap" if mix else "mean_D"] - base["mean_D"])
                              for x, mix in ((base, True), (own, False), (own, True)))
    show = lambda v: both(*(n(x, 1) for x in v))                                     # noqa: E731
    on_top = both(*(n(a - b, 1) for a, b in zip(together, rule)))
    text(where, "Letting head office pick among their proposals adds {a} points. A suitable threshold for the units alone "
         "adds {b} points, about {c}% as much. Both together add {d} points.", BAR, a=show(screen), b=show(rule),
         c=both(*(n(100 * a / b, 0) for a, b in zip(rule, screen))), d=show(together))
    text(where, "but head office still adds {a} points on top", BAR, a=on_top)
    text("Summary", "letting head office pick among the units' proposals adds {a} points over units alone. A suitable "
         "threshold for the units alone adds {b} points. Head office still adds {c} points on top of it.", BAR,
         a=show(screen), b=show(rule), c=on_top)


# --------------------------------------------------------- 5.4, manager or AI

def manager_or_ai() -> None:
    """All 800 settings, and the 600 added ones on their own."""
    where, led = "Paper 5.4", ("ai_only", "ai_authority")
    whole, added = {"range": "all 800"}, {"range": "600 added"}
    old = pick(table(ML, "wins"), tool=2, group="all", design=led)
    w = pick(table(SET, "p3_wins"), group="all", **whole)
    again = pick(w, design=led)
    loss = pick(w, version="tuned", seed=SEEDS[0]).set_index("design")["mean_loss"]
    never = old["wins"].sum() == 0 and again["wins"].sum() == 0 and set(again["settings"]) == {800}
    text(where, "was the best of ten designs in {a} of the {b} settings, with or without thresholds.", f"{ML}, {SET}",
         a="none" if never else "?", b=int(old["settings"].iloc[0]))
    m = pick(table(SET, "p3_settings"), version="tuned", seed=SEEDS[0])
    levels = m[[c for c in m if c in {f"mean_{d}" for d in w["design"].unique()}]]
    behind = (levels.max(axis=1) - levels[[f"mean_{d}" for d in led]].max(axis=1)).mean()
    text(where, "With suitable thresholds the better of the two designs was {a} points behind the best design on average.",
         SET, a=p(behind) if p(behind) == p(loss[list(led)].min()) else "?")

    def joint(rows, seed=SEEDS[0], **where_):
        """Joint decision minus advice."""
        r = one(pick(table(SET, "p3_by_noise"), group="all", **rows), seed=seed, **where_)
        return {"diff": -r["diff"], "lo": -r["hi"], "hi": -r["lo"]}
    lows = sorted(table(SET, "p3_by_noise")["noise_low"].unique())
    top = lows[-1]
    get = lambda v, looks, low, seed=SEEDS[0], rows=whole: joint(                    # noqa: E731
        rows, seed, version=v, looks=looks, noise_low=low)
    less = lambda r: f"({p(-r['hi'])} to {p(-r['lo'])})"                             # noqa: E731
    a, b = (get("none", "twice", x) for x in lows[:2])
    c, d = (get("tuned", "twice", x) for x in lows[:2])
    text(where, "by {a} points {b} at noise up to 0.04, with thresholds or without. Between 0.04 and 0.06 it leads by {c} "
         "points {d} without thresholds and by {e} with them.", SET, a=p(-a["diff"]) if p(a["diff"]) == p(c["diff"]) else "?",
         b=less(a), c=p(-b["diff"]), d=less(b), e=p(-d["diff"]))
    none, tuned = get("none", "twice", top), get("tuned", "twice", top)
    text(where, "the joint decision leads by {a} points {b}, if any gain is enough", SET, a=p(none["diff"]), b=span(none))
    fine = f"({p(tuned['lo'], 2)} to {p(tuned['hi'], 2)})"
    text(where, "the lead falls from {a} to {b} points {c}, which is too close to call", SET, a=p(none["diff"], 2),
         b=p(tuned["diff"], 2) if tuned["diff"] < .005 else "?", c=fine)
    text(where, "If nobody checks twice, it falls from {a} to {b} points.", SET, a=p(get("none", "once", top)["diff"]),
         b=p(get("tuned", "once", top)["diff"]))
    fact(where, "With the simple threshold and a second look the difference is below 0.1 points.", SET,
         max(abs(get("simple", "twice", top, x)["diff"]) for x in SEEDS) < .001)
    j = pick(table(SET, "p3_joint"), group="all", looks="twice", noise_low=top, seed=SEEDS[0], **whole)
    r = one(j, joint_version="none", rival="advisory_recheck")
    text(where, "is behind advice with a suitable one, by {a} points {b}.", SET, a=p(-r["diff"]),
         b=less(r))
    r = one(j, joint_version="tuned", rival="human_recheck")
    text(where, "beats a manager without any AI by {a} points {b} at noise above 0.10", SET, a=p(r["diff"]), b=span(r))
    q = table(SET, "p3_changes").set_index(["range", "version", "seed"]).sort_index()
    change = lambda c, rows="all 800": both(*(str(int(q.loc[(rows, "tuned", x), c])) for x in SEEDS))   # noqa: E731
    text(where, "the best of the ten designs is another one in {a} of the 800 settings. In {b} the former best is then at "
         "least half a point behind. Between the two seeds, without thresholds, only {c} change.", SET,
         a=change("best_changes"), b=change("old_best_behind_0.005"),
         c=int(q.loc[("all 800", "none, between the two seeds")]["best_changes"].iloc[0]))
    twice = w[w["design"].str.endswith("_recheck")].groupby(["version", "seed"])["wins"].sum().astype(int)
    text(where, "Designs in which someone checks twice are best in {a} settings instead of {b}.", SET,
         a=both(*(str(twice["tuned", x]) for x in SEEDS)), b=both(*(str(twice["none", x]) for x in SEEDS)))
    count = w.set_index(["design", "version", "seed"])["wins"].astype(int)
    first = lambda d, v: both(*(str(count[d, v, x]) for x in SEEDS))                 # noqa: E731
    text(where, "\"AI lists options\" is best in {a} of the 800 settings, and advice with a single look in {b}. Without "
         "thresholds the list was best in only {c}, and advice in {d}.", SET, a=first("shortlist_always", "tuned"),
         b=first("ai_advisory", "tuned"), c=first("shortlist_always", "none"), d=first("ai_advisory", "none"))
    text(where, "it is {a} points behind the best design of a setting, and the list {b} points.", SET,
         a=p(loss["ai_advisory"]), b=p(loss["shortlist_always"]))
    n600 = [get(v, "twice", top, rows=added)["diff"] for v in ("none", "tuned")]
    six = pick(table(SET, "p3_wins"), group="all", design=led, **added)
    text(where, "In the 600 others alone, the joint decision's lead falls from {a} to {b} points, the best design changes in "
         "{c}, and an AI that decides is again {d} first.", SET, a=p(n600[0]), b=p(n600[1]),
         c=change("best_changes", "600 added"), d="never" if six["wins"].sum() == 0 else "?")
    values = dict(a=p(none["diff"]), b=p(tuned["diff"], 2))
    text("Paper, abstract", "cuts the lead of a joint human-AI decision over AI advice from {a} to {b} points", SET, **values)
    text("Summary", "leads advice by {a} points if any seen gain is enough. With a suitable threshold for both, the lead is "
         "{b} points, too close to call.", SET, **values)


# ------------------------------------------------------- 5.5, 5.6, supply, verdicts

def supply() -> None:
    where = "Paper 5.5"
    a = pick(table(PROFILES), seed=9009, variant="main").drop_duplicates("item").set_index("item")
    us = ("0.0", "0.25", "0.5", "0.75", "1.0")
    silent = [100 * a.loc[f"silent K=4 u={u} human_contestation", "value"] for u in us]
    text(where, "this happened in {a}% of the periods in good conditions and in {b}% in the hardest ones", PROFILES,
         a=n(silent[0], 0), b=n(silent[-1], 0))
    gain = {k: [100 * a.loc[f"S1 K={k} u={u}", "value"] for u in us] for k in (4, 6)}
    text(where, "performance rises by {a} to {b} points at *K* = 4 and by {c} to {d} points at *K* = 6", PROFILES,
         **dict(zip("abcd", [n(f(gain[k]), 1) for k in (4, 6) for f in (min, max)])))


def verdicts() -> None:
    where = "Paper, Table 5"
    q = table(SEARCH, "p3")
    count = [int(pick(q, seed=x)["m4_dominates"].sum()) for x in (9109, 9110)]
    text(where, "They did in {a} of {b} conditions", SEARCH, a=both(*map(str, count)), b=len(q) // 2)
    m = pick(table(RIGHTS), variant="main", seed=8010)
    lead = [one(m, section="P6", k=k, item="advisory - VOT (strongest rival)")["value"] for k in (4, 6)]
    text(where, "{a} points at *K* = 4 and {b} at *K* = 6. At *K* = 2 the joint decision leads by {c}", RIGHTS,
         a=p(lead[0]), b=p(lead[1]), c=p(-pick(m, section="P6", k=2)["value"].min()))
    fact(where, "Best in none of six settings", RIGHTS, (pick(m, section="P4a")["value"] < 0).sum() == 6)
    held = pd.concat([table(BAR, "verdicts")["supported"], table(MEM, "m_verdicts")["supported"],
                      table(SEARCH, "predictions")["supported"], table(SECOND, "predictions")["supported"]])
    fact("Paper, Table 6", "| X1 to X4 |", f"{BAR}, {MEM}, {SEARCH}, {SECOND}", (held.astype(str) == "True").all())


# -------------------------------------------------------- 6, do the results hold

def published() -> None:
    t = table(PUB).set_index(["alpha", "form"])
    forms = ("one", "hierarchy", "polyarchy")
    names = {str(a): a for a in t.index.get_level_values("alpha").unique()}
    for alpha in ("1", "3", "10", "perfect"):
        key = names[alpha]
        row = [f"{t.loc[(key, f), 'mean']:.3f} / {t.loc[(key, f), 'paper_figure_8']:.2f}" for f in forms]
        text("Paper, Table 7", "| {a} | {b} | {c} |", PUB, a=alpha, b=" | ".join(row),
             c=n(t.loc[(key, "two_looks_paid"), "minus_one_look"], 3, True))
    gap = (t["mean"] - t["paper_figure_8"]).dropna().abs()
    text("Paper 6.1", "they differ from the published figure by {a} on average and by up to {b}", PUB,
         a=n(gap.mean(), 2), b=n(gap.max(), 2))


def hold() -> None:
    t = pick(table(ROB), finding=("1a", "1b", "2"))
    t = t[t["change"] != "reference"]
    t = t[t["has_direction"].astype(str) == "True"]
    text("Paper 6.2", "The direction held in {a} of the {b} comparisons under changed settings, both seeds counted.", ROB,
         a=int((t["keeps"].astype(str) == "True").sum()), b=len(t))
    dial = table(AI, "dial")
    ahead = dial[dial["ai_minus_rest"] > 0]
    own = table(AI, "learning_ai_errors")
    own = own[own["ai"] != "better AI"]["near_sd"]
    text("Paper 6.3", "came first only if the error was {a} or less, and then by less than {b} points. The learning AI has "
         "errors of {c} to {d} on the same scale.", AI, a=n(ahead["s"].max(), 2),
         b=n(math.floor(1000 * ahead["ai_minus_rest"].max() + 1) / 10, 1), c=n(own.min(), 2), d=n(own.max(), 2))
    b = table(AI, "better_ai")
    won = b.groupby(["k", "turb", "manager_noise"])["ai_minus_rest"].min()
    behind = -100 * b[b["k"] > 2]["ai_minus_rest"]
    text("Paper 6.3", "It came first in {a} of {b} settings, all with *K* = 2, by less than 0.1 points. With *K* of 4 and 6 "
         "it was {c} to {d} points behind, over both seeds.", AI,
         a=int((won > 0).sum()) if set(won[won > 0].index.get_level_values("k")) == {2}
         and b["ai_minus_rest"].max() < .001 else "?", b=len(won), c=n(behind.min(), 1), d=n(behind.max(), 1))
    i = pick(table(IND), reading="as read")
    text("Paper 6.4", "In all {a} conditions compared, the two versions agree. The largest difference is {b} points.", IND,
         a={12: "twelve"}[len(i)] if (i["z"].abs() < 2).all() else "?", b=p(i["difference"].abs().max(), 2))
    c = table(CHECK, "ca_changes").set_index(["r", "version"])
    text("Paper 6.5", "the best of the ten designs changed in {a} of the 24 with a fresh second look, and in {b} when the "
         "second look mostly repeated the first error. Without thresholds, only {c} of the 24 differed between two seeds.",
         CHECK, a=int(c.loc[(0, "tuned"), "changed"]), b=int(c.loc[(.8, "tuned"), "changed"]),
         c=int(c.loc[[(0, "none"), (.8, "none")], "differs_between_seeds"].max()))
    s = pick(table(STAB), level="design", r=0)
    text("Paper 6.5", "Without thresholds, {a} of {b} were stable over 100 such draws.", STAB,
         a=int((s["verdict"] == "stable").sum()), b=len(s))
    text("Paper 3.2", "has a standard deviation of about {a}", "calculated: 12 uniform draws averaged",
         a=n(1 / math.sqrt(12 * 12), 3))


def short_findings() -> None:
    for i, sentence in enumerate(rendered_findings().strip().splitlines()[4:8], 1):
        fact(f"Summary, finding {i}", f"{i}. {sentence}", "the dashboard's short findings", True)


CLAIM_SETS = (table3, second_look, memory, searches, manager_or_ai, supply, verdicts, published, hold, short_findings)
