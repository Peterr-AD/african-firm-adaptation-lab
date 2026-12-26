"""The second check: what a second look is worth, against noise and r."""

import streamlit as st

from components import charts, data, findings, page, theme

page.start(
    "The second check",
    "Before acting on a promising change, a decision maker can look at it once more and go ahead "
    "only if it still looks like a gain. That second look uses up attention that could have gone "
    "to another option. Is it worth it?")
page.more(page.POINTS, "How to read these pages")

FOGGY = "How foggy is the information? (noise in performance data, sigma)"
STRUCTURES = {"random": "Spread across units", "block": "Mostly inside each unit"}
with st.container(border=True):
    st.markdown("**Choose a case for the next three charts**")
    a, b, c = st.columns(3)
    structure = a.radio("Where linked decisions sit (structure)", list(STRUCTURES),
                        format_func=STRUCTURES.get, key="sc_structure")
    k = b.radio("How many other decisions each decision depends on (K)", [2, 4, 6], index=1,
                horizontal=True, key="sc_k")
    attention = c.radio("Options head office can study per period (A)", [4, 12], horizontal=True,
                        key="sc_attention")

table = data.table("second_look_gains")
chosen = table[(table["structure"] == structure) & (table["k"] == k)
               & table["attention"].isin((0, attention))]
main = chosen[chosen["seed"] == data.SEEDS["architectures"][0]]


def at(design: str, against: str, sigma: float, r: float) -> dict:
    t = main[(main["design"] == design) & (main["against"] == against) & (main["sigma"] == sigma)
             & (main["r"] == r)]
    return t.iloc[0].to_dict()


def say(row: dict) -> str:
    """'+4.8 points (4.6 to 5.0)', with a note when it is too close to call."""
    text = f"{100 * row['diff']:+z.1f} points ({100 * row['lo']:z.1f} to {100 * row['hi']:z.1f})"
    return text + (", too close to call" if abs(row["diff"]) < data.SMALL else "")


st.header("Worth it when information is foggy, a small cost when it is clear")
st.markdown(f"For head office in this case, the second check changes performance by "
            f"**{say(at('CR', 'noise', 0.02, 0.0))}** when data are nearly clean (noise {theme.with_fog(0.02)}) and "
            f"by **{say(at('CR', 'noise', 0.10, 0.0))}** when they are noisy ({theme.with_fog(0.10)}).")
page.chart(charts.gain_lines(main[main["against"] == "noise"], "sigma", FOGGY))
st.caption("Vertical bars: 95% intervals, often smaller than the marks. Each second look is fresh "
           "here (r = 0). Noise is the typical size of a misjudgment on the model's 0-to-1 scale. "
           "The units see their own results as noisily as head office sees the firm's.")

st.header("Only if the second look is a fresh one")
sigma = st.radio(FOGGY, [0.05, 0.10], index=1, horizontal=True, format_func=theme.with_fog, key="sc_sigma")
st.markdown(f"With a fresh look, head office gains **{say(at('CR', 'r', sigma, 0.0))}**. When the "
            f"second look almost repeats the first (r = 0.95), the change is "
            f"**{say(at('CR', 'r', sigma, 0.95))}**.")
page.chart(charts.gain_lines(main[(main["against"] == "r") & (main["sigma"] == sigma)], "r",
                             "How much the second look repeats the first mistake (r)"))
st.caption("r = 0: the second judgment is independent of the first. r = 1: the same mistake again. "
           "The model cannot say which is true for real managers.")

st.header("Being harder to convince does most of the work")
st.markdown("A second look does two things: it brings new information, and it makes the firm harder to "
            "convince. A head office can also be harder to convince without looking twice, by asking "
            "for a clearly bigger gain before it changes anything.")
fresh = st.radio("How much does the second look repeat the first mistake? (r)", [0.0, 0.5, 0.8],
                 horizontal=True, format_func={0.0: "Not at all (0)", 0.5: "Half (0.5)",
                                               0.8: "Mostly (0.8)"}.get, key="sc_r_bar")
ways = data.table("bar_gains")
ways = ways[(ways["structure"] == structure) & (ways["k"] == k) & (ways["attention"] == attention)]
now = ways[(ways["seed"] == data.SEEDS["bar"][0]) & (ways["r"] == fresh)]
page.chart(charts.ways_lines(now, "sigma", FOGGY))
row = {f: g.iloc[0].to_dict() for f, g in now[now["sigma"] == 0.10].groupby("firm")}
st.markdown(f"At noise {theme.with_fog(0.10)}, asking for the gain that suits this case, above "
            f"{row['tuned bar']['bar']:g} x the noise, adds **{say(row['tuned bar'])}**. Checking twice adds "
            f"**{say(row['second look'])}**, and "
            f"doing both **{say(row['second look, tuned bar'])}**. A simple rule, always "
            f"above 1 x the noise, adds **{say(row['simple rule'])}**.")
page.more("Gains over a head office that looks once and acts on any gain it sees. How much bigger the "
          "gain must be was chosen on one set of random problems and tested on others. This assumes "
          "that head office knows how noisy its data are. A second look does not need that, which is "
          "a real advantage. With nearly clean data (0.02) the best rule is to act on any gain.")

st.subheader("If head office does not know how foggy its information is, it gains less")
st.markdown("Two ways to find its own threshold were tried. One head office first spends some of its looks on "
            "something whose value it knows, and so measures its noise. The other starts without a threshold and "
            "raises it after each disappointment.")
own = data.table("own_threshold")
page.chart(charts.ways_lines(own[own["seed"] == data.SEEDS["objections"][0]], "sigma", FOGGY,
                             ways=("second look", "tuned bar", "tests its own data",
                                   "learns from disappointment")))
found = findings.own_threshold(0.10)
gain, share = found["gain"], found["share"]
st.markdown(f"At noise {theme.with_fog(0.10)}, the first gains {gain['tests its own data']:.1f} points, "
            f"{share['tests its own data']:.0f}% of what a fresh second look adds, and the second "
            f"{gain['learns from disappointment']:.1f} points, "
            f"{share['learns from disappointment']:.0f}%. With nearly clean data both lose almost a "
            f"point, about as much as a second look does.")
st.caption("Averages of 18 cases: K of 2, 4 and 6, both structures, and 4, 6 or 12 options. They do not "
           "change with the choices at the top. Source: reports/tables/objections.csv.")

st.subheader("If head office remembers its reports, it often gains less, too")
noisy, very = findings.memory_gains(0.10), findings.memory_gains(0.15)
st.markdown(f"Above, head office judges every option afresh. If it keeps "
            f"everything it has seen and rates an option by the average, asking for a bigger gain "
            f"still helps: {noisy['with']:.1f} points on average at noise 0.10, instead of "
            f"{noisy['without']:.1f}, and {very['with']:.1f} at noise 0.15, instead of "
            f"{very['without']:.1f}.")
page.more(f"If it can also study all 12 options, it adds only "
          f"{noisy['with, all options']:.1f} at noise 0.10. Averages of 12 cases. "
          f"If it also starts from a sensible view of untried options and knows its noise, asking for a "
          f"bigger gain added nothing in any case. "
          f"Sources: reports/tables/memory.csv and objections.csv.", "More about these numbers")

st.header("With an AI too, a second look helps if any gain is enough")
gains = data.table("manager_gains")
repeat = st.radio("How fresh is the manager's second look?", [0.0, 0.8], horizontal=True,
                  format_func={0.0: "Fresh (r = 0)", 0.8: "Mostly repeats the first (r = 0.8)"}.get,
                  key="sc_r")
labels = {"human_recheck - human_only": "Manager alone",
          "advisory_recheck - ai_advisory": "AI advises, manager decides",
          "voting_recheck - hybrid_voting": "Manager and AI decide jointly"}
rows = gains[(gains["seed"] == data.SEEDS["human_ai"][0]) & (gains["r"] == repeat)
             & (gains["k"] == k)]
page.chart(charts.interval_dots(rows.assign(label=rows["comparison"].map(labels)),
                                "Gain from the second check, points", sort=list(labels.values()),
                                color=theme.now().twice))
strict = findings.second_check_with_a_bar("all")
st.markdown(f"This too is mostly about being harder to convince. In {strict['settings']} mixed settings in which "
            f"each arrangement asks for the gain that suits its noise, a second check no longer helps: it "
            f"costs **{strict['cost_low']:.1f} to {strict['cost_high']:.1f} points** on average. How fresh the "
            f"second look is differs between these settings.")
st.caption(f"The chart: average over 40 mixed settings with decisions linked across units, K = {k}, with 95% "
           "intervals. Gray band: too close to call. The joint decision gains least: the AI's view "
           "may already do part of what a second look does.")

page.numbers(ways.rename(columns={"diff": "gain", "lo": "95% low", "hi": "95% high"}),
             "Show the numbers: harder to convince",
             note="Both runs. bar: how many times the noise a gain must exceed. "
                  "Source: reports/tables/thresholds.csv.")
page.numbers(chosen.rename(columns={"diff": "gain", "lo": "95% low", "hi": "95% high"}),
             "Show the numbers: checking twice",
             note="Both runs. design: CR = head office checks twice, DR = units check twice. "
                  "Source: reports/tables/second_look.csv.")
