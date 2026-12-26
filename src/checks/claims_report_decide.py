"""Report, section 5: human-AI designs."""

import re

from src.checks.claims import ci, fact, n, one, pick, rng, s, table, text

ARCH, RIGHTS, PROFILES, SECOND, JOINT = ("architectures", "decision_rights", "option_supply",
                        "second_look", "joint_second_look")
A, B = 8010, 8011


def decision_rights() -> None:
    e = table(ARCH, "ai_error")
    err = lambda k, m, tuned=True: one(e, k=k, n_train=m, tuned=tuned)["rmse"]    # noqa: E731
    text("Report 5, agents", "With 800 training configurations its error is {a} at K = 0 and {b} at K = 4", ARCH,
         a=n(err(0, 800)), b=n(err(4, 800)))
    text("Report 5, agents", "with 100 configurations its error at K = 6 was {a}, against {b} tuned", ARCH,
         a=n(err(6, 100, False)), b=n(err(6, 100)))
    text("Report 5, correction", "at K = 6 its out-of-sample error was {a} times the spread of performance", ARCH,
         a=n(err(6, 100, False) / one(e, k=6, n_train=100, tuned=False)["sd_performance"], 1))
    t = table(RIGHTS)
    m = pick(t, variant="main", seed=A)
    m2 = pick(t, variant="main", seed=B)

    def v(sec, item, k, cell, frame=m, col="value"):
        return one(frame, section=sec, item=item, k=k, cell=cell)[col]
    p4 = pick(m, section="P4a")
    fact("Report 5, P4a", "Authority is the best design in none of the six cells.", RIGHTS,
         len(p4) == 6 and (p4["hi"] < 0).all())
    text("Report 5, P4a", "by {a} (contestation, K = 2, `turb` 0 and `n_train` 800) to {b} (advisory, K = 6, u = 0)",
         RIGHTS, a=n(-p4["value"].max()), b=n(-p4["value"].min()))
    fact("Report 5, P4a", "Advisory is the strongest rival in four cells, voting and contestation in one each.", RIGHTS,
         p4["text"].value_counts().to_dict() == {"best: ADV": 4, "best: VOT": 1, "best: CON": 1})
    deg = [re.findall(r"[\d.]+", x) for x in pick(m, section="P4b")["text"]]
    text("Report 5, P4b", "contestation degrades most at K = 4 and 6: {a} and {b}", RIGHTS,
         a=n(float(deg[1][0])), b=n(float(deg[2][0])))
    text("Report 5, P4b", "Authority loses {a}, {b} and {c} at K = 2, 4 and 6", RIGHTS,
         **{q: n(float(d[1])) for q, d in zip("abc", deg)})
    p5 = [[float(x) for x in re.findall(r"0\.\d+", y)] for y in pick(m, section="P5")["text"]]
    text("Report 5, P5", "voting at K = 2 ({a} against {b}), advisory at K = 4 ({c} against {d}) and K = 6 "
         "({e} against {f})", RIGHTS, a=n(p5[0][1]), b=n(p5[0][0]), c=n(p5[1][1]), d=n(p5[1][0]), e=n(p5[2][1]),
         f=n(p5[2][0]))
    lead = {k: one(m, section="P6", k=k, item="advisory - VOT (strongest rival)") for k in (2, 4, 6)}
    text("Report 5, P6", "advisory's lead on average is {a} at K = 4 and {b} at K = 6", RIGHTS,
         a=n(lead[4]["value"], 4), b=n(lead[6]["value"], 4))
    text("Report 5, P6", "K = 4 ({a} over voting, CI {b}) and K = 6 ({c} over voting, {d})", RIGHTS,
         a=s(lead[4]["value"], 4), b=ci(lead[4], digits=4)[1:-1], c=s(lead[6]["value"], 4),
         d=ci(lead[6], digits=4)[1:-1])
    text("Report 5, P6", "At K = 2 voting beats it by {a} ({b} to {c})", RIGHTS, a=n(-lead[2]["value"], 4),
         b=n(-lead[2]["hi"], 4), c=n(-lead[2]["lo"], 4))
    share = [[int(100 * one(q, section="P6", k=k, item="share of settings advisory best")["value"] + 0.5)
              for k in (2, 4, 6)] for q in (m, m2)]
    text("Report 5, P6", "Advisory is the best design in {a}%, {b}% and {c}% of the settings at K = 2, 4 and 6 "
         "[{d}%, {e}%, {f}%]", RIGHTS, **dict(zip("abcdef", share[0] + share[1])))
    curve = lambda k, u: v("P7 curve", "synergy of best hybrid", k, f"u={u}")    # noqa: E731
    text("Report 5, P7", "synergy goes from {a} at u = 0 to a peak of {b} at u = 0.625 and back to {c} at u = 1", RIGHTS,
         a=s(curve(4, 0)), b=s(curve(4, 0.625)), c=s(curve(4, 1)))
    text("Report 5, P7", "from {a} at u = 0.25 to {b} at u = 0.875", RIGHTS, a=s(curve(6, 0.25)), b=s(curve(6, 0.875)))
    h = pick(m, section="P7", k=4)
    text("Report 5, P7", "by {a} {b} over u = 0 and by {c} {d} over u = 1", RIGHTS,
         a=n(h.iloc[0]["value"]), b=ci(h.iloc[0]), c=n(h.iloc[1]["value"]), d=ci(h.iloc[1]),
         was="by 0.016 (0.012 to 0.019) over u = 1", why="0.01545 was rounded twice")

    ma = pick(m, section="map MA")
    won = ma["item"].str.extract(r"winner (\w+) ")[0]
    text("Report 5, map", "in {a} of the {b} cells the winner is ahead by less than 0.005", RIGHTS,
         a=(ma["value"] < 0.005).sum(), b=len(ma))
    clear = ma["text"] == "distinguishable"
    text("Report 5, map", "In {a} of the 75 cells the winner can be told apart from the runner-up", RIGHTS, a=clear.sum())
    text("Report 5, map", "{a} of those {b} leads are below 0.005", RIGHTS, a=(clear & (ma["value"] < 0.005)).sum(),
         b=clear.sum())
    other = pick(m2, section="map MA").set_index(["k", "cell"])["item"].str.extract(r"winner (\w+) ")[0]
    same = (ma.set_index(["k", "cell"])["item"].str.extract(r"winner (\w+) ")[0] == other).sum()
    text("Report 5, map", "seed 8011 gives the same winner in {a} of the 75", RIGHTS, a=same)
    fact("Report 5, map", "AI only, AI authority and human only win no cell.", RIGHTS,
         set(won) <= {"ADV", "VOT", "CON"})
    precise = ma[ma["cell"].str.startswith("sigma_h=0.02,")]
    fact("Report 5, map", "advisory wins at every K and every data level", RIGHTS,
         precise["item"].str.startswith("winner ADV").all() and len(precise) == 15)
    text("Report 5, map", "At K = 2 and 4 these are the largest leads on the map, {a}.", RIGHTS,
         a=rng(precise[precise["k"].isin((2, 4))]["value"]))

    for k in (2, 4, 6, 8):
        for u in ("0", "0.5", "1"):
            i, b = (one(m, section="split", k=k, cell=f"u={u}", item=x) for x in ("information", "breadth"))
            text("Report 5, information or breadth", "| {i} ({il}, {ih}) | {b} ({bl}, {bh}) |", RIGHTS,
                 i=s(i["value"]), il=n(i["lo"]), ih=n(i["hi"]), b=s(b["value"]), bl=n(b["lo"]), bh=n(b["hi"]))
    reach = lambda u: [one(m, section="split", k=k, cell=f"u={u}", item="reach")["value"] for k in (2, 4, 6, 8)]  # noqa: E731
    text("Report 5, information or breadth", "is {a} at u = 0 and {b} at u = 1", RIGHTS, a=rng(reach(0), sign=True),
         b=rng(reach(1), sign=True))
    q = pick(m, section="split", k=(2, 4))
    fact("Report 5, information or breadth", "the information effect exceeds the breadth effect in all 10 cells", RIGHTS,
         (pick(q, item="information")["value"].to_numpy() > pick(q, item="breadth")["value"].to_numpy()).all())
    lc = pick(m, section="country range LC", cell="all 40").set_index("k")
    text("Report 5, country range", "by {a} (CI {b}) over voting at K = 4 and by {c} ({d}) over voting at K = 6", RIGHTS,
         a=n(lc.loc[4, "value"], 4), b=ci(lc.loc[4], digits=4)[1:-1], c=n(lc.loc[6, "value"], 4),
         d=ci(lc.loc[6], digits=4)[1:-1])
    text("Report 5, country range", "contestation is best on average, but only by a small {a} {b} over voting", RIGHTS,
         a=n(lc.loc[2, "value"], 4), b=ci(lc.loc[2], digits=4))

    r = pick(t, section="robustness", seed=A)
    r = r[r["variant"] != "main"]
    names = {"block": "Block structure", "retrain5": "Retrain every 5", "retrain10": "Retrain every 10",
             "retrain40": "Retrain every 40", "retrain_never": "Never retrained", "radius1": "AI radius 1",
             "radius2": "AI radius 2", "radius4": "AI radius 4", "ai_order3": "Three-way AI",
             "own_history": "Own-history training", "T120": "T = 120", "untuned": "Untuned AI (penalty 1)"}
    tests = ("P4a", "P4b", "P5", "P6", "P7", "C1", "C2", "C3")
    main = dict(zip(tests, ("not supported", "not supported", "not supported", "supported", "not supported",
                            "holds", "holds", "fails")))
    for key, label in names.items():
        found = pick(r, variant=key).drop_duplicates("item").set_index("item")["text"]
        text("Report 5, robustness", "| {l} | {c} |", RIGHTS, l=label,
             c=" | ".join("=" if found[x] == main[x] else found[x] for x in tests))
    by = {x: pick(r, item=x).drop_duplicates("variant")["text"].value_counts() for x in tests}
    text("Report 5, robustness", "P6 holds in {a} runs and P7's \"not supported\" in {b}", RIGHTS,
         a=by["P6"]["supported"], b=by["P7"]["not supported"])
    fact("Report 5, robustness", "None becomes supported in any of the 15 runs.", RIGHTS,
         all("supported" not in by[x] for x in ("P4a", "P4b", "P5")) and by["P5"].sum() == 15)


def option_supply() -> None:
    t = table(PROFILES)
    a, b = (pick(t, seed=q, variant="main").set_index("item") for q in (9009, 9010))
    us = ("0.0", "0.25", "0.5", "0.75", "1.0")
    gains = lambda f, k: [f.loc[f"S1 K={k} u={u}", "value"] for u in us]     # noqa: E731
    text("Report 5, S1", "by {a} at K = 4 and {b} at K = 6 [{c} and {d}]", PROFILES, a=rng(gains(a, 4)), b=rng(gains(a, 6)),
         c=rng(gains(b, 4)), d=rng(gains(b, 6)))
    lead = lambda f, u, d: n(f.loc[f"S3 u={u} adv-{d}", "value"])     # noqa: E731
    text("Report 5, S3", "Advisory leads the always-on shortlist by {a} and {b} and ranked single changes by {c} "
         "and {d} [{e}, {f}, {g}, {h}]", PROFILES, **{q: lead(f, u, d) for q, (f, u, d) in zip("abcdefgh", [
             (a, "0.0", "shortlist_always"), (a, "0.25", "shortlist_always"), (a, "0.0", "ranked_single"),
             (a, "0.25", "ranked_single"), (b, "0.0", "shortlist_always"), (b, "0.25", "shortlist_always"),
             (b, "0.0", "ranked_single"), (b, "0.25", "ranked_single")])})
    silent = lambda k, u: 100 * a.loc[f"silent K={k} u={u} human_contestation", "value"]     # noqa: E731
    top2 = max(us, key=lambda u: silent(2, u))
    text("Report 5, silence", "in {a}% of periods 21-60 at K = 4 in good conditions (u = 0), rising to {b}% at u = 1. "
         "At K = 6 the share is {c}% to {d}%, and at K = 2 it is {e}% to {f}%", PROFILES,
         **{q: n(silent(k, u), 0) for q, (k, u) in zip("abcdef", [(4, "0.0"), (4, "1.0"), (6, "0.0"), (6, "1.0"),
                                                                  (2, "0.0"), (2, top2)])})


def manager_second_look() -> None:
    g = table(SECOND, "h_nigeria")
    small = {4: "**loses** to advisory with a recheck, small: ", 6: "**loses** to advisory with a recheck, small: ",
             2: "**tied** with contestation: "}
    for k in (2, 4, 6):
        x, y, z = (one(g, seed=q, k=k, r=r) for q, r in ((10109, 0), (10110, 0), (10109, .8)))
        text("Report 5, Nigeria, one look for the vote", "| {k} | **loses** to advisory with a recheck: {a} {b} | "
             "**loses**: {c} {d} | {w}{e} {f} |", SECOND, k=k, a=s(x["diff"]), b=ci(x), c=s(y["diff"]), d=ci(y),
             w=small[k], e=s(z["diff"]), f=ci(z).replace("to 0", "to +0"),
             was={2: "| 2 | **loses** to advisory with a recheck: \u22120.019",
                  6: "\u22120.029 (\u22120.031 to \u22120.027)"}.get(k, ""),
             why={2: "\u22120.01849 was rounded to \u22120.019",
                  6: "\u22120.02649 was rounded to \u22120.027"}.get(k, ""))
    p = table(SECOND, "h_profiles")
    top = [pick(p, seed=q, r=0)["winner9"].value_counts() for q in (10109, 10110)]
    text("Report 5, profiles", "advisory with a recheck has the highest mean in {a} [{b}] of 24 cells", SECOND,
         a=top[0]["advisory_recheck"], b=top[1]["advisory_recheck"])
    text("Report 5, profiles", "Plain advisory wins {a} [{b}]", SECOND, a=top[0]["ai_advisory"], b=top[1]["ai_advisory"])
    text("Report 5, profiles", "Voting wins {a} [{b}]", SECOND, a=top[0]["hybrid_voting"], b=top[1]["hybrid_voting"])
    r8 = pick(p, seed=10109, r=.8)["winner9"].value_counts()
    text("Report 5, profiles", "Voting has the highest mean in {a} cells, advisory in {b} and advisory with a recheck "
         "in {c}", SECOND, a=r8["hybrid_voting"], b=r8["ai_advisory"], c=r8["advisory_recheck"])
    m = table(SECOND, "h_set_l")
    rows = [one(m, seed=q, r=0, settings="all 40", k=k) if "all 40" in set(m["settings"].astype(str)) else
            pick(m, seed=q, r=0, k=k).iloc[0] for k in (2, 4, 6) for q in (10109, 10110)]
    lv = [n(x["mean_advisory_recheck"]) for x in rows]
    text("Report 5, set L", "{a} [{b}], {c} [{d}] and {e} [{f}] at K = 2, 4 and 6", SECOND, **dict(zip("abcdef", lv)))


def joint_second_look() -> None:
    c = table(JOINT, "counts")
    group = sorted(set(c["cells_group"]))
    prof = [g for g in group if "24" in g or "profile" in g][0]
    cell = lambda q, r: one(c, seed=q, r=r, cells_group=prof)     # noqa: E731
    w = lambda x: " / ".join(str(int(x[k])) for k in ("advisory_wins", "voting_wins", "not_told_apart"))  # noqa: E731
    big = lambda x: f"{int(x['advisory_wins_not_small'])} / {int(x['voting_wins_not_small'])}"     # noqa: E731
    text("Report 5, both look twice", "not told apart | {a} [{b}] | {c} [{d}] |", JOINT, a=w(cell(11109, 0)),
         b=w(cell(11110, 0)), c=w(cell(11109, .8)), d=w(cell(11110, .8)))
    text("Report 5, both look twice", "advisory / voting | {a} [{b}] | {c} [{d}] |", JOINT, a=big(cell(11109, 0)),
         b=big(cell(11110, 0)), c=big(cell(11109, .8)), d=big(cell(11110, .8)))
    h = table(JOINT, "head_to_head")
    for k in (2, 4, 6):
        x = [one(h, seed=q, r=r, scope="set L", k=k)["diff"] for r in (0, .8) for q in (11109, 11110)]
        text("Report 5, both look twice", "| Set L, K = {k} | {a} [{b}] | {c} [{d}] |", JOINT, k=k,
             **dict(zip("abcd", map(s, x))))
    for k in (2, 4, 6):
        x = [one(h, seed=q, r=r, scope="profile", country="NGA", k=k) for r in (0, .8) for q in (11109, 11110)]
        note = lambda y: (", not told apart" if y["lo"] <= 0 <= y["hi"]      # noqa: E731
                          else ", small" if abs(y["diff"]) < .005 else "")
        text("Report 5, Nigeria, both look twice", "| {k} | {a} {ai}{an} [{b}{bn}] | {c} {ci}{cn} [{d}{dn}] |", JOINT,
             k=k, a=s(x[0]["diff"]), ai=ci(x[0], sign=True), an=note(x[0]), b=s(x[1]["diff"]), bn=note(x[1]),
             c=s(x[2]["diff"]), ci=ci(x[2]), cn=note(x[2]), d=s(x[3]["diff"]), dn=note(x[3]))
    p = table(JOINT, "profiles")
    top = {(q, r): pick(p, seed=q, r=r)["winner10"].value_counts() for q in (11109, 11110) for r in (0, .8)}
    get = lambda q, r, d: int(top[q, r].get(d, 0))     # noqa: E731
    text("Report 5, all ten", "has the highest mean in {a} [{b}] of 24 profile cells, plain advisory in {c} [{d}], "
         "voting in {e} [{f}] and voting with a recheck in {g} [{h}]", JOINT,
         **{z: get(q, 0, d) for z, (d, q) in zip("abcdefgh", [(d, q) for d in (
             "advisory_recheck", "ai_advisory", "hybrid_voting", "voting_recheck") for q in (11109, 11110)])})
    text("Report 5, all ten", "plain advisory {a} [{b}], advisory with a recheck {c} [{d}], voting with a recheck {e} "
         "[{f}], voting {g} [{h}] and the always-on shortlist {i} [{j}]", JOINT,
         **{z: get(q, .8, d) for z, (d, q) in zip("abcdefghij", [(d, q) for d in (
             "ai_advisory", "advisory_recheck", "voting_recheck", "hybrid_voting", "shortlist_always")
             for q in (11109, 11110)])})
    clear = [((x["lead10"] >= .005) & (x["lead10_lo"] > 0)) for x in (pick(p, seed=q, r=0) for q in (11109, 11110))]
    text("Report 5, all ten", "Only {a} [{b}] of these leads reach 0.005 with an interval above zero", JOINT,
         a=clear[0].sum(), b=clear[1].sum())
    g = table(JOINT, "gains")
    g = pick(g, scope="profile", country="NGA")
    span = lambda q, r, d: rng(pick(g, seed=q, r=r, comparison=d)["diff"])      # noqa: E731
    adv, vot = "advisory_recheck - ai_advisory", "voting_recheck - hybrid_voting"
    text("Report 5, all ten", "it adds {a} to advisory [{b}] and {c} to voting [{d}]. At `r` = 0.8 it adds {e} [{f}] "
         "and {g} [{h}]", JOINT, a=span(11109, 0, adv), b=span(11110, 0, adv), c=span(11109, 0, vot),
         d=span(11110, 0, vot), e=span(11109, .8, adv), f=span(11110, .8, adv), g=span(11109, .8, vot),
         h=span(11110, .8, vot))


CLAIM_SETS = (decision_rights, option_supply, manager_second_look, joint_second_look)
