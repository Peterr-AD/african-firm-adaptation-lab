"""Threshold figure: the gain from asking for a larger seen gain, with one look
and with two. Colours as in second_look_plots (validated palette, fixed order); each
line also has its own marker and a direct label."""

import matplotlib.pyplot as plt
import pandas as pd

from src.visualization.plots import GRID, INK, MUTED, SURFACE, _style

SERIES = (("one look", 0.0, "One look", "#257de0", "o"),
          ("second look", 0.0, "Two looks, second one fresh", "#f47230", "s"),
          ("second look", 0.5, "Two looks, r = 0.5", "#00b894", "^"),
          ("second look", 0.8, "Two looks, r = 0.8", "#f2a600", "D"))
LAST_BAR = 2.0


def plot_gain_by_bar(curve: pd.DataFrame, sigmas=(0.05, 0.10, 0.15)):
    """curve: the p1_by_bar rows of one seed (averages over 12 cells)."""
    fig, axes = plt.subplots(1, len(sigmas), figsize=(12, 4.4), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, sigma in zip(axes, sigmas):
        _style(ax)
        ax.axhline(0, color=MUTED, linewidth=0.8)
        for firm, r, label, colour, marker in SERIES:
            s = curve[(curve["firm"] == firm) & (curve["r"] == r) & (curve["sigma"] == sigma)
                      & (curve["bar"] <= LAST_BAR)].sort_values("bar")
            ax.plot(s["bar"], 100 * s["gain"], color=colour, linewidth=2, marker=marker,
                    markersize=8, markeredgecolor=SURFACE, markeredgewidth=1.5, label=label)
        ax.set_title(f"Noise {sigma:.2f}", loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Bar m (0 = any seen gain is enough)", color=MUTED)
        ax.set_xticks([0, 0.5, 1, 1.5, 2])
        ax.grid(axis="y", color=GRID, linewidth=0.6)
    axes[0].set_ylabel("Gain over one look without a bar, points", color=MUTED)
    for firm, r, label, _, _ in SERIES:                 # labels at the line ends, well apart
        end = curve[(curve["firm"] == firm) & (curve["r"] == r) & (curve["sigma"] == sigmas[-1])
                    & (curve["bar"] == LAST_BAR)]["gain"].item()
        axes[-1].annotate(label, xy=(LAST_BAR, 100 * end), xytext=(9, 0), va="center",
                          textcoords="offset points", fontsize=8.5, color=INK,
                          annotation_clip=False)
    fig.suptitle("Being harder to convince, with one look or two", x=0.01, ha="left", color=INK)
    fig.tight_layout()
    return fig
