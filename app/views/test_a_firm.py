"""Test a firm: the two prediction tools, and a fresh simulation beside them."""

import os

import streamlit as st

from components import charts, data, page, settings
from components.designs import BY_TOOL, DESIGNS, name, names
from src.dashboard import summaries
from src.simulation.second_look_experiments import N_STARTS
from src.simulation.prediction_tools_first_experiments import ML_LANDSCAPES

TABS = {1: "Who should search?", 2: "Who should decide, human or AI?"}
QUESTION = {
    1: "Head office, the firm's units, or both together: who should look for better decisions?",
    2: "The manager, the AI, or both together: who should make the final call?"}
FIRMS = ML_LANDSCAPES * N_STARTS          # behind each setting the tool learned from
FRESH_LIMIT = int(os.environ.get("DASHBOARD_FRESH_LANDSCAPES", 0)) or None     # used by the tests


def show_prediction(tool: int, setting: dict) -> tuple[dict, object]:
    result = data.predict(setting, tool)
    lost = summaries.predicted_loss(result)
    st.markdown("In this setting the simulation favors")
    st.subheader(name(result["pick"]), anchor=False)
    st.caption(DESIGNS[result["pick"]].rule)
    if result["out_of_range"]:
        st.warning("**Outside the range this tool was trained on, so do not rely on the answer.** "
                   "The tool covers: " + settings.range_text(tool, result["out_of_range_features"]) + ".")
    if result["near_ties"]:
        order = lost.sort_values("loss")["design"]
        close = [d for d in order if d in result["near_ties"]]
        st.markdown(f"**Too close to call** (within half a point): {names(close)}.")
    else:
        st.markdown("No other design comes within half a point.")
    page.chart(charts.loss_dots(lost), key=f"prediction_{tool}")
    test = data.table("tool_test").set_index("tool").loc[tool]
    st.caption(f"A prediction, made by a model trained on simulated firms. On {test['n']:.0f} "
               f"settings it had not seen, its pick was within half a point of the best design in "
               f"{100 * test['near_best']:.0f}% of cases. Gray band: too close to call. Diamonds: "
               "someone checks twice.")
    return result, lost


def show_fresh(tool: int, setting: dict, result: dict, lost) -> None:
    from src.dashboard.fresh_check import fresh_check
    st.markdown("**Do you trust the prediction?** Run the real model on this exact setting, with "
                "new random numbers. It can take up to half a minute.")
    slot = f"fresh_{tool}"
    if st.button("Check this with a fresh simulation", key=f"check_{tool}", type="primary"):
        with st.spinner("Simulating new firms"):
            st.session_state[slot] = {"setting": setting, **fresh_check(
                tool, setting, result["pick"], max_landscapes=FRESH_LIMIT)}
    run = st.session_state.get(slot)
    if run is None or run["setting"] != setting:
        return
    pick, first = name(result["pick"]), name(run["first"])
    interval = f"95% interval {100 * run['lo']:z.1f} to {100 * run['hi']:z.1f}"
    if run["verdict"] == "same":
        st.success(f"**They agree.** The small simulation also puts \"{pick}\" first.")
    elif run["verdict"] == "close":
        st.info(f"**Too close to call.** The small simulation puts \"{first}\" first, but "
                f"\"{pick}\", the tool's pick, is only {data.points(run['loss'])} behind "
                f"({interval}).")
    else:
        st.error(f"**They disagree.** The small simulation puts \"{first}\" first. \"{pick}\", the "
                 f"tool's pick, is {data.points(run['loss'])} behind ({interval}).")
    order = lost.sort_values("loss")["design"].tolist()
    top = charts.axis_top(100 * max(lost["loss"].max(), run["table"]["loss_hi"].max()))
    left, right = st.columns(2, gap="medium")
    with left:
        page.chart(charts.loss_dots(lost, top, order, "The tool's prediction"),
                   key=f"beside_{tool}")
    with right:
        page.chart(charts.loss_dots(run["table"], top, order, "Fresh simulation, 95% intervals"),
                   key=f"simulated_{tool}")
    st.caption(f"**This is a small sample:** {run['runs']:,} simulated firms on "
               f"{run['landscapes']} random problems (seed {run['seed']}), in "
               f"{run['seconds']:.0f} seconds. The tool learned from {FIRMS:,} per setting. "
               "Losses are measured against the best design in each panel. Intervals that reach 0 "
               "are cut off there." +
               (" The human-AI model is slower, so it gets fewer problems and firms than the "
                "other tool." if tool == 2 else ""))


@st.fragment
def show(tool: int) -> None:
    st.markdown(QUESTION[tool])
    left, right = st.columns([0.42, 0.58], gap="large")
    with left:
        setting = settings.controls(tool)
    with right:
        result, lost = show_prediction(tool, setting)
    st.divider()
    show_fresh(tool, setting, result, lost)
    with st.expander("What each design does"):
        for d in BY_TOOL[tool]:
            st.markdown(f"**{d.name}.** {d.rule}")


page.start("Test a firm",
           "Describe a simulated firm and see which design the simulation favors for it. Then "
           "check the answer by running the simulation yourself.")
st.caption(page.ANY_GAIN)
page.more(page.POINTS, "How to read these pages")
tabs = st.tabs(list(TABS.values()), key="tool_tab", on_change="rerun")
for tool, tab in zip(TABS, tabs):
    if tab.open:
        with tab:
            show(tool)
