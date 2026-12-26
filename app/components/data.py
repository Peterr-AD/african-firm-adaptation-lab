"""Cached access to the committed tables and to the prediction tools."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parent
PROCESSED = ROOT / "data" / "processed"
SEEDS = {"architectures": (10109, 10110), "human_ai": (11109, 11110), "tools": (11010, 11011),
         "supply": (9009, 9010), "validation": (12009, 12010),
         "bar": (12110, 12111), "memory": (13210, 13211),
         "objections": (14110, 14111)}                        # main run, then its repeat
SMALL = 0.005


@st.cache_data(show_spinner=False)
def table(name: str) -> pd.DataFrame:
    """One of the small tables in app/data (`src/dashboard/tables.py`)."""
    return pd.read_csv(APP / "data" / f"{name}.csv")


@st.cache_data(show_spinner=False)
def index_table() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "institutional_index.csv").sort_values("country_name")


@st.cache_data(show_spinner=False)
def parameters() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "calibrated_parameters.csv")


def countries() -> dict[str, str]:
    """Code to name, in alphabetical order."""
    t = index_table()
    return dict(zip(t["country_iso3"], t["country_name"]))


def profile(code: str) -> dict:
    return parameters().set_index("country_iso3").loc[code].to_dict()


@st.cache_resource(show_spinner="Training the prediction model once (a few seconds)")
def warm_up(tool: int) -> bool:
    """Trains the tool's model; `recommend` keeps it in memory for everyone."""
    from src.models.recommend import recommend
    recommend(MIDDLE[tool], tool)
    return True


def predict(setting: dict, tool: int) -> dict:
    from src.models.recommend import recommend
    warm_up(tool)
    return recommend(setting, tool)


# Starting values of the sliders: the middle of each range the tools cover
MIDDLE = {
    1: {"structure": "random", "k": 4, "sigma": 0.07, "rho": 0.7, "A": 6, "turb": 0.15,
        "r": 0.5, "move_cost": 0.02, "unit_attention": 3},
    2: {"k": 4, "sigma_h": 0.07, "label_noise": 0.07, "budget": 4, "n_train": 430,
        "turb": 0.15, "move_cost": 0.02, "r": 0.5},
}


def points(x: float, digits: int = 1) -> str:
    """0.013 -> '1.3 points'."""
    return f"{100 * x:.{digits}f} points"
