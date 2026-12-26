"""Report section 4, "Or simply harder to convince?": the threshold runs."""

from src.checks.claims import both, fact, n, one, pick, rng, table, text

BAR, WHERE = "thresholds", "Report 4, the bar"
SEEDS = (12110, 12111)
FIRMS = ("second look", "simple rule", "tuned bar", "second look, tuned bar")
LINKS = {"many": "Several links to other units (384)", "few": "One link (64)",
         "none": "No links (192)"}
VERSIONS = ("none", "simple", "tuned")
PREDICTIONS = {
    "X1": "One look with a tuned bar beats one look without by at least 2 points",
    "X2": "It gives at least 60% of the gain from a fresh second look",
    "X3": "At `r` = 0.8 it beats the second look by at least 1 point",
    "X4": "A fresh second look with a tuned bar beats one look with a tuned bar"}


def gains():
    return pick(table(BAR, "p1_gains"), A=(4, 12))


def gain_rows() -> list[str]:
    t = table(BAR, "p1_table")
    rows = []
    for sigma, r in ((.02, 0), (.05, 0), (.10, 0), (.10, .5), (.10, .8), (.15, 0), (.15, .8)):
        cells = [both(*(n(100 * one(t, seed=x, sigma=sigma, r=r, firm=f)["mean"], 1, True)
                        for x in SEEDS)) for f in FIRMS]
        rows.append(f"| {sigma:.2f}, {r:g} | " + " | ".join(cells) + " |")
    return rows


def prediction_rows() -> list[str]:
    v = table(BAR, "verdicts").set_index("prediction")
    rows = []
    for name, words in PREDICTIONS.items():
        q = v.loc[name]
        full = q["supported"] and all(q[f"holds_{x}"] == q[f"of_{x}"] == 12 for x in SEEDS)
        close = q["closest"].split(" (")[0]
        value = (f"{100 * q['share']:.0f}%" if name == "X2" else
                 f"{n(100 * q['diff'], 1, True)} points ({n(100 * q['lo'], 1)} to {n(100 * q['hi'], 1)})")
        rows.append(f"| {name} | {words} | **{'Supported' if full else 'Not supported'}** | "
                    f"{close}: {value} |")
    return rows


def count_rows() -> list[str]:
    t = table(BAR, "p2_counts").set_index(["seed", "version", "links"])
    return [f"| {label} | " + " | ".join(
        both(*(f"{t.loc[(x, v, links), 'head']:.0f} / {t.loc[(x, v, links), 'units']:.0f}"
               for x in SEEDS)) for v in VERSIONS) + " |" for links, label in LINKS.items()]


def values() -> dict[str, str]:
    """The numbers in the running text."""
    g = pick(gains(), sigma=.10).pivot(index=["r", "seed", "structure", "k", "A"], columns="firm",
                                       values="diff")
    share = 100 * g["tuned bar"][0.0] / g["second look"][0.0]
    stale = 100 * (g["tuned bar"] - g["second look"])[0.8]
    extra = 100 * (g["second look, tuned bar"] - g["tuned bar"])[0.0]
    clean = -100 * pick(table(BAR, "p1_table"), sigma=.02, r=0, firm="simple rule")["mean"]
    t = table(BAR, "p2_counts").set_index(["seed", "version", "links"])
    many = [100 * t.loc[(x, "tuned", "many"), "head"] / t.loc[(x, "tuned", "many"), "conditions"]
            for x in SEEDS]
    best = pick(table(BAR, "p2_best"), best="M1cap").groupby(["seed", "version"])["cells"].sum()
    main = share.xs(SEEDS[0], level="seed")
    return {"SHARE": f"{share.min():.0f}% to {share.max():.0f}%", "MAIN": f"{main.min():.0f}% to {main.max():.0f}%", "X3": rng(stale, 1),
            "X4": rng(extra, 1), "CLEAN": both(*(n(x, 1) for x in clean)),
            "MANY": both(*(f"{x:.0f}%" for x in many)),
            "M1T": both(*(f"{best[x, 'tuned']:.0f}" for x in SEEDS)),
            "M1N": both(*(f"{best[x, 'none']:.0f}" for x in SEEDS))}


def second_look_or_bar() -> None:
    for row in gain_rows() + prediction_rows() + count_rows():
        text(WHERE, "{x}", BAR, x=row)
    v = values()
    text(WHERE, "At noise 0.10 the tuned bar gives {SHARE} of what a fresh second look gives, over both "
         "seeds ({MAIN} on the main seed). If the second look mostly repeats the first mistake, the bar is better by {X3} points.", BAR, **v)
    text(WHERE, "A fresh second look still adds something: {X4} points on top of a tuned bar, over both seeds.", BAR, **v)
    t = table(BAR, "p1_table").pivot(index=["seed", "sigma", "r"], columns="firm", values="mean")
    fresh = t.xs(0, level="r")
    text(WHERE, "With nearly clean data (0.02) the best bar is zero, and the simple rule costs {CLEAN} "
         "points.", BAR, **v)
    fact(WHERE, "On top of a fresh second look the simple rule lowers the gain at every noise level.",
         BAR, (fresh["second look, simple rule"] < fresh["second look"]).all())


def head_office_or_units() -> None:
    v = values()
    holds = pick(table(BAR, "p2_holds"), version="tuned").iloc[0]
    text(WHERE, "It fails the rule fixed in advance (head office wins more than 95% of the conditions "
         "with several links): {MANY} with a tuned bar.", BAR,
         MANY=v["MANY"] if not holds["holds"] else "?")
    c = table(BAR, "p2_cells")
    c["gap"] = c["units_minus_head"]
    gap = c.groupby("version")["gap"].mean()
    many = pick(c, version="tuned", links="many")
    clear = many["rho"].astype(float) < 1
    fact(WHERE, "The units gain more from a bar, and they win where they see their own results more "
         "clearly than head office does.", BAR,
         gap["tuned"] > gap["none"] and clear[many["lo"] > 0].all())
    fact(WHERE, "Where they see no more clearly, head office wins all 96.", BAR,
         (many[~clear].groupby("seed")["head_wins"].agg(lambda x: x.astype(bool).sum()) == 96).all())
    text(WHERE, "is again the most frequent winner, in {M1T} of 640 conditions against {M1N} without a "
         "bar.", BAR, **v)


def noisiest(name: str = "p3_by_noise"):
    t = pick(table(BAR, name), group="all")
    return t[t["noise_low"] > .099]


def joint_rows() -> list[str]:
    t = noisiest()
    return [f"| {label} | " + " | ".join(both(*(
        n(-100 * one(t, seed=x, version=v, looks=looks)["diff"], 1, True) for x in SEEDS))
        for v in VERSIONS) + " |" for looks, label in (("twice", "Manager checks twice"),
                                                       ("once", "Nobody checks twice"))]


def ai_values() -> dict[str, str]:
    j = noisiest("p3_joint")

    def lead(looks, version, rival):
        return both(*(n(100 * one(j, seed=x, looks=looks, joint_version=version, rival=rival)["diff"], 1, True)
                      for x in SEEDS))
    c = table(BAR, "p3_changes").set_index(["seed", "version"])
    w = pick(table(BAR, "p3_wins"), group="all")
    checks = w[w["design"].str.endswith("_recheck")].groupby(["seed", "version"])["wins"].sum()
    loss = w[w["version"] == "tuned"].pivot(index="seed", columns="design", values="mean_loss")
    cost = [100 * (loss[a] - loss[b]).loc[x] for x in SEEDS for a, b in (
        ("human_recheck", "human_only"), ("advisory_recheck", "ai_advisory"),
        ("voting_recheck", "hybrid_voting"))]
    alone = [100 * one(j, seed=x, looks=k, joint_version="tuned", rival=r)["diff"] for x in SEEDS
             for k, r in (("twice", "human_recheck"), ("once", "human_only"))]
    return {"J2": lead("twice", "none", "advisory_recheck"), "J1": lead("once", "none", "ai_advisory"),
            "ALONE": rng(alone, 1),
            "CH": both(*(f"{c.loc[(x, 'tuned'), 'best_changes']:.0f}" for x in SEEDS)),
            "YARD": f"{pick(table(BAR, 'p3_changes'), seed=0)['best_changes'].iloc[0]:.0f}",
            "BEHIND": both(*(f"{c.loc[(x, 'tuned'), 'old_best_behind_0.005']:.0f}" for x in SEEDS)),
            "R1": both(*(f"{checks[x, 'tuned']:.0f}" for x in SEEDS)),
            "R0": both(*(f"{checks[x, 'none']:.0f}" for x in SEEDS)), "COST": rng(cost, 1)}


def human_or_ai() -> None:
    for row in joint_rows():
        text(WHERE, "{x}", BAR, x=row)
    v = ai_values()
    h = table(BAR, "p3_holds").set_index(["finding", "version"])
    h["holds"] = h["holds"].astype(str) == "True"
    w = pick(table(BAR, "p3_wins"), group="all", design=("ai_only", "ai_authority"))
    fact(WHERE, "**Finding 3 holds.** A design in which the AI decides is best in none of the 200 settings, "
         "whichever rule is used.", BAR, w["wins"].sum() == 0 and set(w["settings"]) == {200}
         and all(h.loc[(3, x), "holds"] for x in VERSIONS))
    lead = [-100 * one(noisiest(), seed=x, version="tuned", looks="twice")["diff"] for x in SEEDS]
    fact(WHERE, "**Finding 4 holds with a tuned bar, but its second half becomes weak.** It passes the rule "
         "fixed in advance, yet with a second check the joint decision's lead is too close to call. With the "
         "simple rule it fails.", BAR,
         h.loc[(4, "tuned"), "holds"] and not h.loc[(4, "simple"), "holds"] and 0 < max(lead) < .5)
    text(WHERE, "Against advice with a tuned bar, a joint decision without one has no lead left ({J2} points "
         "with a second check, {J1} without).", BAR, **v)
    fact(WHERE, "When both have a tuned bar a small lead remains, so the AI's view still adds a little.", BAR,
         (pick(noisiest("p3_joint"), joint_version="tuned",
               rival=("advisory_recheck", "ai_advisory"))["lo"] > 0).all())
    text(WHERE, "Over a manager alone with a tuned bar it keeps {ALONE} points.", BAR, **v)
    text(WHERE, "**The best design changes in {CH} of 200 settings** (between seeds, without a bar: "
         "{YARD}). In {BEHIND} the old best is at least half a point behind.", BAR, **v)
    text(WHERE, "Designs in which someone checks twice are best in {R1} settings instead of {R0}. Once the bar "
         "fits, a second check costs {COST} points on average.", BAR, **v)


CLAIM_SETS = (second_look_or_bar, head_office_or_units, human_or_ai)
