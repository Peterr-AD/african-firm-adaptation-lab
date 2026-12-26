"""The sliders and presets of 'Test a firm'."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from components import data, theme
from src.dashboard.summaries import profile_setting
from src.models.train_predictor import FINAL, TOOLS


@dataclass(frozen=True)
class Slider:
    key: str
    label: str
    text: str
    low: float
    high: float
    step: float
    format: str = "%.2f"


FOGGY = ("sigma", "sigma_h", "label_noise")          # shown with the website's word for the fog
STRUCTURES = {"random": "Spread across units", "block": "Mostly inside each unit"}
K = "How many other decisions each decision depends on (K)"
K_TEXT = "0 means every decision stands alone. Higher values make good solutions harder to find."
R = "How much a second look repeats the first mistake (r)"
R_TEXT = "0: a fresh, independent judgment. Near 1: the same mistake again."
TURB = "How often conditions change (turbulence)"
TURB_TEXT = "Chance per period that one decision's payoffs change."
COST = "Cost of changing one decision (move cost)"
COST_TEXT = "On the model's 0-to-1 performance scale, paid once per change."
NOISE_TEXT = ("Typical size of a misjudgment on the model's 0-to-1 performance scale. "
              "0 means results are seen exactly.")
SLIDERS = {
    1: (Slider("k", K, K_TEXT, 0, 8, 1, "%d"),
        Slider("sigma", "How foggy is the information? (noise in performance data, sigma)", NOISE_TEXT, 0.0, 0.20, 0.005, "%.3f"),
        Slider("rho", "Noise in the units' own data, compared with head office's (rho)",
               "1: the units see their own results as noisily as head office sees the firm's. "
               "Lower: the units see more clearly.", 0.4, 1.0, 0.05),
        Slider("A", "Options head office can study per period (A)",
               "Head office's attention. The firm has 12 decisions.", 2, 12, 1, "%d"),
        Slider("unit_attention", "Options each unit can study per period",
               "Each unit runs four decisions.", 2, 4, 1, "%d"),
        Slider("r", R, R_TEXT, 0.0, 0.95, 0.05),
        Slider("turb", TURB, TURB_TEXT, 0.0, 0.40, 0.005, "%.3f"),
        Slider("move_cost", COST, COST_TEXT, 0.0, 0.06, 0.001, "%.3f")),
    2: (Slider("k", K, K_TEXT, 2, 8, 1, "%d"),
        Slider("sigma_h", "How foggy is what the manager sees? (noise in the manager's data, sigma_h)", NOISE_TEXT,
               0.01, 0.20, 0.005, "%.3f"),
        Slider("label_noise", "How foggy is what the AI learns from? (label noise)",
               "The same scale, for the past results the AI is trained on.", 0.01, 0.20, 0.005,
               "%.3f"),
        Slider("budget", "Options the manager can study per period (B)",
               "The manager's attention, including any second look.", 2, 6, 1, "%d"),
        Slider("n_train", "Past cases the AI learns from (n_train)",
               "The AI is retrained on this many cases every 20 periods.", 60, 800, 1, "%d"),
        Slider("r", R, R_TEXT, 0.0, 0.95, 0.05),
        Slider("turb", TURB, TURB_TEXT, 0.0, 0.40, 0.005, "%.3f"),
        Slider("move_cost", COST, COST_TEXT, 0.0, 0.06, 0.001, "%.3f")),
}
PLAIN = {"structure": "Where linked decisions sit",
         **{s.key: s.label for tool in SLIDERS.values() for s in tool}}
PRESETS = {
    1: {"Middle values": {},
        "Clear data, separate units": {"structure": "block", "k": 2, "sigma": 0.02, "turb": 0.05},
        "Noisy data, linked units": {"structure": "random", "k": 6, "sigma": 0.12, "A": 10,
                                     "r": 0.1},
        "Noisy data, busy head office": {"structure": "random", "k": 4, "sigma": 0.10, "A": 2}},
    2: {"Middle values": {},
        "Manager sees clearly": {"sigma_h": 0.02, "label_noise": 0.02},
        "Very noisy data": {"sigma_h": 0.14, "label_noise": 0.14, "r": 0.2},
        "Little data for the AI": {"n_train": 80, "label_noise": 0.10}},
}
# Starting values for what a country profile leaves open. No data stand behind them.
PROFILE_START = {1: {"structure": "random", "k": 4, "rho": 1.0, "r": 0.0}, 2: {"k": 4, "r": 0.0}}
FROM_INDICATORS = {
    1: "noise in performance data (from infrastructure), options head office and each unit can "
       "study (finance), cost of a change (institutional friction) and how often conditions "
       "change (turbulence)",
    2: "noise in the manager's data and in the AI's data (from infrastructure), options the "
       "manager can study (finance), past cases the AI learns from (digital capacity), cost of a "
       "change (institutional friction) and how often conditions change (turbulence)"}
FREE = {1: "how many other decisions each one depends on (K), where linked decisions sit "
           "(structure), how clear the units' own data are (rho) and how fresh a second look is (r)",
        2: "how many other decisions each one depends on (K) and how fresh a second look is (r)"}


def profile_label(country: str) -> str:
    return f"Firms with {country}'s profile"


def preset_names(tool: int) -> list[str]:
    return list(PRESETS[tool]) + [profile_label(c) for c in data.countries().values()]


def preset(tool: int, choice: str) -> dict:
    """The full setting of a preset."""
    base = dict(data.MIDDLE[tool])
    if choice in PRESETS[tool]:
        return base | PRESETS[tool][choice]
    code = next(c for c, n in data.countries().items() if profile_label(n) == choice)
    return profile_setting(tool, data.profile(code), base | PROFILE_START[tool])


def _key(tool: int, name: str) -> str:
    return f"tool{tool}_{name}"


def _load(tool: int) -> None:
    for name, value in preset(tool, st.session_state[_key(tool, "preset")]).items():
        st.session_state[_key(tool, name)] = value


def controls(tool: int) -> dict:
    """Draws the preset list and the sliders; returns the setting."""
    names = preset_names(tool)
    for name, value in preset(tool, names[0]).items():
        st.session_state.setdefault(_key(tool, name), value)
    choice = st.selectbox("Start from", names, key=_key(tool, "preset"), on_change=_load,
                          args=(tool,))
    if choice not in PRESETS[tool]:
        st.caption(f"**From the country's indicators:** {FROM_INDICATORS[tool]}. **Free choices "
                   f"with no data behind them:** {FREE[tool]}. The answer is not "
                   "a best design for this country. It holds only if any gain is enough, and more than "
                   "half of the country results change with a stricter rule (see Country profiles).")
    setting = {}
    if tool == 1:
        setting["structure"] = st.radio(PLAIN["structure"] + " (structure)", list(STRUCTURES),
                                        format_func=STRUCTURES.get, key=_key(1, "structure"),
                                        horizontal=True)
    for s in SLIDERS[tool]:
        kind = int if s.format == "%d" else float
        now = f" **{theme.fog(st.session_state[_key(tool, s.key)])}**" if s.key in FOGGY else ""
        st.markdown(f"{s.label}{now}")
        st.caption(s.text)
        setting[s.key] = st.slider(s.label, kind(s.low), kind(s.high), step=kind(s.step),
                                   format=s.format, key=_key(tool, s.key),
                                   label_visibility="collapsed")
    if {k: round(float(v), 6) for k, v in setting.items() if k != "structure"} != \
            {k: round(float(v), 6) for k, v in preset(tool, choice).items() if k != "structure"} \
            or setting.get("structure") != preset(tool, choice).get("structure"):
        st.caption(f"You have changed the values of \"{choice}\".")
    return setting


def range_text(tool: int, names: list[str]) -> str:
    """'Noise in performance data (sigma): 0 to 0.15' for each feature."""
    ranges = TOOLS[FINAL[tool]]["ranges"]
    return "; ".join(f"{PLAIN[n]}: {ranges[n][0]:g} to {ranges[n][1]:g}" for n in names)
