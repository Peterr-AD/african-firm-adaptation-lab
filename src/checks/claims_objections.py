"""Three objections (B1 to B3), all 800 human-AI settings and the
first eleven predictions made without a prototype, in the paper, its summary and the technical report."""

from __future__ import annotations

import pandas as pd

from src.checks.claims import both, fact, n, one, pick, table, text

NEW, SET, BAR = "objections", "all_settings", "thresholds"
SEEDS, SETTING_SEEDS = (14110, 14111), (12110, 12111)
NOISE = (.02, .05, .10, .15)
OWN, HURT, KNOWN, SIMPLE, LOOK = ("tests its own data", "learns from disappointment", "tuned bar",
                                  "simple rule", "second look")
REPORT = "Report 4, three objections"


def p(x: float, digits: int = 1, sign: bool = False) -> str:
    return n(100 * x, digits, sign)


def pts(values, sign: bool = False) -> str:
    return both(*(p(v, 1, sign) for v in values))


def b1(window: str = "late") -> pd.Series:
    return pick(table(NEW, "b1_table"), window=window).set_index(["sigma", "firm", "seed"])["diff"]


def b1_shares(firm: str) -> pd.Series:
    """Per case and seed at noise 0.10: % of the gain of a fresh second look."""
    t = pick(table(NEW, "b1_cells"), window="late", sigma=.10)
    t["A"] = t["A"].astype(str)
    t = t.pivot(index=["seed", "structure", "k", "A"], columns="firm", values="diff")
    return 100 * t[firm] / t[LOOK]


def own_threshold() -> None:
    where, g, early = "Paper 5.1", b1(), b1("early")
    avg = lambda s, f, sign=1, plus=False: pts([sign * g[s, f, x] for x in SEEDS], plus)     # noqa: E731
    for s in NOISE:
        row = [avg(s, f, plus=True).replace("+0.0", "0.0") for f in (HURT, OWN, SIMPLE, KNOWN, LOOK)]
        text("Paper, Table 4", "| {a:.2f} | {b} |", NEW, a=s, b=" | ".join(row))
        text(REPORT, "| {a:.2f} | {b} |", NEW, a=s, b=" | ".join(row).replace("| 0.0", "| +0.0"))
    ratio = lambda f, by: both(*(n(100 * g[.10, f, x] / g[.10, by, x], 0) + "%" for x in SEEDS))  # noqa: E731
    text(where, "At noise 0.10 the firm that tests its own data gains {a} points. That is about {b} of what a fresh second "
         "look adds, and {c} of what the suitable threshold adds. The firm that learns from disappointment gains {d} "
         "points, about {e} of the second look's gain.", NEW, a=avg(.10, OWN), b=ratio(OWN, LOOK), c=ratio(OWN, KNOWN),
         d=avg(.10, HURT), e=ratio(HURT, LOOK))
    text(REPORT, "At noise 0.10 the firm that tests its own data gets {a} of the gain of a fresh second look, and the one "
         "that learns from disappointment {b}.", NEW, a=ratio(OWN, LOOK), b=ratio(HURT, LOOK))
    text("Report 8, three objections", "a firm that first measures its noise gets {a} of what a fresh second look gives, "
         "and one that learns from its disappointments {b}.", NEW, a=ratio(OWN, LOOK), b=ratio(HURT, LOOK))
    text("Paper, claim 1", "gets less: {a} to {b} of the gain of a fresh second look at a noise of 0.10.", NEW,
         a=ratio(HURT, LOOK).split(" ")[0], b=ratio(OWN, LOOK))
    text("Paper, abstract", "A firm that first has to measure its noise gets about {a}.", NEW, a=ratio(OWN, LOOK))
    text("Summary", "gain less at this noise, {a} and {b} of what a fresh second look adds.", NEW, a=ratio(OWN, LOOK),
         b=ratio(HURT, LOOK).split(" ")[0])
    lost = sorted(p(-g[.02, f, x]) for f in (OWN, HURT) for x in SEEDS)
    text(where, "With nearly clean data both lose {a} to {b} points, about as much as a second look does.", NEW, a=lost[0],
         b=lost[-1] if g[.02, LOOK, SEEDS[0]] < -.007 else "?")
    fact(where, "At noise 0.05 the firm that learns from disappointment gains almost nothing. At 0.15 it is slightly ahead "
         "of the firm that tests its data.", NEW, all(0 < g[.05, HURT, x] < .002 and 0 < g[.15, HURT, x] - g[.15, OWN, x] < .005
                                                      for x in SEEDS))
    own, hurt, known = (b1_shares(f) for f in (OWN, HURT, KNOWN))
    span = lambda v: f"{v.min():.0f}% to {v.max():.0f}%"                                     # noqa: E731
    text(where, "the firm that tests its own data gets between {a} and {b} of the second look's gain over both seeds, and on "
         "average least when head office can study all twelve options.", NEW, a=f"{own.min():.0f}%",
         b=f"{own.max():.0f}%" if own.groupby("A").mean().idxmin() == "12" else "?")
    text(where, "The suitable threshold gives {a} of the fresh second look's gain here, over both seeds.", NEW, a=span(known))
    text(REPORT, "Per cell and over both seeds this is {a} and {b}. The tuned bar gets {c} in these runs. No cell has "
         "either firm ahead of the fresh second look.", NEW, a=span(own), b=span(hurt),
         c=span(known) if max(own.max(), hurt.max()) < 100 else "?")
    behind = lambda f: pts([g[.10, LOOK, x] - g[.10, f, x] for x in SEEDS])                  # noqa: E731
    text(where, "A fresh second look leads the suitable threshold by {a} points at noise 0.10, the firm that tests its own "
         "data by {b}, and the firm that learns from disappointment by {c}.", NEW, a=behind(KNOWN), b=behind(OWN),
         c=behind(HURT))
    e = [pts([early[.10, f, x] for x in SEEDS]) for f in (HURT, OWN, LOOK)]
    text(where, "In periods 1 to 20 the firm that learns from disappointment gains only {a} points and the one that tests its "
         "data {b}, against {c} for the second look.", NEW, a=e[0], b=e[1], c=e[2])
    text(REPORT, "In periods 1 to 20 at noise 0.10 they gain {a} and {b} points, against {c} for a second look.", NEW, a=e[0],
         b=e[1], c=e[2])
    bars = table(NEW, "b1_bars").groupby(["firm", "sigma", "seed", "period"])["bar_over_noise"].mean()
    at = lambda f, t, d=1: both(*(n(bars[f, .10, x, t], d) for x in SEEDS))                  # noqa: E731
    best = sorted(set(pick(table(BAR, "p1_chosen"), firm=KNOWN, r=0, sigma=.10)["bar"]))
    best = f"{best[0]:g} to {best[-1]:g}"
    grows = bars[HURT, .10, SEEDS[0]].is_monotonic_increasing
    text(where, "At noise 0.10 its threshold grows during the whole run and ends at {a} times the noise, above the best values "
         "of {b}.", NEW, a=at(HURT, 60) if grows else "?", b=best)
    text(REPORT, "At noise 0.10 its bar is {a} times the noise in period 10 and {b} in period 60, above the best values of "
         "{c}.", NEW, a=at(HURT, 10), b=at(HURT, 60), c=best)
    text(REPORT, "From period 10 on its bar is {a} times the noise.", NEW,
         a=at(OWN, 10, 2) if abs(bars[OWN, .10, SEEDS[0], 60] - bars[OWN, .10, SEEDS[0], 10]) < 1e-9 else "?")


def equal_looks() -> None:
    where = "Paper 5.3"
    c = pick(table(NEW, "b2_counts"), window="late", bars="tuned").set_index(["links", "arrangement", "seed"])
    first = lambda k, a: both(*(str(int(c.loc[(k, a, x), "first"])) for x in SEEDS))         # noqa: E731
    total = lambda k: int(c.loc[(k, "head", SEEDS[0]), "conditions"])                        # noqa: E731
    far = lambda k, a: pts([c.loc[(k, a, x), "mean_loss"] for x in SEEDS])                   # noqa: E731
    for k, label in (("many", "Several links to other units"), ("few", "One link"), ("none", "No links"), ("all", "All")):
        text(REPORT, "| {a} ({b}) | {c} | {d} | {e} |", NEW, a=label, b=total(k), c=first(k, "head"), d=first(k, "units"),
             e=first(k, "propose"))
    text(where, "Head office alone comes first in {a} of the {b} conditions, units alone in {c}, and units that propose in {d} "
         "(Figure 5). With several links to other units, head office is first in {e} of {f}. With one link it is first in "
         "{g} of {h}. When problems are separate, units alone are first in {i} of {j}, and units that propose in {k}.", NEW,
         a=first("all", "head"), b=total("all"), c=first("all", "units"), d=first("all", "propose"),
         e=first("many", "head"), f=total("many"), g=first("few", "head"), h=total("few"), i=first("none", "units"),
         j=total("none"), k=first("none", "propose"))
    used = lambda a: n(c.loc[("all", a, SEEDS[0]), "looks"], 1)                              # noqa: E731
    text(REPORT, "The looks really used per period are {a} for head office, {b} for units alone and {c} when units propose",
         NEW, a=used("head"), b=used("units"), c=used("propose"))
    text(where, "units that propose are {a} points behind the best arrangement in the conditions with several links, and units "
         "alone {b} (Figure 5).", NEW, a=far("many", "propose"), b=far("many", "units"))
    text(REPORT, "There it is {a} points behind the best on average, and units alone {b}.", NEW, a=far("many", "propose"),
         b=far("many", "units"))
    text("Literature, finding 2", "With the same 12 looks for everyone it comes first in only {a} of the {b} conditions with "
         "several links to other units, and it is {c} points behind the best arrangement there on average", NEW,
         a=first("many", "propose"), b=total("many"), c=far("many", "propose"))
    always = lambda k, a: both(*(str(int(c.loc[(k, a, x), "first"])) for x in SEEDS), always=True)    # noqa: E731
    text("Propositions, P2 objections", "head office alone comes first in {a} of {b} conditions, the units alone in {c}, and "
         "units that propose in {d}. With several links across units head office is first in {e} of {f}.", NEW,
         a=always("all", "head"), b=total("all"), c=always("all", "units"), d=always("all", "propose"),
         e=always("many", "head"), f=total("many"))
    q = pick(table(BAR, "p2_cells"), version="tuned")
    q["A"] = q["A"].astype(int)
    by_a = q[q["best"] == "M1cap"].groupby(["A", "seed"]).size()
    cells = len(pick(q, A=2, seed=SETTING_SEEDS[0]))
    old = lambda a: both(*(str(by_a[a, x]) for x in SETTING_SEEDS))                          # noqa: E731
    text(where, "With two looks for head office, \"units propose\" comes first in {a} of {b} conditions", BAR, a=old(2), b=cells)
    text(REPORT, "{a} of {b} conditions with 2 looks, {c} with 4, {d} with 6, and {e} with 12.", BAR, a=old(2), b=cells,
         c=old(4), d=old(6), e=old(12))
    text("Summary", "head office alone comes first in {a} of {b} conditions and units alone in {c}.", NEW,
         a=first("all", "head").split(" ")[0], b=total("all"), c=first("all", "units").split(" ")[0])
    text("Report 8, three objections", "it comes first in {a} of {b} conditions, and head office alone in {c}.", NEW,
         a=first("all", "propose"), b=total("all"), c=first("all", "head"))


def prior_view() -> None:
    where = "Paper 5.2"
    t = pick(table(NEW, "b3_table"), window="late")
    g = t.set_index(["sigma", "version", "seed"])["diff"]
    avg = lambda s, v, sign=1, plus=False: pts([sign * g[s, v, x] for x in SEEDS], plus)     # noqa: E731
    columns = ("memory", "memory, tuned bar", "learner 1", "learner 1, tuned bar", "learner 0.5",
               "learner 0.5, tuned bar", "too hopeful", "too gloomy")
    for s in (.05, .10, .15):
        text(REPORT, "| {a:.2f} | {b} |", NEW, a=s, b=" | ".join(avg(s, v, plus=True) for v in columns))
    zero = set(pick(table(NEW, "b3_chosen"), firm="learner 1, tuned bar")["bar"]) == {0}
    half = "bar for the learner 0.5"
    fact(where, "That value was zero in every case, at noise 0.05, 0.10 and 0.15.", NEW, zero)
    fact("Paper, abstract", "A firm that starts from a sensible prior view and knows its noise gains nothing from a "
         "threshold.", NEW, zero)
    fact("Paper, claim 2", "and adding one gives it nothing.", NEW, zero)
    fact("Summary", "untried options and knows its noise gains nothing from a threshold.", NEW, zero)
    fact("Dashboard, The second check", "and knows its noise, asking for a bigger gain added nothing in any case.", NEW, zero)
    text(where, "a threshold then helps again: by {a} points at noise 0.10 and by {b} at 0.15.", NEW, a=avg(.10, half),
         b=avg(.15, half))
    text(REPORT, "gains {a} and {b} points from a bar at noise 0.10 and 0.15.", NEW, a=avg(.10, half) if zero else "?",
         b=avg(.15, half))
    gloomy, hopeful = "cost of being too gloomy", "cost of being too hopeful"
    behind = pts([g[.10, "memory, tuned bar", x] - g[.10, "too gloomy", x] for x in SEEDS])
    text(where, "At noise 0.10 the gloomy learner loses {a} points against the learner with the right view. It is then {b} "
         "points behind memory with a suitable threshold. The hopeful learner does better than the one with the right "
         "view, by {c} points, and also at noise 0.05 ({d} points) and 0.15 ({e} points).", NEW, a=avg(.10, gloomy), b=behind,
         c=avg(.10, hopeful, -1), d=avg(.05, hopeful, -1), e=avg(.15, hopeful, -1))
    text(REPORT, "Too gloomy costs {a}, {b} and {c} points at noise 0.05, 0.10 and 0.15. Too hopeful gains {d}, {e} and {f}.",
         NEW, **dict(zip("abcdef", [avg(s, v, sign) for v, sign in ((gloomy, 1), (hopeful, -1)) for s in (.05, .10, .15)])))
    text("Report 8, three objections", "A view that is too gloomy costs {a} points at noise 0.10, and one that is too hopeful "
         "gains {b}.", NEW, a=avg(.10, gloomy), b=avg(.10, hopeful, -1))


def predictions() -> None:
    """The eleven verdicts, recomputed from the counts and averages."""
    where, g = "Paper, Table 6", b1()
    v = pd.concat([table(SET, "verdicts").groupby("prediction")["supported"].agg(lambda x: set(x.astype(str))),
                   table(NEW, "verdicts").groupby("prediction")["supported"].agg(lambda x: set(x.astype(str)))])
    held = sorted(k for k, x in v.items() if x == {"True"})
    failed = sorted(k for k, x in v.items() if x == {"False"})
    split = held == ["A2", "A3", "B1b", "B1c", "B3a"] and failed == ["A1", "B1a", "B1d", "B2a", "B2b", "B3b"]
    fact(REPORT, "Five of eleven held.", f"{SET}, {NEW}", split)
    share = both(*(n(100 * g[.10, HURT, x] / g[.10, KNOWN, x], 0) + "%" for x in SEEDS))
    own = both(*(n(100 * g[.10, OWN, x] / g[.10, KNOWN, x], 0) + "%" for x in SEEDS))
    text(where, "gets over 80% of the suitable threshold's gain | **no** | **Fails.** {a} |", NEW, a=share)
    text(REPORT, "gets over 80% of the tuned bar's gain | **Not supported.** {a} |", NEW, a=share)
    text(REPORT, "gets over 80% of it | **Supported.** {a} |", NEW, a=own)
    text(REPORT, "It is {a} points behind |", NEW, a=pts([g[.10, LOOK, x] - g[.10, HURT, x] for x in SEEDS]))
    text(REPORT, "They lose {a} and {b} points |", NEW, a=p(-g[.02, HURT, SEEDS[0]]), b=p(-g[.02, OWN, SEEDS[0]]))
    c = pick(table(NEW, "b2_counts"), window="late", bars="tuned", arrangement="propose").set_index(["links", "seed"])
    text(where, "**Both fail.** In {a} of 160 and {b} of 96.", NEW, a=int(c.loc[("all", SEEDS[0]), "first"]),
         b=int(c.loc[("many", SEEDS[0]), "first"]))
    b3 = pick(table(NEW, "b3_table"), window="late", sigma=.10).set_index(["version", "seed"])["diff"]
    text(where, "**Fails.** The gloomy view costs {a} points, the hopeful one gains {b} |", NEW,
         a=pts([b3["cost of being too gloomy", x] for x in SEEDS]), b=pts([-b3["cost of being too hopeful", x] for x in SEEDS]))
    text(REPORT, "Too gloomy costs more, by {a} points |", NEW, a=pts([-b3["too hopeful costs more by", x] for x in SEEDS]))
    s = table(SET, "verdicts").groupby("prediction")[["main", "repeat"]].first()
    text(REPORT, "**Supported.** {a} points |", SET, a=both(*(p(x, 2) for x in s.loc["A2"])))
    text(REPORT, "**Supported.** {a} |", SET, a=both(*(f"{x:.0f}" for x in s.loc["A3"])))
    fact(where, "comes first in at least one of the 600 added settings | **no** | **Fails.** In none |", SET,
         (s.loc["A1"] == 0).all())


def settings() -> None:
    """Technical report: all 800 settings."""
    t = pick(table(SET, "p3_by_noise"), group="all")
    t = t[t["noise_low"] > .099].set_index(["range", "looks", "version", "seed"])["diff"]
    for rows, looks, label in (("600 added", "twice", "600 added, manager checks twice"), ("all 800", "twice", "All 800, manager "
                               "checks twice"), ("600 added", "once", "600 added, nobody checks twice"),
                               ("all 800", "once", "All 800, nobody checks twice")):
        text(REPORT, "| {a} | {b} |", SET, a=label, b=" | ".join(
            pts([-t[rows, looks, v, x] for x in SETTING_SEEDS], True) for v in ("none", "simple", "tuned")))
    w = pick(table(SET, "p3_wins"), group="all", range="all 800")
    ai = pick(w, design=("ai_only", "ai_authority"))
    fact(REPORT, "An AI that decides is best in none of the 800 settings, whichever rule is used.", SET,
         ai["wins"].sum() == 0 and set(ai["version"]) == {"none", "simple", "tuned"} and set(ai["settings"]) == {800})
    h = pick(table(SET, "p3_holds"), range="all 800", finding=4).set_index("version")["holds"].astype(str)
    fact(REPORT, "**Finding 4 holds with a tuned bar, and fails with the simple rule,**", SET,
         h["tuned"] == "True" and h["simple"] == "False")
    main = SETTING_SEEDS[0]
    b = one(pick(table(SET, "p3_by_noise"), group="all", range="all 800", looks="twice", version="tuned", seed=main), noise_low=.10)
    text(REPORT, "the lead falls from {a} to {b} points ({c} to {d}).", SET, a=p(-t["all 800", "twice", "none", main], 2),
         b=p(-b["diff"], 2), c=p(-b["hi"], 2), d=p(-b["lo"], 2))
    j = pick(table(SET, "p3_joint"), group="all", range="all 800", looks="twice", noise_low=.10, seed=main)
    text(REPORT, "A joint decision without a bar is {a} points behind advice with a tuned one. Over a manager alone with a "
         "tuned bar and a second check it keeps {b} points.", SET,
         a=p(-one(j, joint_version="none", rival="advisory_recheck")["diff"]),
         b=p(one(j, joint_version="tuned", rival="human_recheck")["diff"]))
    q = table(SET, "p3_changes").set_index(["range", "version", "seed"]).sort_index()
    change = lambda c: both(*(str(int(q.loc[("all 800", "tuned", x), c])) for x in SETTING_SEEDS))   # noqa: E731
    text(REPORT, "**The best design changes in {a} of the 800 settings** (between seeds, without a bar: {b}). In {c} the old "
         "best is at least half a point behind.", SET, a=change("best_changes"),
         b=int(q.loc[("all 800", "none, between the two seeds", 0), "best_changes"]), c=change("old_best_behind_0.005"))
    text("Report 9", "{a} of 800 best human-AI designs changed", SET, a=change("best_changes").split(" ")[0])
    text("Report 10, limits", "With a bar that suits the noise the best design changes in {a} of 800 settings", SET,
         a=change("best_changes").split(" ")[0])
    wins = w.set_index(["design", "version", "seed"])["wins"].astype(int)
    count = lambda d, v: both(*(str(wins[d, v, x]) for x in SETTING_SEEDS))                  # noqa: E731
    twice = w[w["design"].str.endswith("_recheck")].groupby(["version", "seed"])["wins"].sum().astype(int)
    loss = pick(w, version="tuned").pivot(index="seed", columns="design", values="mean_loss")
    cost = [p(loss.loc[x, a] - loss.loc[x, b]) for x in SETTING_SEEDS for a, b in (
        ("human_recheck", "human_only"), ("advisory_recheck", "ai_advisory"), ("voting_recheck", "hybrid_voting"))]
    text(REPORT, "Designs in which someone checks twice are best in {a} settings instead of {b}. Once the bar fits, a second "
         "check costs {c} to {d} points on average.", SET, a=both(*(str(twice["tuned", x]) for x in SETTING_SEEDS)),
         b=both(*(str(twice["none", x]) for x in SETTING_SEEDS)), c=min(cost), d=max(cost))
    text(REPORT, "in {a} settings against {b}. Without a bar it was {c} against {d}. On average the list is {e} points behind "
         "the best of a setting, and advice {f}.", SET, a=count("shortlist_always", "tuned"), b=count("ai_advisory", "tuned"),
         c=count("shortlist_always", "none"), d=count("ai_advisory", "none"), e=p(loss.loc[main, "shortlist_always"]),
         f=p(loss.loc[main, "ai_advisory"]))


CLAIM_SETS = (own_threshold, equal_looks, prior_view, predictions, settings)
