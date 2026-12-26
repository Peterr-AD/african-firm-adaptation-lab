"""The first page: what this is, the four findings and the limit."""

import streamlit as st

from components import charts, data, findings, page

page.start(
    "Full research dashboard",
    "Every design, setting and table of the project, for readers who want the details. It asks two questions: "
    "who should look for better decisions in a firm, and who should make the final call: the manager, an AI, "
    "or both?")
st.markdown(f"**New here? [Start with the website.]({page.address('website')})** "
            f"Or read the [paper]({page.paper('paper')}), the [two-page summary]({page.paper('summary')}) or the "
            f"[code and data]({page.REPO}).\n\nBy Peter Adepoju.")
page.more(
    "The firms are simulated. They face noisy performance data, little attention, costly change and unstable "
    "conditions. The simulated settings run from easy to hard on each of these. Eight further settings are firm "
    "profiles, inspired by public indicators for eight African countries.\n\n"
    + page.POINTS + " A *look* is one noisy evaluation of one option.\n\n"
    "**Words.** The website says *company*, *department* and *fog*. This dashboard says *firm*, *unit* and *noise*, as "
    "the paper does. The fog has five steps: very clear (noise up to 0.04), clear (0.06), a bit foggy (0.08), foggy "
    "(0.10) and very foggy (more).", "How to read these pages")

second, search, never, joint = findings.all_findings()


def box(column, number: int, finding: dict, figure, note: str, link: str, label: str) -> None:
    """Headline, one sentence, chart, link, and below it all the numbers. Boxes in a row are equally high."""
    with column, st.container(border=True, height="stretch"):
        st.markdown(f"### {number}. {finding['headline']}")
        st.markdown(finding["plain"])
        st.space("stretch")
        page.chart(figure)
        st.page_link(link, label=label)
        page.more(f"{finding['text']}\n\n**The chart.** {note}", "All the numbers")


st.header("What the simulations show")
left, right = st.columns(2, gap="medium")
gains = second["noisy"]
shown = gains[(gains["attention"] == 4) & (gains["seed"] == data.SEEDS["bar"][0])
              & (gains["structure"] == "random") & (gains["k"] == 4)]
box(left, 1, second,
    charts.ways_lines(shown, "r", "Second look repeats the first mistake (r)", 260, ("second look", "tuned bar")),
    "Compared with a head office that looks once and acts on any gain it sees. The chart shows one case: noise 0.10 "
    "(foggy), decisions linked across units, each depending on 4 others, and 4 options studied per period. The "
    f"percentages cover {second['cases']} cases at the same noise. The last two are averages of 18 cases from separate runs.",
    "views/second_check.py", "See the second check")
box(right, 2, search, charts.link_dots(search["shares"][data.SEEDS["bar"][0]]),
    "Both sides may check their choice twice, and both ask for the gain that suits their noise. Conditions with some "
    "noise in the data. Where units see their own results no more clearly than head office does, head office won "
    "every condition with several links. The tests with the same number of looks for everyone were run separately and "
    "are not in the chart.",
    "views/test_a_firm.py", "Try it in Test a firm")
left, right = st.columns(2, gap="medium")
wins = never["wins"][never["wins"]["seed"] == data.SEEDS["bar"][0]]
total = int(wins["settings"].iloc[0])
box(left, 3, never, charts.share_dots(wins, f"Settings won, out of {total}", total),
    f"The {total} settings, with the AI that learns from the firm's own noisy data. Any gain is enough here. Diamonds: "
    "someone checks twice.",
    "views/who_decides.py", "See who should decide")
bands = joint["bands"][joint["bands"]["seed"] == data.SEEDS["bar"][0]]
rows = findings.advice_rows(bands)
box(right, 4, joint, charts.two_rules(rows, "Lead of advice, points", 440, "Joint is better", "Advice is better"),
    "The manager checks twice in both. Average over the simulated settings in each band "
    f"({int(rows[rows['version'] == 'tuned']['n'].sum())} in all), with 95% intervals. The words are the noise in the "
    "manager's data. Gray band: too close to call.",
    "views/who_decides.py", "See advice against a joint decision")

st.header("What the model cannot say")
st.markdown("The model cannot say how noisy the data of any real firm are, how fresh its second "
            "looks are, or what any real firm should do. Asking for the gain that suits the noise assumes "
            "that a firm knows how noisy its data are. A second look does not need that.")
st.caption("Findings 1, 2 and 4 are averages or counts over simulated conditions. All four hold in "
           "the main run and in a repeat with new random numbers. In finding 3, *error* is how far the AI's ratings are "
           "off, on a performance scale from 0 to 1.")
st.page_link("views/method.py", label="How the model works, and what had to be corrected")
