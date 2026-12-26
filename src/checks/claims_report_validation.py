"""Report section 10: the validation results."""

import pandas as pd

from src.checks.claims import both, fact, n, one, pick, rng, s, table, text

AI, ROB, IND, STAB = ("ai_accuracy", "other_settings", "independent_check",
                      "country_stability")
SEEDS = (12009, 12010)
SETTINGS = {"reference": "Reference (frame of the second-look runs)", "200 periods": "200 periods, last 40 measured",
            "turbulence 0": "No turbulence", "turbulence 0.30": "Turbulence 0.30",
            "heavy-tailed errors": "Heavy-tailed errors", "15 decisions": "15 decisions, units of five"}


def _up_to(value: float) -> str:
    return "never" if pd.isna(value) else f"{value:g}"


def dial_rows() -> list[str]:
    t = pick(table(AI, "break_even"), r=0)
    rows = []
    for noise in (0.02, 0.05, 0.10):
        cells = []
        for column in ("best_up_to", "within_small_up_to"):
            cells += [both(*(_up_to(one(t, seed=x, k=k, manager_noise=noise)[column])
                             for x in SEEDS)) for k in (2, 4, 6)]
        rows.append(f"| {noise:.2f} | " + " | ".join(cells) + " |")
    return rows


def error_rows() -> list[str]:
    t = table(AI, "learning_ai_errors")
    names = {"little, noisy data": "Little, noisy data (100 cases, label noise 0.10)",
             "middle": "Middle (450 cases, 0.02)", "rich data": "Rich data (800 cases, 0.01)",
             "better AI": "Better AI (1,600 cases, 0.01, three-way terms)"}
    rows = []
    for ai, label in names.items():
        cells = [" to ".join(dict.fromkeys(rng(pick(t, ai=ai, k=k)["near_sd"]).split(" to ")))
                 for k in (2, 4, 6)]
        rows.append(f"| {label} | " + " | ".join(cells) + " |")
    return rows


def _count(finding: str, change: str) -> str:
    t = pick(table(ROB), finding=finding, change=change, has_direction=True)
    a, b = (pick(t, seed=x)["keeps"] for x in SEEDS)
    assert len(a) == len(b)
    return f"{a.sum()} of {len(a)}" + ("" if a.sum() == b.sum() else f" [{b.sum()}]")


def _flips(change: str) -> str:
    t = pick(table(ROB), finding=("1a", "1b", "2"), change=change)
    return both(*(str(pick(t, seed=x)["flip"].sum()) for x in SEEDS))


def setting_rows() -> list[str]:
    return [f"| {label} | {_count('1a', c)} | {_count('1b', c)} | {_count('2', c)} | {_flips(c)} |"
            for c, label in SETTINGS.items()]


def check_rows() -> list[str]:
    t = pick(table(IND), reading="as read")
    return [f"| {r.cell} | {r.design} | {r.structure}, K = {r.k} | {r.settings} | "
            f"{n(r.independent, 4)} | {n(r.main, 4)} | {n(r.difference, 4, True)} | "
            f"{n(r.z, 1, True)} |" for r in t.itertuples()]


def dial() -> None:
    for row in dial_rows():
        text("Report 10, accuracy dial", "{x}", AI, x=row)
    for row in error_rows():
        text("Report 10, the AI's error", "{x}", AI, x=row)
    d = table(AI, "dial")
    ahead = d[d["ai_minus_rest"] > 0]
    text("Report 10, accuracy dial", "The AI-led designs come first in {a} of {b} cells, by at most {c}.",
         AI, a=len(ahead), b=len(d), c=n(d["ai_minus_rest"].max()))
    b = table(AI, "break_even")
    same = [one(b, seed=x, r=0, k=k, manager_noise=m)[c] for x in SEEDS for k in (2, 4, 6)
            for m in (.02, .05, .10) for c in ("best_up_to", "within_small_up_to")]
    other = [one(b, seed=x, r=.8, k=k, manager_noise=m)[c] for x in SEEDS for k in (2, 4, 6)
             for m in (.02, .05, .10) for c in ("best_up_to", "within_small_up_to")]
    fact("Report 10, accuracy dial", "With `r` = 0.8 every entry is the same.", AI,
         [_up_to(v) for v in same] == [_up_to(v) for v in other])
    p = pick(d, s=0, r=0, manager_noise=.02)
    text("Report 10, accuracy dial", "ahead at K = 4 and 6 by {a} and {b} at *s* = 0", AI,
         a=both(*(n(-one(p, seed=x, k=4)["ai_minus_rest"]) for x in SEEDS)),
         b=both(*(n(-one(p, seed=x, k=6)["ai_minus_rest"]) for x in SEEDS)))
    w = pick(d, s=.08)
    text("Report 10, accuracy dial", "At *s* = 0.08 the AI-led designs are {a} behind.", AI,
         a=both(*(rng(-pick(w, seed=x)["ai_minus_rest"]) for x in SEEDS)))
    e = pick(table(AI, "learning_ai_errors"), ai=("little, noisy data", "middle", "rich data"))
    text("Report 10, the AI's error", "The AI of sections 5 to 7 is off by {a} to {b}", AI,
         a=n(e["near_sd"].min(), 2), b=n(e["near_sd"].max(), 2))
    fact("Report 10, the AI's error", "almost two to four times the largest error at which an AI that "
         "decides came first in any cell", AI, ahead["s"].max() == .02
         and 1.7 < e["near_sd"].min() / .02 < 2 and 4 < e["near_sd"].max() / .02 < 4.25)
    q = pick(e, path="ai_only", ai=("middle", "rich data"))
    text("Report 10, the AI's error", "as well as an AI with independent errors of {a} to {b} at K = 2",
         AI, a=n(pick(q, k=2)["s_same_level"].min(), 2), b=n(pick(q, k=2)["s_same_level"].max(), 2))
    fact("Report 10, the AI's error", "and worse than one with 0.08 at K = 4 and 6", AI,
         (pick(q, k=(4, 6))["s_same_level"] == float("inf")).all())


def settings() -> None:
    for row in setting_rows():
        text("Report 10, other settings", "{x}", ROB, x=row)
    t = pick(table(ROB), finding=("1a", "1b", "2"), has_direction=True)
    c = t[t["change"] != "reference"]
    text("Report 10, other settings", "in {a} of {b} changed cells ({p}%),** with an interval on the "
         "same side of zero in {q}", ROB, a=c["keeps"].sum(), b=len(c),
         p=round(100 * c["keeps"].mean()), q=c["clear"].sum())
    f = t[t["flip"]]
    fact("Report 10, other settings", "All flips are one and the same case, and it is in the reference "
         "too.", ROB, set(zip(f["finding"], f["structure"], f["sigma"], f["A"], f["crossing"],
                              f["first"], f["second"]))
         == {("2", "block", .10, 12, 0, "DR", "CR12")} and "reference" in set(f["change"]))

    def gap(change, k):
        return both(*(n(-one(f, change=change, k=k, seed=x)["diff"]) for x in SEEDS))
    text("Report 10, other settings", "by {a} in the reference, {b} over 200 periods, {c} without "
         "turbulence, and with 15 decisions {d} at K = 2 and {e} at K = 4", ROB,
         a=gap("reference", 2), b=gap("200 periods", 2), c=gap("turbulence 0", 2),
         d=gap("15 decisions", 2), e=gap("15 decisions", 4))
    m = pick(t, finding="2")
    m = m[m["crossing"] > 1]
    text("Report 10, other settings", "head office is ahead in all {a} cells,** reference included, by "
         "at least {b}", ROB, a=len(m) if m["keeps"].all() else "?", b=n(m["diff"].min()))
    g = pick(table(ROB), finding="1a")
    text("Report 10, other settings", "At noise 0.10 it is at least {a} in every setting.", ROB,
         a=n(pick(g, sigma=.10)["diff"].min()))
    text("Report 10, other settings", "At noise 0.05 with 12 looks it is between about zero and {a}.",
         ROB, a=n(pick(g, sigma=.05, A=12)["diff"].max()))
    fact("Report 10, other settings", "At noise 0.05 with 12 looks it is between about zero", ROB,
         abs(pick(g, sigma=.05, A=12)["diff"].min()) < .0005)
    h = pick(g, change="turbulence 0.30")["diff"]
    text("Report 10, other settings", "smallest with turbulence 0.30, where it is {a}", ROB, a=rng(h))
    o = pick(table(ROB), finding="2", has_direction=False)
    text("Report 10, other settings", "head office is ahead in {a} of {b} such cells (by up to {c})",
         ROB, a=(o["diff"] > 0).sum(), b=len(o), c=n(o["diff"].max()))
    low = pick(o, sigma=.05, A=4)
    text("Report 10, other settings", "under turbulence 0.30 ({a}) and level or slightly behind under "
         "heavy-tailed errors ({b})", ROB,
         a=both(*(s(one(low, change="turbulence 0.30", seed=x)["diff"]) for x in SEEDS)),
         b=both(*(s(one(low, change="heavy-tailed errors", seed=x)["diff"]) for x in SEEDS)))


def independent() -> None:
    for row in check_rows():
        text("Report 10, independent version", "{x}", IND, x=row)
    t = pick(table(IND), reading="as read")
    text("Report 10, independent version", "All twelve cells agree. The largest difference is {a} of the "
         "optimum, no difference is more than {b} standard errors, and the sum of the squared "
         "standardised differences is {c}", IND, a=n(t["difference"].abs().max(), 4),
         b=n(t["z"].abs().max(), 2), c=n((t["z"] ** 2).sum(), 1))
    c = one(table(IND), reading="0/1 coding", cell=12)
    text("Report 10, independent version", "the AI-advised firm ends {a} lower", IND,
         a=n(-c["difference"], 4))


LEVELS = (("design", 0), ("design", .8), ("family", 0), ("family", .8))


def _verdicts(t: pd.DataFrame) -> list[int]:
    return [int((t["verdict"] == v).sum()) for v in ("stable", "leaning", "open")]


def count_rows() -> list[str]:
    """Stable / leaning / open, of 24 results, for each way of deciding."""
    names = {("design", 0): "Ten designs, fresh second look",
             ("design", .8): "Ten designs, second look mostly repeats the first",
             ("family", 0): "Six kinds, fresh second look",
             ("family", .8): "Six kinds, second look mostly repeats the first"}
    bars, none = table("threshold_checks", "cb_stability"), table(STAB)
    show = lambda t: " / ".join(map(str, _verdicts(t)))     # noqa: E731
    rows = [f"| Six designs, nobody checks twice (first runs) | {show(table('country_sensitivity'))} | not run | not run |"]
    for (level, r), name in names.items():
        cells = [show(pick(none, level=level, r=r))]
        cells += [show(pick(bars, level=level, r=r, version=v)) for v in ("simple", "tuned")]
        rows.append(f"| {name} | " + " | ".join(cells) + " |")
    return rows


def stability() -> None:
    t = table(STAB)
    where = "Report 6, stability"
    for row in count_rows():
        text(where, "{x}", STAB, x=row)
    design, fam = ({r: pick(t, level=v, r=r) for r in (0, .8)} for v in ("design", "family"))
    a, b = (_verdicts(design[r]) for r in (0, .8))
    text("Report 10, country results", "{a} of 24 results are stable, {b} lean one way and {c} are open. If a second "
         "look mostly repeats the first, the counts are {d}, {e} and {f}.", STAB, **dict(zip("abcdef", a + b)))
    fact(where, "An arrangement in which the AI decides won no draw in any cell", STAB,
         (pick(t, level="family")["win_ai_decides"] == 0).all())
    lead = [100 * design[r]["lead_ge_small_share"].mean() for r in (0, .8)]
    text(where, "leads the second by at least 0.005 in only {a}% of the draws, and in {b}% when the second look "
         "mostly repeats the first", STAB, a=round(lead[0]), b=round(lead[1]))
    text(where, "some form of AI advice wins most often in {a} of 24 cells", STAB,
         a=(fam[0]["top"] == "ai_advises").sum())
    text(where, "it wins most often in {a}, and a joint decision in {b}", STAB,
         a=(fam[.8]["top"] == "ai_advises").sum(), b=(fam[.8]["top"] == "joint_decision").sum())
    others = [c for c in t if c.endswith("_winner") and c != "baseline_winner"]
    changed = {(v, r): int((~pick(t, level=v, r=r)[others].eq(
        pick(t, level=v, r=r)["baseline_winner"], axis=0).all(axis=1)).sum()) for v, r in LEVELS}
    text(where, "At least one of the five changes the winning kind of arrangement in {a} of 24 cells, and in {b} "
         "when the second look mostly repeats the first", STAB, a=changed["family", 0], b=changed["family", .8])


def better_rows() -> list[str]:
    """Lead of the better AI-led design, better learning AI, r = 0."""
    t = pick(table(AI, "better_ai"), r=0)
    rows = []
    for noise in (.02, .05, .10):
        cells = [both(*(n(100 * one(t, seed=x, k=k, turb=turb, manager_noise=noise)["ai_minus_rest"],
                          2, True) for x in SEEDS)) for k in (2, 4, 6) for turb in (0, .05)]
        rows.append(f"| {noise:.2f} | " + " | ".join(cells) + " |")
    return rows


def better_ai() -> None:
    for row in better_rows():
        text("Report 10, better learning AI", "{x}", AI, x=row)
    t = table(AI, "better_ai")
    ahead = t.groupby(["k", "turb", "manager_noise"])["ai_minus_rest"].agg(["min", "max"])
    wins = ahead[ahead["min"] > 0]
    fact("Report 10, better learning AI", "The count is the same on both seeds and at both values of `r`.",
         AI, ((ahead["min"] > 0) == (ahead["max"] > 0)).all())
    low = -100 * t[t["k"] > 2]["ai_minus_rest"]
    values = dict(a=len(wins), b=len(ahead), c=n(low.min(), 1), d=n(low.max(), 1))
    text("Report 10, better learning AI", "With this AI, a design in which the AI decides has the highest "
         "mean in {a} of 18 settings, all at K = 2", AI, a=len(wins) if set(
             wins.index.get_level_values("k")) == {2} and len(ahead) == 18 else "?")
    text("Report 10, better learning AI", "by at most {a} points", AI,
         a=n(100 * t["ai_minus_rest"].max(), 2))
    text("Report 10, better learning AI", "At K = 4 and 6 the AI-led designs are {c} to {d} points behind",
         AI, **values)
    text("Dashboard, Who should decide", "came first in {a} of {b} settings, all with K = 2, by less "
         "than 0.1 points. With K = 4 or 6 it was {c} to {d} points behind.", AI, **values)
    text("Report 8, validation", "A better learning AI came first in {a} of {b} settings, all with K = 2, by "
         "less than 0.1 points, and was {c} to {d} points behind at K = 4 and 6.", AI, **values)


CLAIM_SETS = (dial, better_ai, settings, independent, stability)
