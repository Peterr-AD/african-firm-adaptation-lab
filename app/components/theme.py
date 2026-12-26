"""The colors of the dashboard's charts, for the light and the dark theme, and
the website's words for noise.

The page, its text and its buttons take their colors from .streamlit/config.toml.
Both follow the website (site/style.css). The three rules have the same colors
as there: any gain coral, a clear gain yellow, checking twice green-blue.
"""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st


@dataclass(frozen=True)
class Colors:
    dark: bool
    page: str                       # the ground
    box: str                        # tables, menus and the shapes of the diagram
    ink: str
    muted: str                      # captions, axes
    link: str
    grid: str
    zero: str
    band: str                       # "too close to call"
    any: str
    clear: str
    twice: str
    both: str
    measures: str
    learns: str
    noise: tuple[str, str, str]     # three levels of the manager's noise, low to high
    ai_error: str                   # the range of this project's AI
    edge: str = ""                  # around a mark too bright for the page: yellow on white

    def around(self, color: str) -> str:
        """The outline of a mark: the page, so that marks stay apart, or a dark edge."""
        return self.edge if self.edge and color == self.clear else self.page


LIGHT = Colors(dark=False, page="#ffffff", box="#eef2ff", ink="#11162b", muted="#4b5270", link="#2149c9",
               grid="#e4e7f1", zero="#7c84a3", band="#e6e7ec", any="#f0532d", clear="#f2b500", twice="#0e9c86",
               both="#2149c9", measures="#8a3fb0", learns="#5b6484", noise=("#5b8cf0", "#2149c9", "#101f5c"),
               ai_error="#fdeecb", edge="#7a5800")
DARK = Colors(dark=True, page="#0c1022", box="#141a35", ink="#eef0fa", muted="#b3bad6", link="#8ba7ff",
              grid="#232a4a", zero="#7d86ab", band="#30343f", any="#ff7f61", clear="#ffd23f", twice="#42d6bd",
              both="#8ba7ff", measures="#d09bf0", learns="#b3bad6", noise=("#4f78e8", "#9db4ff", "#eef0fa"),
              ai_error="#3b3420")


def now() -> Colors:
    """The colors for the theme that the visitor sees."""
    return DARK if st.context.theme.type == "dark" else LIGHT


# The website's scale (site/city.js): noise in points, up to and including
FOG = ((4, "Very clear"), (6, "Clear"), (8, "A bit foggy"), (10, "Foggy"), (float("inf"), "Very foggy"))


def fog(sigma: float) -> str:
    """0.10 -> 'Foggy'."""
    return next(word for limit, word in FOG if round(100 * sigma, 6) <= limit)


def with_fog(sigma: float) -> str:
    """0.10 -> '0.10, foggy'."""
    return f"{sigma:.2f}, {fog(sigma).lower()}"
