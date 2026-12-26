"""Report, section 4: who searches."""

from src.checks.claims import both, ci, fact, n, one, pick, removed, rng, s, table, text

ARCH, SEARCH, SECOND = "architectures", "who_searches", "second_look"
STRUCT = [("block", 0), ("block", 2), ("block", 4), ("block", 6), ("block", 8),
          ("random", 0), ("random", 2), ("random", 4), ("random", 6), ("random", 8)]


def early() -> None:
    b = table(ARCH, "baseline").set_index("k")
    text("Report 4", "The mean number of local optima rises from exactly one at K = 0 to {a} at K = 8",
         ARCH, a=n(b.loc[8, "n_local_optima"], 0))
    text("Report 4", "to {a} at K = 2, {b} at K = 4, {c} at K = 6 and {d} at K = 8, while the share of "
         "searches that find the global optimum drops from 100% to {e}%", ARCH,
         **{x: n(b.loc[k, "final_mean"]) for x, k in zip("abcd", (2, 4, 6, 8))},
         e=n(100 * b.loc[8, "share_reached_global"], 0))
    text("Report 4", "(from {a} at K = 0 to {b} at K = 8 in the baseline runs)", ARCH,
         a=n(b.loc[0, "global_max_raw"], 2), b=n(b.loc[8, "global_max_raw"], 2))
    fact("Report 4", "after about two periods at K = 8 against six at K = 0", ARCH,
         round(b.loc[8, "converged_period_mean"]) == 2 and round(b.loc[0, "converged_period_mean"]) == 6)

    d = table(ARCH, "designs")

    def v(metric, design, structure, k, col="value"):
        return one(d, metric=metric, design=design, structure=structure, k=k)[col]
    loss = {(st, k): -v("level", "decentralized", st, k, "diff_vs_centralized")
            for st in ("block", "random") for k in (2, 4, 6, 8)}
    text("Report 4", "On random landscapes it rises from {a} of the optimum at K = 2 to {b} at K = 8; on "
         "block landscapes from zero at K = 2 to {c} at K = 8", ARCH, a=n(loss["random", 2]),
         b=n(loss["random", 8]), c=n(loss["block", 8]))
    fact("Report 4", "the decentralized firm's loss grows with interdependence", ARCH,
         all(loss[st, a] < loss[st, b] for st in ("block", "random") for a, b in ((2, 4), (4, 6), (6, 8))))
    fact("Report 4", "Modular coordination every four periods lies between the two at every K \u2265 4", ARCH,
         all(v("level", "decentralized", st, k) < v("level", "modular_tau4", st, k)
             < v("level", "centralized", st, k) for st in ("block", "random") for k in (4, 6, 8)))
    text("Report 4", "in about half the time, {a} periods against {b} at K = 2", ARCH,
         a=n(v("speed", "decentralized", "block", 2), 1), b=n(v("speed", "centralized", "block", 2), 1))
    text("Report 4", "the standard deviation of the level is {a}, against {b} for centralized firms", ARCH,
         a=n(v("variance", "decentralized", "random", 6)), b=n(v("variance", "centralized", "random", 6)))
    designs = ("centralized", "decentralized", "modular_tau4", "modular_tau1")
    for label, metric, digits in (("Speed (periods), block / random", "speed", 1),
                                  ("SD across landscapes, block / random", "variance", 3),
                                  ("Recovery, periods 51-55, block / random", "recovery", 3),
                                  ("Level, periods 91-100, block / random", "level_end", 3)):
        text("Report 4, table K = 6", "| " + label + " | {c} |", ARCH, c=" | ".join(
            f"{n(v(metric, x, 'block', 6), digits)} / {n(v(metric, x, 'random', 6), digits)}"
            for x in designs))
    for st in ("block", "random"):
        text("Report 4, table K = 6", "| Level, {st} | {c} |", ARCH, st=st,
             c=" | ".join(n(v("level", x, st, 6)) for x in designs))
    text("Report 4, table K = 6", "| Still changing at period 50, block / random | {c} |", ARCH, c=" | ".join(
        f"{n(100 * v('instability', x, 'block', 6), 0)}% / {n(100 * v('instability', x, 'random', 6), 0)}%"
        for x in designs))
    gap = [v("level", "modular_tau4", "block", k) - v("level", "modular_tau1", "block", k) for k in (4, 6, 8)]
    text("Report 4", "coordinating every four periods beats coordinating every period, by {a}", ARCH, a=rng(gap))
    fact("Report 4", "the centralized firm recovers best after the shock and stays highest to period 100", ARCH,
         all(v(m, "centralized", st, k) > max(v(m, x, st, k) for x in designs[1:])
             for m in ("recovery", "level_end")
             for st, k in (("block", 4), ("block", 6), ("block", 8), ("random", 2), ("random", 4),
                           ("random", 6), ("random", 8))))
    t = table(ARCH, "temporary")
    late = pick(t, k=(4, 6, 8))
    text("Report 4", "from between {a} and {b} at `T0 = 1` to between {c} and {d} at `T0 = 20`", ARCH,
         a=n(pick(late, t0=1)["gain"].min()), b=n(pick(late, t0=1)["gain"].max()),
         c=n(pick(late, t0=20)["gain"].min()), d=n(pick(late, t0=20)["gain"].max()))
    fact("Report 4", "the 95% confidence interval excludes zero in every cell", ARCH, (late["ci_low"] > 0).all())
    fact("Report 4", "There is a small gain, about 0.005, on random landscapes at K = 2", ARCH,
         0.003 < pick(t, structure="random", k=2)["gain"].mean() < 0.007)


def who_searches() -> None:
    p = table(SEARCH, "predictions").set_index("prediction")
    fact("Report 4", "Every prediction held in every cell", SEARCH,
         p["supported"].all() and (p["holds_9109"] == p["of_9109"]).all()
         and (p["holds_9110"] == p["of_9110"]).all())
    for u, count in (("U1", 24), ("U2", 4), ("U3", 8), ("U4", 16), ("U5", 6), ("U6", 24), ("D1", 16)):
        r = p.loc[u]
        fact("Report 4, predictions", f"| **Supported** | {count} of {count}", SEARCH,
             r["holds_9109"] == r["of_9109"] == count == r["holds_9110"], )
    text("Report 4, predictions", "Block K 2, \u03c3 0.05: centralized \u2212 modular {a} {b} [seed 9110]", SEARCH,
         a=s(p.loc["U1", "closest_diff"]), b=ci(p.loc["U1"], "closest_lo", "closest_hi"))
    text("Report 4, predictions", "\u03c3 0.10: decentralized \u2212 centralized {a} {b}", SEARCH,
         a=s(p.loc["U2", "closest_diff"]), b=ci(p.loc["U2"], "closest_lo", "closest_hi"))
    text("Report 4, predictions", "Random K 2, \u03c3 0.10: {a} {b} [seed 9110]", SEARCH,
         a=s(p.loc["U4", "closest_diff"]), b=ci(p.loc["U4"], "closest_lo", "closest_hi"))
    text("Report 4, predictions", "Block K 2: {a} {b}", SEARCH,
         a=s(p.loc["U5", "closest_diff"]), b=ci(p.loc["U5"], "closest_lo", "closest_hi"))
    text("Report 4, predictions", "Random K 4, \u03c3 0.10, \u03c1 1: {a} {b}", SEARCH,
         a=s(p.loc["D1", "closest_diff"]), b=ci(p.loc["D1"], "closest_lo", "closest_hi"))

    m = table(SEARCH, "best_design_map")
    wins = {x: m[m["seed"] == x]["winner"].value_counts() for x in (9109, 9110)}
    a, b = wins[9109], wins[9110]
    text("Report 4", "It is best in {a} of the map's 800 cells [{b}].", SEARCH, a=a["M1"], b=b["M1"])
    text("Report 4", "Centralized search is best in {a} [{b}] cells", SEARCH, a=a["C"], b=b["C"])
    text("Report 4", "Decentralized is best in {a} [{b}]", SEARCH, a=a["D"], b=b["D"])
    text("Report 4", "Modular \u03c44 is best in {a} [{b}]", SEARCH, a=a["M4"], b=b["M4"])
    tied = [m[(m["seed"] == x) & m["tied_with"].notna()].shape[0] for x in (9109, 9110)]
    text("Report 4", "In {a} [{b}] cells the winner is tied", SEARCH, a=tied[0], b=tied[1])
    fair = pick(m, seed=9109)["winner_fair"].value_counts(), pick(m, seed=9110)["winner_fair"].value_counts()
    text("Report 4", "leaves it best in {a} [{b}]", SEARCH, a=fair[0]["M1"], b=fair[1]["M1"])

    c = table(SEARCH, "crossover")
    for st, k in STRUCT:
        cells = []
        for A, sg in ((12, .05), (12, .10), (4, .05), (4, .10), (2, .10)):
            u, w = (one(c, seed=x, structure=st, k=k, sigma=sg, A=A) for x in (9109, 9110))
            cells.append(both(*(crossover(r["cross_best"]) for r in (u, w))))
        text("Report 4, crossovers", "| {st} {k} | {c} |", SEARCH, st=st, k=k, c=" | ".join(cells))

    split = table(SEARCH, "three_step_split")
    for st, k in (("block", 2), ("block", 4), ("block", 6), ("random", 2), ("random", 4), ("random", 6)):
        text("Report 4, three steps", "| {st} {k} | {c} |", SEARCH, st=st, k=k, c=split_row(split, st, k))

    q = table(SEARCH, "p3")
    x, y = pick(q, seed=9109), pick(q, seed=9110)
    text("Report 4, P3", "It dominates in **{a} of 96 cells [{b} of 96]**", SEARCH, a=x["m4_dominates"].sum(),
         b=y["m4_dominates"].sum())
    by = lambda t, r, A: t[(abs(t["rho"] - r) < .01) & (t["A"] == A)]["m4_dominates"].sum()   # noqa: E731
    text("Report 4, P3", "the counts are {a} (\u03c1 1, A 12), {b} (\u03c1 1, A 4), {c} (\u03c1 1/\u221a3, A 12) "
         "and {d} (\u03c1 1/\u221a3, A 4)", SEARCH, **{z: f"{by(x, r, A)} [{by(y, r, A)}]" for z, r, A in
                                             (("a", 1, 12), ("b", 1, 4), ("c", .577, 12), ("d", .577, 4))})
    fact("Report 4, P3", "Every cell where it dominates is on block landscapes with K \u2264 4", SEARCH,
         ((q[q["m4_dominates"]]["structure"] == "block") & (q[q["m4_dominates"]]["k"] <= 4)).all())
    cols = ("C", "D", "M4")
    text("Report 4, P3", "(periods 41-50 minus 51-55) | {c} |", SEARCH,
         c=" | ".join(n(x[f"drop_{v}"].mean()) for v in cols))
    text("Report 4, P3", "| Level after the shock (51-55) | **{a}** | {b} | {c} |", SEARCH,
         **{z: n(x[f"post_{v}"].mean()) for z, v in zip("abc", cols)})
    text("Report 4, P3", "| Level at the end (91-100) | **{a}** | {b} | {c} |", SEARCH,
         **{z: n(x[f"end_{v}"].mean()) for z, v in zip("abc", cols)})
    best = x["best_post"].value_counts()
    fast = x["best_recovery"].value_counts()
    text("Report 4, P3", "| Cells with the highest level after the shock | **{a}** | {b} | {c} |", SEARCH,
         a=best["C"], b=best["D"], c=best["M4"])
    text("Report 4, P3", "| Cells with the shortest recovery | {a} | {b} | **{c}** |", SEARCH,
         a=fast["C"], b=fast["D"], c=fast["M4"])


def crossover(kind: str) -> str:
    return "units win at every \u03c1" if kind == "localized at all rho" else kind


def split_row(split, st: str, k: int) -> str:
    a, b = (one(split, seed=x, structure=st, k=k, sigma=0.05) for x in (9109, 9110))
    return " | ".join([f"{s(a['total'])} [{s(b['total'])}]"] + [
        f"{s(a[c])} {ci(a, c + '_lo', c + '_hi')} [{s(b[c])}]"
        for c in ("fewer_options", "own_payoff", "simultaneous")])


def second_look() -> None:
    p = table(SECOND, "predictions").set_index("prediction")
    fact("Report 4, second look", "V1-V6 were written after a prototype", SECOND,
         p["supported"].all() and list(p["of_10109"]) == [6, 6, 16, 4, 24, 6])
    for v, label in (("V1", "Random K 2: {a} {b}"), ("V3", "modular \u03c41 \u2212 `CR` {a} {b}"),
                     ("V4", "Block K 4, \u03c1 1: {a} {b}"), ("V5", "Block K 2, \u03c3 0.05, \u03c1 1/\u221a3: {a} {b}"),
                     ("V6", "Block K 6: {a} {b}")):
        r = p.loc[v]
        text("Report 4, second look", label, SECOND, a=s(r["closest_diff"]), b=ci(r, "closest_lo", "closest_hi"))
    c = table(SECOND, "map_counts")

    def cells(which, design, seed):
        found = pick(c, map=which, design=design, seed=seed)["cells"]
        return int(found.iloc[0]) if len(found) else 0
    rows = (("Centralized", "C", "C"), ("`CR`", "CR", "CR"), ("Decentralized", "D", "D"),
            ("`DR`", "DR", "DR"), ("Winner tied with another design", "(tied)", "(tied)"))
    for label, code, fair in rows:
        cell = [f"{cells(w, code if 'fair' not in w else fair, 10109)} "
                f"[{cells(w, code if 'fair' not in w else fair, 10110)}]"
                for w in ("who-searches designs, new seeds", "second look", "second look, fair")]
        if code in ("CR", "DR"):
            cell[0] = "\u2014"
        text("Report 4, best-design counts", "| {c} |", SECOND, c=" | ".join(cell))
    text("Report 4, best-design counts", "| Modular \u03c41 | {a} | {b} [{c}] | **{d} [{e}]** | {f} [{g}] (capped) |",
         SECOND, a=cells("who-searches runs", "M1", 9109), b=cells("who-searches designs, new seeds", "M1", 10109),
         c=cells("who-searches designs, new seeds", "M1", 10110), d=cells("second look", "M1", 10109),
         e=cells("second look", "M1", 10110), f=cells("second look, fair", "M1cap", 10109),
         g=cells("second look, fair", "M1cap", 10110))
    m = table(SECOND, "second_look_map")
    a, b = pick(m, seed=10109), pick(m, seed=10110)
    m1 = lambda t, A: ((t["winner"] == "M1") & (t["A"] == A)).sum()       # noqa: E731
    text("Report 4, second look", "Its {t} [{u}] wins are at A = 2 ({a} [{b}]), 4 ({c} [{d}]), 6 ({e} [{f}]) and "
         "12 ({g} [{h}])", SECOND, t=(a["winner"] == "M1").sum(), u=(b["winner"] == "M1").sum(), a=m1(a, 2), b=m1(b, 2),
         c=m1(a, 4), d=m1(b, 4), e=m1(a, 6), f=m1(b, 6), g=m1(a, 12), h=m1(b, 12))
    head = [(t["units_minus_head_hi"] < 0).sum() for t in (a, b)]
    unit = [(t["units_minus_head_lo"] > 0).sum() for t in (a, b)]
    text("Report 4, second look", "Head office is ahead with a CI above zero in {a} [{b}] of 800 cells, the units "
         "in {c} [{d}]", SECOND, a=head[0], b=head[1], c=unit[0], d=unit[1])
    cr = lambda t, sg: ((t["winner"] == "CR") & (t["sigma"] == sg)).sum()      # noqa: E731
    text("Report 4, second look", "It wins {a}, {b} and {c} cells at \u03c3 = 0.05, 0.10 and 0.15 [{d}, {e}, {f}]", SECOND,
         a=cr(a, .05), b=cr(a, .10), c=cr(a, .15), d=cr(b, .05), e=cr(b, .10), f=cr(b, .15))
    low = [((t["winner"] == "C") & (t["sigma"] <= .02)).sum() for t in (a, b)]
    all_ = [(t["winner"] == "C").sum() for t in (a, b)]
    text("Report 4, second look", "{a} of its {b} [{c} of {d}] cells have \u03c3 \u2264 0.02", SECOND,
         a=low[0], b=all_[0], c=low[1], d=all_[1])
    w = lambda d: (a["winner"] == d).sum()      # noqa: E731
    x = lambda d: (b["winner"] == d).sum()      # noqa: E731
    text("Report 4, second look", "it is best in {a} [{b}] of 800 cells, against {c} for centralized, {d} for `CR` "
         "and {e} for `DR`", SECOND, a=w("M1"), b=x("M1"), c=w("C"), d=w("CR"), e=w("DR"))
    g = table(SECOND, "gain_sigma")
    hi = pick(g, seed=10109, k=(2, 4, 6), sigma=0.10)
    text("Report 4, second look", "At \u03c3 = 0.10, `CR` gains {a} (A = 12) and {b} (A = 4)", SECOND,
         a=rng(pick(hi, comparison="CR12 - C12")["diff"]), b=rng(pick(hi, comparison="CR4 - C4")["diff"]))
    lo = pick(g, seed=10109, k=(2, 4, 6), sigma=0.02, comparison="CR12 - C12")["diff"]
    text("Report 4, second look", "`CR` with A = 12 does worse than centralized by {a} at K 2-6", SECOND, a=rng(-lo))
    dr = pick(g, seed=10109, k=(2, 4, 6), sigma=0.05, comparison="DR@1 - D@1")["diff"]
    text("Report 4, second look", "at \u03c3 = 0.05 it gains {a} over decentralized at \u03c1 = 1", SECOND, a=rng(dr))
    r = pick(table(SECOND, "gain_r"), seed=10109, structure="block", k=4, sigma=0.10, comparison="CR12 - C12")
    r0 = one(g, seed=10109, structure="block", k=4, sigma=0.10, comparison="CR12 - C12")["diff"]
    v = [r0] + [one(r, r=q)["diff"] for q in (0.5, 0.8, 0.95)]
    text("Report 4, second look", "at block K = 4, \u03c3 = 0.10 is {a}, {b}, {c} and {d} at r = 0, 0.5, 0.8 and 0.95",
         SECOND, **{z: s(q) for z, q in zip("abcd", v)})
    looks = table(SECOND, "looks")

    def look(design, sigma, column="total_looks"):
        return n(one(looks, design=design, sigma=sigma)[column], 1).replace(".0", "")
    text("Report 4, looks used", "| 12 / {a} | 12 / {b} |", SECOND, a=look("CR12", .05), b=look("CR12", .10),
         was="| 12 / 11.8 | 12 / 11.9 |", why="11.747 was rounded to 11.8")
    text("Report 4, looks used", "| 4 / {a} | 4 / {b} |", SECOND, a=look("CR4", .05), b=look("CR4", .10),
         was="| 4 / 3.5 | 4 / 3.7 |", why="3.649 was rounded to 3.7")
    text("Report 4, looks used", "| 12 / {a} | 12 / {b} |", SECOND, a=look("DR@1", .05), b=look("DR@1", .10))
    text("Report 4, looks used", "| 12 + {a} | 12 + {b} |", SECOND, a=look("M1@1", .05, "head_looks"),
         b=look("M1@1", .10, "head_looks"))
    cross = table(SECOND, "crossover")
    CROSS.clear()
    for st, k in (("block", 0), ("block", 2), ("block", 4), ("block", 6), ("random", 0), ("random", 2)):
        for sg, A in ((.05, 12), (.10, 12), (.05, 4), (.10, 4), (.10, 2)):
            a, b = (one(cross, seed=z, structure=st, k=k, sigma=sg, A=A) for z in (10109, 10110))
            CROSS.append((st, k, sg, A, crossover(a["cross"]), crossover(b["cross"]),
                          crossover(a["cross_who_searches"])))
    row = {(st, k): "" for st, k, *_ in CROSS}
    for st, k, sg, A, x, y, old in CROSS:
        if x.startswith("units"):
            word = x + (f" ({old})" if not old.startswith("units") else "")
        elif x.startswith("none"):
            word = x + (f" ({old})" if not old.startswith("none") else "")
        else:
            word = both(x, y.replace("units win at every", "every")) + f" ({old.replace('none in range', 'none')})"
        row[st, k] += f" {word} |"
    for (st, k), cells_ in row.items():
        text("Report 4, crossovers with a second look", "| {st} {k} |{c}", SECOND, st=st, k=k, c=cells_,
             **(dict(was="| **0.48** (none) |", why="the repeat run gives 0.47, which was not shown")
                if (st, k) == ("block", 6) else {}))
    t = table(SECOND, "countries")
    for att, line in (("budget", "With a second look: {a} [{b}] of 96"),
                      ("full", "modular \u03c41 is first in {a} [{b}] of 96 cells, `CR` in {c} [{d}]")):
        q = [pick(t, seed=z, attention=att)["winner"].value_counts() for z in (10109, 10110)]
        text("Report 4, second look", line, SECOND, a=q[0]["M1"], b=q[1]["M1"], c=q[0]["CR"], d=q[1]["CR"])
    noisy = pick(t, seed=10109, attention="budget", country=("NGA", "ETH", "TZA", "SEN"))["winner"].value_counts()
    text("Report 4, second look", "and {a} of the 48 cells of the four noisiest profiles (`DR` {b}, `CR` {c})", SECOND,
         a=noisy["M1"], b=noisy["DR"], c=noisy["CR"])
    units = lambda z, att: pick(t, seed=z, attention=att)["winner"].isin(("D", "DR", "M4")).sum()   # noqa: E731
    text("Report 4, second look", "the units alone come first in {a} [{b}] of 96 cells with budget attention and "
         "{c} [{d}] with full attention", SECOND, a=units(10109, "budget"), b=units(10110, "budget"),
         c=units(10109, "full"), d=units(10110, "full"))


CROSS: list = []
def removals() -> None:
    why = "a cause was stated that no run tested"
    removed("Report 4, P3", "It drops less because it sits lower", "who_searches", why)
    removed("Report 4, P3", 'drops less and "recovers" sooner because it starts lower', "who_searches", why)
    old = "true for the six designs of the first country runs; section 6 now has the check with all ten"
    removed("Report 5, limits", "Only seven of 24 profile-by-K verdicts are stable across them",
            "country_stability", old)
    removed("Report 6, notes", "The sensitivity draws were not rerun with", "country_stability",
            "they were rerun in the validation")


CLAIM_SETS = (removals, early, who_searches, second_look)
