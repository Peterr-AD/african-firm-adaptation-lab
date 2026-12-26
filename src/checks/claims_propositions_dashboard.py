"""Report 8, propositions file and dashboard."""

import math

from src.checks.claims import (both, ci, fact, n, one, pick, removed, rendered_findings, rng, table,
                               text)

ARCH, RIGHTS, PROFILES, SENS, SUPPLY, SEARCH, SECOND, JOINT, ML, ML1, AI = (
    "architectures", "decision_rights", "country_profiles", "country_sensitivity", "option_supply",
    "who_searches", "second_look", "joint_second_look", "prediction_tools", "prediction_tools_first",
    "ai_accuracy")
BAR, SET, LOOKS = "thresholds", "all_settings", "equal_looks"


def readme() -> None:
    w = pick(table(ML, "wins"), tool=2, group="all", design=("ai_only", "ai_authority"))
    fact("Report 8, advice or a vote", "was never the best arrangement in 800 simulated settings", ML,
         w["wins"].sum() == 0 and set(w["settings"]) == {800})
    p = pick(table(ML, "w1"), seed=10109).iloc[0]
    text("Report 8, advice or a vote", "({a} instead of {b} points)", ML, a=n(100 * p["final_version"], 2),
         b=n(100 * p["first_version"], 2))
    c = table(JOINT, "counts")
    c = pick(c, seed=11109, r=.8, cells=24).iloc[0]
    text("Report 8, advice or a vote", "advice wins {a} of the 24 profile results and voting {b}", JOINT,
         a=int(c["advisory_wins"]), b=int(c["voting_wins"]),
         was="a manager who takes the AI's advice then still comes out ahead or level, but mostly by less than half",
         why="true only when the second look is fresh; at r = 0.8 voting wins 6 of 24 profile results")
    m = table(SECOND, "map_counts")
    now = one(m, map="second look", seed=10109, design="M1")["cells"] / 800
    old = one(m, map="who-searches designs, new seeds", seed=10109, design="M1")["cells"] / 800
    fact("Report 8, the second look", "is best in about a fifth of the conditions instead of about three fifths", SECOND,
         .17 < now < .23 and .57 < old < .63)
    g = table(SECOND, "h_nigeria")                              # the noisiest of the eight profiles
    fact("Report 8, the second look", "with very noisy data a fresh second look at one's own pick did better than a joint "
         "decision without one, and a repeated one did not", SECOND,
         pick(g, r=0)["hi"].max() < 0 and pick(g, r=.8)["diff"].abs().max() < .005)
    t = table(ML1, "test")
    best = pick(t, picker=("logistic", "forest", "boosting"))["near_best"]
    text("Report 8, the second look", "within half a point of the best in {a}-{b}% of cases", ML1, a=n(100 * best.min(), 0),
         b=n(100 * best.max(), 0))
    ratio = [one(t, tool=k, picker=x)["mean_loss"] / one(t, tool=k, picker="boosting")["mean_loss"]
             for k in (1, 2) for x in ("best_single", "hand_rule")]
    words = {14: "fourteen", 26: "twenty-six"}
    text("Report 8, the second look", "lost about {a} to {b} times as much as gradient boosting", ML1, a=words[round(min(ratio))],
         b=words[round(max(ratio))], was="lost fifteen to twenty-five times as much",
         why="the ratios in the table run from 13.7 to 26.2, and they compare "
             "with gradient boosting only")
    pr = table(SEARCH, "predictions")
    fact("Report 8, who should search", "All seven predictions fixed in advance held on both seeds", SEARCH,
         len(pr) == 7 and pr["supported"].all())
    q = pick(table(SEARCH, "p3"), seed=9109)
    fact("Report 8, who should search", "They often recovered fastest, but to a lower level than head office.", SEARCH,
         q["best_recovery"].value_counts().idxmax() == "M4" and q["post_M4"].mean() < q["post_C"].mean()
         and q["end_M4"].mean() < q["end_C"].mean(),
         was="They lost less only because they had less to lose.",
         why="a cause was stated that no run tested; the measured facts are given instead")
    x = pick(table(SUPPLY), seed=9009, variant="main")
    x = x[x["item"].str.match(r"silent K=4 .*human_contestation")]["value"] * 100
    text("Report 8, option supply", "in {a}-{b}% of periods at moderate interdependence", SUPPLY, a=n(x.min(), 0), b=n(x.max(), 0))
    y = table(SENS)
    text("Report 8, option supply", "{a} of 24 profile results were stable with the six original designs", SENS,
         a=(y["verdict"] == "stable").sum(), was="7 of 24 profile results were stable. These",
         why="the count holds for six designs, before anyone could check twice")
    fact("Report 8, option supply", "the best arrangement was always either the manager deciding with AI advice or deciding "
         "jointly with the AI", PROFILES, table(PROFILES, "country")["winner"].isin(("ai_advisory", "hybrid_voting")).all())
    fact("Report 8, who should decide", "Handing the decision to the AI never came out best", RIGHTS,
         not pick(table(RIGHTS), section="map MA")["item"].str.contains("winner (?:AUT|AI)").any())
    old_claims = (
        ("adapt better under uneven African institutional conditions. It combines",
         "no result measures African conditions; the firms are simulated"),
        ("Institutional unevenness enters through four channels", "since the calibration was repaired there are five, and no delay"),
        ("in one of four ways (advisory, authority, contestation, voting)", "ten designs are compared"),
        ("(Mesa optional)", "Mesa, XGBoost, SHAP, Plotly and seaborn are not used by any code"))
    for sentence, why in old_claims:
        removed("README, introduction", sentence, "the code and technical report section 6", why)


def propositions() -> None:
    m = pick(table(RIGHTS), variant="main", seed=8010)
    p4 = pick(m, section="P4a")["value"]
    text("Propositions, P4", "Another design beats it in all six, by {a} to {b} of the optimum, and AI advisory is", RIGHTS,
         a=n(-p4.max()), b=n(-p4.min()))
    d = pick(m, section="P4b")["text"].str.extract(r"authority ([\d.]+)")[0].astype(float)
    text("Propositions, P4", "authority loses {a}, {b} and {c} at K = 2, 4 and 6. Human contestation loses as much", RIGHTS,
         **dict(zip("abc", map(n, d))))
    x = pick(m, section="P5")["text"].str.extract(r"contestation ([\d.]+), top \w+ ([\d.]+)").astype(float)
    text("Propositions, P5", "{a} against {b} for voting at K = 2, {c} against {d} for advisory at K = 4, and {e} "
         "against {f} for advisory at K = 6", RIGHTS, **dict(zip("abcdef", [n(v) for v in x.to_numpy().ravel()])))
    k4, k6 = (one(m, section="P6", k=k, item="advisory - VOT (strongest rival)") for k in (4, 6))
    text("Propositions, P6", "at K = 4 ({a} over voting, 95% CI {b}) and K = 6 ({c} over voting, {d})", RIGHTS,
         a=n(k4["value"], 4, True), b=ci(k4, digits=4)[1:-1], c=n(k6["value"], 4, True), d=ci(k6, digits=4)[1:-1])
    h = pick(m, section="P7", k=4)
    text("Propositions, P7", "exceeds u = 0 by {a} {b} and u = 1 by {c} {d}", RIGHTS, a=n(h.iloc[0]["value"]),
         b=ci(h.iloc[0]), c=n(h.iloc[1]["value"]), d=ci(h.iloc[1]), was="u = 1 by 0.016 (0.012 to 0.019)",
         why="0.01545 was rounded twice")
    q = table(SEARCH, "p3")
    a, b = pick(q, seed=9109), pick(q, seed=9110)
    text("Propositions, P3", "in {a} of 96 cells (seed 9109) and {b} of 96 (seed 9110)", SEARCH,
         a=a["m4_dominates"].sum(), b=b["m4_dominates"].sum())
    text("Propositions, P3", "The modular firm drops less ({a} against {b} on average), but it stays lower: {c} "
         "against {d} after the shock.", SEARCH, a=n(a["drop_M4"].mean()), b=n(a["drop_C"].mean()),
         c=n(a["post_M4"].mean()), d=n(a["post_C"].mean()),
         was="on average) because it sits lower", why="a cause was stated that no run tested")
    c = table(SECOND, "map_counts")
    v = {(s, m_, d_): int(one(c, seed=s, map=m_, design=d_)["cells"]) for s, m_, d_ in (
        (10109, "second look", "M1"), (10110, "second look", "M1"),
        (10109, "who-searches designs, new seeds", "M1"), (10110, "who-searches designs, new seeds", "M1"))}
    text("Propositions, P2", "modular \u03c41 is best in {a} [{b}] of 800 map cells instead of {c} [{d}]",
         SECOND, **dict(zip("abcd", v.values())))
    c = table(BAR, "p2_counts").set_index(["version", "links", "seed"])[["head", "units"]].astype(int)

    def won(version, links, side):
        return both(*(str(c.loc[(version, links, x), side]) for x in (12110, 12111)), always=True)

    text("Propositions, P2 note", "Head office then wins {a} of the 384 conditions with several links across units "
         "instead of {b}, the units {c} instead of {d}. With one link the units win {e} of 64 and head office {f}. "
         "With separate problems the units win {g} of 192.", BAR, a=won("tuned", "many", "head"),
         b=won("none", "many", "head"), c=won("tuned", "many", "units"), d=won("none", "many", "units"),
         e=won("tuned", "few", "units"), f=won("tuned", "few", "head"), g=won("tuned", "none", "units"))
    m1 = pick(table(BAR, "p2_best"), best="M1cap").groupby(["version", "seed"])["cells"].sum().astype(int)
    text("Propositions, P2 note", "is again the most frequent winner, in {a} [{b}] of 640 conditions instead of "
         "{c} [{d}].", BAR, a=m1["tuned", 12110], b=m1["tuned", 12111], c=m1["none", 12110], d=m1["none", 12111])
    y = [pick(table(JOINT, "head_to_head"), seed=11109, scope="set L", r=0, k=k)["diff"].item() for k in (2, 4, 6)]
    text("Propositions, P6 note", "by {a}, {b} and {c} over voting with a recheck", JOINT, **dict(zip("abc", map(n, y))))
    removed("Propositions, end", "P2 is the novel organization-design claim", "plan, section 14.11",
            "nothing is called new before the literature check; P2 is a question and was answered")
    removed("Propositions, end", "Open decisions for you", "none",
            "an early note on open questions that have been settled")


def dashboard() -> None:
    q = pick(table(SEARCH, "p3"), seed=9109)
    fact("Dashboard, Method", "They often recovered fastest, but to a lower level than head office.", SEARCH,
         q["best_recovery"].value_counts().idxmax() == "M4" and q["post_M4"].mean() < q["post_C"].mean(),
         was="They dropped less, but only because they had less to lose.",
         why="a cause was stated that no run tested")
    removed("Dashboard, Overview", "set to levels suggested by public indicators for eight African countries",
            "plan 14.8 and 15.4", "only the eight profiles are; the simulated settings cover wide ranges")
    removed("Dashboard, Overview", "When decisions in one unit affect the others, a head office", SECOND,
            "the count covers only decisions with more than one link to other units; with one it is close to even")
    m = pick(table(BAR, "p2_cells"), version="tuned", links="many")
    even = m[m["rho"].astype(float) == 1]
    fact("Dashboard, Overview", "Where units see their own results no more clearly than head office does, head office "
         "won every condition with several links.", BAR, len(even) == 192 and (even["hi"] < 0).all(),
         was="The few conditions with several links that head office does not win are those where it can study very "
             "few options and the units see much more clearly.",
         why="true without a bar; with one, head office also loses some with 6 or 12 options")
    twelve = pick(table(BAR, "p1_gains"), sigma=.10, A=(4, 12))
    twelve = twelve.pivot(index=["seed", "structure", "k", "A", "r"], columns="firm", values="diff")
    fresh, stale = twelve.xs(0, level="r"), twelve.xs(.8, level="r")
    fact("Dashboard, Method", "A head office that judges every option afresh, looks once and asks for a clearly bigger gain gets most of the same "
         "benefit, and more than a second look that mostly repeats the first.", BAR,
         (fresh["tuned bar"] > .5 * fresh["second look"]).all()
         and (stale["tuned bar"] > stale["second look"]).all())
    best = pick(table(BAR, "p2_cells"), version="tuned").groupby("seed")["best"].agg(lambda x: x.value_counts().idxmax())
    fact("Dashboard, Method", "When every design also asked for the gain that suits its noise, it was again the most "
         "frequent winner", BAR, set(best) == {"M1cap"})
    clean = pick(table(BAR, "p1_chosen"), sigma=.02, firm="tuned bar")
    fact("Dashboard, The second check", "With nearly clean data (0.02) the best rule is to act on any gain.", BAR,
         set(clean["bar"]) == {0})
    s = table(ML, "second_look_by_noise")
    s = pick(s, group="all")
    fact("Dashboard, Who should decide", "Taking the AI's advice works better while the manager sees results fairly "
         "clearly.", ML, (s[s["noise_high"] < .061]["lo"] > .005).all())
    fact("Dashboard, Who should decide", "When the data are very noisy, averaging the manager's view with the AI's "
         "works better.", ML, (s[s["noise_low"] > .099]["hi"] < -.005).all())
    g = table(JOINT, "gains")
    g = pick(g, scope="set L", seed=11109)
    top = g.groupby(["r", "k", "comparison"])["diff"].mean().unstack()
    fact("Dashboard, The second check", "The joint decision gains least", JOINT,
         (top.idxmin(axis=1) == "voting_recheck - hybrid_voting").all())
    w = pick(table(SUPPLY), variant="main")
    gains = w[w["item"].str.match(r"S1 K=[46] u=")]
    fact("Dashboard, Who should decide", "even ones it doubts, the firm keeps moving and performs better", SUPPLY,
         (gains["lo"] > 0).all())
    # the plain sentences under the four headlines of the first page
    where = "Dashboard, Overview"
    fact(where, "When information is foggy, a firm that asks for a clearly bigger gain gets most of the benefit of checking twice, "
         "if it knows how foggy its information is.", BAR, (fresh["tuned bar"] > .7 * fresh["second look"]).all())
    links = pick(table(BAR, "p2_counts"), version="tuned").set_index(["seed", "links"])[["conditions", "head", "units"]].astype(int)
    many, none = links.xs("many", level="links"), links.xs("none", level="links")
    fact(where, "When the departments (units) are closely connected, head office usually does better. When each unit's problems are "
         "its own, the units do better by themselves.", BAR, (many["head"] > .9 * many["conditions"]).all()
         and (none["units"] > .95 * none["conditions"]).all())
    led = pick(table(SET, "p3_wins"), group="all", range="all 800", design=("ai_only", "ai_authority"))
    fact(where, "In 800 simulated settings it was never best to let this AI decide alone, or with a manager who can only block "
         "large losses.", SET, led["wins"].sum() == 0 and set(led["settings"]) == {800} and set(led["version"]) >= {"none", "tuned"})
    late = pick(table(SET, "p3_by_noise"), group="all", looks="twice", version=("none", "tuned"), range="all 800")
    late = late[late["noise_low"] > .099].pivot(index="seed", columns="version", values="diff")
    fact(where, "When both ways ask for a clear gain, most of that lead goes away, and what is left is too close to call.", SET,
         (-late["tuned"] < .5 * -late["none"]).all() and (late["tuned"].abs() < .005).all())
    m1 = table(SECOND, "map_counts")
    fact("Dashboard, Method", "Once other designs could check twice too, it was best in far fewer conditions.", SECOND,
         one(m1, seed=10109, map="second look", design="M1")["cells"]
         < .4 * one(m1, seed=10109, map="who-searches designs, new seeds", design="M1")["cells"])
    e = table(ARCH, "ai_error")
    fact("Dashboard, Method", "made its predictions worse than a plain average when it had little data", ARCH,
         (lambda r: r["rmse"] > r["sd_performance"])(one(e, tuned=False, k=6, n_train=100)))
    base = table(ARCH, "designs")
    base = base[(base["metric"] == "level") & (base["design"] == "decentralized")]
    fact("Dashboard, Method", "firms whose units search alone lose more than firms led by head office", ARCH,
         (base[base["k"] >= 4]["diff_vs_centralized"] < 0).all())


def overview() -> None:
    """The four findings, recomputed here from the result tables, not from the
    dashboard's own small tables."""
    t = pick(table(BAR, "p1_gains"), sigma=.10, A=(4, 12))
    t = t.pivot(index=["r", "seed", "structure", "k", "A"], columns="firm", values="diff")
    bar, second, both = t["tuned bar"], t["second look"], t["second look, tuned bar"]
    share = 100 * (bar / second)[0.0]
    text("Dashboard, Overview finding 1", "If it judges every option afresh, at a noise of 0.10, asking for a clearly bigger gain before it changes anything "
         "adds {a} to {b} points over both seeds, {c}% to {d}% of what a fresh second check adds with the same "
         "attention.", BAR, a=n(100 * bar.min(), 1), b=n(100 * bar.max(), 1), c=n(share.min(), 0),
         d=n(share.max(), 0),
         was="a head office that checks its choice a second time before acting gains 3.7 to 5.7 points, "
             "but at most 0.6 when the second look almost repeats the first mistake.",
         why="true, but it left out that most of the gain needs no second look")
    fact("Dashboard, Overview finding 1", "Checking twice adds more only when the second look is really "
         "fresh.", BAR, (second > bar)[0.0].all() and (both > bar)[0.0].all()
         and (second < bar)[0.5].all() and (second < bar)[0.8].all() and (both - bar)[0.8].mean() < 0)
    c = pick(table(BAR, "p2_counts"), seed=12110).set_index(["version", "links"])[
        ["conditions", "head", "units"]].astype(int)
    cells = pick(table(BAR, "p2_cells"), seed=12110, version="tuned")
    lead = cells["mean_M1cap"] - cells[["mean_C", "mean_CR", "mean_D", "mean_DR"]].max(axis=1)
    mixed = lead > 0
    equal = pick(table(LOOKS, "by_limit"), run="main", window="late", bars="tuned", links="all")
    limit = int(equal["conditions"].iloc[0])
    equal = equal.sort_values("limit").groupby("arrangement")["first"].agg(lambda x: "{:.0f}, {:.0f} and {:.0f}".format(*x))
    text("Dashboard, Overview finding 2", "When each decision has several links to other units, a head "
         "office that searches itself usually does better than units searching alone: in {a} of {b} "
         "simulated conditions if each side asks for the gain that suits its noise, and in {c} if any "
         "gain is enough. With a single such link the units do better a little more often: in {d} of "
         "{e}, against {f} for head office. When the units' problems are separate, the units do better "
         "in {g} of {h}. In a mix of the two, units propose and head office picks. If everyone may use "
         "the same number of looks per period, this mix seldom comes first: with 6, 9 and 12 looks in {k} of {l} "
         "conditions. Head office alone comes first in {m} of them, and the units alone in {o}. Without a common "
         "limit the mix came first most often, in "
         "{i} of {j} conditions, but it could then use more looks than the others.", f"{BAR}, {LOOKS}",
         i=int(mixed.sum()), j=len(mixed), k=equal["propose"], l=limit, m=equal["head"], o=equal["units"], a=c.loc[("tuned", "many"), "head"], b=c.loc[("tuned", "many"), "conditions"],
         c=c.loc[("none", "many"), "head"], d=c.loc[("tuned", "few"), "units"],
         e=c.loc[("tuned", "few"), "conditions"], f=c.loc[("tuned", "few"), "head"],
         g=c.loc[("tuned", "none"), "units"], h=c.loc[("tuned", "none"), "conditions"],
         was="With a single such link it is close to even: head office does better in 33 of 64, the units in 28.",
         why="true without a bar; the units gain more from one, so the count moves towards them")
    wins = pick(table(ML, "wins"), tool=2, group="all", design=("ai_only", "ai_authority"))
    again = pick(table(SET, "p3_wins"), group="all", range="all 800", design=("ai_only", "ai_authority"))
    dial = table(AI, "dial")
    ahead = dial[dial["ai_minus_rest"] > 0]
    own = table(AI, "learning_ai_errors")
    own = own[own["ai"] != "better AI"]["near_sd"]
    t = table(AI, "better_ai")
    won = t.groupby(["k", "turb", "manager_noise"])["ai_minus_rest"].min()
    better = "two" if set(won[won > 0].index.get_level_values("k")) == {2} else "?"
    text("Dashboard, Overview finding 3", "was {a} the best of ten arrangements in {b} simulated "
         "settings. That holds if any gain is enough, and also if each arrangement asks for the gain that suits "
         "its noise. A much more accurate AI can come first, with an error of {c} or less against {d} "
         "to {e} for this one, but only by less than {f} points. A better learning AI got there "
         "only when each decision depended on just {g} others. Both of these assume that any gain is "
         "enough.", f"{ML}, {AI}, {SET}",
         a="never" if wins["wins"].sum() + again["wins"].sum() == 0 and set(again["settings"]) == {800} else "not never", b=int(wins["settings"].iloc[0]),
         c=n(ahead["s"].max(), 2), d=n(own.min(), 2), e=n(own.max(), 2),
         f=n(math.floor(1000 * ahead["ai_minus_rest"].max() + 1) / 10, 1),
         g=better)
    old = pick(table(ML, "second_look_by_noise"), group="all")
    b = pick(table(SET, "p3_by_noise"), group="all", looks="twice", version=("none", "tuned"), range="all 800")
    clear, noisy = b[b["noise_high"] < .061], b[b["noise_low"] > .099]
    fact("Dashboard, Overview finding 4", "Taking the AI's advice works better while the manager sees "
         "results fairly clearly.", f"{ML}, {SET}",
         (old[old["noise_high"] < .061]["lo"] > .005).all() and (clear["lo"] > .005).all())
    lead = -100 * pick(noisy, seed=12110).set_index("version")["diff"]
    text("Dashboard, Overview finding 4", "Once the manager's data are very noisy, deciding jointly with the "
         "AI works better, by {a} points on average if any gain is enough. If both ask for the gain that "
         "suits their noise, that lead shrinks to {b} points{c}.", SET, a=n(lead["none"], 1), b=n(lead["tuned"], 2),
         c=", too close to call" if (noisy["hi"] < 0).all() and lead["tuned"] < .5 else "?",
         was="and deciding jointly with the AI works better once the manager's data are very noisy.",
         why="true, but most of the lead comes from being harder to convince")


def with_thresholds() -> None:
    """Report 8, "Is it the second look, or being harder to convince?"."""
    where = "Report 8, harder to convince"
    t = pick(table(BAR, "p1_gains"), sigma=.10, A=(4, 12))
    t = t.pivot(index=["r", "seed", "structure", "k", "A"], columns="firm", values="diff")
    share = 100 * (t["tuned bar"] / t["second look"])[0.0]
    text(where, "one look with the right bar gives {a}% to {b}% of what a fresh second look gives, and beats a "
         "second look that mostly repeats the first by {c} points, over both seeds", BAR, a=n(share.min(), 0), b=n(share.max(), 0),
         c=rng(100 * (t["tuned bar"] - t["second look"])[0.8], 1))
    fact(where, "All four predictions fixed in advance held", BAR,
         (table(BAR, "verdicts")["supported"].astype(str) == "True").all())
    c = pick(table(BAR, "p2_counts"), links="many", seed=12110).set_index("version")
    text(where, "head office wins {a} of the {b} conditions with several links instead of {c}, which fails the "
         "limit of 95% set in advance", BAR, a=int(c.loc["tuned", "head"]), b=int(c.loc["tuned", "conditions"]),
         c=int(c.loc["none", "head"]) if c.loc["tuned", "head"] < .95 * c.loc["tuned", "conditions"] else "?")
    few = pick(table(BAR, "p2_counts"), links="few", version="tuned")
    fact(where, "With one link the units now win more often than head office.", BAR, (few["units"] > few["head"]).all())
    w = pick(table(BAR, "p3_wins"), group="all")
    fact(where, "An AI that decides was best in none of the 200 settings run again (later: of all 800).", BAR,
         pick(w, design=("ai_only", "ai_authority"))["wins"].sum() == 0)
    b = pick(table(BAR, "p3_by_noise"), group="all", looks="twice", seed=12110)
    b = b[b["noise_low"] > .099].set_index("version")["diff"]
    text(where, "the joint decision's lead over advice falls from {a} to {b} points", BAR, a=n(-100 * b["none"], 1),
         b=n(-100 * b["tuned"], 1))
    q = pick(table(BAR, "p3_changes"), seed=12110, version="tuned").iloc[0]
    changes = {"a": f"{q['best_changes']:.0f}", "b": f"{q['old_best_behind_0.005']:.0f}"}
    text(where, "in {a} of the 200 settings, and in {b} of them by at least half a point", BAR, **changes)
    twice = pick(w[w["design"].str.endswith("_recheck")], seed=12110).groupby("version")["wins"].sum()
    text(where, "Designs in which someone checks twice are best in {a} settings instead of {b}.", BAR,
         a=int(twice["tuned"]), b=int(twice["none"]))
    text("Report 5, threshold note", "the joint decision's lead at high noise falls from {a} to {b} points", BAR,
         a=n(-100 * b["none"], 1), b=n(-100 * b["tuned"], 1))
    loss = pick(w, version="tuned", seed=12110).set_index("design")["mean_loss"]
    pairs = (("human_recheck", "human_only"), ("advisory_recheck", "ai_advisory"), ("voting_recheck", "hybrid_voting"))
    fact("Dashboard, The second check", "a second check no longer helps", BAR,
         all(loss[x] > loss[y] for x, y in pairs))
    fact("Dashboard, Method", "When both also ask for the gain that suits their noise, most of that last lead goes away.", BAR,
         0 < -b["tuned"] < .5 * -b["none"])


def main_findings() -> None:
    """The findings of the Overview page: in full in the technical report, in
    short in the README."""
    lines = rendered_findings().strip().splitlines()
    for i in range(1, 5):
        fact(f"Report 8, main finding {i}", f"{i}. {lines[i - 1]}", "the Overview page", True)
        fact(f"README, finding {i}", f"{i}. {lines[i + 3]}", "the Overview page", True)
    c = pick(table("threshold_checks", "ca_changes"), version="tuned").set_index("r")["changed"].astype(int)
    text("README, limits", "{a} of 24 results change", "threshold_checks", a=c[0])


CLAIM_SETS = (readme, with_thresholds, main_findings, propositions, dashboard, overview)
