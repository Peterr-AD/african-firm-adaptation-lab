"""The dashboard's tables, names, colors, findings and fresh
simulation. None of these tests needs Streamlit except the findings."""

import re
import tomllib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.dashboard import fresh_check as fc
from src.dashboard import summaries, tables
from src.models.train_predictor import TOOLS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from components.designs import BY_TOOL, DECIDE, DESIGNS, SEARCH, names, wrap  # noqa: E402
from components.propositions import CORRECTIONS, PROPOSITIONS  # noqa: E402

RESULTS = ROOT / "reports" / "tables"


def app_table(name):
    return pd.read_csv(ROOT / "app" / "data" / f"{name}.csv")


@pytest.fixture(scope="module")
def raw():
    cache = {}

    def read(name):
        if name not in cache:
            cache[name] = pd.read_csv(RESULTS / f"{name}.csv", low_memory=False)
        return cache[name]
    return read


# ------------------------------------------------------- tables match sources

@pytest.mark.parametrize("name", list(tables.BUILDERS))
def test_committed_table_is_what_the_script_builds(name, tmp_path):
    path = tmp_path / "t.csv"
    tables.BUILDERS[name]().to_csv(path, index=False, lineterminator="\n")
    built, committed = pd.read_csv(path), app_table(name)
    pd.testing.assert_frame_equal(built, committed)
    assert (ROOT / "app" / "data" / f"{name}.csv").stat().st_size < 150_000


def test_no_other_files_in_app_data():
    assert {p.stem for p in (ROOT / "app" / "data").iterdir()} == set(tables.BUILDERS)


def lookup(frame, **where):
    keep = np.ones(len(frame), dtype=bool)
    for column, value in where.items():
        keep &= (frame[column] == value).to_numpy()
    assert keep.sum() == 1, (where, keep.sum())
    return frame[keep].iloc[0]


def test_second_look_gains_match_the_original_rows(raw):
    source = raw("second_look")
    ours = app_table("second_look_gains")
    assert len(ours) == 2 * 2 * 3 * 3 * 5 + 2 * 2 * 3 * 3 * 2 * 4
    label = {("CR", 4): "CR4 - C4", ("CR", 12): "CR12 - C12", ("DR", 0): "DR@1 - D@1"}
    for _, row in ours.sample(60, random_state=1).iterrows():
        where = dict(table="gain_sigma" if row["against"] == "noise" else "gain_r",
                     seed=row["seed"], structure=row["structure"], k=row["k"], sigma=row["sigma"],
                     comparison=label[row["design"], row["attention"]])
        if row["against"] == "r":
            where["r"] = row["r"]
        original = lookup(source, **where)
        assert (original[["diff", "lo", "hi"]] == row[["diff", "lo", "hi"]]).all()


def test_who_searches_matches_the_map(raw):
    source = raw("second_look")
    source = source[(source["table"] == "second_look_map") & (source["sigma"] > 0)]
    ours = app_table("who_searches")
    assert len(ours) == len(source) == 2 * 640
    for c in ours.columns:
        assert (ours[c].to_numpy() == source[c].to_numpy()).all()


def test_tables_with_a_bar_match_their_source(raw):
    source = raw("thresholds")
    ours = app_table("bar_gains")
    assert len(ours) == 2 * 2 * 3 * 2 * 4 * 3 * 5
    for _, row in ours.sample(40, random_state=3).iterrows():
        original = lookup(source, table="p1_gains", seed=row["seed"], structure=row["structure"],
                          k=row["k"], A=row["attention"], sigma=row["sigma"], r=row["r"],
                          firm=row["firm"])
        assert (original[["bar", "diff", "lo", "hi"]] == row[["bar", "diff", "lo", "hi"]]).all()
    ours = app_table("bar_who_searches")
    assert (ours["head"] + ours["units"] + ours["neither"] == ours["conditions"]).all()
    # the counts are those of the conditions themselves
    cells = source[source["table"] == "p2_cells"]
    won = cells.assign(head=cells["hi"] < 0, units=cells["lo"] > 0).groupby(
        ["seed", "version", "links"])[["head", "units"]].sum()
    for _, row in ours.iterrows():
        assert won.loc[(row["seed"], row["version"], row["links"])].tolist() == [row["head"], row["units"]]
    # the settings won are those of the settings' own means (all 800)
    from src.simulation.thresholds_experiments import p3_settings
    manager_noise = p3_settings()["sigma_h"].to_numpy()
    source = raw("all_settings")
    means = source[source["table"] == "p3_settings"]
    assert (means.groupby(["seed", "version"]).size() == 800).all()
    ours = app_table("bar_who_decides")
    for (seed, version), t in means.groupby(["seed", "version"]):
        level = t[[c for c in t if c.startswith("mean_") and t[c].notna().all()]]
        level = level[[f"mean_{d}" for d in ours["design"].unique()]]
        best = level.idxmax(axis=1).str.removeprefix("mean_").value_counts()
        mine = ours[(ours["seed"] == seed) & (ours["version"] == version) & (ours["group"] == "all")]
        assert mine.set_index("design")["wins"].to_dict() == {
            d: best.get(d, 0) for d in ours["design"].unique()}
        noise = manager_noise[t["setting"].astype(int).to_numpy()]
        gap = 100 * (t["mean_advisory_recheck"] - t["mean_voting_recheck"])[noise > 0.10].mean()
        band = app_table("bar_advice_or_joint")
        band = band[(band["seed"] == seed) & (band["version"] == version) & (band["group"] == "all")]
        assert abs(100 * band.sort_values("noise_low")["diff"].iloc[-1] - gap) < 1e-3


def test_tables_of_the_three_objections_match_their_source(raw):
    source = raw("objections")
    late = source[source["window"] == "late"]
    # averages of the cells' own rows
    cells = late[late["table"] == "b1_cells"].groupby(["seed", "sigma", "firm"])["diff"].mean()
    ours = app_table("own_threshold").set_index(["seed", "sigma", "firm"])["diff"]
    assert len(ours) == len(cells) == 2 * 4 * 5
    assert abs(ours - cells).max() < 1e-5
    cells = late[(late["table"] == "b3_cells") & (late["kind"] == "gain")]
    cells = cells.groupby(["seed", "sigma", "version"])["diff"].mean()
    ours = app_table("prior_view").set_index(["seed", "sigma", "version"])["diff"]
    assert len(ours) == len(cells) == 2 * 3 * 8 and abs(ours - cells).max() < 1e-5
    # first places, counted from the conditions
    cells = late[(late["table"] == "b2_cells") & (late["bars"] == "tuned")].assign(limit=12)
    smaller = raw("equal_looks")
    smaller = smaller[(smaller["table"] == "cells") & (smaller["window"] == "late") & (smaller["bars"] == "tuned")]
    cells = pd.concat([cells, smaller], ignore_index=True)
    assert (cells.groupby(["limit", "seed"]).size() == 160).all()
    ours = app_table("equal_looks")
    assert len(ours) == 2 * 3 * 4 * 3 and set(ours["limit"]) == {6, 9, 12}
    for _, row in ours.iterrows():
        t = cells[(cells["seed"] == row["seed"]) & (cells["limit"] == row["limit"])]
        t = t if row["links"] == "all" else t[t["links"] == row["links"]]
        assert (len(t), (t["best"] == row["arrangement"]).sum()) == (row["conditions"], row["first"])
        assert t[f"looks_{row['arrangement']}"].max() <= row["limit"]


def test_country_counts_match_their_sources(raw):
    source = raw("threshold_checks")
    best = source[source["table"] == "ca_results"]
    ours = app_table("country_firsts")
    assert (ours.groupby(["r", "version"])["wins"].sum() == 24).all() and len(ours) == 2 * 3 * 10
    for _, row in ours.iterrows():
        same = (best["r"] == row["r"]) & (best["version"] == row["version"])
        assert (best[same]["best"] == row["design"]).sum() == row["wins"]
    ours, counts = app_table("country_changes"), source[source["table"] == "ca_changes"]
    assert ours["changed"].tolist() == counts["changed"].astype(float).tolist()
    stable = app_table("country_stability").set_index(["level", "r", "version"])
    assert (stable.sum(axis=1) == 24).all() and len(stable) == 2 * 2 * 3
    stability = raw("country_stability")
    for level in ("design", "family"):
        for r in (0.0, 0.8):
            t = stability[(stability["level"] == level) & (stability["r"] == r)]
            assert stable.loc[(level, r, "none"), "stable"] == (t["verdict"] == "stable").sum()
    search, source = app_table("country_search"), raw("second_look")
    source = source[source["table"] == "countries"]
    for _, row in search.iterrows():
        same = (source["seed"] == row["seed"]) & (source["attention"] == row["attention"])
        assert (source[same]["fair_winner"] == row["design"]).sum() == row["wins"]


def test_no_dashboard_table_names_a_design_for_a_country():
    for path in (ROOT / "app" / "data").glob("*.csv"):
        assert "country" not in pd.read_csv(path, nrows=1).columns, path.name


def test_other_tables_match_their_sources(raw):
    ml = raw("prediction_tools")
    row = lookup(ml, table="test", picker="boosting", tool=2)
    assert app_table("tool_test").set_index("tool").loc[2, "near_best"] == row["near_best"]
    supply, source = app_table("option_supply"), raw("option_supply")
    row = lookup(supply, seed=9009, k=4, u=0.5)
    original = lookup(source, seed=9009, variant="main", item="S1 K=4 u=0.5")
    assert (row["gain"], row["gain_lo"], row["gain_hi"]) == \
        (original["value"], original["lo"], original["hi"])
    gains, source = app_table("manager_gains"), raw("joint_second_look")
    row = gains.iloc[5]
    assert lookup(source, table="gains", scope="set L", seed=row["seed"], r=row["r"], k=row["k"],
                  comparison=row["comparison"])["diff"] == row["diff"]


# ------------------------------------------------------------- names and colors

def test_every_design_has_a_name_a_rule_and_its_own_color():
    assert {d.code for d in SEARCH} == set(TOOLS["1v2"]["designs"])
    assert {d.code for d in DECIDE} == set(TOOLS["2v2"]["designs"])
    everything = SEARCH + DECIDE
    assert len(DESIGNS) == len(everything) == 16
    assert len({d.name for d in everything}) == len({d.color for d in everything}) \
        == len({d.in_the_dark for d in everything}) == 16
    for d in everything:
        assert re.fullmatch(r"#[0-9a-f]{6}", d.color) and re.fullmatch(r"#[0-9a-f]{6}", d.in_the_dark)
        assert d.name and d.rule.endswith(".") and not d.rule.startswith("The same")
        assert d.twice == ("twice" in d.name) == (d.shape == "diamond")
        assert all(len(line) <= 27 for line in wrap(d.name).split("\n"))


def test_colors_stand_out_from_the_page_in_both_themes():
    """Marks 3 to 1, text 4.5 to 1. Yellow on white has a dark edge that stands out."""
    pytest.importorskip("streamlit")
    from components import theme

    def light(color):
        c = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    def ratio(a, b):
        a, b = sorted((light(a), light(b)))
        return (b + 0.05) / (a + 0.05)
    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
    for t in (theme.LIGHT, theme.DARK):
        for d in DESIGNS.values():
            assert ratio(d.shade(t.dark), t.page) >= 3.0, (d.code, t.dark)
        for c in (t.any, t.clear, t.twice, t.both, t.measures, t.learns, *t.noise, t.zero):
            edge = t.around(c)
            assert ratio(c if edge == t.page else edge, t.page) >= 3.0, (c, t.dark)
        for ground in (t.page, t.box, t.band, t.ai_error):
            assert ratio(t.ink, ground) >= 4.5, (ground, t.dark)
        assert min(ratio(t.muted, t.page), ratio(t.link, t.page), ratio(t.muted, t.box)) >= 4.5
        own = config["dark" if t.dark else "light"]
        assert (own["backgroundColor"], own["secondaryBackgroundColor"], own["textColor"], own["linkColor"]) == (
            t.page, t.box, t.ink, t.link)


def test_colors_fonts_and_fog_words_are_those_of_the_website():
    pytest.importorskip("streamlit")
    from components import charts, findings, theme
    css = (ROOT / "site" / "style.css").read_text(encoding="utf-8")
    sets = [dict(re.findall(r"--([a-z]+):(#[0-9a-f]{3,8})", css[css.index(start):].split("}")[0])) for start in
            (":root{color-scheme:light", ":root[data-theme=dark]{color-scheme:dark")]
    for t, own in zip((theme.LIGHT, theme.DARK), sets):
        assert (t.any, t.clear, t.twice) == (own["any"], own["clear"], own["twice"])
        assert (t.ink, t.muted, t.link) == (own["ink"], own["soft"], own["blue"])
    assert charts.WAYS["second look"][1] == "twice" and charts.WAYS["tuned bar"][1] == "clear"
    assert [rule[1] for rule in charts.RULES.values()] == ["any", "clear"]
    fonts = sorted((ROOT / "app" / "static").iterdir())
    content = lambda f: f.read_text(encoding="utf-8") if f.suffix == ".txt" else f.read_bytes()   # noqa: E731
    assert len(fonts) == 6 and all(content(f) == content(ROOT / "site" / "fonts" / f.name) for f in fonts)

    city = (ROOT / "site" / "city.js").read_text(encoding="utf-8")
    assert re.findall(r'"([^"]+)"', re.search(r"const FOG = \[(.*?)\]", city).group(1)) == [word for _, word in theme.FOG]
    assert [int(v) for v in re.findall(r"v <= (\d+)", city[city.index("const FOG"):][:300])] == [4, 6, 8, 10] == [
        limit for limit, _ in theme.FOG[:-1]]
    assert [theme.fog(v) for v in (0.0, 0.04, 0.045, 0.10, 0.105)] == ["Very clear", "Very clear", "Clear", "Foggy", "Very foggy"]
    bands = findings.advice_or_joint()["bands"]
    assert [findings.noise_label(a, b).split(" (")[0] for a, b in sorted(set(zip(bands["noise_low"], bands["noise_high"])))] == [
        word for _, word in theme.FOG]
    page = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert [f["headline"] for f in findings.all_findings()] == [h.rstrip(".") for h in re.findall(r"<h3>(.*?)</h3>", page)][:4]


def test_lists_of_names_read_well():
    assert names(["C"]) == "Head office decides"
    assert names(["C", "D"]) == "Head office decides and Units decide"
    assert names(["C", "D", "DR"]).count(";") == 2


# ------------------------------------------------------- verdicts and findings

def test_verdicts_are_those_of_the_propositions_file():
    text = (ROOT / "reports" / "model_design_and_propositions.md").read_text(encoding="utf-8")
    assert [p[0] for p in PROPOSITIONS] == [f"P{i}" for i in range(1, 8)]
    parts = re.split(r"\n\*\*(P[1-7])\b", text)
    section = {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}
    for code, _, verdict, _ in PROPOSITIONS:
        verdicts = [line for line in section[code].split("\n") if line.startswith("> **Verdict")
                    and "superseded" not in line.split("**")[1]]
        if verdict == "Not supported":
            assert len(verdicts) == 1 and "not supported" in verdicts[0].split("**")[1]
        elif code == "P6":
            assert "supported on both seeds, by small margins, and not robust" in verdicts[0]
    assert "> **Answer" in section["P2"]
    assert len(CORRECTIONS) == 5


def test_pages_name_no_weeks():
    """Visitors do not know the project's calendar."""
    for path in (ROOT / "app").rglob("*.py"):
        code = path.read_text(encoding="utf-8")
        assert not re.search(r"\bWeeks? \d", re.sub(r'"""(?s:.*?)"""', "", code)), path


def test_overview_numbers_equal_the_committed_tables_and_hold_on_both_seeds(raw):
    pytest.importorskip("streamlit")
    from components import findings
    second, search, never, joint = findings.all_findings()
    second_text = second["text"]

    bar = raw("thresholds")
    g = bar[(bar["table"] == "p1_gains") & (bar["sigma"] == 0.10) & bar["A"].isin((4, 12))]
    assert set(g["seed"]) == {12110, 12111}
    g = g.pivot(index=["r", "seed", "structure", "k", "A"], columns="firm", values=["diff", "lo"])
    tuned, second = g["diff"]["tuned bar"], g["diff"]["second look"]
    assert len(tuned) == 3 * 24 and g["lo"]["tuned bar"].min() > 0.02
    share = 100 * tuned[0.0] / second[0.0]
    numbers = re.search(r"adds ([\d.]+) to ([\d.]+) points over both seeds, (\d+)% to (\d+)% of", second_text).groups()
    assert numbers == (f"{100 * tuned.min():.1f}", f"{100 * tuned.max():.1f}",
                       f"{share.min():.0f}", f"{share.max():.0f}")
    assert (second[0.0] > tuned[0.0]).all() and (second[0.8] < tuned[0.8]).all()

    m = raw("memory")                    # averages of the cells' own rows
    m = m[(m["table"] == "m_gains") & (m["window"] == "late") & (m["sigma"] == 0.10) & (m["turb"] == 0.05)]
    m = m.assign(A=m["A"].astype(str)).pivot_table(index=["seed", "structure", "k", "A"],
                                                   columns="version", values="diff")
    assert len(m) == 24
    gain = 100 * (m["memory, bar"] - m["memory"])
    for seed in (13210, 13211):
        assert (gain[seed] > 0).all() and gain[seed].mean() < 100 * m["one look, bar"][seed].mean()
    said = re.search(r"([\d.]+) points on average instead of ([\d.]+), and only ([\d.]+) when", second_text)
    own = raw("objections")
    own = own[(own["table"] == "b1_cells") & (own["window"] == "late") & (own["sigma"] == 0.10)]
    own = own.groupby(["seed", "firm"])["diff"].mean()
    for seed in (14110, 14111):
        part = [100 * own[seed, f] / own[seed, "second look"] for f in ("tests its own data", "learns from disappointment")]
        assert part[0] == pytest.approx(71, abs=0.6) and part[1] == pytest.approx(59.5, abs=0.8)
        if seed == 14110:
            assert re.search(r"measure its noise gets about (\d+)%.*disappointments about (\d+)%",
                             second_text).groups() == tuple(f"{v:.0f}" for v in part)
            assert f"about {part[0]:.0f}% on average" in findings.second_check()["short"]
    chosen = raw("objections")
    chosen = chosen[(chosen["table"] == "b3_chosen") & (chosen["firm"] == "learner 1, tuned bar")]
    assert (chosen["bar"] == 0).all() and "the rule adds nothing" in second_text

    assert said.groups() == (f"{gain[13210].mean():.1f}", f"{100 * m['one look, bar'][13210].mean():.1f}",
                             f"{gain[13210].xs('12', level='A').mean():.1f}")

    c = bar[bar["table"] == "p2_counts"].set_index(["seed", "version", "links"])
    several, one_link, none = (c.loc[(12110, "tuned", x)] for x in ("many", "few", "none"))
    cells = bar[(bar["table"] == "p2_cells") & (bar["version"] == "tuned") & (bar["seed"] == 12110)]
    twelve, smaller = raw("objections"), raw("equal_looks")
    equal = pd.concat([twelve[(twelve["table"] == "b2_cells") & (twelve["seed"] == 14110)].assign(limit=12),
                       smaller[(smaller["table"] == "cells") & (smaller["seed"] == 15110)]])
    equal = equal[(equal["window"] == "late") & (equal["bars"] == "tuned")]
    equal = equal.groupby(["best", "limit"]).size().unstack()[[6, 9, 12]]
    assert (equal.sum() == 160).all() and (equal.loc["propose"] < 0.1 * equal.sum()).all()       # "seldom"
    assert (equal.loc["head"] > equal.loc["units"]).all()
    mixed = [6, 9, 12, *equal.loc["propose"], 160, *equal.loc["head"], *equal.loc["units"],
             (cells["best"] == "M1cap").sum(), len(cells)]
    said = re.search(r"same (\d+), (\d+) or (\d+) looks.*\((\d+), (\d+) and (\d+) of (\d+)\)", search["short"])
    assert [int(v) for v in said.groups()] == [6, 9, 12, *equal.loc["propose"], 160]
    assert [int(v) for v in re.findall(r"\d+", search["text"])] == [
        several["head"], several["conditions"], c.loc[(12110, "none", "many")]["head"],
        one_link["units"], one_link["conditions"], one_link["head"], none["units"],
        none["conditions"], *mixed]
    for seed in (12110, 12111):
        s = search["shares"][seed].set_index("links")
        assert s.loc["many", "head_share"] > 0.9 and s.loc["none", "units_share"] > 0.95
        assert s.loc["few", "units"] > s.loc["few", "head"]

    wins = raw("prediction_tools")
    wins = wins[(wins["table"] == "wins") & (wins["tool"] == 2) & (wins["group"] == "all")]
    ai = wins[wins["design"].isin(("ai_only", "ai_authority"))]
    assert len(ai) == 4 and ai["wins"].sum() == 0 and "never" in never["text"]
    assert f"{int(wins['settings'].iloc[0])} simulated settings" in never["text"]
    source = raw("ai_accuracy")
    dial = source[source["table"] == "dial"]
    assert set(dial["seed"]) == {12009, 12010} and len(dial) == 252
    limit = float(re.search(r"error of ([\d.]+) or less", never["text"]).group(1))
    lead = float(re.search(r"by less than ([\d.]+) points", never["text"]).group(1))
    assert (dial.loc[dial["s"] > limit, "ai_minus_rest"] < 0).all()
    assert (dial.loc[dial["s"] == limit, "ai_minus_rest"] > 0).any()
    assert 0 < lead - 100 * dial["ai_minus_rest"].max() <= 0.1
    own = source[(source["table"] == "learning_ai_errors") & (source["ai"] != "better AI")]
    low, high = re.search(r"against ([\d.]+) to ([\d.]+) for this one", never["text"]).groups()
    assert (low, high) == (f"{own['near_sd'].min():.2f}", f"{own['near_sd'].max():.2f}")

    better = source[source["table"] == "better_ai"]
    assert set(better["seed"]) == {12009, 12010} and len(better) == 72
    won = better.groupby(["k", "turb", "manager_noise"])["ai_minus_rest"].min() > 0
    assert set(won[won].index.get_level_values("k")) == {2}
    assert "only when each decision depended on just two others" in never["text"]
    assert f"came first in {won.sum()} of {len(won)} settings" in findings.better_ai_sentence()
    assert better["ai_minus_rest"].max() < lead / 100

    bar = raw("all_settings")
    bar = bar[bar["range"] == "all 800"]
    again = bar[(bar["table"] == "p3_wins") & (bar["group"] == "all")
                & bar["design"].isin(("ai_only", "ai_authority"))]
    assert again["wins"].sum() == 0 and set(again["settings"]) == {800} and len(again) == 2 * 2 * 3
    assert "also if each arrangement asks for the gain that suits its noise" in never["text"]
    assert "with or without thresholds" in never["short"]
    for (seed, version), t in joint["bands"].groupby(["seed", "version"]):
        t = t.sort_values("noise_low")
        if version != "simple":
            assert t["lo"].iloc[0] > 0.005 and t["lo"].iloc[1] > 0.005, seed
            assert t["hi"].iloc[-1] < 0 and t["diff"].is_monotonic_decreasing
            assert (t["diff"].iloc[-1] > -0.005) == (version == "tuned")     # "too close to call"
    t = joint["bands"]
    last = t[(t["seed"] == 12110) & (t["noise_low"] == t["noise_low"].max())].set_index("version")
    assert re.findall(r"([\d.]+) points", joint["text"]) == [
        f"{-100 * last.loc['none', 'diff']:.1f}", f"{-100 * last.loc['tuned', 'diff']:.2f}"]
    assert last.loc["tuned", "diff"] > 0.5 * last.loc["none", "diff"] and "most of that lead" in joint["short"]
    assert joint["text"].endswith("too close to call.")
    # with a tuned bar a second check costs something on average, on both seeds
    strict = bar[(bar["table"] == "p3_wins") & (bar["group"] == "all") & (bar["version"] == "tuned")]
    strict = strict.pivot(index="seed", columns="design", values="mean_loss")
    cost = 100 * np.stack([strict[a] - strict[b] for a, b in (
        ("human_recheck", "human_only"), ("advisory_recheck", "ai_advisory"),
        ("voting_recheck", "hybrid_voting"))])
    shown = findings.second_check_with_a_bar("all")
    assert cost.min() > 0.5
    assert abs(shown["cost_low"] - cost[:, 0].min()) < 1e-9 and abs(shown["cost_high"] - cost[:, 0].max()) < 1e-9


# ------------------------------------------------------------- fresh simulation

SETTING = {1: {"structure": "random", "k": 3, "sigma": 0.08, "rho": 0.8, "A": 5, "turb": 0.1,
               "r": 0.3, "move_cost": 0.01, "unit_attention": 3},
           2: {"k": 3, "sigma_h": 0.08, "label_noise": 0.05, "budget": 3, "n_train": 150,
               "turb": 0.1, "move_cost": 0.01, "r": 0.3}}


@pytest.mark.parametrize("tool", [1, 2])
def test_fresh_simulation_runs_the_real_model_and_repeats(tool):
    from src.simulation.prediction_tools_experiments import tool1_levels, tool2_levels
    n = fc.BATCH[tool] + 1
    values = fc.simulate_setting(tool, SETTING[tool], 123456, max_landscapes=n)
    assert values.shape == (len(TOOLS[f"{tool}v2"]["designs"]), n)
    seqs = np.random.SeedSequence([123456, fc.STREAM, tool]).spawn(n)
    direct = (tool1_levels if tool == 1 else tool2_levels)(SETTING[tool], seqs, fc.N_STARTS[tool])
    np.testing.assert_allclose(values, direct, rtol=0, atol=1e-12)     # batches change nothing


def test_fresh_simulation_stops_on_time_but_not_too_early():
    values = fc.simulate_setting(1, SETTING[1], 5, seconds=0.0)
    assert fc.MIN_LANDSCAPES <= values.shape[1] <= fc.MIN_LANDSCAPES + fc.BATCH[1]


def test_fresh_seeds_are_never_registered_ones():
    seeds = {fc.new_seed() for _ in range(200)}
    assert min(seeds) >= 100_000 and len(seeds) > 190


def test_comparison_words():
    rng = np.random.default_rng(0)
    base = rng.normal(0.8, 0.05, 40)
    noise = rng.normal(0, 0.002, (3, 40))
    table = fc.summarise(np.stack([base, base - 0.03, base - 0.003]) + noise, ("a", "b", "c"))
    assert table.loc[table["best"], "design"].item() == "a" and (table["loss"] >= 0).all()
    assert fc.compare("a", table)["verdict"] == "same"
    assert fc.compare("b", table)["verdict"] == "disagree"
    assert fc.compare("c", table)["verdict"] == "close"
    wide = fc.summarise(np.stack([base, base[::-1] - 0.006]), ("a", "b"))
    assert fc.compare("b", wide)["verdict"] == "close"


def test_profile_settings_use_only_what_the_indicators_give():
    base = SETTING[1] | {"k": 8}
    profile = {"budget": 5, "sigma_h": 0.03, "train_noise": 0.04, "n_train": 500,
               "move_cost": 0.002, "turb": 0.02}
    one = summaries.profile_setting(1, profile, base)
    assert {k for k in base if one[k] != base[k]} == {"sigma", "unit_attention", "turb",
                                                      "move_cost"}      # A is 5 in both
    assert (one["A"], one["unit_attention"], one["k"]) == (5, 4, 8)
    two = summaries.profile_setting(2, profile, SETTING[2])
    assert {k for k in two if two[k] != SETTING[2][k]} == {"sigma_h", "label_noise", "budget",
                                                           "n_train", "turb", "move_cost"}


def test_loss_by_noise_counts_agree_with_the_wins_table(raw):
    wins = raw("prediction_tools")
    wins = wins[wins["table"] == "wins"]
    for group in ("all", "r < 0.5", "r >= 0.5"):
        live = summaries.loss_by_noise(group, (0.01, 0.15)).set_index("design")
        t = wins[(wins["tool"] == 2) & (wins["seed"] == 11011) & (wins["group"] == group)]
        for _, row in t.iterrows():
            assert live.loc[row["design"], "wins"] == row["wins"]
            assert live.loc[row["design"], "loss"] == pytest.approx(row["mean_loss"], abs=1e-5)
    assert len(BY_TOOL[2]) == len(live)
