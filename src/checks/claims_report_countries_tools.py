"""Report, sections 6 (country profiles) and 7 (prediction tools)."""

from src.checks.claims import both, ci, fact, n, one, pick, s, table, text

PROFILES, SEARCH, SECOND, ML, ML1 = ("country_profiles", "who_searches", "second_look", "prediction_tools", "prediction_tools_first")


def profiles() -> None:
    """The first runs (six designs, any gain enough), as counts only."""
    t = table(PROFILES, "country")
    a, b = pick(t, seed=9009), pick(t, seed=9010)
    where = "Report 10, corrections"
    fact(where, "Advice or voting had the highest mean in all 24 results, with the same winner on both seeds", PROFILES,
         t["winner"].isin(("ai_advisory", "hybrid_voting")).all()
         and (a["winner"].to_numpy() == b["winner"].to_numpy()).all())
    text(where, "advice in {a} and voting in {b}", PROFILES, a=(a["winner"] == "ai_advisory").sum(),
         b=(a["winner"] == "hybrid_voting").sum())
    clear = [((q["lead"] >= .005) & (q["lead_lo"] > 0)).sum() for q in (a, b)]
    text(where, "at least 0.005 with an interval above zero in {a} [{b}]", PROFILES, a=clear[0], b=clear[1])
    c = table(PROFILES, "channel")
    c["size"] = c["change"].abs()
    first = c.loc[c.groupby(["seed", "country", "k"])["size"].idxmax()]
    most = [(pick(first, seed=q)["channel"] == "infrastructure").sum() for q in (9009, 9010)]
    text(where, "noise changed the gap between voting and advice the most in {a} [{b}] of the 24 results", PROFILES,
         a=most[0], b=most[1])


def by_profile_search() -> None:
    t = table(SEARCH, "countries")
    where = "Report 6, who should search"
    for code, name in (("C", "Centralized"), ("D", "Decentralized"), ("M4", "Modular \u03c44"),
                       ("M1", "Modular \u03c41")):
        cells = [both(*(str((pick(t, seed=q, attention=att)["winner"] == code).sum()) for q in (9109, 9110)))
                 for att in ("budget", "full")]
        text(where, "| {n} | {c} |", SEARCH, n=name, c=" | ".join(cells))
    s2 = table(SECOND, "countries")
    won = [(pick(s2, seed=q, attention=att)["fair_winner"] == "M1cap").sum()
           for att in ("budget", "full") for q in (10109, 10110)]
    text(where, "capped modular \u03c41 comes first in {a} [{b}] of 96 cells with budget attention and in {c} [{d}] with "
         "full attention", SECOND, **dict(zip("abcd", won)))


def tools() -> None:
    w = table(ML, "wins")
    names = {"voting_recheck": "Voting with a recheck", "ai_advisory": "Advisory",
             "advisory_recheck": "Advisory with a recheck", "hybrid_voting": "Voting", "human_only": "Human only",
             "shortlist_always": "Always-on shortlist", "human_recheck": "Human with a recheck",
             "human_contestation": "Contestation", "ai_only": "AI only", "ai_authority": "Authority"}
    for code, name in names.items():
        c = [f"{int(one(w, tool=2, seed=11010, group=g, design=code)['wins'])} "
             f"[{int(one(w, tool=2, seed=11011, group=g, design=code)['wins'])}]"
             for g in ("all", "r < 0.5", "r >= 0.5")]
        text("Report 7, wins", "| {n} | {c} |", ML, n=name, c=" | ".join(c))
    near = [int(one(w, tool=2, seed=q, group="all", design=d)["within_0.005"])
            for d in ("ai_only", "ai_authority") for q in (11010, 11011)]
    text("Report 7, wins", "in {a} [{b}] and {c} [{d}] settings, about 1%", ML, **dict(zip("abcd", near)))
    v = table(ML, "second_look_by_noise")
    for lo, hi in ((.01, .04), (.04, .06), (.06, .08), (.08, .10), (.10, .15)):
        c = []
        for g in ("r < 0.5", "r >= 0.5"):
            x, y = (one(v[(v["noise_low"] - lo).abs() < 1e-9], seed=q, group=g) for q in (11010, 11011))
            c.append(f"{s(x['diff'])} [{s(y['diff'])}]" + (", not told apart" if x["lo"] <= 0 <= x["hi"] else ""))
        text("Report 7, advice or a vote by noise", "| {l:.2f} to {h:.2f} | {c} |", ML, l=lo, h=hi, c=" | ".join(c))
    one_ = pick(w, tool=1, group="all")
    x = [f"{int(one(one_, seed=11010, design=d)['wins'])} [{int(one(one_, seed=11011, design=d)['wins'])}]"
         for d in ("M1cap", "CR", "C", "DR", "D", "M4cap")]
    text("Report 7, wins", "capped modular \u03c41 wins {a} of 1,200, `CR` {b}, centralized {c}, `DR` {d}, "
         "decentralized {e}, capped modular \u03c44 {f}", ML, **dict(zip("abcdef", x)))

    t, old = table(ML, "test"), table(ML1, "test")
    rows = {"best_single": "Best single design", "hand_rule": "Hand rule", "logistic": "Logistic regression",
            "tree3": "Tree, depth 3", "forest": "Random forest", "boosting": "Gradient boosting",
            "oracle": "Training-seed winner (noise floor)"}
    for code, name in rows.items():
        c = []
        for tool in (1, 2):
            r = one(t, tool=tool, picker=code)
            c.append(f"{n(r['mean_loss'], 4)} {ci(r, 'loss_lo', 'loss_hi', 4)} | {n(r['p95_loss'])} | "
                     f"{n(100 * r['near_best'], 0)}% | *{n(one(old, tool=tool, picker=code)['mean_loss'], 4)}*")
        text("Report 7, comparison", "| {n} | {c} |", ML, n=name, c=" | ".join(c))
    ratio = [one(t, tool=k, picker=x)["mean_loss"] / one(t, tool=k, picker="boosting")["mean_loss"]
             for k in (1, 2) for x in ("best_single", "hand_rule")]
    words = {8: "eight", 22: "twenty-two"}
    text("Report 7, comparison", "loses roughly {a} to {b} times as much as gradient boosting does", ML,
         a=words[round(min(ratio))], b=words[round(max(ratio))],
         was="loses roughly eight to twenty times as much",
         why="the ratios run from 8.3 to 22.1, and they compare with gradient boosting only")
    p = table(ML, "w1")
    a, b = pick(p, seed=10109).iloc[0], pick(p, seed=10110).iloc[0]
    text("Report 7, W1", "{a} against {b} on seed 10109: {c} less {d}. On seed 10110, {e} against {f}: {g} less {h}",
         ML, a=n(a["final_version"], 4), b=n(a["first_version"], 4), c=n(a["first_minus_final"], 4),
         d=ci(a, digits=4), e=n(b["final_version"], 4), f=n(b["first_version"], 4),
         g=n(b["first_minus_final"], 4), h=ci(b, digits=4))
    r = table(ML, "range")
    left = {"Tool 1: \u03c3 > 0.10": (1, "sigma > 0.10"), "Tool 1: A \u2264 3": (1, "A <= 3"),
            "Tool 1: K \u2265 7": (1, "K >= 7"), "Tool 2: manager's noise > 0.10": (2, "sigma_h > 0.10"),
            "Tool 2: B = 2": (2, "budget = 2"), "Tool 2: K \u2265 7": (2, "K >= 7")}
    for label, (tool, region) in left.items():
        q = pick(r, tool=tool, left_out=region).set_index("picker")
        text("Report 7, outside the range", "| {l} | {n} | {c} |", ML, l=label, n=int(q["n"].iloc[0]),
             c=" | ".join(n(q.loc[x, "mean_loss"], 4) for x in
                          ("best_single", "hand_rule", "logistic", "tree3", "forest", "boosting")),
             **(dict(was="| 0.0183 | 0.0051 | 0.0021 |", why="0.002048 was rounded twice")
                if region == "budget = 2" else {}))
    imp = pick(table(ML, "importance"), picker="boosting")
    i1, i2 = (pick(imp, tool=k).set_index("feature")["importance"] for k in (1, 2))
    text("Report 7, features", "*Tool 1:* \u03c3 ({a}), crossing links ({b}), head office's attention A ({c}), `r` ({d})",
         ML, a=n(i1["sigma"], 4), b=n(i1["crossing"], 4), c=n(i1["A"], 4), d=n(i1["r"], 4))
    text("Report 7, features", "*Tool 2:* the manager's noise ({a}), K ({b}), the budget B ({c}), move cost ({d})", ML,
         a=n(i2["sigma_h"], 4), b=n(i2["k"], 4), c=n(i2["budget"], 4), d=n(i2["move_cost"], 4))
    c1, c8 = table(ML, "countries"), table(ML, "countries_r08")
    for code, name in list(rows.items())[:6]:
        x = [one(c1, tool=1, picker=code, seed=q) for q in (10109, 10110)]
        y = [one(c1, tool=2, picker=code, seed=q) for q in (11109, 11110)]
        z = [one(c8, tool=2, picker=code, seed=q) for q in (11109, 11110)]
        loss = lambda v: f"{n(v[0]['mean_loss'], 4)} [{n(v[1]['mean_loss'], 4)}]"     # noqa: E731
        near = lambda v: both(*(f"{n(100 * q['near_best'], 0)}%" for q in v))        # noqa: E731
        text("Report 7, country check", "| {n} | {a} | {b} | {c} | {d} | {e} |", ML, n=name, a=loss(x), b=near(x),
             c=loss(y), d=near(y), e=loss(z))
    d = pick(table(ML, "country_detail"), tool=1, seed=10109)
    text("Report 7, country check", "It picks the simulated best design in {a} of 192 cells", ML,
         a=(d["boosting_pick"] == d["simulated_best"]).sum())
    curve = pick(table(ML, "learning_curve"), picker="boosting")
    lc = [n(x, 4) for tool in (1, 2) for x in pick(curve, tool=tool).sort_values("n_train")["mean_loss"]]
    text("Report 7, more data", "gradient boosting lost {a}, {b}, {c} and {d} (Tool 1) and {e}, {f}, {g} and {h} "
         "(Tool 2)", ML, **dict(zip("abcdefgh", lc)))


CLAIM_SETS = (profiles, by_profile_search, tools)
