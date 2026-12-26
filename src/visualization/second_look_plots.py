"""Second-look figures: the gain from a second look against noise and against
the error correlation r; performance lost by model; SHAP summaries.

Colours: categorical slots 1-4 of the validated default palette in fixed
order (blue, orange, aqua, yellow; adjacent-pair CVD and normal-vision checks
pass on SURFACE). Orange, aqua and yellow sit below 3:1 contrast, so every
line also carries its own marker and a direct label."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.visualization.plots import GRID, INK, MUTED, SURFACE, _style

GAIN_SERIES = (   # comparison, label, colour, marker
    ("CR12 - C12", "Head office rechecks, A = 12", "#257de0", "o"),
    ("DR@1 - D@1", "Units recheck, ρ = 1", "#f47230", "s"),
    ("CR4 - C4", "Head office rechecks, A = 4", "#00b894", "^"),
    ("DR@0.577 - D@0.577", "Units recheck, ρ = 1/√3", "#f2a600", "D"),
)


def _gain_panels(table: pd.DataFrame, x: str, xlabel: str, title: str):
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.8), sharey=True, sharex=True)
    fig.patch.set_facecolor(SURFACE)
    for row, structure in enumerate(("block", "random")):
        for col, k in enumerate((2, 4, 6)):
            ax = axes[row, col]
            _style(ax)
            ax.axhline(0, color=MUTED, linewidth=0.8)
            sub = table[(table.structure == structure) & (table.k == k)]
            for comp, label, color, marker in GAIN_SERIES:
                s = sub[sub.comparison == comp].sort_values(x)
                if s.empty:
                    continue
                ax.fill_between(s[x], s["lo"], s["hi"], color=color, alpha=0.18, linewidth=0)
                ax.plot(s[x], s["diff"], color=color, linewidth=2, marker=marker, markersize=6,
                        markeredgecolor=SURFACE, markeredgewidth=1, label=label)
            ax.set_title(f"{structure.capitalize()}, K = {k}", loc="left", fontsize=10, color=INK)
            if row == 1:
                ax.set_xlabel(xlabel, color=MUTED)
            if col == 0:
                ax.set_ylabel("Gain from the second look\n(recheck − one look)", color=MUTED)
            ax.grid(axis="y", color=GRID, linewidth=0.6)
    # direct labels at the right end of the last panel
    ax = axes[0, 2]
    sub = table[(table.structure == "block") & (table.k == 6)]
    ends = []
    for comp, label, color, _ in GAIN_SERIES:
        s = sub[sub.comparison == comp].sort_values(x)
        if not s.empty:
            ends.append([s[x].iloc[-1], s["diff"].iloc[-1], label])
    ends.sort(key=lambda e: e[1])
    span = np.ptp(table["diff"]) or 1
    for i in range(1, len(ends)):                       # keep labels apart
        ends[i][1] = max(ends[i][1], ends[i - 1][1] + 0.09 * span)
    for xe, ye, label in ends:
        ax.annotate(label, xy=(xe, ye), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=7.5, color=INK, annotation_clip=False)
    axes[1, 2].legend(frameon=False, loc="upper left", fontsize=8, labelcolor=INK)
    fig.suptitle(title, x=0.01, ha="left", color=INK)
    fig.tight_layout()
    return fig


def plot_gain_against_sigma(table: pd.DataFrame):
    """table: gain_against_sigma rows for one seed."""
    return _gain_panels(table, "sigma", "Noise in head office's evaluations, σ",
                        "Gain from looking twice, against noise (bands: 95% CI across 200 landscapes)")


def plot_gain_against_r(table: pd.DataFrame, sigma: float = 0.10):
    """table: gain_against_r rows for one seed."""
    return _gain_panels(table[np.isclose(table.sigma, sigma)], "r",
                        "Correlation of first and second error, r",
                        f"Gain from looking twice, against r (σ = {sigma:g}; r = 0 is a fresh look)")


PICKER_ORDER = ("best_single", "hand_rule", "logistic", "tree3", "forest", "boosting", "oracle")
PICKER_NAMES = {"best_single": "Best single design", "hand_rule": "Hand rule",
                "logistic": "Logistic regression", "tree3": "Tree, depth 3",
                "forest": "Random forest", "boosting": "Gradient boosting",
                "oracle": "Training-seed winner"}


def plot_loss_by_model(tables: dict):
    """tables: tool name -> test-set evaluation (picker, mean_loss, loss_lo,
    loss_hi). One panel per tool; dots with bootstrap 95% intervals."""
    fig, axes = plt.subplots(1, len(tables), figsize=(11, 3.8), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    axes = np.atleast_1d(axes)
    for ax, (name, t) in zip(axes, tables.items()):
        _style(ax)
        t = t.set_index("picker").loc[list(PICKER_ORDER)]
        y = np.arange(len(t))[::-1]
        ax.hlines(y, t["loss_lo"], t["loss_hi"], color="#257de0", linewidth=2)
        ax.plot(t["mean_loss"], y, "o", color="#257de0", markersize=7,
                markeredgecolor=SURFACE, markeredgewidth=1)
        for yi, v in zip(y, t["mean_loss"]):
            ax.annotate(f"{v:.4f}", xy=(v, yi), xytext=(0, 7), textcoords="offset points",
                        ha="center", fontsize=7.5, color=INK)
        ax.set_yticks(y, [PICKER_NAMES[p] for p in t.index], color=INK)
        ax.set_xlim(left=0)
        ax.set_xlabel("Mean performance lost on the test set (scoring seed)", color=MUTED)
        ax.set_title(name, loc="left", fontsize=10, color=INK)
        ax.grid(axis="x", color=GRID, linewidth=0.6)
    fig.suptitle("Performance lost by picker (95% bootstrap intervals over test settings)",
                 x=0.01, ha="left", color=INK)
    fig.tight_layout()
    return fig


def plot_shap_summary(panels: dict):
    """panels: title -> (phi (n, p), x (n, p) DataFrame). Beeswarm-style: one
    row per feature ordered by mean |SHAP|, points coloured by the feature's
    value (sequential blue ramp, low light to high dark)."""
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("ramp", ["#cfe0f7", "#2a78d6", "#0b2f5c"])
    fig, axes = plt.subplots(1, len(panels), figsize=(12, 4.6))
    fig.patch.set_facecolor(SURFACE)
    axes = np.atleast_1d(axes)
    rng = np.random.default_rng(0)
    for ax, (title, (phi, x)) in zip(axes, panels.items()):
        _style(ax)
        order = np.argsort(np.abs(phi).mean(axis=0))
        for row, j in enumerate(order):
            v = x.iloc[:, j].to_numpy(float)
            scaled = (v - v.min()) / (np.ptp(v) or 1)
            ax.scatter(phi[:, j], row + rng.uniform(-0.28, 0.28, len(v)), c=scaled, cmap=cmap,
                       s=9, linewidths=0)
        ax.axvline(0, color=MUTED, linewidth=0.8)
        ax.set_yticks(range(len(order)), [x.columns[j] for j in order], color=INK)
        ax.set_xlabel("SHAP value (contribution to the predicted lead)", color=MUTED)
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.grid(axis="x", color=GRID, linewidth=0.6)
    sm = plt.cm.ScalarMappable(cmap=cmap)
    cb = fig.colorbar(sm, ax=list(axes), fraction=0.02, pad=0.01)
    cb.set_ticks([0, 1], labels=["low", "high"])
    cb.set_label("feature value", color=MUTED)
    fig.suptitle("What the gradient boosting model's predicted lead responds to (test settings)",
                 x=0.01, ha="left", color=INK)
    return fig
