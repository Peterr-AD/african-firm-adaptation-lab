"""The website: every number inside its text against its saved table. The numbers
that its charts and scores show come from `site/data.js`, which
`src/site/build.py` writes from the tables."""

from __future__ import annotations

import pandas as pd

from src.checks.claims import ROOT, fact, n, one, pick, table, text

BAR, SET, MEM, OBJ, LOOKS, CHECK = ("thresholds", "all_settings", "memory", "objections",
                                    "equal_looks", "threshold_checks")
SEEDS, MEMORY_SEEDS = (12110, 12111), (13210, 13211)
WORDS = {6: "six", 8: "eight"}


def model() -> None:
    from src.simulation.nk_landscape import NKLandscape
    size = len(NKLandscape(12, 0, seed=1).fitness_table)
    text("Website, the city", "There are {a:,} of them, because the company makes {b} yes-or-no decisions.",
         "src/simulation/nk_landscape.py", a=size, b=12 if size == 2 ** 12 else "?")
    game = table("site_game").set_index("item")["value"]
    text("Website, the game", "The report is often wrong, typically by about {a} points.", "site_game",
         a=n(game["typical_error"], 0))


def finding_1() -> None:
    where = "Website, finding 1"
    t = pick(table(BAR, "p1_gains"), sigma=.10, A=(4, 12), r=0.0)
    t = t.pivot(index=["seed", "structure", "k", "A"], columns="firm", values="diff")
    share = 100 * t["tuned bar"] / t["second look"]
    own = pick(table(OBJ, "b1_table"), window="late", sigma=.10)
    from src.simulation.objections_experiments import B1_ATTENTION, B1_K, STRUCTURES
    cases = len(STRUCTURES) * len(B1_K) * len(B1_ATTENTION)
    own = own.set_index(["seed", "firm"])["diff"]
    of_a_look = lambda firm: {n(100 * own[s, firm] / own[s, "second look"], 0) for s in (14110, 14111)}     # noqa: E731
    text(where, "At a noise of 0.10, over {a} cases and {b} sets of random numbers, a suitable threshold gives {c}% to {d}% of "
         "the gain of a fresh second look. In separate runs with {g} cases, a firm that first has to measure its noise gets about "
         "{e}% on average, and one that only learns from its disappointments about {f}%.", f"{BAR}, {OBJ}", a=len(t) // 2, g=cases,
         b={2: "two"}[t.index.get_level_values("seed").nunique()], c=n(share.min(), 0), d=n(share.max(), 0),
         e=n(100 * own[14110, "tests its own data"] / own[14110, "second look"], 0) if len(of_a_look("tests its own data")) == 1 else "?",
         f=n(100 * own[14110, "learns from disappointment"] / own[14110, "second look"], 0))
    case = pick(table(BAR, "p1_gains"), sigma=.10, k=4, A=4, structure="random", seed=SEEDS[0], firm="tuned bar")
    fact(where, "The chart shows one case: noise 0.10, decisions linked across units, each depending on 4 others, 4 options "
         "studied per period.", BAR, len(case) == 3)
    m = pick(table(MEM, "m_table"), window="late", turb=.05, kind="contrast")
    m = m[m["A"].astype(str) == "all"].set_index(["sigma", "seed", "version"])["diff"]
    less = lambda sigma, who: all(m[sigma, s, f"{who}, with memory"] < m[sigma, s, f"{who}, no memory"] for s in MEMORY_SEEDS)  # noqa: E731
    fact(where, "At this noise, both protections add less if head office remembers everything it has seen.", MEM,
         less(.10, "bar") and less(.10, "second look"))
    fact(where, "It often gains less, too, if it remembers all its earlier reports, because a good memory is already a "
         "protection.", MEM, less(.05, "bar") and less(.10, "bar"))
    text(where, "At a noise of 0.15 a threshold helps such a firm as much as one without memory ({a} against {b} points).", MEM,
         a=n(100 * m[.15, MEMORY_SEEDS[0], "bar, with memory"], 1), b=n(100 * m[.15, MEMORY_SEEDS[0], "bar, no memory"], 1))
    g = pick(table(BAR, "p1_gains"), seed=SEEDS[0], r=0.0)
    gain = lambda sigma, firm: pick(g, sigma=sigma, firm=firm)["diff"]                                       # noqa: E731
    fact(where, "When information is foggy, checking twice protects a company from bad changes.", BAR,
         min(gain(.10, "second look").min(), gain(.15, "second look").min()) > 0)
    fact(where, "When information is very clear, being stricter does not pay.", BAR, max(
        gain(.02, firm).max() for firm in ("second look", "simple rule")) < 0 and 100 * gain(.02, "tuned bar").max() < .5)
    fact(where, "If it first has to find that out, it gains less.", OBJ, all(
        own[s, firm] < own[s, "tuned bar"] for s in (14110, 14111) for firm in ("tests its own data", "learns from disappointment")))
    p = pick(table(OBJ, "b3_table"), window="late", kind="gain").pivot(index=["seed", "sigma"], columns="version", values="diff")
    fact(where, "If head office also starts from a sensible view of untried options and knows its noise, a threshold adds nothing.",
         OBJ, 100 * (p["learner 1, tuned bar"] - p["learner 1"]).abs().max() < .05)


def finding_2() -> None:
    where = "Website, finding 2"
    c = pick(table(BAR, "p2_counts"), version="tuned", seed=SEEDS[0]).set_index("links")[["head", "units", "conditions"]].astype(int)
    text(where, "With several links to other units, head office does better in {a} of {b} simulated conditions. With one link "
         "the units do better in {c} of {d} and head office in {e}. When problems are separate, the units do better in {f} of "
         "{g}.", BAR, a=c.loc["many", "head"], b=c.loc["many", "conditions"], c=c.loc["few", "units"],
         d=c.loc["few", "conditions"], e=c.loc["few", "head"], f=c.loc["none", "units"], g=c.loc["none", "conditions"])
    fact(where, "When they are only loosely connected, the departments come out ahead a little more often.", BAR,
         c.loc["few", "head"] < c.loc["few", "units"] < c.loc["few", "conditions"] * .6)
    from src.simulation.second_look_experiments import crossing_links
    from src.simulation.thresholds_analysis import links
    from src.simulation.thresholds_experiments import P2_K, STRUCTURES
    crossing = {kind: [float(crossing_links(s, k)) for s in STRUCTURES for k in P2_K if links(s, k) == kind] for kind in ("few", "many")}
    fact(where, "Loosely means that each decision has one link to another department. Closely means several.",
         "src/simulation/second_look_experiments.py", set(crossing["few"]) == {1.0} and min(crossing["many"]) > 1)
    e = pick(table(LOOKS, "by_limit"), window="late", bars="tuned", links="all", run="main", arrangement="propose")
    e = e.astype({"limit": int, "first": int, "conditions": int}).sort_values("limit")
    text(where, "all get the same {a}, {b} or {c} looks per period, the mix comes first in {d}, {e} and {f} of {g} conditions.",
         LOOKS, **dict(zip("abcdefg", [*e["limit"], *e["first"], e["conditions"].iloc[0]])))


def run_it_yourself() -> None:
    """The captions under the questions: who comes first over all positions of the sliders (src/site/run_grid.js),
    and that this agrees with the study once everyone may check twice."""
    where, page = "Website, run it yourself", table("site_run_check")
    total = {q: page[(page["question"] == q) & (page["slider"] == "fog")].groupby(["rule", "first"])["count"].sum() for q in ("search", "decide")}
    of = {q: total[q]["any"].sum() for q in total}
    # In the study too, with second checks and any gain, the mix is seldom first in situations like these: 5 of 144
    cells = [table(LOOKS, "cells"), table(OBJ, "b2_cells")]
    first = [pick(t, window="late", bars="none", structure="block", k=(2, 4, 6), seed=(15110, 14110))["best"] for t in cells]
    fact(where, "The mix often comes first here, because it is the only one whose changes must convince two judges: the department "
         "and then head office. Choose \"Checks twice\" to give the others a second check too.", f"site_run_check, {LOOKS}, {OBJ}",
         total["search"]["any", "mix"] > .5 * of["search"] and total["search"]["twice", "mix"] < .02 * of["search"]
         and sum(int((f == "propose").sum()) for f in first) == 5 and sum(map(len, first)) == 144)
    cells = pick(table(BAR, "p2_cells"), seed=SEEDS[0], version="tuned", links="few").astype({"head_wins": str, "units_win": str})
    wins = cells.groupby("A")[["head_wins", "units_win"]].agg(lambda x: (x == "True").sum())
    loose = pick(page, question="search", slider="links", position=1).set_index(["rule", "first"])["count"]
    fact(where, "With loose connections, head office leads more often here than in the finding above. "
         "There it often had fewer looks than the departments, and here everyone has the same number.", f"site_run_check, {BAR}",
         all(loose[rule, "head"] > loose[rule, "departments"] for rule in ("any", "clear", "twice")) and list(wins.index) == [2, 4, 6, 12]
         and wins["head_wins"].sum() < wins["units_win"].sum() and wins.loc[12, "head_wins"] > wins.loc[12, "units_win"])
    ai = pick(page, question="decide", first="alone-ai")
    ai = ai[ai["count"] > 0]
    at = {slider: own.set_index("position")["count"] for slider, own in ai.groupby("slider")}
    fact(where, "In rare situations the AI alone can come first here: few connections, much fog, many past cases and few changes. "
         "Choose \"Checks twice\" to see what happens when the manager checks twice.", "site_run_check",
         set(ai["rule"]) == {"any"} and at["fog"].sum() < .02 * of["decide"] and set(at["k"].index) == {2} and at["fog"].index.min() >= 10
         and at["cases"].index.min() >= 300 and at["turb"][at["turb"].index <= 10].sum() > .9 * at["turb"].sum())


def finding_3() -> None:
    where = "Website, finding 3"
    t = pick(table(SET, "p3_wins"), range="all 800", group="all").astype({"wins": int, "settings": int, "seed": int})
    ai = t[t["design"].isin(("ai_only", "ai_authority"))].groupby("version")["wins"].sum()
    total = t["settings"].iloc[0]
    text(where, "In {a} different situations it was never best to let it decide alone, or to let a manager only block its big "
         "mistakes.", SET, a=total if ai["none"] == ai["tuned"] == 0 else "?")
    text(where, "{a} designs were compared in {b} settings", SET, a={10: "Ten"}[t["design"].nunique()], b=total)
    text(where, "Without thresholds the two designs led by the AI are best in {a} of {b}, and with suitable thresholds also in "
         "{c} of {b}.", SET, a=ai["none"], b=total, c=ai["tuned"])
    wins = t[t["seed"] == SEEDS[0]].set_index(["version", "design"])["wins"]
    group = lambda v, *d: sum(wins[v, x] for x in d)                                                         # noqa: E731
    advises, together = ("ai_advisory", "advisory_recheck"), ("hybrid_voting", "voting_recheck")
    fact(where, "It did best as an adviser or a partner, with a manager involved in the decision.", SET,
         min(group("none", *advises), group("none", *together)) > max(w for (v, d), w in wins.items() if v == "none" and d not in advises + together)
         and group("tuned", *advises) == max(group("tuned", *advises), group("tuned", *together), group("tuned", "shortlist_always")))
    fact(where, "When companies asked for a clear gain, it also did well as a source of options for the manager to choose from.",
         SET, group("tuned", "shortlist_always") > .3 * total)
    dial = table("ai_accuracy", "dial")["ai_minus_rest"].max()
    text(where, "There it came first in some settings, but by less than {a} points.", "ai_accuracy",
         a="0.1" if 0 < 100 * dial < .1 else "?")


def finding_4() -> None:
    where = "Website, finding 4"
    t = pick(table(SET, "p3_by_noise"), range="all 800", group="all", looks="twice", seed=SEEDS[0])
    last = t[t["noise_low"] == t["noise_low"].max()].set_index("version")
    first = t[t["noise_low"] == t["noise_low"].min()].set_index("version")
    fact(where, "When the manager sees clearly, the AI's advice works better. In thick fog, deciding together is slightly ahead.",
         SET, first["lo"].min() > 0 > last.loc[["none", "tuned"], "hi"].max())
    fact(where, "When both ways ask for a clear gain, most of that lead goes away, and what is left is too close to call.", SET,
         abs(last.loc["tuned", "diff"]) < min(.005, abs(last.loc["none", "diff"]) / 2))
    text(where, "Averages over all {a} settings, grouped by the noise in the manager's data.", SET,
         a=int(t[t["version"] == "tuned"]["n"].sum()))
    text(where, "At a noise above {a:.2f} the joint decision leads by {b} points if any gain is enough, and by {c} points if each "
         "design has a suitable threshold.", SET, a=last["noise_low"].iloc[0], b=n(-100 * last.loc["none", "diff"], 1),
         c=n(-100 * last.loc["tuned", "diff"], 2))


def africa_and_predictions() -> None:
    c = one(table(CHECK, "ca_changes"), r=0.0, version="tuned")
    text("Website, why Africa", "When companies ask for a clear gain instead of any gain, {a} of {b} country results change.",
         CHECK, a=int(c["changed"]), b=int(c["cells"]))
    countries = len(pd.read_csv(ROOT / "data" / "processed" / "institutional_index.csv"))
    text("Website, why Africa", "{a} simulated company profiles are built from public indicators for {b} African countries.",
         "data/processed/institutional_index.csv", a=WORDS[countries].capitalize(), b=WORDS[countries])
    from src.site.build import predictions
    held, failed = predictions()
    text("Website, what went wrong", "{a} of {b} predictions failed. Before the last tests were run, the author wrote down what "
         "he expected. {c} held and {d} did not.", f"{SET}, {OBJ}, {LOOKS}", a=failed, b=held + failed,
         c=WORDS[held].capitalize(), d=WORDS[failed])


def pages() -> None:
    from pypdf import PdfReader
    count = {name: len(PdfReader(ROOT / "reports" / f"{name}.pdf").pages) for name in ("paper", "summary")}
    text("Website, read more", "How Much Evidence Before a Change? {a} pages", "reports/paper.pdf", a=count["paper"])
    text("Website, read more", "{a}-page summary", "reports/summary.pdf", a={2: "Two"}[count["summary"]])


CLAIM_SETS = (model, finding_1, finding_2, run_it_yourself, finding_3, finding_4, africa_and_predictions, pages)
