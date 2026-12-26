"""Method and limits: how the model works, what failed, what it cannot say."""

import pandas as pd
import streamlit as st

from components import data, page, theme
from components.propositions import CORRECTIONS, PROPOSITIONS

page.start("Method and limits",
           "How the results were made, which expectations failed, what had to be corrected, and "
           "what the model leaves out.")

st.header("How the model works")
c = theme.now()
st.graphviz_chart("""digraph {
  rankdir=TB; bgcolor="transparent"; nodesep=0.25; ranksep=0.3;
  node [shape=box, style="rounded,filled", fillcolor="BOX", color="ZERO", fontcolor="INK",
        fontname="Red Hat Text", fontsize=12, margin="0.15,0.09"];
  edge [color="ZERO", arrowsize=0.7, fontname="Red Hat Text", fontsize=11, fontcolor="MUTED"];
  a [label="A simulated firm: 12 linked decisions in 3 units"];
  b [label="Each period, someone studies a few options\\nand sees their results with noise"];
  c [label="The design says who proposes, who decides\\nand whether anyone checks twice"];
  d [label="The firm changes, at a cost, or stays as it is"];
  e [label="Average performance, compared with\\nevery other design on the same problems"];
  a -> b -> c -> d -> e;
  d -> b [label="  60 periods", constraint=false];
}""".replace("BOX", c.box).replace("ZERO", c.zero).replace("INK", c.ink).replace("MUTED", c.muted), width="content")
st.markdown(
    "- **The problem.** The payoff of each decision depends on a number of others (K). The more "
    "links, the harder it is to improve one thing at a time. This is a standard model in "
    "organization research, the NK model.\n"
    "- **The people.** Head office, units and managers study only a few options per period and "
    "misjudge each of them by a random amount.\n"
    "- **The AI.** A simple statistical model learns from noisy records of past choices. It cannot "
    "represent every link between decisions, and it goes out of date until it is retrained.\n"
    "- **Fair comparison.** All designs face the same problems and the same random numbers. A head "
    "office or manager never gets more looks than their attention allows, second looks included. "
    "When units check twice, that look comes on top of theirs.\n"
    "- **Rules before results.** Tests, seeds and decision rules were written down and stored in the "
    "project's history before each run. That history is private, so readers cannot check the order "
    "themselves. Main results were repeated with new random numbers.\n"
    "- **The prediction tools.** Models trained on simulated firms give an instant answer. They "
    "learn what the simulation favors, not what real firms should do.")

st.header("Expectations and results")
st.table(pd.DataFrame(PROPOSITIONS, columns=["", "Expectation", "Verdict", "In short"]).set_index(""))
failed = sum(verdict == "Not supported" for _, _, verdict, _ in PROPOSITIONS)
st.caption(f"{failed} of the {len(PROPOSITIONS)} did not hold. The numbers behind each verdict are "
           "in the propositions file linked below.")

st.header("Corrections made along the way")
for title, text in CORRECTIONS:
    st.markdown(f"- **{title}.** {text}")

st.header("Main limits")
stable = data.table("country_stability").set_index(["level", "r", "version"]).loc[("design", 0.0, "none")]
changes = data.table("country_changes").set_index(["r", "version"])["changed"]
st.markdown(
    "- **A model, not data on firms.** No result here was measured in a real firm.\n"
    "- **One simple AI and one simple manager.** The manager does not learn. A stronger or fresher "
    "AI changes some results.\n"
    "- **Small firms, short runs.** 12 decisions and 60 periods.\n"
    "- **Many leads are small.** Below half a point they are marked too close to call. That cutoff "
    "was chosen after the first human-AI results.\n"
    "- **Prototypes were seen first.** Most predictions were written after a small trial run, so "
    "passing them is weaker evidence than it sounds. The last fourteen were made without one: "
    "six held and eight failed.\n"
    f"- **No best design is named for any country.** The mapping from indicators to the model is a "
    f"choice: only {stable['stable']} of {stable.sum()} country results were stable when it changed. And "
    f"{changes[0.0, 'tuned']} of them change when firms ask for the gain that suits their noise.\n"
    "- **Most of the general ideas were known before.** Published work already showed that noisy "
    "data call for a stricter bar, that checking helps poor judges and hurts good ones, that units "
    "do well when their problems are separate, and that a little noise can help a search. This "
    "project mainly compares how much each of these adds. Some published results point the "
    "other way: an AI alone was more accurate than people and AI together in some data sets, and "
    "firms that remember what they saw did better in complex settings when they underestimated the "
    "noise. The same was often true here.")

st.header("Read more")
st.markdown(f"- [Website]({page.address('website')}): the findings in plain words, with a small game\n"
            f"- [Paper]({page.paper('paper')}): the argument, the model, the tests and "
            "the references\n"
            f"- [Two-page summary]({page.paper('summary')})\n"
            f"- [Technical report]({page.REPO}/blob/main/reports/technical_report.md): all results in "
            "detail\n"
            f"- [Experiment plan]({page.REPO}/blob/main/reports/experiment_plan.md): rules "
            "fixed before each run, and every deviation\n"
            f"- [Check against published research]({page.REPO}/blob/main/reports/literature_check.md): what "
            "was known, what is the same, and what disagrees\n"
            f"- [Propositions]({page.REPO}/blob/main/reports/model_design_and_propositions.md): "
            "original wording and verdicts\n"
            f"- [Code and data]({page.REPO})")
