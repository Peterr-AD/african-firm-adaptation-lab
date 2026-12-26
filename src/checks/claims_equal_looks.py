"""Equal looks at 6 and 9, and the fourteen predictions made without a
prototype, wherever a text repeats them."""

from __future__ import annotations

from src.checks.claims import both, fact, n, pick, table, text

LOOKS, OBJ, SET, BAR = "equal_looks", "objections", "all_settings", "thresholds"
RUNS, SEEDS, BAR_SEEDS = ("main", "replication"), (15110, 15111), (12110, 12111)
REPORT = "Report 4, equal looks"
GROUPS = (("all", "All"), ("many", "Several links to other units"), ("few", "One link"), ("none", "No links"))
NAMES = ("head", "units", "propose")


def counts(window: str = "late", bars: str = "tuned"):
    t = pick(table(LOOKS, "by_limit"), window=window, bars=bars)
    return t.assign(limit=t["limit"].astype(int)).set_index(["links", "limit", "arrangement", "run"]).sort_index()


def smaller_limits() -> None:
    c = counts()
    first = lambda k, m, a, t=c, **kw: both(*(str(int(t.loc[(k, m, a, r), "first"])) for r in RUNS), **kw)   # noqa: E731
    far = lambda k, m, a: both(*(n(100 * c.loc[(k, m, a, r), "mean_loss"], 1) for r in RUNS))               # noqa: E731
    used = lambda a: [n(c.loc[("all", m, a, "main"), "looks"], 1) for m in (6, 9, 12)]                      # noqa: E731
    total = {k: int(c.loc[(k, 6, "head", "main"), "conditions"]) for k, _ in GROUPS}
    main = lambda k, m, a: first(k, m, a).split(" ")[0]                                                     # noqa: E731
    for k, label in GROUPS:
        for m in (6, 9, 12):
            text(REPORT, "| {a} ({b}) | {m} | {c} |", LOOKS, a=label, b=total[k], m=m,
                 c=" | ".join([first(k, m, a) for a in NAMES] + [far(k, m, a) for a in NAMES]))
    where = "Paper 5.3"
    text(where, "Head office alone comes first in {a} of the {b} conditions with 9 looks and in {c} with 6. Units alone come "
         "first in {d} and {e}, and units that propose in {f} and {g} (Figure 5, right). With several links to other units, head "
         "office is first in {h} of {i} conditions with 9 looks and in all {j} with 6. When problems are separate, units alone "
         "are first in {k} and {l} of {m}.", LOOKS, a=first("all", 9, "head"), b=total["all"], c=first("all", 6, "head"),
         d=first("all", 9, "units"), e=first("all", 6, "units"), f=first("all", 9, "propose"), g=first("all", 6, "propose"),
         h=first("many", 9, "head"), i=total["many"], j=first("many", 6, "head"), k=first("none", 9, "units"),
         l=first("none", 6, "units"), m=total["none"])
    text(where, "In the conditions with several links they are {a} points behind the best arrangement with 12 looks, {b} with 9 "
         "and {c} with 6.", LOOKS, a=far("many", 12, "propose"), b=far("many", 9, "propose"), c=far("many", 6, "propose"))
    text(where, "On average head office alone really used {a}, {b} and {c} looks per period under the limits of 12, 9 and 6. "
         "Units alone used {d}, {e} and {f}, and units that propose {g}, {h} and {i}.", LOOKS,
         **dict(zip("abcdefghi", [x for a in NAMES for x in reversed(used(a))])))
    text(REPORT, "Looks really used per period at 6, 9 and 12: head office alone {a}, {b} and {c}; units alone {d}, {e} and {f}; "
         "units that propose {g}, {h} and {i}.", LOOKS, **dict(zip("abcdefghi", [x for a in NAMES for x in used(a)])))
    q = pick(table(BAR, "p2_cells"), version="tuned", best="M1cap")
    old = q.groupby([q["A"].astype(int), "seed"]).size()
    before = lambda a: both(*(str(old[a, x]) for x in BAR_SEEDS))                                           # noqa: E731
    text(where, "With twelve looks for head office, \"units propose\" comes first in {a} of {b} conditions without the common "
         "limit and in {c} with it. With six looks it comes first in {d} without it and in {e} with it.", f"{BAR}, {LOOKS}", a=before(12),
         b=total["all"], c=first("all", 12, "propose"), d=before(6), e=first("all", 6, "propose"))
    behind = [100 * c.loc[("many", m, "propose", r), "mean_loss"] for m in (6, 9, 12) for r in RUNS]
    text("Paper 7", "it comes first in only {a} of the {b} conditions with several links, both at 12 and at 9 looks, and in none at 6. "
         "On average it is then {c} to {d} points behind the best arrangement there.", LOOKS,
         a=first("many", 12, "propose") if first("many", 12, "propose") == first("many", 9, "propose") else "?",
         b=total["many"], c=n(min(behind), 1), d=n(max(behind), 1) if first("many", 6, "propose") == "0" else "?")
    text("Literature, finding 2", "With 9 looks for everyone it is first in {a} and with 6 looks in none, {b} and {c} points "
         "behind", LOOKS, a=first("many", 9, "propose"), b=far("many", 9, "propose"),
         c=far("many", 6, "propose") if first("many", 6, "propose") == "0" else "?")
    text("Summary", "The order is the same with at most 9 looks ({a} and {b}) and with at most 6 ({c} and {d}).", LOOKS,
         a=main("all", 9, "head"), b=main("all", 9, "units"), c=main("all", 6, "head"), d=main("all", 6, "units"))
    text("Dashboard, Method", "With the same 6, 9 or 12 looks for everyone it came first in only {a}, {b} and {c} of {d} "
         "conditions.", LOOKS, a=first("all", 6, "propose"), b=first("all", 9, "propose"), c=first("all", 12, "propose"),
         d=total["all"])
    text("Report 8, three objections", "With the same 9 or 6 looks for everyone it comes first in {a} and {b} of {c} "
         "conditions.", LOOKS, a=first("all", 9, "propose"), b=first("all", 6, "propose"), c=total["all"])
    always = lambda k, m, a: first(k, m, a, always=True)                                                    # noqa: E731
    text("Propositions, P2 equal looks", "With at most 9 looks per period head office alone comes first in {a} of {b} conditions, "
         "the units alone in {c} and units that propose in {d}. With at most 6 looks these numbers are {e}, {f} and {g}. With "
         "several links across units head office is first in {h} and {i} of {j}.", LOOKS, a=always("all", 9, "head"),
         b=total["all"], c=always("all", 9, "units"), d=always("all", 9, "propose"), e=always("all", 6, "head"),
         f=always("all", 6, "units"), g=always("all", 6, "propose"), h=always("many", 9, "head"),
         i=always("many", 6, "head"), j=total["many"])
    order = all(c.loc[("all", m, "head", r), "first"] > c.loc[("all", m, "units", r), "first"]
                > c.loc[("all", m, "propose", r), "first"] for m in (6, 9, 12) for r in RUNS)
    fact(where, "The order is the same with fewer looks for everyone.", LOOKS, order)
    fact(REPORT, "The order does not change with the limit. Head office alone comes first most often, then the units alone, "
         "then units that propose.", LOOKS, order)
    plain, early = counts(bars="none"), counts("early")
    text(REPORT, "units that propose come first in {a} of {b} conditions with 6 looks and in {c} with 9.", LOOKS,
         a=first("all", 6, "propose", plain), b=total["all"], c=first("all", 9, "propose", plain))
    text(REPORT, "with a tuned bar they come first in {a} conditions with 6 looks, {b} with 9 and {c} with 12. Head office alone "
         "is still first most often at every limit.", LOOKS, a=first("all", 6, "propose", early),
         b=first("all", 9, "propose", early), c=first("all", 12, "propose", early)
         if (early.loc["all"]["first"].unstack("arrangement").idxmax(axis=1) == "head").all() else "?")
    e = table(LOOKS, "edge").set_index("arrangement")
    text(REPORT, "was the choice in {a} of {b} conditions for each version of units alone at both limits, and never for the "
         "other arrangements.", LOOKS, a=int(e.loc["units", "at_edge"].iloc[0]) if e.loc["units", "at_edge"].nunique() == 1
         and e.drop("units")["at_edge"].sum() == 0 else "?", b=int(e["choices"].iloc[0]))


def predictions() -> None:
    v = table(LOOKS, "verdicts")
    v = v.assign(limit=v["limit"].astype(int), seed=v["seed"].astype(int)).set_index(["prediction", "seed"])
    at = lambda e, a: both(*(str(int(v.loc[(e, x), f"first_{a}"])) for x in SEEDS))                        # noqa: E731
    ok = v["supported"].astype(str).groupby("prediction").agg(set)
    good, bad = ok["E1"] == {"True"}, ok["E2"] == ok["E3"] == {"False"}
    text(REPORT, "comes first most often over all 160 conditions | **Supported.** In {a} |", LOOKS,
         a=at("E1", "head") if good else "?")
    text(REPORT, "**Not supported.** In {a}. Head office alone does, in {b} |", LOOKS, a=at("E2", "propose") if bad else "?",
         b=at("E2", "head"))
    fact(REPORT, "**Not supported.** In none of 96. Head office alone is first in all of them |", LOOKS,
         at("E3", "propose") == "0" and at("E3", "head") == "96")
    text(REPORT, "The answer is no: {a} against {b}.", f"{LOOKS}, {OBJ}", a=at("E2", "propose"),
         b=both(*(str(int(counts().loc[("all", 12, "propose", r), "first"])) for r in RUNS)))
    fact("Paper, Table 6", "| E1 | At 9 looks each, head office alone comes first most often over all conditions | **no** | "
         "Supported |", LOOKS, good)
    text("Paper, Table 6", "**Both fail.** In {a} of 160 and none of 96. Head office alone comes first most often |", LOOKS,
         a=at("E2", "propose") if bad and at("E3", "propose") == "0" else "?")
    every = [x for name in (SET, OBJ, LOOKS)
             for x in table(name, "verdicts")["supported"].astype(str).groupby(table(name, "verdicts")["prediction"]).agg(set)]
    count = len(every) == 14 and every.count({"True"}) == 6 and every.count({"False"}) == 8
    for doc, sentence in (
            ("Paper 4", "Six of the fourteen held and eight failed."),
            ("Paper, statement", "and he wrote the predictions for the last fourteen tests before they were run; six held and "
             "eight failed."),
            ("Paper 5.6", "Eight of the fourteen predictions that the author made without a prototype also failed"),
            ("README, What I did", "and I wrote the predictions for the last fourteen tests before they were run; six held and "
             "eight failed."),
            ("Summary", "The author wrote the last fourteen without one: six held and eight failed."),
            ("Dashboard, Method", "The last fourteen were made without one: six held and eight failed."),
            ("Report 8, three objections", "The author made fourteen predictions without a prototype, three of them for a later "
             "test with fewer looks. Six held and eight failed.")):
        fact(doc, sentence, f"{SET}, {OBJ}, {LOOKS}", count)


CLAIM_SETS = (smaller_limits, predictions)
