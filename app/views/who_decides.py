"""Who should decide, human or AI?"""

import streamlit as st

from components import charts, data, findings, page, theme
from components.designs import DECIDE
from src.dashboard import summaries

page.start(
    "Who should decide, human or AI?",
    "Ten ways to share a decision between a manager and an AI were run in the same simulated "
    "settings. The AI learns from past cases in the firm's own noisy data and goes out of date when "
    "conditions change. The manager sees today's conditions, but imprecisely and only a few options "
    "at a time.")
page.more(page.POINTS, "How to read these pages")

GROUPS = {"all": "All settings", "r < 0.5": "Fairly fresh (r below 0.5)",
          "r >= 0.5": "Mostly repeats the first (r of 0.5 or more)"}
group = st.radio("When someone checks twice, how fresh is the second look?", list(GROUPS),
                 format_func=GROUPS.get, horizontal=True, key="wd_group")
seed, repeat = data.SEEDS["bar"]
runs = data.table("bar_who_decides")
runs = runs[runs["group"] == group]
names = {d.code: d.name for d in DECIDE}

st.header("The AI was never the best one to have the final say")
wins = runs[runs["version"] == "none"]
main = wins[wins["seed"] == seed].set_index("design")
count = main[["wins", "within_0.005", "settings"]].astype(int)
total = count["settings"].iloc[0]
st.markdown(
    f"**AI alone was best in {count.loc['ai_only', 'wins']} of {total} settings, and AI deciding with "
    f"a manager who can block large losses in {count.loc['ai_authority', 'wins']}.** They came within "
    f"half a point of the best design in {count.loc['ai_only', 'within_0.005']} and "
    f"{count.loc['ai_authority', 'within_0.005']}. Here any gain is enough.")
page.chart(charts.share_dots(main.reset_index(), f"Settings won, out of {total}", total))
st.caption("The settings spread every condition evenly over its range, so these are not shares of "
           "real firms. Many wins are narrow: see the performance lost below. Diamonds: someone checks twice.")
page.numbers(wins.pivot(index="design", columns="seed", values="wins").reindex(list(names)).rename(
    index=names, columns={seed: "Main run", repeat: "Repeat"}).reset_index(names="Design"),
    note="Settings won if any gain is enough. Source: reports/tables/all_settings.csv.")

st.header("What if a gain must be clearly bigger?")
bar = findings.second_check_with_a_bar(group)
st.markdown(
    f"All {bar['settings']} settings were also run with "
    f"each design asking for the gain that suits its noise. Checking twice then loses its advantage: "
    f"**the designs in which someone checks twice are best in {bar['wins']['tuned']} settings instead of "
    f"{bar['wins']['none']}**, and a second check costs {bar['cost_low']:.1f} to {bar['cost_high']:.1f} "
    f"points on average. Designs in which the AI decides still never come first.")
rows = bar["wins_table"].assign(value=bar["wins_table"]["wins"])
rows = rows[rows["design"].isin(names)].assign(label=lambda t: t["design"].map(names))
rows = rows.sort_values(["version", "value"], ascending=[False, False])
page.chart(charts.two_rules(rows, f"Settings won, out of {bar['settings']}", 640, band=False))
st.caption("How much bigger the gain must be was chosen for each design and setting on one set of random "
           "problems and tested on others. It assumes that the manager knows how noisy the data are. "
           "Source: reports/tables/all_settings.csv.")

st.header("How accurate must an AI be before it should decide?")
accuracy = findings.accuracy()
k_ai = st.radio("How many other decisions each decision depends on (K)", [2, 4, 6], index=1,
                horizontal=True, key="wd_k_ai")
dial = data.table("ai_accuracy")
dial = dial[(dial["seed"] == data.SEEDS["validation"][0]) & (dial["r"] == 0) & (dial["k"] == k_ai)]
errors = accuracy["errors"]
errors = errors[errors["k"] == k_ai]["near_sd"]
st.markdown(
    f"Here the AI was replaced by one whose error can be set. **Letting it decide came out best "
    f"only when its error was {accuracy['best_up_to']:.2f} or less, and then by less than "
    f"{accuracy['largest_lead']:.1f} points.** The AI of this project, which learns from the firm's "
    f"own noisy data, is off by {accuracy['own_low']:.2f} to {accuracy['own_high']:.2f}. "
    + findings.better_ai_sentence())
page.chart(charts.break_even_lines(dial, (errors.min(), errors.max())))
page.more("Here everyone acts on any gain they see. Error: typical size of a misjudgment on the model's 0-to-1 performance scale, for options "
           "near the current choice. The lead is that of the better AI-led design over the best of the "
           "eight others. Vertical bars: 95% intervals. Second looks are fresh here; with r = 0.8 the "
           "picture is the same. A learning AI's errors repeat from option to option, which hurts more "
           "than the independent errors used here, so the comparison is a guide, not an exact "
           "threshold. Source: reports/tables/ai_accuracy.csv.")

st.header("What the wrong choice costs")
low, high = st.slider("How foggy is what the manager sees? (noise in the manager's data, sigma_h)", 0.01, 0.15,
                      (0.01, 0.15), 0.01, key="wd_noise")
st.caption(f"From {theme.fog(low).lower()} ({low:.2f}) to {theme.fog(high).lower()} ({high:.2f}).")
lost = summaries.loss_by_noise(group, (low, high)) if high > low else None
if lost is None or lost["settings"].iloc[0] < 10:
    st.info("Fewer than 10 simulated settings fall in this range. Please widen it.")
else:
    page.chart(charts.loss_dots(lost))
    st.caption(f"Average over {lost['settings'].iloc[0]} simulated settings in this range, with 95% "
               "intervals over settings. In each setting, the loss is the distance to that "
               "setting's best design, so even the design at the top loses something on average. "
               "Gray band: below half a point, too close to call.")

st.header("When the manager sees clearly, the AI's advice works better. In thick fog, deciding together is slightly ahead")
strict = data.table("bar_advice_or_joint")
strict = strict[(strict["group"] == group) & (strict["seed"] == seed)]
foggiest = strict[strict["noise_low"] == strict["noise_low"].max()].set_index("version")
st.markdown("Taking the AI's advice works better while the manager sees results fairly clearly. "
            "When the data are very noisy, averaging the manager's view with the AI's works better. "
            "Part of that is only being harder to convince: at the highest noise the joint decision leads by "
            f"{-100 * foggiest.loc['none', 'diff']:.1f} points if any gain is enough, and by "
            f"{-100 * foggiest.loc['tuned', 'diff']:.2f} if both ask for the gain that suits their noise.")
page.chart(charts.two_rules(findings.advice_rows(strict), "Lead of advice over a joint decision, points", 400,
                            "Joint is better", "Advice is better"))
st.caption("The manager checks twice in both. 95% intervals over settings. The words are the noise in the manager's "
           "data. Gray band: too close to call. Source: reports/tables/all_settings.csv.")

st.header("A firm that waits for the AI to see a gain stops searching")
supply = data.table("option_supply")
k = st.radio("How many other decisions each decision depends on (K)", [4, 6], horizontal=True,
             key="wd_k")
part = supply[(supply["seed"] == data.SEEDS["supply"][0]) & (supply["k"] == k)]
silent = 100 * part["silent_shortlist_stops"]
st.markdown(
    f"Suppose the manager judges a list of the AI's options. If the AI lists only options it "
    f"expects to be gains, it offers **nothing at all in {silent.min():.0f}% to {silent.max():.0f}% "
    "of periods**. If it always lists its best options, even ones it doubts, the firm keeps moving "
    "and performs better:")
conditions = {0.0: "Favorable conditions (0)", 0.25: "0.25", 0.5: "Middle (0.5)", 0.75: "0.75",
              1.0: "Difficult conditions (1)"}
page.chart(charts.interval_dots(
    part.rename(columns={"gain": "diff", "gain_lo": "lo", "gain_hi": "hi"}).assign(
        label=part["u"].map(conditions)),
    "Gain from a list that never stops, points"))
st.caption("Conditions run from 0 (precise data, much attention, stable) to 1 (the opposite). "
           "Nobody checks twice here. 95% intervals. Source: reports/tables/option_supply.csv.")
