"""The four findings: the website's headline (`headline`), one plain sentence
(`plain`), in full (`text`), and short with the main numbers (`short`, for the
two-page summary and the README). Every number in a sentence is read from a
table in app/data. A finding is listed only if it holds on both seeds, which
`tests/test_dashboard_data.py` checks."""

from __future__ import annotations

import math

from components import data, theme
from src.dashboard import summaries


def memory_gains(noise: float) -> dict:
    """What the tuned bar adds on average (points) for a head office with and
    without a memory of its looks, main seed."""
    t = data.table("memory_gains")
    t = t[(t["seed"] == data.SEEDS["memory"][0]) & (t["sigma"] == noise)]
    t = 100 * t.set_index(["version", "attention"])["diff"]
    return {"with": t["bar, with memory", "all"], "without": t["bar, no memory", "all"],
            "with, all options": t["bar, with memory", "12"]}


def own_threshold(noise: float) -> dict:
    """Average gain (points) of the firms that know their noise and of those
    that find their own threshold, and the share of a fresh second look's gain
    that each gets (%), main seed."""
    t = data.table("own_threshold")
    t = t[(t["seed"] == data.SEEDS["objections"][0]) & (t["sigma"] == noise)]
    gain = 100 * t.set_index("firm")["diff"]
    return {"gain": gain, "share": 100 * gain / gain["second look"]}


def bar_for_a_learner() -> float:
    """The most that a tuned bar adds, in points, to a head office with a right
    prior view of untried options and a right idea of its noise."""
    t = data.table("prior_view").pivot(index=["seed", "sigma"], columns="version", values="diff")
    return 100 * (t["learner 1, tuned bar"] - t["learner 1"]).abs().max()


def second_check() -> dict:
    """Noise 0.10, 12 cases, both seeds: a second look, a tuned bar, or both."""
    t = data.table("bar_gains")
    noisy = t[t["sigma"] == 0.10]
    cell = ["seed", "structure", "k", "attention"]
    fresh = noisy[noisy["r"] == 0].pivot(index=cell, columns="firm", values="diff")
    bar = fresh["tuned bar"]
    share = 100 * bar / fresh["second look"]
    memory, own = memory_gains(0.10), own_threshold(0.10)["share"]
    nothing = "nothing" if bar_for_a_learner() < 0.05 else "?"
    text = (f"With noisy data, a head office does better when it is harder to convince. If it judges "
            f"every option afresh, at a noise of 0.10, asking for a clearly bigger gain before it changes anything adds "
            f"{100 * bar.min():.1f} to {100 * bar.max():.1f} points over both seeds, {share.min():.0f}% to "
            f"{share.max():.0f}% of what a fresh second check adds with the same attention. For "
            f"that it must know its noise and the best multiple of it. A head office that first has to "
            f"measure its noise gets about {own['tests its own data']:.0f}% on average, and one that "
            f"only learns from its disappointments about {own['learns from disappointment']:.0f}%. "
            f"Checking twice adds more only when the second look is really fresh. If head office also remembers "
            f"everything it has seen, the rule still helps, but less: {memory['with']:.1f} points on "
            f"average instead of {memory['without']:.1f}, and only {memory['with, all options']:.1f} "
            f"when it can study every option. If it also starts from a sensible view of untried "
            f"options and knows its noise, the rule adds {nothing}.")
    short = (f"With noisy data, a firm does better if it asks for a clearly bigger gain before changing "
             f"anything. If it knows its noise and the best multiple of it, this rule gives "
             f"{share.min():.0f}% to {share.max():.0f}% of a fresh second look's benefit. A firm that "
             f"first has to measure its noise gets about {own['tests its own data']:.0f}% on average.")
    return {"key": "second_check", "headline": "Being harder to convince does most of the work",
            "plain": "When information is foggy, a firm that asks for a clearly bigger gain gets most of the "
                     "benefit of checking twice, if it knows how foggy its information is.",
            "text": text, "short": short, "noisy": noisy,
            "cases": len(fresh) // len(data.SEEDS["bar"])}


def who_searches() -> dict:
    """The counts with a tuned bar on both sides, and those without a bar."""
    t = data.table("bar_who_searches")
    shares = {s: summaries.link_share_with_bar(t, s, "tuned") for s in data.SEEDS["bar"]}
    main = shares[data.SEEDS["bar"][0]].set_index("links")
    plain = summaries.link_share_with_bar(t, data.SEEDS["bar"][0], "none").set_index("links")
    mixed = data.table("bar_units_propose")
    mixed = mixed[(mixed["seed"] == data.SEEDS["bar"][0]) & (mixed["version"] == "tuned")]
    total = mixed.sum(numeric_only=True).astype(int)
    equal = data.table("equal_looks")
    equal = equal[(equal["run"] == "main") & (equal["links"] == "all")]
    first, limit = equal.set_index(["arrangement", "limit"])["first"], equal["conditions"].iloc[0]
    few, some, many = sorted(equal["limit"].unique())

    def three(arrangement: str) -> str:
        return f"{first[arrangement, few]}, {first[arrangement, some]} and {first[arrangement, many]}"
    text = (f"When each decision has several links to other units, a head office that searches "
            f"itself usually does better than units searching alone: in {main.loc['many', 'head']} of "
            f"{main.loc['many', 'conditions']} simulated conditions if each side asks for the gain "
            f"that suits its noise, and in {plain.loc['many', 'head']} if any gain is enough. With a "
            f"single such link the units do better a little more often: in "
            f"{main.loc['few', 'units']} of {main.loc['few', 'conditions']}, against "
            f"{main.loc['few', 'head']} for head office. When the units' problems are separate, the units do better in "
            f"{main.loc['none', 'units']} of {main.loc['none', 'conditions']}. In a mix of the two, "
            f"units propose and head office picks. If everyone may use the same number of looks "
            f"per period, this mix seldom comes first: with {few}, {some} and {many} looks in "
            f"{three('propose')} of {limit} conditions. Head office alone comes first in "
            f"{three('head')} of them, and the units alone in {three('units')}. Without "
            f"a common limit the mix came first most often, in {total['best']} of "
            f"{total['conditions']} conditions, but it could then use more looks than the others.")
    short = (f"When decisions have several links to other units, head office usually beats units "
             f"working alone ({main.loc['many', 'head']} of {main.loc['many', 'conditions']} conditions). "
             f"When problems are separate, the units win ({main.loc['none', 'units']} of "
             f"{main.loc['none', 'conditions']}). If everyone has the same {few}, {some} or {many} "
             f"looks, \"units propose, head office picks\" seldom comes first ({three('propose')} of "
             f"{limit}).")
    return {"key": "who_searches",
            "headline": "Who should look for changes depends on how connected the departments are",
            "plain": "When the departments (units) are closely connected, head office usually does better. When each "
                     "unit's problems are its own, the units do better by themselves.",
            "text": text, "short": short, "shares": shares, "equal": equal}


def accuracy() -> dict:
    """What the accuracy dial says, over every case, both values of r and both
    seeds: the largest error at which an AI that decides is best, its largest
    lead, and the error of the learning AI."""
    t = data.table("ai_accuracy")
    ahead = t[t["ai_minus_rest"] > 0]
    errors = data.table("ai_error")
    errors = errors[errors["ai"] != "better AI"]
    # A lead is rounded up, so that "less than" stays true.
    return {"best_up_to": ahead["s"].max(), "errors": errors,
            "largest_lead": math.floor(1000 * ahead["ai_minus_rest"].max() + 1) / 10,
            "own_low": errors["near_sd"].min(), "own_high": errors["near_sd"].max()}


def better_ai() -> dict:
    """The better learning AI: the settings in which an AI-led design has the
    highest mean on both seeds and at both values of r, and how far it is
    behind at higher K."""
    t = data.table("better_ai")
    ahead = t.groupby(["k", "turb", "manager_noise"])["ai_minus_rest"].min() > 0
    wins = sorted(ahead[ahead].index.get_level_values("k").unique())
    behind = -100 * t[~t["k"].isin(wins)]["ai_minus_rest"]
    return {"settings": len(ahead), "wins": int(ahead.sum()), "k": wins,
            "largest_lead": math.floor(1000 * t["ai_minus_rest"].max() + 1) / 10,
            "behind_low": behind.min(), "behind_high": behind.max()}


def better_ai_sentence() -> str:
    b = better_ai()
    return (f"A better learning AI, with 1,600 precise past cases and a richer model, came first in "
            f"{b['wins']} of {b['settings']} settings, all with K = {b['k'][0]}, by less than "
            f"{b['largest_lead']:.1f} points. With K = 4 or 6 it was {b['behind_low']:.1f} to "
            f"{b['behind_high']:.1f} points behind.")


def ai_never_best() -> dict:
    """The counts of the 800 settings in which every design was run with and
    without thresholds, as on the website."""
    t = data.table("bar_who_decides")
    t = t[t["group"] == "all"]
    settings = int(t["settings"].iloc[0])
    wins = t[t["design"].isin(("ai_only", "ai_authority"))].groupby("version")["wins"].sum()
    times = {0: "never"}.get(int(wins["none"]), f"only {int(wins['none'])} times")
    again = "with or without thresholds" if wins["none"] == wins["tuned"] == 0 else "?"
    a, b = accuracy(), better_ai()
    words = {2: "two"}
    text = (f"With an AI that learns from the firm's own noisy data, letting it decide, alone or "
            f"with a manager who can only block large losses, was {times} the best of ten "
            f"arrangements in {settings} simulated settings. That holds if any gain is enough, and "
            f"also if each arrangement asks for the gain that suits its noise. A much more accurate AI can come "
            f"first, with an error of {a['best_up_to']:.2f} or less against {a['own_low']:.2f} to "
            f"{a['own_high']:.2f} for this one, but only by less than {a['largest_lead']:.1f} "
            f"points. A better learning AI got there only when each decision depended on just "
            f"{words[b['k'][0]]} others. Both of these assume that any gain is enough.")
    short = (f"An AI that learns from the firm's own noisy data was {times} the best one to hold the "
             f"final say, in {settings} simulated settings, {again}. A much more accurate AI "
             f"could be, but only by less than {a['largest_lead']:.1f} points.")
    return {"key": "ai_never_best", "headline": "The AI was never the best one to have the final say",
            "plain": f"In {settings} simulated settings it was {times} best to let this AI decide alone, or with a "
                     "manager who can only block large losses.",
            "text": text, "short": short, "wins": t[t["version"] == "none"]}


def advice_or_joint() -> dict:
    """Advice against a joint decision, without a bar and with a tuned one."""
    t = data.table("bar_advice_or_joint")
    t = t[t["group"] == "all"]
    noisiest = t[(t["noise_low"] == t["noise_low"].max()) & (t["seed"] == data.SEEDS["bar"][0])]
    lead = -100 * noisiest.set_index("version")["diff"]
    small = ", too close to call" if lead["tuned"] < 100 * data.SMALL else ""
    text = (f"Taking the AI's advice works better while the manager sees results fairly clearly. "
            f"Once the manager's data are very noisy, deciding jointly with the AI works better, by "
            f"{lead['none']:.1f} points on average if any gain is enough. If both ask for the gain "
            f"that suits their noise, that lead shrinks to {lead['tuned']:.2f} points{small}.")
    most = "most of that" if lead["tuned"] < 0.5 * lead["none"] else "part of that"
    short = (f"Advice from the AI works better while the manager sees clearly. With very noisy data a "
             f"joint decision leads, but {most} lead goes away ({lead['none']:.1f} to "
             f"{lead['tuned']:.2f} points) when both sides ask for a gain that suits their noise.")
    left = "what is left is too close to call" if small else "?"
    return {"key": "advice_or_joint",
            "headline": "When the manager sees clearly, the AI's advice works better. In thick fog, deciding together "
                        "is slightly ahead",
            "plain": f"When both ways ask for a clear gain, {most} lead goes away, and {left}.",
            "text": text, "short": short, "bands": t}


def second_check_with_a_bar(group: str) -> dict:
    """The human-AI settings run again: how often a design in which someone
    checks twice is best, and what a second check changes on average, when any
    gain is enough and when each design asks for the gain that suits it."""
    t = data.table("bar_who_decides")
    t = t[(t["group"] == group) & (t["seed"] == data.SEEDS["bar"][0])]
    wins = t[t["design"].str.endswith("_recheck")].groupby("version")["wins"].sum().astype(int)
    loss = t.pivot(index="design", columns="version", values="mean_loss")["tuned"]
    cost = [100 * (loss[twice] - loss[once]) for twice, once in (
        ("human_recheck", "human_only"), ("advisory_recheck", "ai_advisory"),
        ("voting_recheck", "hybrid_voting"))]
    return {"settings": int(t["settings"].iloc[0]), "wins": wins, "wins_table": t,
            "cost_low": min(cost), "cost_high": max(cost)}


def all_findings() -> list[dict]:
    return [second_check(), who_searches(), ai_never_best(), advice_or_joint()]


def noise_label(low: float, high: float) -> str:
    """'Foggy (0.08 to 0.10)': the website's word for the noise in a band."""
    word = theme.fog((low + high) / 2)
    return f"{word} ({low:.2f} to {high:.2f})"


def advice_rows(bands):
    """The bands of advice against a joint decision, in points, for charts.two_rules."""
    rows = bands.rename(columns={"diff": "value"})
    rows[["value", "lo", "hi"]] *= 100
    return rows.assign(label=[noise_label(a, b) for a, b in zip(rows["noise_low"], rows["noise_high"])])
