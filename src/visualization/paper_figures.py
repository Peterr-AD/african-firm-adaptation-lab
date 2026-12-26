"""The six figures of `reports/paper.md`, in one style, from the saved tables.

    python -m src.visualization.paper_figures

No simulation is run. Values are those of the main seed; the second seed is
compared in the text. One point is 0.01 of the best possible performance.

Each figure is saved as SVG for the PDF, at its printed size, and as PNG for the
Markdown page. The look follows the paper: its sans font (`assets/fonts`), framed
panels, and the panel title in a grey strip.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "reports" / "tables"
OUT = ROOT / "reports" / "figures" / "paper"
MAIN = {"bar": 12110, "memory": 13210, "equal looks": 14110}

INK, MUTED, GRID, BAND, STRIP = "#231f20", "#231f20", "#ebebeb", "#efeeea", "#d9d9d9"
# One colour and one marker per idea in every figure.
THRESHOLD = ("#257de0", "o")
SECOND = ("#f47230", "s")
BOTH = ("#6b6a66", "^")
HEAD, UNITS, MIXED = ("#1757ac", "o"), ("#e0651f", "s"), ("#6a4ce2", "D")
WIDTH, ONE_COLUMN = 493 / 72, 237.5 / 72            # inches, as printed
for _font in (ROOT / "assets" / "fonts").glob("texgyreheros-*.otf"):
    font_manager.fontManager.addfont(_font)
STYLE = {"font.family": ["TeX Gyre Heros", "DejaVu Sans"], "font.size": 7.5, "axes.labelsize": 8, "axes.unicode_minus": True,
         "svg.fonttype": "path", "mathtext.fontset": "custom", "mathtext.it": "TeX Gyre Heros:italic",
         "mathtext.rm": "TeX Gyre Heros", "mathtext.cal": "TeX Gyre Heros:italic"}


def load(name: str, part: str) -> pd.DataFrame:
    t = pd.read_csv(TABLES / f"{name}.csv", low_memory=False)
    return t[t["table"] == part].dropna(axis=1, how="all")


def frame(ncols: int, height: float, width: float = WIDTH, **kw):
    plt.rcParams.update(STYLE)
    fig, axes = plt.subplots(1, ncols, figsize=(width, height), **kw)
    for ax in ([axes] if ncols == 1 else axes):
        ax.grid(color=GRID, linewidth=0.5)
        ax.set_axisbelow(True)
        ax.tick_params(length=2.5, width=0.6, colors=INK)
        for side in ax.spines.values():
            side.set(linewidth=0.8, color=INK)
    return fig, axes


def strip(ax, title: str) -> None:
    """The panel title in a grey strip that sits on the frame."""
    high = 13 / (ax.figure.get_figheight() * 72 * ax.get_position().height)
    ax.add_patch(Rectangle((0, 1), 1, high, transform=ax.transAxes, facecolor=STRIP, edgecolor=INK, linewidth=0.8, clip_on=False))
    ax.text(0.5, 1 + high / 2, title, transform=ax.transAxes, ha="center", va="center", fontsize=7.5, color=INK)


def line(ax, x, y, style, label, dashed=False):
    colour, marker = style
    ax.plot(x, y, color=colour, marker=marker, linewidth=1.4, markersize=5, label=label,
            markeredgecolor="white", markeredgewidth=0.7, linestyle="--" if dashed else "-", clip_on=False)


def dots(ax, x, t, style, label):
    """Means with 95% intervals; t has the columns diff, lo and hi, in points."""
    colour, marker = style
    ax.errorbar(x, t["diff"], yerr=[t["diff"] - t["lo"], t["hi"] - t["diff"]], color=colour, marker=marker,
                markersize=5.5, linewidth=0, elinewidth=1.2, markeredgecolor="white", markeredgewidth=0.7, label=label)


def legend(fig, ax, ncol):
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=ncol, frameon=False, labelcolor=INK, fontsize=7.5,
               bbox_to_anchor=(0.5, 0), handletextpad=0.5, columnspacing=1.8, borderaxespad=0.1)


# ------------------------------------------------------------------ figure 1

STEPS = ("Conditions\nmay change", "A few options\nare proposed", "A look shows\nthe true value\nplus an error",
         "Change if the\nseen gain is over\nthe threshold", "True\nperformance\nis recorded")


def figure1():
    plt.rcParams.update(STYLE)
    fig, ax = plt.subplots(figsize=(WIDTH, 0.95))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set(xlim=(0, 493), ylim=(0, 68))
    ax.axis("off")
    width, gap = 82, 20
    for i, step in enumerate(STEPS):
        x = 1.5 + i * (width + gap)
        ax.add_patch(Rectangle((x, 3), width, 62, facecolor="#e3e8f0" if i == 3 else "#f4f4f4",
                               edgecolor="#194081" if i == 3 else INK, linewidth=1 if i == 3 else 0.7))
        ax.text(x + width / 2, 54, str(i + 1), ha="center", va="center", fontsize=7.5, fontweight="bold", color="#194081")
        ax.text(x + width / 2, 27, step, ha="center", va="center", fontsize=8, color=INK, linespacing=1.25)
        if i:
            ax.annotate("", xy=(x - 1, 34), xytext=(x - gap + 1, 34), arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 0.8,
                                                                               "shrinkA": 0, "shrinkB": 0})
    return fig


# --------------------------------------------------------------- figures 2-6

def figure2():
    t = load("thresholds", "p1_by_bar")
    t = t[t["seed"] == MAIN["bar"]]
    fig, axes = frame(3, 2.75, sharey=True)
    for ax, sigma in zip(axes, (0.05, 0.10, 0.15)):
        ax.axhline(0, color=MUTED, linewidth=0.8)
        for firm, r, style, label, dashed in (("one look", 0, THRESHOLD, "One look", False),
                                              ("second look", 0, SECOND, "Two looks, second one fresh", False),
                                              ("second look", 0.8, BOTH, "Two looks, second mostly repeats ($r$ = 0.8)", True)):
            s = t[(t["firm"] == firm) & (t["r"] == r) & (t["sigma"] == sigma)].sort_values("bar")
            line(ax, s["bar"], 100 * s["gain"], style, label, dashed)
        ax.set_xticks([0, 0.5, 1, 1.5, 2, 2.5], ["0", "0.5", "1", "1.5", "2", "2.5"])
    axes[1].set_xlabel("Threshold $m$, as a multiple of the noise (0 = any seen gain is enough)", color=MUTED)
    axes[0].set_ylabel("Gain, points", color=MUTED)
    legend(fig, axes[0], 3)
    fig.tight_layout(rect=(0, 0.08, 1, 0.94), pad=0.3, w_pad=0.6)
    for ax, sigma in zip(axes, (0.05, 0.10, 0.15)):
        strip(ax, f"Noise {sigma:.2f}")
    return fig


def figure3():
    t = load("thresholds", "p1_table")
    t = t[(t["seed"] == MAIN["bar"]) & (t["sigma"] == 0.10)]
    fig, ax = frame(1, 2.75, ONE_COLUMN)
    for firm, style, label in (("tuned bar", THRESHOLD, "Threshold, one look"), ("second look", SECOND, "Second look, no threshold"),
                               ("second look, tuned bar", BOTH, "Second look and threshold")):
        s = t[t["firm"] == firm].sort_values("r")
        line(ax, s["r"], 100 * s["mean"], style, label, firm.endswith("look, tuned bar"))
        for r, y in zip(s["r"], 100 * s["mean"]):
            # Labels go where the three lines leave room.
            spot = {("tuned bar", 0): (0, -14), ("tuned bar", 0.5): (0, -14), ("tuned bar", 0.8): (0, 7),
                    ("second look", 0): (-9, -3), ("second look, tuned bar", 0.8): (0, -14)}.get(
                        (firm, r), (0, -14 if firm == "second look" else 7))
            ax.annotate(f"{y:.1f}", (r, y), xytext=spot, textcoords="offset points",
                        va="baseline", ha="right" if spot[0] else "center", fontsize=7.5, color=INK)
    ax.set(ylim=(0, 6), xlim=(-0.1, 0.9))
    ax.set_xticks([0, 0.5, 0.8], ["0\n(fresh)", "0.5\n(half)", "0.8\n(mostly)"])
    ax.set_xlabel("How far the second look repeats the first error, $r$", color=MUTED)
    ax.set_ylabel("Gain, points", color=MUTED)
    legend(fig, ax, 1)
    fig.tight_layout(rect=(0, 0.17, 1, 1), pad=0.3)
    return fig


def figure4():
    t = load("memory", "m_table")
    t = t[(t["seed"] == MAIN["memory"]) & (t["window"] == "late") & (t["turb"] == 0.05) & (t["A"].astype(str) == "all")].copy()
    t[["diff", "lo", "hi"]] *= 100
    fig, axes = frame(2, 2.7, sharey=True)
    noise = (0.05, 0.10, 0.15)
    for ax, title, kind in zip(axes, ("Judges every option afresh", "Remembers what it saw"), ("no memory", "with memory")):
        ax.axhline(0, color=MUTED, linewidth=0.8)
        for shift, name, style, label in ((-0.1, "bar", THRESHOLD, "Threshold, one look"),
                                          (0.1, "second look", SECOND, "Second look, no threshold")):
            s = t[t["version"] == f"{name}, {kind}"].set_index("sigma").loc[list(noise)]
            dots(ax, [i + shift for i in range(3)], s, style, label)
            for i, y in enumerate(s["diff"]):
                ax.annotate(f"{y:.1f}", (i + shift, y), xytext=(-6 if shift < 0 else 6, 5 if y < 0.5 else 0),
                            textcoords="offset points", ha="right" if shift < 0 else "left", va="center", fontsize=7.5, color=INK)
        ax.set_xticks(range(3), [f"{s:.2f}" for s in noise])
        ax.set(xlim=(-0.5, 2.5), ylim=(-0.5, 6))
        ax.set_xlabel("Noise in the data", color=MUTED)
    axes[0].set_ylabel("Added, points", color=MUTED)
    legend(fig, axes[0], 2)
    fig.tight_layout(rect=(0, 0.08, 1, 0.94), pad=0.3, w_pad=0.6)
    for ax, title in zip(axes, ("Judges every option afresh", "Remembers what it saw")):
        strip(ax, title)
    return fig


GROUPS = (("none", "None"), ("few", "One"), ("many", "Several"))


def searchers(seed: int = MAIN["equal looks"]) -> pd.DataFrame:
    """Per condition with at most 12 looks for everyone and suitable thresholds:
    the mean performance (points) of head office, the units, and the mix."""
    t = load("objections", "b2_cells")
    t = t[(t["seed"] == seed) & (t["bars"] == "tuned") & (t["window"] == "late")]
    return pd.DataFrame({"links": t["links"], "head": 100 * t["mean_head"], "units": 100 * t["mean_units"],
                         "mixed": 100 * t["mean_propose"]})


def by_limit() -> pd.DataFrame:
    """First places over all conditions, %, at 6, 9 and 12 looks for everyone."""
    t = load("equal_looks", "by_limit")
    t = t[(t["run"] == "main") & (t["bars"] == "tuned") & (t["window"] == "late") & (t["links"] == "all")]
    t = t.assign(share=100 * t["first"] / t["conditions"], limit=t["limit"].astype(int))
    return t.pivot(index="limit", columns="arrangement", values="share").rename(columns={"propose": "mixed"})


def figure5():
    t, limits = searchers(), by_limit()
    names = ["head", "units", "mixed"]
    first = t[names].idxmax(axis=1)
    fig, axes = frame(3, 2.8)
    for i, (group, _) in enumerate(GROUPS):
        sel = t["links"] == group
        for shift, name, style, label in ((-0.23, "head", HEAD, "Head office alone"), (0, "units", UNITS, "Units alone"),
                                          (0.23, "mixed", MIXED, "Units propose, head office picks")):
            for ax, y in zip(axes, (100 * (first[sel] == name).mean(), (t[names].max(axis=1) - t[name])[sel].mean(),
                                    limits[name].iloc[i])):
                ax.plot(i + shift, y, style[1], color=style[0], markersize=5.5, markeredgecolor="white",
                        label=label if i == 0 else None, clip_on=False)
                ax.annotate(f"{y:.1f}" if ax is axes[1] else f"{y:.0f}", (i + shift, y), xytext=(0, 5.5),
                            textcoords="offset points", ha="center", fontsize=7.5, color=INK)
    counts = t["links"].value_counts()
    titles = ("12 looks: comes first, %", "12 looks: distance to the best, points", "All conditions: comes first, %")
    groups = [f"{label}\n({counts[g]})" for g, label in GROUPS]
    for ax, top, ticks in zip(axes, (110, 8, 110), (groups, groups, [f"{n}\nlooks" for n in limits.index])):
        ax.set_xticks(range(3), ticks)
        ax.set(xlim=(-0.45, 2.45), ylim=(-top / 25, top))
        if top == 110:
            ax.set_yticks(range(0, 101, 20))
        ax.set_xlabel("Links to other units (conditions)" if ticks is groups else "Limit for each arrangement", color=MUTED)
    legend(fig, axes[0], 3)
    fig.tight_layout(rect=(0, 0.08, 1, 0.94), pad=0.3, w_pad=1.2)
    for ax, title in zip(axes, titles):
        strip(ax, title)
    return fig


def figure6():
    t = load("all_settings", "p3_by_noise")
    t = t[(t["range"] == "all 800") & (t["seed"] == MAIN["bar"]) & (t["group"] == "all") & (t["looks"] == "twice")].copy()
    t[["diff", "lo", "hi"]] = -100 * t[["diff", "hi", "lo"]].to_numpy()          # joint minus advice
    fig, ax = frame(1, 2.7)
    ax.axhspan(-0.5, 0.5, color=BAND, zorder=0)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    for shift, version, style, label in ((-0.09, "none", SECOND, "Any seen gain is enough"),
                                         (0.09, "tuned", THRESHOLD, "Each design has a suitable threshold")):
        s = t[t["version"] == version].sort_values("noise_low")
        dots(ax, [i + shift for i in range(len(s))], s, style, label)
        for i, y in enumerate(s["diff"]):
            ax.annotate(("0.0" if abs(y) < .05 else f"{y:+.1f}").replace("-", "\u2212"), (i + shift, y),
                        xytext=(-6 if shift < 0 else 6, 6 if -0.15 < y <= 0.05 else 0), textcoords="offset points", ha="right" if shift < 0 else "left", va="center", fontsize=7.5, color=INK)
    ax.set_xticks(range(len(s)), [f"{a:.2f} to {b:.2f}\n({n:.0f})" for a, b, n in zip(s["noise_low"], s["noise_high"], s["n"])])
    ax.set(xlim=(-0.5, len(s) - 0.5), ylim=(-1.6, 1.6))
    ax.set_xlabel("Noise in the manager's data (number of settings)", color=MUTED)
    ax.set_ylabel("Lead of the joint decision, points", color=MUTED)
    legend(fig, ax, 2)
    fig.tight_layout(rect=(0, 0.08, 1, 1), pad=0.3)
    return fig


FIGURES = {"fig1_one_period": figure1, "fig2_strictness": figure2, "fig3_repeated_errors": figure3,
           "fig4_memory": figure4, "fig5_who_searches": figure5, "fig6_joint_decision": figure6}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in FIGURES.items():
        fig = draw()
        fig.savefig(OUT / f"{name}.svg", facecolor="white", metadata={"Date": None})
        fig.savefig(OUT / f"{name}.png", dpi=220, facecolor="white")
        plt.close(fig)


if __name__ == "__main__":
    main()
