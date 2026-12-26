"""The frame every page shares: title, disclaimer, links, notes and tables."""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from components import data, theme

PROJECT = "African Firm Adaptation Lab"
DISCLAIMER = ("Simulated firms. Not estimates, and not advice to real firms or governments.")
ADDRESSES = json.loads((data.ROOT / "assets" / "addresses.json").read_text(encoding="utf-8"))
REPO = ADDRESSES["repository"]
POINTS = ("Performance runs from 0 to 100 points, where 100 is the best the firm could possibly "
          "do in its situation. *Performance lost* is the distance to the best design in the "
          "comparison, so 0 is best. Leads below 0.5 points are marked **too close to call**.")
# Red Hat Display comes from .streamlit/config.toml
STYLE = """<style>
.block-container {{max-width: 1100px; padding-top: 4.4rem; padding-bottom: 3rem;}}
.project {{font: 700 1.05rem/1.2 "Red Hat Display", sans-serif; color: {link}; margin: 0 0 -.4rem 0;}}
.disclaimer {{border-left: 4px solid {clear}; padding: .3rem .8rem; margin: 0 0 1rem 0;
             color: {muted}; font-size: .95rem;}}
h1, h2, h3, h4 {{text-wrap: balance;}}
[data-testid="stPageLink"] a {{padding-left: 0;}}
[data-testid="stPageLink"] a p {{color: {link}; text-decoration: underline;}}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {{color: {muted}; opacity: 1;}}
[data-testid="stSidebarNavLink"][aria-current=page] {{background: #ffffff24;}}
{button}@media (max-width: 640px) {{h1 {{font-size: 2.1rem !important;}}}}
</style>"""


# Streamlit does not run the page again when a visitor switches between light and dark, so the charts would keep the
# colors of the other theme. This element of one pixel takes the color of the page. When that changes, it asks for a run.
SWITCH = st.components.v2.component(
    "theme_switch", html="<i></i>",
    css="i {display: block; width: 1px; height: 1px; background: var(--st-background-color); transition: background-color .05s;}",
    js="""export default function ({ parentElement, setTriggerValue }) {
      const i = parentElement.querySelector("i"), changed = () => setTriggerValue("switched", getComputedStyle(i).backgroundColor);
      i.addEventListener("transitionend", changed);
      return () => i.removeEventListener("transitionend", changed);
    }""")


def address(of: str) -> str:
    """Where the website is: online, or on this computer if it is not online."""
    here = ADDRESSES[of]
    return here["address"] if here["online"] else here["local"]


def paper(name: str) -> str:
    """The PDF of the website, which opens at once, or the one in the repository."""
    return (f"{address('website')}{name}.pdf" if ADDRESSES["website"]["online"]
            else f"{REPO}/blob/main/reports/{name}.pdf")


LINKS = (f"[Website]({address('website')}) | [Paper]({paper('paper')}) | "
         f"[Two-page summary]({paper('summary')}) | [Code and data]({REPO})")


def start(title: str, intro: str) -> None:
    c = theme.now()
    # White on the light blue of the dark theme is too pale. Dark text needs that light blue
    # under the mouse too, where Streamlit would take a darker one
    blue = st.get_option("theme.dark.primaryColor")
    button = (f'button[kind="primary"], button[kind="primary"] p {{color: {c.page};}}\n'
              f'button[kind="primary"]:hover {{background-color: {blue}; border-color: {blue};}}\n') if c.dark else ""
    st.html(STYLE.format(link=c.link, muted=c.muted, clear=c.clear, button=button))
    st.html(f'<div class="project">{PROJECT}</div>')
    st.title(title)
    st.html(f'<div class="disclaimer">{DISCLAIMER}</div>')
    st.markdown(intro)
    with st.sidebar:
        st.markdown(LINKS.replace(" | ", "  \n"))
        SWITCH(key="theme_switch", on_switched_change=lambda: None)


def chart(figure, key: str | None = None) -> None:
    st.altair_chart(figure, width="stretch", key=key)


ANY_GAIN = ("Here everyone acts on any gain they see. Asking for a clearly bigger gain, as in finding 1, "
            "was not part of these runs and can change which design comes first.")


def more(text: str, label: str = "More about this chart") -> None:
    """Conditions, symbols and sources, for readers who want them."""
    with st.expander(label):
        st.markdown(text)


def numbers(frame: pd.DataFrame, label: str = "Show the numbers", note: str = "") -> None:
    """The table behind a chart."""
    with st.expander(label):
        if note:
            st.caption(note)
        st.dataframe(frame, hide_index=True, width="stretch")
