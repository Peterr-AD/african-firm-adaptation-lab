"""Small tables for the dashboard, cut from the committed result tables.

The result tables are up to 3 MB and very wide. Each function below selects
rows and columns from one of them and changes no number. `build()` writes the
results to `app/data/`; `tests/test_dashboard_data.py` checks every file
against its source.

    python -m src.dashboard.tables
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "reports" / "tables"
APP_DATA = ROOT / "app" / "data"
SHOWN_ATTENTION = (4, 12)          # the gain against r was run for these two


@lru_cache(maxsize=None)
def _source(name: str) -> pd.DataFrame:
    return pd.read_csv(TABLES / f"{name}.csv", low_memory=False)


def _part(name: str, table: str, column: str = "table") -> pd.DataFrame:
    full = _source(name)
    return full[full[column] == table].dropna(axis=1, how="all").drop(columns=column) \
        .reset_index(drop=True)


def second_look_gains() -> pd.DataFrame:
    """What a second look adds to head office (4 or 12 options) and to the
    units (as noisy as head office), against noise and against r."""
    names = {f"CR{a} - C{a}": ("CR", a) for a in SHOWN_ATTENTION} | {"DR@1 - D@1": ("DR", 0)}
    parts = []
    for table, against in (("gain_sigma", "noise"), ("gain_r", "r")):
        t = _part("second_look", table)
        t = t[t["comparison"].isin(names) & t["k"].isin((2, 4, 6))]
        t = t.assign(against=against, r=t["r"] if "r" in t else 0.0)
        parts.append(t)
    out = pd.concat(parts, ignore_index=True)
    out["design"] = [names[c][0] for c in out["comparison"]]
    out["attention"] = [names[c][1] for c in out["comparison"]]
    return out[["against", "seed", "structure", "k", "sigma", "r", "design", "attention",
                "diff", "lo", "hi"]]


def who_searches() -> pd.DataFrame:
    """The second-look map: the better units-only design minus the better
    head-office design, each allowed a second look, for every condition with
    some noise."""
    t = _part("second_look", "second_look_map")
    t = t[t["sigma"] > 0]
    return t[["seed", "structure", "k", "sigma", "rho", "A", "units_minus_head",
              "units_minus_head_lo", "units_minus_head_hi"]].reset_index(drop=True)


def manager_gains() -> pd.DataFrame:
    """What a second look adds to the manager alone, to advice and to the
    joint decision, over the 40 mixed settings (set L)."""
    t = _part("joint_second_look", "gains")
    t = t[t["scope"] == "set L"]
    return t[["seed", "r", "k", "comparison", "diff", "lo", "hi"]].reset_index(drop=True)


def country_changes() -> pd.DataFrame:
    """How many of the 24 country results change when firms ask for a bigger
    gain. No table for the dashboard says which design a country's
    profile favours: the results depend on how firms decide."""
    counts = ["cells", "changed", "old_best_behind_0005", "family_changed"]
    t = _part("threshold_checks", "ca_changes")[["r", "version", *counts]]
    return t.astype({c: float for c in counts}).astype({c: int for c in counts})


def country_firsts() -> pd.DataFrame:
    """How often each human-AI design comes first in the 24 country results."""
    t = _part("threshold_checks", "ca_results")
    designs = [c.removeprefix("mean_") for c in t if c.startswith("mean_")]
    count = t.groupby(["r", "version"], sort=False)["best"].value_counts().unstack(fill_value=0)
    return count.reindex(columns=designs, fill_value=0).stack().rename("wins").reset_index().rename(
        columns={"best": "design"})


def country_stability() -> pd.DataFrame:
    """How many of the 24 results are stable, lean one way or are open when the
    mapping's end points are redrawn 100 times."""
    return _part("threshold_checks", "cb_counts")[
        ["level", "r", "version", "stable", "leaning", "open"]].astype(
        {"stable": int, "leaning": int, "open": int})


def country_search() -> pd.DataFrame:
    """How often each who-searches design comes first over the eight profiles
    (every head office capped at the options it can study, second look fresh)."""
    t = _part("second_look", "countries")
    count = t.groupby(["seed", "attention"])["fair_winner"].value_counts().unstack(fill_value=0)
    return count.stack().rename("wins").reset_index().rename(columns={"fair_winner": "design"})


def option_supply() -> pd.DataFrame:
    """Option supply, main AI: the shortlist that is always on minus the one that
    stops, and the share of periods in which the AI offers nothing."""
    t = _source("option_supply")
    t = t[t["variant"] == "main"]
    rows = []
    for k in (4, 6):
        for u in (0.0, 0.25, 0.5, 0.75, 1.0):
            for seed in sorted(t["seed"].unique()):
                s = t[t["seed"] == seed].set_index("item")
                key = f"K={k} u={u}"
                rows.append({"seed": seed, "k": k, "u": u, "gain": s.loc[f"S1 {key}", "value"],
                             "gain_lo": s.loc[f"S1 {key}", "lo"],
                             "gain_hi": s.loc[f"S1 {key}", "hi"],
                             **{f"silent_{d}": s.loc[f"silent {key} {d}", "value"]
                                for d in ("human_contestation", "shortlist_stops",
                                          "shortlist_always")}})
    return pd.DataFrame(rows)


def ai_accuracy() -> pd.DataFrame:
    """Lead of the better AI-decides design over the best other design, by the
    size of the AI's error (s) and the manager's noise."""
    t = _part("ai_accuracy", "dial")
    return t[["seed", "r", "k", "manager_noise", "s", "best_ai", "best_rest", "ai_minus_rest",
              "lo", "hi"]]


def ai_error() -> pd.DataFrame:
    """How far the learning AI's ratings are off, on the scale of s."""
    t = _part("ai_accuracy", "learning_ai_errors")
    return t[["seed", "k", "ai", "path", "near_sd", "near_sd_lo", "near_sd_hi"]]


def better_ai() -> pd.DataFrame:
    """The same lead for a better learning AI."""
    t = _part("ai_accuracy", "better_ai")
    return t[["seed", "r", "k", "turb", "manager_noise", "best_ai", "best_rest", "ai_minus_rest",
              "lo", "hi"]]


def tool_test() -> pd.DataFrame:
    """Test-set scores of the model the dashboard uses."""
    t = _part("prediction_tools", "test")
    return t[t["picker"] == "boosting"][["tool", "n", "mean_loss", "loss_lo", "loss_hi",
                                         "near_best"]].reset_index(drop=True)


def bar_gains() -> pd.DataFrame:
    """What a head office gains over one look without a bar: by checking
    twice, by asking for a larger seen gain (the simple rule or the tuned
    bar), or by both. `bar` is in multiples of the noise."""
    t = _part("thresholds", "p1_gains")
    t = t[t["A"].isin(SHOWN_ATTENTION)].rename(columns={"A": "attention"})
    return t[["seed", "structure", "k", "attention", "sigma", "r", "firm", "bar", "diff", "lo",
              "hi"]].reset_index(drop=True)


def memory_gains() -> pd.DataFrame:
    """What the tuned bar adds for a head office without and with a memory of
    its looks: averages over 12 cases, or the 6 with 4 or 12 options (plan,
    turbulence 0.05, periods 21 to 60)."""
    t = _part("memory", "m_table")
    t = t[t["version"].isin(("bar, no memory", "bar, with memory")) & (t["window"] == "late")
          & (t["turb"] == 0.05)].rename(columns={"A": "attention"})
    t["seed"] = t["seed"].astype(int)
    return t[["seed", "sigma", "version", "attention", "diff", "lo", "hi"]].reset_index(drop=True)


def bar_who_searches() -> pd.DataFrame:
    """Conditions won by head office and by the units alone when nobody, or
    everybody, asks for a larger seen gain."""
    t = _part("thresholds", "p2_counts")
    return t[["seed", "version", "links", "conditions", "head", "units", "neither"]]


def bar_units_propose() -> pd.DataFrame:
    """How often "units propose, head office picks" has the highest mean of the
    five designs that divide search, and how often it leads the best of the
    others, or trails it, by at least half a point."""
    t = _part("thresholds", "p2_cells")
    lead = t["mean_M1cap"] - t[["mean_C", "mean_CR", "mean_D", "mean_DR"]].max(axis=1)
    t = t.assign(best=t["best"] == "M1cap", ahead=lead >= 0.005, behind=lead <= -0.005)
    t = t.groupby(["seed", "version", "links"], sort=False)
    return t.agg(conditions=("k", "size"), best=("best", "sum"), ahead=("ahead", "sum"),
                 behind=("behind", "sum")).reset_index()


def own_threshold() -> pd.DataFrame:
    """What a head office gains over one look without a bar if it knows its
    noise and if it has to find its own threshold: averages over 18 cases
    (objection B1, periods 21 to 60)."""
    t = _part("objections", "b1_table")
    t = t[t["window"] == "late"].assign(seed=lambda x: x["seed"].astype(int))
    return t[["seed", "sigma", "firm", "diff", "lo", "hi"]].reset_index(drop=True)


def equal_looks() -> pd.DataFrame:
    """How often head office alone, the units alone, and units that propose
    while head office picks come first when each may use at most 6, 9 or 12
    looks per period and has a tuned bar (periods 21 to 60; the rows
    for 12 looks are those of objection B2, on other seeds)."""
    t = _part("equal_looks", "by_limit")
    t = t[(t["window"] == "late") & (t["bars"] == "tuned")]
    t = t.astype({"seed": int, "conditions": int, "first": int, "limit": int})
    return t[["run", "limit", "seed", "links", "conditions", "arrangement", "first", "mean_loss",
              "looks"]].reset_index(drop=True)


def prior_view() -> pd.DataFrame:
    """Gains of a head office with memory over one look without memory, with
    and without a prior view of untried options and a tuned bar (objection B3,
    periods 21 to 60)."""
    t = _part("objections", "b3_table")
    t = t[(t["window"] == "late") & (t["kind"] == "gain")].assign(seed=lambda x: x["seed"].astype(int))
    return t[["seed", "sigma", "version", "diff", "lo", "hi"]].reset_index(drop=True)


def _all_settings(table: str) -> pd.DataFrame:
    """The rows on all 800 human-AI settings run with thresholds."""
    t = _part("all_settings", table)
    t = t[t["range"] == "all 800"]
    return t.assign(seed=t["seed"].astype(int))


def bar_who_decides() -> pd.DataFrame:
    """Settings won by each human-AI design, with and without a bar."""
    t = _all_settings("p3_wins").astype({"settings": int, "wins": int, "within_0.005": int})
    return t[["seed", "version", "group", "settings", "design", "wins", "within_0.005",
              "mean_loss"]].reset_index(drop=True)


def bar_advice_or_joint() -> pd.DataFrame:
    """Advice minus a joint decision by the manager's noise, with and without
    a bar, the manager checking twice in both."""
    t = _all_settings("p3_by_noise")
    t = t[t["looks"] == "twice"].astype({"n": int})
    return t[["seed", "version", "group", "noise_low", "noise_high", "n", "diff", "lo",
              "hi"]].reset_index(drop=True)


BUILDERS = {f.__name__: f for f in (
    second_look_gains, who_searches, manager_gains, country_changes, country_firsts,
    country_stability, country_search, option_supply, tool_test,
    ai_accuracy, ai_error, better_ai, bar_gains, memory_gains, bar_who_searches, bar_units_propose,
    own_threshold, equal_looks, prior_view, bar_who_decides, bar_advice_or_joint)}


def build() -> None:
    APP_DATA.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDERS.items():
        path = APP_DATA / f"{name}.csv"
        fn().to_csv(path, index=False, lineterminator="\n")
        print(f"{path.relative_to(ROOT).as_posix()}: {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    build()
