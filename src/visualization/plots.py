"""Shared figure helpers."""

import matplotlib.pyplot as plt
import pandas as pd

INK, MUTED, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df"
# Ordinal blue ramp (validated): light = low K, dark = high K.
K_COLORS = {0: "#86b6ef", 2: "#5598e7", 4: "#2a78d6", 6: "#1c5cab", 8: "#104281"}


def _style(ax):
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, colors=MUTED)
    for s in ax.spines.values():
        s.set_visible(False)


def plot_adaptation_by_k(primary: pd.DataFrame, robustness: pd.DataFrame | None = None):
    """Mean normalized performance vs period, one line per K.
    primary: steepest-ascent curves; robustness: random-mutation curves."""
    panels = [(primary, "Steepest-ascent local search (primary)")]
    if robustness is not None:
        panels.append((robustness, "Random-mutation hill climbing (robustness)"))
    fig, axes = plt.subplots(1, len(panels), figsize=(5.5 * len(panels), 4), squeeze=False)
    fig.patch.set_facecolor(SURFACE)
    for ax, (curves, title) in zip(axes[0], panels):
        for k, grp in curves.groupby("k"):
            ax.plot(grp["period"], grp["mean"], color=K_COLORS.get(k, MUTED),
                    linewidth=2, label=f"K = {k}")
        ax.set_title(title, loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Period", color=MUTED)
        ax.set_ylim(0.6, 1.02)
        _style(ax)
    axes[0][0].set_ylabel("Performance (fraction of global optimum)", color=MUTED)
    axes[0][-1].legend(frameon=False, loc="lower right", labelcolor=INK)
    fig.suptitle("Adaptation over time by interdependence K (N = 12)",
                 x=0.01, ha="left", color=INK)
    fig.tight_layout()
    return fig


# -------------------------------------------------------- architecture figures

# Categorical slots 1-4 of the validated default palette, fixed order
# (adjacent-pair CVD and normal-vision checks pass on SURFACE). Orange, aqua
# and yellow sit below 3:1 contrast, so every line is also direct-labeled and
# carries its own marker.
DESIGN_STYLES = {
    "centralized": ("Centralized", "#257de0", "o", "-"),
    "decentralized": ("Decentralized", "#f47230", "s", "-"),
    "modular_tau4": ("Modular, tau 4", "#00b894", "^", "-"),
    "modular_tau1": ("Modular, tau 1", "#f2a600", "D", "--"),
}
STRUCTURE_TITLES = {"block": "Block interdependence", "random": "Random interdependence"}


def _spread_labels(ys, min_gap):
    """Nudge label positions apart so none sit closer than `min_gap`,
    keeping their order."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    placed = list(ys)
    for prev, cur in zip(order, order[1:]):
        placed[cur] = max(placed[cur], placed[prev] + min_gap)
    shift = (max(placed) - max(ys)) / 2  # recentre the stack
    return [p - shift if len(ys) > 1 else p for p in placed]


def _label_line_ends(ax, x, ends, min_gap):
    names = list(ends)
    ys = _spread_labels([ends[n] for n in names], min_gap)
    for name, y in zip(names, ys):
        ax.annotate(DESIGN_STYLES[name][0], xy=(x, y), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8, color=INK)


def plot_level_by_design(summary: pd.DataFrame):
    """Performance level (periods 41-50) against K by design, one panel per
    structure, with 95% CIs across landscapes."""
    level = summary[summary["metric"] == "level"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, structure in zip(axes, ("block", "random")):
        cell = level[level["structure"] == structure]
        ends = {}
        for design, (label, color, marker, ls) in DESIGN_STYLES.items():
            d = cell[cell["design"] == design].sort_values("k")
            if d.empty:
                continue
            ax.errorbar(d["k"], d["value"],
                        yerr=[d["value"] - d["ci_low"], d["ci_high"] - d["value"]],
                        color=color, marker=marker, markersize=6, linewidth=2,
                        linestyle=ls, capsize=3, label=label,
                        markeredgecolor=SURFACE, markeredgewidth=1)
            ends[design] = float(d["value"].iloc[-1])
        _label_line_ends(ax, float(cell["k"].max()), ends, min_gap=0.013)
        ax.set_title(STRUCTURE_TITLES[structure], loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Interdependence K", color=MUTED)
        ax.set_xticks(sorted(cell["k"].unique()))
        ax.set_xlim(-0.5, 10.6)
        _style(ax)
    axes[0].set_ylabel("Performance, periods 41-50\n(fraction of global optimum)", color=MUTED)
    axes[0].legend(frameon=False, loc="lower left", labelcolor=INK, fontsize=8)
    fig.suptitle("Performance level by organizational design (N = 12, three units of 4; "
                 "bars: 95% CI across landscapes)", x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    return fig


def plot_shock_timeline(curves: pd.DataFrame, k: int = 6, shock_after: int = 50):
    """Mean performance over time at one K, through the shock, one panel per
    structure, with 95% CI bands across landscapes."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, structure in zip(axes, ("block", "random")):
        cell = curves[(curves["structure"] == structure) & (curves["k"] == k)]
        ends = {}
        for design, (label, color, marker, ls) in DESIGN_STYLES.items():
            d = cell[cell["design"] == design].sort_values("period")
            if d.empty:
                continue
            ax.fill_between(d["period"], d["mean"] - 1.96 * d["se"], d["mean"] + 1.96 * d["se"],
                            color=color, alpha=0.18, linewidth=0)
            ax.plot(d["period"], d["mean"], color=color, linewidth=2, linestyle=ls,
                    marker=marker, markevery=10, markersize=6, markeredgecolor=SURFACE,
                    label=label)
            ends[design] = float(d["mean"].iloc[-1])
        ax.axvline(shock_after + 0.5, color=MUTED, linewidth=1, linestyle=":")
        ax.annotate(f"Shock: 4 decisions redrawn\nafter period {shock_after}",
                    xy=(shock_after + 1.5, 0.63), fontsize=8, color=MUTED)
        _label_line_ends(ax, float(cell["period"].max()), ends, min_gap=0.016)
        ax.set_title(STRUCTURE_TITLES[structure], loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Period", color=MUTED)
        ax.set_xlim(0, 125)
        ax.set_xticks(range(0, 101, 10))
        ax.set_ylim(0.6, 1.0)
        _style(ax)
    axes[0].set_ylabel("Performance (fraction of the\ncurrent global optimum)", color=MUTED)
    axes[0].legend(frameon=False, loc="lower right", labelcolor=INK, fontsize=8)
    fig.suptitle(f"Adaptation through a shock at K = {k} (bands: 95% CI across landscapes)",
                 x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    return fig


def plot_temporary_gain(temp_summary: pd.DataFrame, k_values=(2, 4, 6, 8)):
    """Gain of temporary decentralization over permanent centralization
    against the length of the decentralized phase t0, one line per K."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    fig.patch.set_facecolor(SURFACE)
    for ax, structure in zip(axes, ("block", "random")):
        cell = temp_summary[temp_summary["structure"] == structure]
        ends = {}
        for k in k_values:
            d = cell[cell["k"] == k].sort_values("t0")
            if d.empty:
                continue
            ax.errorbar(d["t0"], d["gain"], yerr=[d["gain"] - d["ci_low"], d["ci_high"] - d["gain"]],
                        color=K_COLORS[k], marker="o", markersize=6, linewidth=2, capsize=3,
                        markeredgecolor=SURFACE, label=f"K = {k}")
            ends[k] = float(d["gain"].iloc[-1])
        x_end = float(cell["t0"].max())
        for k, y in zip(ends, _spread_labels(list(ends.values()), min_gap=0.0012)):
            ax.annotate(f"K = {k}", xy=(x_end, y), xytext=(8, 0),
                        textcoords="offset points", va="center", fontsize=8, color=INK)
        ax.axhline(0, color=MUTED, linewidth=1)
        ax.set_xscale("log")
        ax.set_xticks(sorted(cell["t0"].unique()))
        ax.set_xticklabels([str(t) for t in sorted(cell["t0"].unique())])
        ax.set_xlim(0.8, 32)
        ax.set_title(STRUCTURE_TITLES[structure], loc="left", fontsize=10, color=INK)
        ax.set_xlabel("Decentralized periods before reintegration, T0", color=MUTED)
        _style(ax)
    axes[0].set_ylabel("Gain over permanent centralization\n(performance at T0 + 40)", color=MUTED)
    axes[0].legend(frameon=False, loc="upper left", labelcolor=INK, fontsize=8)
    fig.suptitle("Temporary decentralization, then centralization (after Siggelkow and "
                 "Levinthal 2003; bars: 95% CI)", x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    return fig


# ------------------------------------------------------------ human-AI figures

# Ordinal orange ramp for training-set size (validated: monotone lightness,
# light end 2.25:1 on SURFACE). Orange because blue already encodes K here.
N_TRAIN_COLORS = {100: "#f69155", 450: "#e0601f", 800: "#a8461a"}


def _mean_band(frame: pd.DataFrame, by: str, value: str = "rmse") -> pd.DataFrame:
    """Mean and 95% CI (normal approximation) across landscapes."""
    g = frame.groupby(by)[value]
    out = pd.DataFrame({"mean": g.mean(), "se": g.std(ddof=1) / g.count() ** 0.5})
    out["lo"], out["hi"] = out["mean"] - 1.96 * out["se"], out["mean"] + 1.96 * out["se"]
    return out.reset_index()


def plot_ai_error(errors: pd.DataFrame, stale: pd.DataFrame,
                  n_train_lines=(100, 450, 800), k_lines=(0, 2, 4, 6, 8),
                  shocks_per_cycle=((0.15, 3), (0.3, 6)), untuned: pd.DataFrame | None = None):
    """Why the AI fails. (a) Prediction error of a freshly trained AI against
    K, one line per training-set size; (b) against training-set size, one
    line per K; (c) error of a K = 4 AI as turbulence redraws decisions and
    it is not retrained. Error is the RMSE of its ratings against true raw F
    over all 4,096 configurations. Bands: 95% CI across landscapes.
    `untuned`: the same errors for the penalty-1 AI of the first runs, drawn as
    thin dashed lines in (b) (plan Amendment 2)."""
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), sharey=True,
                             gridspec_kw={"width_ratios": [1.15, 1.15, 0.9]})
    fig.patch.set_facecolor(SURFACE)

    ax = axes[0]
    sd = errors.groupby("k")["sd_f"].mean()
    ax.plot(sd.index, sd.values, color=MUTED, linewidth=1.2, linestyle=":")
    ends = {"Mean only (sd of F)": float(sd.values[-1])}
    for m in n_train_lines:
        band = _mean_band(errors[errors["n_train"] == m], "k")
        ax.fill_between(band["k"], band["lo"], band["hi"], color=N_TRAIN_COLORS[m],
                        alpha=0.2, linewidth=0)
        ax.plot(band["k"], band["mean"], color=N_TRAIN_COLORS[m], linewidth=2, marker="o",
                markersize=5, markeredgecolor=SURFACE)
        ends[f"n_train = {m}"] = float(band["mean"].iloc[-1])
    x_end = float(errors["k"].max())
    for name, y in zip(ends, _spread_labels(list(ends.values()), min_gap=0.008)):
        ax.annotate(name, xy=(x_end, y), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=8, color=MUTED if name.startswith("Mean") else INK)
    ax.axvspan(-0.3, 1.3, color=GRID, alpha=0.5, linewidth=0)
    ax.annotate("Model exact\n(K ≤ 1)", xy=(0.5, 0.150), ha="center",
                fontsize=8, color=MUTED)
    ax.set_xticks(sorted(errors["k"].unique()))
    ax.set_xlim(-0.3, 11.6)
    ax.set_xlabel("Interdependence K", color=MUTED)
    ax.set_ylabel("AI prediction error\n(RMSE of its ratings, raw F)", color=MUTED)
    ax.set_title("(a) Misspecification: error rises with K", loc="left", fontsize=10, color=INK)

    ax = axes[1]
    ends = {}
    for k in k_lines:
        band = _mean_band(errors[errors["k"] == k], "n_train")
        ax.fill_between(band["n_train"], band["lo"], band["hi"], color=K_COLORS[k],
                        alpha=0.2, linewidth=0)
        ax.plot(band["n_train"], band["mean"], color=K_COLORS[k], linewidth=2, marker="o",
                markersize=5, markeredgecolor=SURFACE)
        ends[k] = float(band["mean"].iloc[-1])
        if untuned is not None:
            ub = _mean_band(untuned[untuned["k"] == k], "n_train")
            ax.plot(ub["n_train"], ub["mean"], color=K_COLORS[k], linewidth=1.1,
                    linestyle="--", marker="x", markersize=4)
    if untuned is not None:
        ax.plot([], [], color=MUTED, linewidth=2, marker="o", label="Penalty tuned")
        ax.plot([], [], color=MUTED, linewidth=1.1, linestyle="--", marker="x",
                label="Penalty fixed at 1 (first runs)")
        ax.legend(frameon=False, loc="upper right", fontsize=7.5, labelcolor=INK)
    x_end = float(errors["n_train"].max())
    for k, y in zip(ends, _spread_labels(list(ends.values()), min_gap=0.007)):
        ax.annotate(f"K = {k}", xy=(x_end, y), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=8, color=INK)
    ax.axvspan(100, 800, color=GRID, alpha=0.5, linewidth=0)
    ax.annotate("Range on the\nunevenness dial", xy=(283, 0.150), ha="center", fontsize=8,
                color=MUTED)
    ax.set_xscale("log")
    ticks = sorted(errors["n_train"].unique())
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(t) for t in ticks])
    ax.minorticks_off()
    ax.set_xlim(85, 2600)
    ax.set_xlabel("Training configurations, n_train (log scale)", color=MUTED)
    ax.set_title("(b) Data: more helps, but not past the misspecification",
                 loc="left", fontsize=10, color=INK)

    ax = axes[2]
    band = _mean_band(stale, "shocks")
    k, m = int(stale["k"].iloc[0]), int(stale["n_train"].iloc[0])
    ax.fill_between(band["shocks"], band["lo"], band["hi"], color=INK, alpha=0.12, linewidth=0)
    ax.plot(band["shocks"], band["mean"], color=INK, linewidth=2, marker="o", markersize=5,
            markeredgecolor=SURFACE)
    for turb, shocks in shocks_per_cycle:
        ax.axvline(shocks, color=MUTED, linewidth=1, linestyle=":")
        ax.annotate(f"turb = {turb:g}:\n{shocks} per\n20 periods", xy=(shocks, 0.012),
                    xytext=(3, 0), textcoords="offset points", fontsize=7.5, color=MUTED)
    ax.set_xticks(sorted(stale["shocks"].unique()))
    ax.set_xlabel("Decisions redrawn since training", color=MUTED)
    ax.set_title(f"(c) Staleness (K = {k}, n_train = {m})", loc="left", fontsize=10,
                 color=INK)

    top = 0.17
    if untuned is not None:
        top = max(top, 1.05 * float(untuned.groupby(["k", "n_train"])["rmse"].mean().max()))
    for ax in axes:
        ax.set_ylim(0, top)
        _style(ax)
    fig.suptitle("Why the learned AI fails: it cannot represent interactions above pairs, "
                 "and it keeps old beliefs until retrained (ridge penalty chosen by "
                 "leave-one-out CV; 100 landscapes per point)",
                 x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout()
    return fig
