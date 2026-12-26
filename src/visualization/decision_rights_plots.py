"""Figures for the human-AI decision-rights experiments.

All figures are drawn to read in black and white: identity is carried by
text labels, markers, line styles and hatching, never by colour alone.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch, Rectangle

from src.visualization.plots import GRID, INK, MUTED, SURFACE, _style

DESIGN_SHORT = {"human_only": "HUM", "ai_only": "AI", "ai_advisory": "ADV",
                "ai_authority": "AUT", "human_contestation": "CON", "hybrid_voting": "VOT"}
DESIGN_NAMES = {"HUM": "Human only", "AI": "AI only", "ADV": "AI advisory",
                "AUT": "AI authority", "CON": "Human contestation", "VOT": "Hybrid voting"}
# Grey fills: the text label in each cell carries identity, the fill only groups.
DESIGN_FILL = {"HUM": "#ffffff", "AI": "#5a5a5a", "ADV": "#c8c8c8", "AUT": "#8c8c8c",
               "CON": "#e6e6e6", "VOT": "#a9a9a9"}
DARK_FILLS = {"AI", "AUT"}
FACTOR_TITLES = {"sigma_h": "Human noise sigma_h", "n_train": "AI training data n_train",
                 "turb": "Turbulence turb", "budget": "Attention budget B"}


def plot_decision_map(cells: pd.DataFrame, k_values=(2, 4, 6), small: float | None = None):
    """Winning design in each cell of map MA (sigma_h x n_train), one panel
    per K. Hatched cells: the winner cannot be told apart from the runner-up
    (paired 95% CI of the difference includes zero). With `small`, leads
    below it are shown in brackets and called small in the legend, whether
    or not their CI excludes zero."""
    sig = sorted(cells["sigma_h"].unique())
    ntr = sorted(cells["n_train"].unique())
    fig, axes = plt.subplots(1, len(k_values), figsize=(4.3 * len(k_values), 5.2))
    fig.patch.set_facecolor(SURFACE)
    seen = set()
    for ax, k in zip(np.atleast_1d(axes), k_values):
        sub = cells[cells["k"] == k]
        for r in sub.itertuples():
            x, y = sig.index(round(r.sigma_h, 3)), ntr.index(r.n_train)
            code = DESIGN_SHORT[r.winner]
            seen.add(code)
            ax.add_patch(Rectangle((x, y), 1, 1, facecolor=DESIGN_FILL[code],
                                   edgecolor=INK, linewidth=0.8,
                                   hatch=None if r.distinguishable else "///"))
            txt = "white" if code in DARK_FILLS and r.distinguishable else INK
            ax.text(x + 0.5, y + 0.58, code, ha="center", va="center", fontsize=10,
                    fontweight="bold", color=txt,
                    bbox=None if r.distinguishable else dict(boxstyle="round,pad=0.15",
                                                             facecolor="white",
                                                             edgecolor="none"))
            lead = f"+{r.margin:.3f}"
            if small is not None and r.margin < small:
                lead = f"({lead})"
            ax.text(x + 0.5, y + 0.25, lead, ha="center", va="center",
                    fontsize=7, color=txt,
                    bbox=None if r.distinguishable else dict(boxstyle="round,pad=0.1",
                                                             facecolor="white",
                                                             edgecolor="none"))
        ax.set_xlim(0, len(sig))
        ax.set_ylim(0, len(ntr))
        ax.set_xticks(np.arange(len(sig)) + 0.5)
        ax.set_xticklabels([f"{s:g}" for s in sig])
        ax.set_yticks(np.arange(len(ntr)) + 0.5)
        ax.set_yticklabels([str(int(n)) for n in ntr])
        ax.tick_params(length=0, colors=MUTED)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_aspect("equal")
        ax.set_xlabel("Human noise sigma_h  (worse →)", color=MUTED)
        if k == k_values[0]:
            ax.set_ylabel("AI training data n_train  (better ↑)", color=MUTED)
        ax.set_title(f"K = {k}", loc="left", fontsize=11, color=INK)
    handles = [Patch(facecolor=DESIGN_FILL[c], edgecolor=INK, label=f"{c} = {DESIGN_NAMES[c]}")
               for c in DESIGN_NAMES if c in seen]
    handles.append(Patch(facecolor="white", edgecolor=INK, hatch="///",
                         label="Winner not told apart from runner-up"))
    if small is not None:
        handles.append(Patch(facecolor="none", edgecolor="none",
                             label=f"(+0.00x): lead below {small:g}, small (cutoff chosen "
                                   "after seeing the first results)"))
    fig.tight_layout(rect=(0, 0.13, 1, 0.92))
    fig.legend(handles=handles, loc="lower center", ncol=min(len(handles), 4), frameon=False,
               fontsize=8.5, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("Who should hold decision rights: the best design in each cell "
                 "(number: lead over the runner-up)", x=0.01, ha="left", fontsize=11,
                 color=INK)
    return fig


def _err(ax, x, mean, lo, hi, **kw):
    ax.errorbar(x, mean, yerr=[np.asarray(mean) - np.asarray(lo),
                               np.asarray(hi) - np.asarray(mean)], capsize=2.5, **kw)


def plot_breadth_information(split: pd.DataFrame, replication: pd.DataFrame | None = None,
                             k_values=(2, 4, 6, 8), replication_seed: int = 8011):
    """Information effect (AI adviser - random adviser) and breadth effect
    (random adviser - human only) against u, one panel per K, with 95% CIs.
    Hollow markers: the replication seed."""
    fig, axes = plt.subplots(1, len(k_values), figsize=(3.6 * len(k_values), 3.9), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, k in zip(axes, k_values):
        _style(ax)
        ax.axhline(0, color=INK, linewidth=0.8)
        for frame, hollow, shift in ((split, False, -0.012), (replication, True, 0.012)):
            if frame is None:
                continue
            s = frame[frame["k"] == k].sort_values("u")
            for col, marker, ls, name in (("information", "o", "-", "Information"),
                                          ("breadth", "s", "--", "Breadth")):
                _err(ax, s["u"] + shift, s[col], s[f"{col}_lo"], s[f"{col}_hi"],
                     color=INK if col == "information" else MUTED, marker=marker,
                     linestyle=ls if not hollow else ":", linewidth=1.8 if not hollow else 1,
                     markersize=6, markerfacecolor="white" if hollow else
                     (INK if col == "information" else MUTED),
                     label=None if hollow else name)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax.set_xlabel("Unevenness u", color=MUTED)
        ax.set_title(f"K = {k}", loc="left", fontsize=11, color=INK)
    axes[0].set_ylabel("Effect on performance level", color=MUTED)
    handles, labels = axes[0].get_legend_handles_labels()
    labels = ["Information: AI adviser − random adviser",
              "Breadth: random adviser − human only"]
    if replication is not None:
        handles.append(plt.Line2D([], [], color=MUTED, linestyle=":", marker="o",
                                  markerfacecolor="white"))
        labels.append(f"Hollow, dotted: replication seed {replication_seed}")
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout()
    return fig


def plot_synergy(curve: pd.DataFrame, shape: pd.DataFrame, verdict: str,
                 k_values=(0, 2, 4, 6, 8)):
    """Synergy of the best hybrid (best hybrid - better of human only and AI
    only) against u, one panel per K, with a bootstrap 95% CI that includes
    the choice of hybrid. Dashed: augmentation (best hybrid - human only)."""
    fig, axes = plt.subplots(1, len(k_values), figsize=(3.2 * len(k_values), 3.9), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, k in zip(axes, k_values):
        _style(ax)
        s = curve[curve["k"] == k].sort_values("u")
        ax.axhline(0, color=INK, linewidth=0.8)
        ax.fill_between(s["u"], s["synergy_lo"], s["synergy_hi"], color=GRID, linewidth=0)
        ax.plot(s["u"], s["synergy"], color=INK, marker="o", markersize=5, linewidth=1.8,
                label="Synergy (vs better single agent)")
        ax.plot(s["u"], s["augmentation"], color=MUTED, linestyle="--", linewidth=1.2,
                label="Augmentation (vs human only)")
        row = shape[shape["k"] == k]
        if len(row):
            r = row.iloc[0]
            result = "rise-then-fall" if r.support else ("against" if r.against
                                                          else "not distinguished")
            ax.axvline(r.u_star, color=MUTED, linestyle=":", linewidth=1)
            note = f"tested: {result}"
        else:
            note = "reported, not tested"
        ax.set_title(f"K = {k}\n{note}", loc="left", fontsize=10, color=INK)
        ax.set_xticks([0, 0.5, 1])
        ax.set_xlabel("Unevenness u", color=MUTED)
    axes[0].set_ylabel("Gap in performance level", color=MUTED)
    handles, labels = axes[0].get_legend_handles_labels()
    handles.append(plt.Line2D([], [], color=MUTED, linestyle=":"))
    labels.append("u* chosen on the even half (tested K)")
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.08))
    fig.suptitle(f"P7, value of coupling along the unevenness dial. Verdict: {verdict}",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    return fig


def plot_one_factor(ob: pd.DataFrame, o: pd.DataFrame | None = None, k: int = 4):
    """One factor at a time from the base case (K = 4). Top: synergy of the
    best hybrid. Bottom: information and breadth effects. Each x axis runs
    from the favourable to the unfavourable end of the parameter's range."""
    factors = list(FACTOR_TITLES)
    fig, axes = plt.subplots(2, 4, figsize=(14, 6.4), sharey="row")
    fig.patch.set_facecolor(SURFACE)
    for j, factor in enumerate(factors):
        s = ob[(ob["factor"] == factor) & (ob["k"] == k)].sort_values("step")
        ax = axes[0, j]
        _style(ax)
        ax.axhline(0, color=INK, linewidth=0.8)
        ax.fill_between(s["step"], s["synergy_lo"], s["synergy_hi"], color=GRID, linewidth=0)
        ax.plot(s["step"], s["synergy"], color=INK, marker="o", linewidth=1.8,
                label="Base case (sigma_h 0.05, n_train 400, turb 0.1, B 4)")
        if o is not None:
            so = o[(o["factor"] == factor) & (o["k"] == k)].sort_values("step")
            ax.plot(so["step"], so["synergy"], color=MUTED, marker="^", linestyle="--",
                    linewidth=1.2, markerfacecolor="white",
                    label="Dial midpoint (registered set O)")
        ax.set_title(FACTOR_TITLES[factor], loc="left", fontsize=10, color=INK)
        ax2 = axes[1, j]
        _style(ax2)
        ax2.axhline(0, color=INK, linewidth=0.8)
        _err(ax2, s["step"] - 0.05, s["information"], s["information_lo"], s["information_hi"],
             color=INK, marker="o", linestyle="-", linewidth=1.8, markersize=5,
             label="Information: AI adviser − random adviser")
        _err(ax2, s["step"] + 0.05, s["breadth"], s["breadth_lo"], s["breadth_hi"],
             color=MUTED, marker="s", linestyle="--", linewidth=1.4, markersize=5,
             label="Breadth: random adviser − human only")
        for a in (ax, ax2):
            a.set_xticks(s["step"])
            a.set_xticklabels([f"{v:g}" for v in s["value"]])
        ax2.set_xlabel("favourable → unfavourable", color=MUTED, fontsize=8.5)
    axes[0, 0].set_ylabel("Synergy of best hybrid", color=MUTED)
    axes[1, 0].set_ylabel("Effect on level", color=MUTED)
    h1, l1 = axes[0, 0].get_legend_handles_labels()
    h2, l2 = axes[1, 0].get_legend_handles_labels()
    fig.legend(h1 + h2, l1 + l2, loc="lower center", ncol=2, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.07))
    fig.suptitle(f"One factor at a time, K = {k}: which institutional channel moves the result",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    return fig
