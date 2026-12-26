"""Figures: who supplies the options, the country profiles, the
country results and the sensitivity of the country results.

All figures read in black and white: identity is carried by markers, line
styles, hatching and text labels, never by colour.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.simulation.hybrid_coupling import DESIGNS
from src.visualization.plots import GRID, INK, MUTED, SURFACE, _style

COUNTRY_ORDER = ("NGA", "ETH", "TZA", "SEN", "KEN", "GHA", "RWA", "ZAF")
COUNTRY_NAMES = {"NGA": "Nigeria", "KEN": "Kenya", "GHA": "Ghana", "ZAF": "South Africa",
                 "RWA": "Rwanda", "ETH": "Ethiopia", "SEN": "Senegal", "TZA": "Tanzania"}
# (label, marker, linestyle, face) per design; face "w" = hollow
LINE_STYLE = {
    "human_only": ("Human only", "s", ":", "w"),
    "ai_advisory": ("Advisory (own options + AI)", "o", "-", INK),
    "human_contestation": ("Contestation (sign-off)", "x", "--", INK),
    "shortlist_stops": ("Shortlist, stops", "v", "-.", "w"),
    "shortlist_always": ("Shortlist, always on", "^", "-", "w"),
    "ranked_single": ("Ranked single, always on", "D", (0, (1, 1)), INK),
    "hybrid_voting": ("Voting", "P", "-", "w"),
    "ai_only": ("AI only", "*", "", INK),
    "ai_authority": ("Authority", "h", "", "w"),
    "random_advisory": ("Random adviser", ".", "", INK),
}


def plot_option_supply(supply: pd.DataFrame, k_values=(4, 6)):
    """Top row: mean level by design against u. Bottom row: the AI's silent
    share (periods 21-60) for the designs whose supply can stop."""
    designs = ("human_only", "ai_advisory", "human_contestation", "shortlist_stops",
               "shortlist_always", "ranked_single")
    fig, axes = plt.subplots(2, len(k_values), figsize=(5.4 * len(k_values), 7.2),
                             gridspec_kw={"height_ratios": [2.3, 1]}, sharex=True)
    fig.patch.set_facecolor(SURFACE)
    for col, k in enumerate(k_values):
        ax, ax2 = axes[0, col], axes[1, col]
        _style(ax), _style(ax2)
        sub = supply[supply.k == k]
        for d in designs:
            label, marker, ls, face = LINE_STYLE[d]
            s = sub[sub.design == d].sort_values("u")
            ax.plot(s.u, s.level, color=INK, marker=marker, linestyle=ls, linewidth=1.6,
                    markersize=7, markerfacecolor=face, label=label)
        for d, ls, marker in (("human_contestation", "--", "x"), ("shortlist_stops", "-.", "v"),
                              ("ai_advisory", "-", "o")):
            s = sub[sub.design == d].sort_values("u")
            ax2.plot(s.u, 100 * s.silent, color=INK, linestyle=ls, marker=marker,
                     markersize=6, markerfacecolor="w", linewidth=1.4,
                     label=f"{LINE_STYLE[d][0].split(' (')[0]}")
        ax.set_title(f"K = {k}", loc="left", fontsize=11, color=INK)
        ax2.set_xlabel("Unevenness u (dial)", color=MUTED)
        ax2.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax2.set_ylim(0, 100)
        if col == 0:
            ax.set_ylabel("Mean performance, periods 21-60", color=MUTED)
            ax2.set_ylabel("AI silent (% of periods)", color=MUTED)
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=3, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 1.0))
    axes[1, 0].legend(frameon=False, fontsize=8, loc="upper left", ncol=3)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    return fig


def plot_country_profiles(params: pd.DataFrame):
    """The five calibrated parameters per country, one panel each."""
    cols = (("sigma_h", "Noise sd\n(manager and AI labels)", "{:.3f}"),
            ("budget", "Options judged\nper period, B", "{:.0f}"),
            ("n_train", "AI training\nconfigurations", "{:.0f}"),
            ("move_cost", "Cost per\nchanged decision", "{:.4f}"),
            ("turb", "Turbulence\n(redraw probability)", "{:.3f}"))
    p = params.set_index("country_iso3").loc[list(COUNTRY_ORDER)]
    fig, axes = plt.subplots(1, 5, figsize=(14, 4.2), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    y = np.arange(len(p))[::-1]
    for ax, (col, title, fmt) in zip(axes, cols):
        ax.set_facecolor(SURFACE)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, colors=MUTED)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.barh(y, p[col], color="#9a9a9a", edgecolor=INK, linewidth=0.6, height=0.62)
        for yi, v in zip(y, p[col]):
            ax.text(v, yi, " " + fmt.format(v), va="center", fontsize=8, color=INK)
        ax.set_xlim(0, p[col].max() * 1.35)
        ax.set_title(title, fontsize=10, color=INK, loc="left")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([COUNTRY_NAMES[c] for c in p.index], color=INK)
    fig.text(0.01, 0.01, "Simulated profiles inspired by each country's indicators "
             "(illustration, not estimation). Longer bars are more constrained, except for B and AI "
             "training configurations, where longer bars are less constrained.",
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return fig


def plot_country_results(table: pd.DataFrame, k_values=(2, 4, 6)):
    """Each design's gap to the best registered design, per country and K."""
    designs = ("hybrid_voting", "ai_advisory", "shortlist_always", "ranked_single",
               "human_only", "human_contestation", "ai_authority", "ai_only")
    fig, axes = plt.subplots(1, len(k_values), figsize=(4.6 * len(k_values), 5.4), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    y = np.arange(len(COUNTRY_ORDER))[::-1]
    for ax, k in zip(axes, k_values):
        ax.set_facecolor(SURFACE)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, colors=MUTED)
        for s in ax.spines.values():
            s.set_visible(False)
        sub = table[table.k == k].set_index("country").loc[list(COUNTRY_ORDER)]
        ax.axvline(0, color=INK, linewidth=0.8)
        ax.axvspan(-0.005, 0, color="#eeeeee", zorder=0)
        for j, d in enumerate(designs):
            label, marker, _, face = LINE_STYLE[d]
            ax.scatter(sub[f"gap_{d}"].clip(lower=-0.10), y + (j - 3.5) * 0.07, marker=marker,
                       s=36, facecolors=face if face != "w" else "white", edgecolors=INK,
                       linewidths=0.9, label=label, zorder=3)
        for yi, (c, r) in zip(y, sub.iterrows()):
            ax.text(0.004, yi, {"hybrid_voting": "Voting", "ai_advisory": "Advisory",
                                "human_contestation": "Contest.", "human_only": "Human"}.get(r.winner, r.winner),
                    fontsize=7, color=MUTED, va="center")
        ax.set_xlim(-0.10, 0.025)
        ax.set_title(f"K = {k}", loc="left", fontsize=11, color=INK)
        ax.set_xlabel("Gap to the best registered design", color=MUTED)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([COUNTRY_NAMES[c] for c in COUNTRY_ORDER], color=INK)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.01))
    fig.text(0.01, 0.97, "Shaded band: within 0.005 of the best (small). Gaps below "
             "-0.10 are drawn at -0.10. Text: the winner.", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.09, 1, 0.96))
    return fig


HATCH = {"ai_advisory": "", "hybrid_voting": "////", "human_contestation": "....",
         "human_only": "xx", "ai_authority": "\\\\\\\\", "ai_only": "oo"}
FILL = {"ai_advisory": "#d0d0d0", "hybrid_voting": "white", "human_contestation": "white",
        "human_only": "white", "ai_authority": "white", "ai_only": "white"}


def plot_sensitivity(sens: pd.DataFrame, k_values=(2, 4, 6)):
    """Share of the 100 magnitude draws won by each registered design."""
    fig, axes = plt.subplots(1, len(k_values), figsize=(4.4 * len(k_values), 4.8), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    y = np.arange(len(COUNTRY_ORDER))[::-1]
    for ax, k in zip(axes, k_values):
        ax.set_facecolor(SURFACE)
        ax.tick_params(length=0, colors=MUTED)
        for s in ax.spines.values():
            s.set_visible(False)
        sub = sens[sens.k == k].set_index("country").loc[list(COUNTRY_ORDER)]
        left = np.zeros(len(sub))
        for d in DESIGNS:
            w = 100 * sub[f"win_{d}"].to_numpy()
            if not w.any():
                continue
            ax.barh(y, w, left=left, color=FILL[d], hatch=HATCH[d], edgecolor=INK,
                    linewidth=0.6, height=0.62, label=d)
            left += w
        for yi, (c, r) in zip(y, sub.iterrows()):
            ax.text(101, yi, r.verdict, va="center", fontsize=8, color=INK)
        ax.axvline(80, color=INK, linestyle=":", linewidth=0.8)
        ax.axvline(60, color=INK, linestyle=":", linewidth=0.8)
        ax.set_xlim(0, 125)
        ax.set_xticks([0, 20, 40, 60, 80, 100])
        ax.set_title(f"K = {k}", loc="left", fontsize=11, color=INK)
        ax.set_xlabel("% of draws won", color=MUTED)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([COUNTRY_NAMES[c] for c in COUNTRY_ORDER], color=INK)
    names = {"ai_advisory": "Advisory", "hybrid_voting": "Voting",
             "human_contestation": "Contestation", "human_only": "Human only",
             "ai_authority": "Authority", "ai_only": "AI only"}
    h, lab = [], []
    for ax in axes:
        for hh, ll in zip(*ax.get_legend_handles_labels()):
            if names[ll] not in lab:
                h.append(hh), lab.append(names[ll])
    fig.legend(h, lab, loc="lower center", ncol=6, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.01))
    fig.text(0.01, 0.97, "Dotted lines: 60% and 80% (verdict thresholds: stable >= 80%, "
             "leaning 60-80%, open < 60%).", fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    return fig
