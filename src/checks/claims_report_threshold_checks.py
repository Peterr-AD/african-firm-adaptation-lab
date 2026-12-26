"""The threshold checks: a wider bar for the units and the country profiles
with a bar."""

from src.checks.claims import both, fact, n, pick, removed, table, text

CHECKS, MEMORY = "threshold_checks", "memory"
MAIN, REP = 13210, 13211


def wider_bar() -> None:
    where = "Report 4, a wider bar"
    edges = table(CHECKS, "w_edges").set_index(["grid", "kind"])["at_edge"].astype(int)
    text(where, "was the best one in {a} of the 160 choices for units that look once and in {b} for units that "
         "check twice", CHECKS, a=edges["old", "D"], b=edges["old", "DR"])
    text(where, "The best bar is now the largest one in {a} and {b} of the 160 choices.", CHECKS,
         a=edges["wide", "D"], b=edges["wide", "DR"])
    counts = table(CHECKS, "w_counts").set_index(["seed", "links", "grid"]).unstack("grid")
    same = all((counts[c, "old"] == counts[c, "wide"]).all() for c in counts.columns.levels[0])
    fact(where, "None of the counts above changes, on either seed.", CHECKS, same)
    cells = table(CHECKS, "w_cells")
    key = ["seed", "structure", "k", "sigma", "rho", "A"]
    level = cells.assign(units=cells[["mean_D", "mean_DR"]].max(axis=1)).pivot(
        index=key, columns="grid", values="units")
    gain = level["wide"] - level["old"]
    text(where, "gained at most {a} points, in {b} of {c} comparisons", CHECKS, a=n(100 * gain.max(), 1),
         b=int((gain.abs() > 1e-9).sum()), c=f"{len(gain):,}")


DESIGN = {"ai_advisory": "Advice", "advisory_recheck": "Advice, manager checks twice",
          "hybrid_voting": "Joint decision", "voting_recheck": "Joint decision, both checked twice",
          "shortlist_always": "AI lists options, always on"}
COLUMNS = [(r, v) for r in (0, .8) for v in ("none", "simple", "tuned")]


def country_bar() -> None:
    where = "Report 6, countries with a bar"
    c = table(CHECKS, "ca_changes").set_index(["r", "version"])
    c = c.astype({x: int for x in c if x != "table"})
    get = lambda name: [c.loc[key, name] for key in COLUMNS if key[1] != "none"]     # noqa: E731
    for label, name in (("The best design changes", "changed"),
                        ("The best kind of arrangement changes", "family_changed")):
        text(where, "| {a} | {b} |", CHECKS, a=label, b=" | ".join(map(str, get(name))))
    for name in ("old_best_behind_0005", "old_family_behind_0005"):
        text(where, "| ... and the old one is at least 0.005 behind | {b} |", CHECKS, b=" | ".join(map(str, get(name))))
    t = table(CHECKS, "ca_results")
    first = t.groupby(["r", "version"])["best"].value_counts().unstack(fill_value=0)
    fact(where, "A design in which the AI decides, alone or with a manager who can only block large losses, comes first "
         "in none of the 24 results", CHECKS, set(first.columns) == set(DESIGN))
    for d, label in DESIGN.items():
        text(where, "| {a} | {b} |", CHECKS, a=label, b=" | ".join(str(first.loc[key, d]) for key in COLUMNS))
    a, b = (c.loc[(r, "tuned"), "changed"] for r in (0, .8))
    text(where, "{a} of the 24 results change if a second look is fresh, and {b} if it mostly repeats the first", CHECKS,
         a=a, b=b)
    text("Report 10, country results", "it changes {a} of the 24 results, and {b} when the second look mostly repeats the "
         "first", CHECKS, a=a, b=b)
    text("Report 7, country check", "{a} or {b} of the 24 country results change", CHECKS, a=a, b=b)
    text("Report 8, main findings", "{a} of 24 results change, and {b} if a second look mostly repeats the first", CHECKS,
         a=a, b=b)
    text("Report 8, country results", "{a} of the 24 results change, and {b} if a second look mostly repeats the first",
         CHECKS, a=a, b=b)
    d = c["differs_between_seeds"]
    fact(where, "without a bar the best design differs between the two test seeds in 1 of 24 results at either `r`", CHECKS,
         d[0, "none"] == d[.8, "none"] == 1)
    text(where, "and with each design's own bar in {a} and {b}", CHECKS, a=d[0, "tuned"], b=d[.8, "tuned"])
    own = pick(t, version="tuned").copy()
    own["changed"] = own["changed"].astype(str) == "True"
    by = own.groupby(["r", "k"])["changed"].sum()
    fact(where, "All eight results at K = 2 change.", CHECKS, by[0, 2] == by[.8, 2] == 8)
    text(where, "At K = 4 and 6, {a} of 16 change with a fresh second look and {b} of 16", CHECKS,
         a=by[0, 4] + by[0, 6], b=by[.8, 4] + by[.8, 6])
    twice = first[["advisory_recheck", "voting_recheck"]].sum(axis=1)
    text(where, "comes first in {a} and {b} results. With its own bar it does so in {c} and {d}", CHECKS,
         a=twice[0, "none"], b=twice[.8, "none"], c=twice[0, "tuned"], d=twice[.8, "tuned"])
    lead = c["lead_ge_0005"]
    text(where, "in {a} and {b} results without a bar, {c} and {d} with the simple bar, and {e} and {f} with each design's "
         "own bar", CHECKS, **{x: lead[r, v] for x, (v, r) in zip(
             "abcdef", [(v, r) for v in ("none", "simple", "tuned") for r in (0, .8)])})
    why = "a best design per country holds only if any gain is enough"
    for place, sentence in (
            ("Report 6, notes", "Firms with Nigeria's profile are the one clear exception."),
            ("Report 6, notes", "three statements survive: firms with Nigeria's profile do best when the decision is shared"),
            ("Report 8, country results", "For firms with Nigeria's profile the answer depends on how fresh the second look is"),
            ("Report 8, advice or a vote", "voting is better by 0.4 to 0.9 points when it is not"),
            ("Report 8, option supply", "Joint decisions came first for firms with Nigeria's profile"),
            ("Propositions, P6", "For firms with the noisiest profile, Nigeria's, voting is better than advice")):
        removed(place, sentence, CHECKS, why)


def stability_with_a_bar() -> None:
    where = "Report 6, stability with a bar"
    counts = table(CHECKS, "cb_counts").set_index(["level", "r", "version"])[["stable", "leaning", "open"]].astype(int)
    d = counts.loc["design"]
    simple, own = d.loc[0, "simple"], [d.loc[r, "tuned"] for r in (0, .8)]
    text(where, "With the simple bar {a} of the 24 exact designs are stable, against {b} and {c} without a bar", CHECKS,
         a=simple["stable"], b=d.loc[(0, "none"), "stable"], c=d.loc[(.8, "none"), "stable"])
    text(where, "{a} are stable and {b} open if a second look is fresh, and {c} are stable and {d} open if it mostly "
         "repeats the first", CHECKS, a=own[0]["stable"], b=own[0]["open"], c=own[1]["stable"], d=own[1]["open"])
    t = table(CHECKS, "cb_stability")
    same = (t["same_top_as_no_bar"].astype(str) == "True").groupby([t["level"], t["r"], t["version"]]).sum()["design"]
    text(where, "in only {a} and {b} of the 24 results with the simple bar, and in {c} and {d} with each design's own bar",
         CHECKS, a=same[0, "simple"], b=same[.8, "simple"], c=same[0, "tuned"], d=same[.8, "tuned"])
    ai = t[[c for c in t if c.startswith("win_ai_only") or c.startswith("win_ai_authority") or c == "win_ai_decides"]]
    fact(where, "It won none with the simple bar or with each design's own bar either.", CHECKS,
         ai.shape[1] == 3 and ai.fillna(0).to_numpy().max() == 0)
    text("Report 10, country results", "With each design's own bar they are {a}, {b} and {c}, and {d}, {e} and {f}. With the "
         "simple bar {g} are stable in both cases", CHECKS, a=own[0]["stable"], b=own[0]["leaning"], c=own[0]["open"],
         d=own[1]["stable"], e=own[1]["leaning"], f=own[1]["open"],
         g=simple["stable"] if simple.equals(d.loc[.8, "simple"]) or (simple == d.loc[.8, "simple"]).all() else "?")
    text("Report 8, country results", "(the gain must be larger than the noise) {a} of 24 results are stable", CHECKS,
         a=simple["stable"])


def average(version: str, sigma: float, a: str = "all", window: str = "late", turb: float = .05, digits: int = 1,
            sign: bool = False, column: str = "diff") -> str:
    """Average over the 12 cells (or the 6 with `a` looks), in points."""
    t = pick(table(MEMORY, "m_table"), version=version, sigma=sigma, window=window, turb=turb)
    t = t[t["A"].astype(str) == a].set_index("seed")[column]
    return both(*(n(100 * t[s], digits, sign) for s in (MAIN, REP)))


MEMORY_COLUMNS = ("one look, bar", "second look", "memory", "memory, bar", "memory, second look",
                  "memory, second look, bar")


def memory_rows() -> list[str]:
    return [f"| {s:.2f} | " + " | ".join(average(v, s, sign=True) for v in MEMORY_COLUMNS) + " |" for s in (.05, .10, .15)]


def learner_rows() -> list[str]:
    return [f"| {s:.2f} | " + " | ".join(average(f"learner {a:g}", s, sign=True) for a in (.25, .5, 1, 2, 4)) + " |"
            for s in (.05, .10, .15)]


def memory() -> None:
    where = "Report 4, a head office that remembers"
    for row in memory_rows() + learner_rows():
        text(where, "{x}", MEMORY, x=row)
    v = table(MEMORY, "m_verdicts").set_index("prediction")
    fact(where, "Each held on both seeds.", MEMORY, all(str(x) == "True" for x in v["supported"]))
    text(where, "**Supported** in {a} of 12 cells on both seeds. Closest: random K6 A12, +{b} points ({c} to {d})", MEMORY,
         a=int(min(v.loc["Y1", ["holds_13210", "holds_13211"]])) if v.loc["Y1", "closest"].startswith("random K6 A12") else 0,
         **{k: n(100 * v.loc["Y1", x], 1) for k, x in zip("bcd", ("diff", "lo", "hi"))})
    less = "bar, with memory minus without"
    text(where, "**Supported.** {a} points", MEMORY, a=average(less, .10, sign=True))
    text(where, "at noise 0.10 it adds {a} points instead of {b}, at 0.15 {c} instead of {d}, and at 0.05 {e} instead of {f}",
         MEMORY, **{k: average(w, s) for k, (w, s) in zip("abcdef", (
             (w, s) for s in (.10, .15, .05) for w in ("bar, with memory", "bar, no memory")))})
    text(where, "at noise 0.10 the bar then adds {a} points, against {b} if it studies four", MEMORY,
         a=average("bar, with memory", .10, "12"), b=average("bar, with memory", .10, "4"))
    g = pick(table(MEMORY, "m_gains"), window="late", turb=.05, sigma=.10)
    g = g.pivot_table(index=["seed", "structure", "k", "A"], columns="version", values="diff")
    bar = g["memory, bar"] - g["memory"]
    small = bar[bar < .005]
    fact(where, "In 2 of the 12 cells, both with 12 options, it adds less than half a point.", MEMORY,
         len(small) == 4 and set(small.index.get_level_values("A").astype(str)) == {"12"})
    text(where, "the smallest gain is {a} points", MEMORY, a=n(100 * bar.min(), 1))
    text(where, "the bar adds more than a second look: {a} points against {b} at noise 0.10, and {c} against {d} at 0.15",
         MEMORY, **{k: average(w, s) for k, (w, s) in zip("abcd", (
             (w, s) for s in (.10, .15) for w in ("bar, with memory", "second look, with memory")))})
    text(where, "With 12 options at noise 0.10 the two are level ({a} points)", MEMORY,
         a=average("bar minus second look, with memory", .10, "12", sign=True))
    text(where, "A second look on top of the bar still adds {a} and {b} points", MEMORY,
         a=average("second look on top of the bar, with memory", .10),
         b=average("second look on top of the bar, with memory", .15))
    text(where, "In periods 1 to 20 the tuned bar adds {a} and {b} points without memory, and {c} and {d} with it", MEMORY,
         **{k: average(w, s, window="early") for k, (w, s) in zip("abcd", (
             (w, s) for w in ("bar, no memory", "bar, with memory") for s in (.10, .15)))})
    e = pick(table(MEMORY, "m_gains"), window="early")
    e = e.pivot_table(index=["seed", "sigma", "turb", "structure", "k", "A"], columns="version", values="diff")
    loss = [e["one look, bar"], e["memory, bar"] - e["memory"]]
    worst = [x[x <= -.005] for x in loss]
    fact(where, "In one of the 72 cells it costs", MEMORY, len(worst[0]) == 2 and len(worst[1]) == 0
         and len({i[1:] for i in worst[0].index}) == 1 and tuple(map(str, worst[0].index[0][1:])) in
         (("0.15", "0.0", "block", "2.0", "12"), ("0.15", "0.0", "block", "2", "12")))
    text(where, "In one of the 72 cells it costs {a} points", MEMORY, a=both(*(n(-100 * worst[0][s].iloc[0], 1) for s in (MAIN, REP))))
    c = pick(table(MEMORY, "m_chosen"), firm="one look", sigma=.15, turb=.05)
    mean = c.groupby("chosen_on")["bar"].mean()
    text(where, "At noise 0.15 the best bar without memory is {a} times the noise on average for periods 1 to 20 and {b} for "
         "periods 21 to 60", MEMORY, a=n(mean["early"], 1), b=n(mean["late"], 1))
    chosen = pick(table(MEMORY, "m_chosen"), chosen_on="late", turb=.05, sigma=.10).groupby("firm")["bar"].mean()
    text(where, "At noise 0.10 it is {a} times the noise on average, against {b} without memory", MEMORY,
         a=n(chosen["memory"], 1), b=n(chosen["one look"], 1))
    top = pick(table(MEMORY, "m_chosen"), chosen_on="late")["bar"].max()
    fact(where, "The largest bar of the grid was never chosen.", MEMORY, top < 2.5)
    al = pick(table(MEMORY, "m_alpha"), window="late", turb=.05)
    low = al[al["alpha"] < 1].groupby(["sigma", "seed"])["cells"].sum()
    text(where, "in {a} of 12 cells at noise 0.05, {b} at 0.10 and {c} at 0.15", MEMORY,
         **{k: both(*(str(int(low[s, x])) for x in (MAIN, REP))) for k, s in zip("abc", (.05, .10, .15))})
    fact(where, "One that overestimates it is never best.", MEMORY, table(MEMORY, "m_alpha")["alpha"].max() <= 1)
    share = al.groupby(["sigma", "alpha", "seed"])["cells"].sum()
    cells = lambda s, x: both(*(str(int(share.get((s, x, y), 0))) for y in (MAIN, REP)))  # noqa: E731
    text(where, "At noise 0.05 the best learner assumed a quarter of the true noise in {a} cells and half of it in {b}. At 0.10 "
         "it assumed a quarter in {c} and half in {d}, and at 0.15 half in {e}.", MEMORY, a=cells(.05, .25), b=cells(.05, .5),
         c=cells(.10, .25), d=cells(.10, .5), e=cells(.15, .5))
    text(where, "about as well as a memory with a tuned bar ({a} and {b} points at 0.10 and 0.15)", MEMORY,
         a=average("learner 1 minus memory and bar", .10, sign=True), b=average("learner 1 minus memory and bar", .15, sign=True))
    text(where, "Without turbulence the bar adds {a} and {b} points with memory at 0.10 and 0.15", MEMORY,
         a=average("bar, with memory", .10, turb=0), b=average("bar, with memory", .15, turb=0))
    text("Report 8, a head office that remembers", "the rule adds {a} points on average at noise 0.10 instead of {b}, and {c} "
         "instead of {d} at 0.15", MEMORY, **{k: average(w, s) for k, (w, s) in zip("abcd", (
             (w, s) for s in (.10, .15) for w in ("bar, with memory", "bar, no memory")))})
    text("Literature check, finding 1", "at noise 0.10 the bar then adds {a} points instead of {b}, and {c} if head office can "
         "study every option", MEMORY, a=average("bar, with memory", .10), b=average("bar, no memory", .10),
         c=average("bar, with memory", .10, "12"))


CLAIM_SETS = (wider_bar, country_bar, stability_with_a_bar, memory)
