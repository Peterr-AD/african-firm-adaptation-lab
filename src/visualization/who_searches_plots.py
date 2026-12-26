"""Who-searches figures: the best-design map, the gap against rho with the
crossover, and performance through the shock."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch, Rectangle

from src.visualization.plots import INK, MUTED, SURFACE, _style

# The architectures' design colours (plots.DESIGN_STYLES), keyed by the map's labels.
MAP_COLORS = {"C": "#257de0", "D": "#f47230", "M4": "#00b894", "M1": "#f2a600"}
MAP_NAMES = {"C": "Centralized", "D": "Decentralized", "M4": "Modular, tau 4",
             "M1": "Modular, tau 1"}
RHO_ORDER = ("1", "0.8", "0.577", "0.4")
STRUCTURE_TITLES = {"block": "Block interdependence", "random": "Random interdependence"}


def plot_best_design_map(best: pd.DataFrame, sigmas=(0.02, 0.05, 0.10, 0.15),
                         attentions=(12, 6, 4, 2), k_values=(0, 2, 4, 6, 8)):
    """One panel per structure and A; tiles: rows sigma x rho, columns K.
    Solid tile: a clear winner (lead >= 0.005, CI above zero); pale tile: the
    winner is tied with another design (lead < 0.005 or CI includes zero)."""
    fig, axes = plt.subplots(2, len(attentions), figsize=(13, 9.6), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    n_rows = len(sigmas) * len(RHO_ORDER)
    for row, structure in enumerate(("block", "random")):
        for col, att in enumerate(attentions):
            ax = axes[row, col]
            cell = best[(best.structure == structure) & (best.A == att)]
            for i, s in enumerate(sigmas):
                for j, r in enumerate(RHO_ORDER):
                    y = n_rows - 1 - (i * len(RHO_ORDER) + j)
                    for x, k in enumerate(k_values):
                        hit = cell[np.isclose(cell.sigma, s) & (cell.rho == r) & (cell.k == k)]
                        if hit.empty:
                            continue
                        h = hit.iloc[0]
                        tied = bool(h.tied_with) if isinstance(h.tied_with, str) else False
                        ax.add_patch(Rectangle((x + 0.04, y + 0.06), 0.92, 0.88,
                                               color=MAP_COLORS[h.winner],
                                               alpha=0.35 if tied else 1.0, linewidth=0))
                        ax.text(x + 0.5, y + 0.5, h.winner + ("=" if tied else ""),
                                ha="center", va="center", fontsize=6.5,
                                color="white" if (h.winner == "C" and not tied) else INK)
            for i in range(1, len(sigmas)):
                ax.axhline(n_rows - i * len(RHO_ORDER), color=INK, linewidth=1.2)
            ax.set_xlim(0, len(k_values))
            ax.set_ylim(0, n_rows)
            ax.set_xticks(np.arange(len(k_values)) + 0.5, [str(k) for k in k_values])
            ax.set_yticks(np.arange(n_rows) + 0.5,
                          [f"σ {s:g}, ρ {r}" for s in sigmas for r in RHO_ORDER][::-1],
                          fontsize=7)
            ax.set_title(f"{STRUCTURE_TITLES[structure].split()[0]}, A = {att}", loc="left",
                         fontsize=10, color=INK)
            ax.set_xlabel("K", color=MUTED)
            ax.tick_params(length=0, colors=MUTED)
            for sp in ax.spines.values():
                sp.set_visible(False)
    handles = [Patch(color=c, label=MAP_NAMES[k]) for k, c in MAP_COLORS.items()]
    handles.append(Patch(color=MUTED, alpha=0.35, label="Pale, '=': tied with another design"))
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, fontsize=9,
               labelcolor=INK)
    n_fair = int((best.winner != best.winner_fair).sum()) if "winner_fair" in best else 0
    fig.suptitle("Best design by interdependence K, head-office noise σ, unit noise ratio ρ and "
                 "head-office attention A (Part A, seed 9109)\nAs fixed in the plan, modular head "
                 "offices look at every combination of proposals (up to 7) whatever A is; "
                 f"capping them at A changes {n_fair} of {len(best)} tiles",
                 x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    return fig


def plot_gap_against_rho(cross: pd.DataFrame, k_values=(2, 4, 6), sigmas=(0.05, 0.10),
                         attentions=(12, 4)):
    """Best localized design minus centralized(A) against rho, with the
    crossover (where the gap turns positive) marked."""
    colors = {12: "#104281", 4: "#5598e7"}      # ordinal: dark = more attention
    styles = {0.05: "-", 0.10: "--"}
    rho_x = {"1": 1.0, "0.8": 0.8, "0.577": 1 / np.sqrt(3), "0.4": 0.4}
    fig, axes = plt.subplots(2, len(k_values), figsize=(12, 7), sharex=True, sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for row, structure in enumerate(("block", "random")):
        for col, k in enumerate(k_values):
            ax = axes[row, col]
            ax.axhline(0, color=MUTED, linewidth=1)
            for att in attentions:
                for s in sigmas:
                    h = cross[(cross.structure == structure) & (cross.k == k)
                              & (cross.A == att) & np.isclose(cross.sigma, s)]
                    if h.empty:
                        continue
                    h = h.iloc[0]
                    xs = [rho_x[r] for r in RHO_ORDER]
                    ys = [h[f"gap_rho_{r}"] for r in RHO_ORDER]
                    ax.plot(xs, ys, color=colors[att], linestyle=styles[s], linewidth=2,
                            marker="o", markersize=5, markeredgecolor=SURFACE,
                            label=f"A = {att}, σ = {s:g}")
                    v = h["cross_best_value"]
                    if np.isfinite(v) and v < 1.0:
                        ax.plot([v], [0], marker="X", markersize=10, color=colors[att],
                                markeredgecolor=INK, markeredgewidth=0.8, linestyle="none")
            ax.axvline(1 / np.sqrt(3), color=MUTED, linewidth=0.8, linestyle=":")
            ax.set_title(f"{STRUCTURE_TITLES[structure].split()[0]}, K = {k}", loc="left",
                         fontsize=10, color=INK)
            _style(ax)
            if row == 1:
                ax.set_xlabel("ρ, unit noise / head-office noise (1/√3 dotted)", color=MUTED)
    for row in range(2):
        axes[row, 0].set_ylabel("Best of decentralized and modular\nminus centralized(A)",
                                color=MUTED)
    axes[0, 0].invert_xaxis()     # shared x: rho falls from left to right in every panel
    axes[0, 0].legend(frameon=False, fontsize=8, labelcolor=INK, loc="upper left",
                      handlelength=4)
    fig.suptitle("Where localized search overtakes head office: the gap against ρ "
                 "(X = crossover; above 0 the units win; Part A, seed 9109)",
                 x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    return fig


def plot_shock(curves: dict, k: int = 4, sigma: float = 0.05, shock_after: int = 50):
    """curves: {(structure, rho): {label: (L, 101) array}}. Mean performance
    with 95% bands across landscapes through the shock."""
    styles = {"C12": ("Centralized, A = 12", "#257de0", "-"),
              "C4": ("Centralized, A = 4", "#257de0", ":"),
              "D": ("Decentralized", "#f47230", "-"),
              "M4": ("Modular, tau 4", "#00b894", "-")}
    keys = list(curves)
    fig, axes = plt.subplots(1, len(keys), figsize=(4 * len(keys), 4.2), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, key in zip(axes, keys):
        for lab, (name, color, ls) in styles.items():
            arr = curves[key][lab]
            mean = arr.mean(axis=0)
            half = 1.96 * arr.std(axis=0, ddof=1) / np.sqrt(len(arr))
            t = np.arange(len(mean))
            ax.fill_between(t, mean - half, mean + half, color=color, alpha=0.15, linewidth=0)
            ax.plot(t, mean, color=color, linestyle=ls, linewidth=2, label=name)
        ax.axvline(shock_after + 0.5, color=MUTED, linewidth=1, linestyle=":")
        ax.set_xlim(30, 100)
        ax.set_title(f"{STRUCTURE_TITLES[key[0]].split()[0]}, ρ = {key[1]}", loc="left",
                     fontsize=10, color=INK)
        ax.set_xlabel("Period (shock after 50)", color=MUTED)
        _style(ax)
    axes[0].set_ylabel("Performance (fraction of the\ncurrent global optimum)", color=MUTED)
    axes[0].legend(frameon=False, fontsize=8, labelcolor=INK, loc="lower left")
    fig.suptitle(f"Through the shock at K = {k}, head-office noise σ = {sigma:g} "
                 "(bands: 95% CI across landscapes; Part D, seed 9109)",
                 x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    return fig
