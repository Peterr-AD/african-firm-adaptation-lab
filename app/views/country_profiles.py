"""Country profiles: index, parameters and directly simulated results."""

import pandas as pd
import streamlit as st

from components import charts, data, page

countries = data.countries()
page.start(
    "Country profiles",
    "Eight simulated firm profiles, inspired by public indicators for eight African countries. "
    "\"Firms with Nigeria's profile\" means firms in the model with the values that Nigeria's "
    "indicators map to. It does not mean Nigerian firms.")
changes = data.table("country_changes")
stability = data.table("country_stability")
OWN = {r: changes[(changes["r"] == r) & (changes["version"] == "tuned")].iloc[0] for r in (0.0, 0.8)}
CELLS = int(OWN[0.0]["cells"])
st.warning(f"**The results depend on how firms decide, so no best design is named for any country.** "
           f"When every firm asks for the gain that suits its noise, {OWN[0.0]['changed']} of the "
           f"{CELLS} country results change, and {OWN[0.8]['changed']} when a second look mostly "
           "repeats the first.")

st.header("What holds firms back differs between the profiles")
SUB = {"infrastructure": "Infrastructure", "finance": "Finance", "digital": "Digital capacity",
       "friction": "Institutional friction", "turbulence": "Turbulence"}
COVERS = {"Infrastructure": "Electricity supply", "Finance": "Credit and bank accounts",
          "Digital capacity": "Internet, phones and websites",
          "Institutional friction": "Corruption, bribery and weak rules",
          "Turbulence": "Political instability and weak government"}
st.markdown("The institutional index, from public indicators. "
            + ". ".join(f"**{group}:** {what[0].lower() + what[1:]}" for group, what in COVERS.items()) + ".")
index = data.index_table()[["country_name", *SUB]].rename(columns={"country_name": "Country", **SUB})
st.dataframe(index, hide_index=True, width="stretch",
             column_config={v: st.column_config.NumberColumn(v, format="%.2f")
                            for v in SUB.values()})
st.caption("0 is the least and 1 the most constrained of these eight countries on that dimension. "
           "Countries are in alphabetical order. This is not a ranking, and the dimensions are not "
           "added up. Source: data/processed/institutional_index.csv.")

st.header("What a profile sets in the model")
code = st.selectbox("Profile", list(countries), format_func=lambda c: f"Firms with "
                    f"{countries[c]}'s profile", key="cp_country",
                    index=list(countries).index("NGA"))
p = data.profile(code)
label = lambda group: f"{COVERS[group]} ({group.lower()})"                          # noqa: E731
st.table(pd.DataFrame([
    (label("Infrastructure"), "Noise in performance data, for manager and AI (sigma_h, label noise)",
     f"{p['sigma_h']:.3f}"),
    (label("Finance"), "Options the manager or head office can study per period (B)",
     f"{p['budget']:.0f}"),
    (label("Digital capacity"), "Past cases the AI learns from (n_train)", f"{p['n_train']:.0f}"),
    (label("Institutional friction"), "Cost of changing one decision (move cost)",
     f"{p['move_cost']:.4f}"),
    (label("Turbulence"), "Chance per period that one decision's payoffs change (turb)",
     f"{p['turb']:.4f}")], columns=["Indicator group", "What it sets in the model", "Value"])
         .set_index("Indicator group"))
st.caption("How strongly decisions depend on each other (K), where linked decisions sit, and how "
           "fresh a second look is (r) have no data behind them. "
           "Source: data/processed/calibrated_parameters.csv.")

st.header("Who should decide, human or AI?")
st.markdown(f"The ten human-AI designs were run for the eight profiles, each with K = 2, 4 and 6. That "
            f"gives {CELLS} results. The chart counts how often each design came first. It does not say "
            "for which country.")
VERSIONS = {"none": "Any gain is enough", "simple": "The gain must be larger than the noise",
            "tuned": "Each design asks for the gain that suits its noise"}
FRESH = {0.0: "Fresh (r = 0)", 0.8: "Mostly repeats the first (r = 0.8)"}
a, b = st.columns(2)
version = a.radio("When does the firm change something?", list(VERSIONS), key="cp_version",
                  format_func=VERSIONS.get)
r = b.radio("How fresh is a second look?", list(FRESH), key="cp_r", format_func=FRESH.get)
firsts = data.table("country_firsts")
firsts = firsts[(firsts["r"] == r) & (firsts["version"] == version)]
page.chart(charts.share_dots(firsts, f"Country results in which the design came first (of {CELLS})", CELLS))
st.caption("Simulated directly, not predicted: 8,000 firms per design and result. Diamonds: someone "
           "checks twice. Many leads are below half a point. Source: "
           "reports/tables/threshold_checks.csv.")
row = changes[(changes["r"] == r) & (changes["version"] == version)].iloc[0]
if version == "none":
    st.markdown("Choose another rule to see how many results change.")
else:
    st.markdown(f"**{row['changed']} of {CELLS} results change** compared with \"any gain is enough\". In "
                f"{row['old_best_behind_0005']} of them the design that came first before is now at "
                "least half a point behind.")

st.header("How stable are the results?")
st.markdown("The step from a country's indicators to the model is a choice, not an estimate. Its end "
            "points were redrawn 100 times. A result is stable if the same winner comes first in at "
            "least 80% of the draws, leaning at 60 to 80% and open below 60%.")
level = st.radio("Compare", ["family", "design"], horizontal=True, key="cp_level",
                 format_func={"family": "Six kinds of arrangement", "design": "All ten designs"}.get)
t = stability[(stability["level"] == level) & (stability["r"] == r)].set_index("version")
st.table(t.loc[list(VERSIONS), ["stable", "leaning", "open"]].rename(
    index=VERSIONS, columns={"stable": "Stable", "leaning": "Leaning", "open": "Open"}).rename_axis(
    f"Of {CELLS} results"))
st.caption("With the second look chosen above. A kind of arrangement counts as the same with or without "
           "a second check. There are fewer kinds than designs, which makes them more stable. Sources: "
           "reports/tables/country_stability.csv and threshold_checks.csv.")

st.header("Who should search, head office or units?")
search = data.table("country_search")
search = search[search["seed"] == data.SEEDS["architectures"][0]]
ATTENTION = {"budget": "Head office studies only what its finance allows",
             "full": "Head office can study every option"}
attention = st.radio("Options that can be studied per period", list(ATTENTION), key="cp_attention",
                     format_func=ATTENTION.get)
search = search[search["attention"] == attention]
total = int(search["wins"].sum())
page.chart(charts.share_dots(search, f"Results in which the design came first (of {total})", total))
st.caption(f"Eight profiles in {total // 8} conditions each, with a fresh second look. These runs were made only "
           "with \"any gain is enough\", so another rule may change them too. "
           "Source: reports/tables/second_look.csv.")
