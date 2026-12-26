"""Who searches, report: the committed summary table and the three figures, from
the saved results in outputs/who_searches/<seed>/.

    python -m src.simulation.who_searches_report
"""

from __future__ import annotations

import pandas as pd

from src.simulation.run_experiments import REPORT_FIGURES_DIR, ROOT
from src.simulation.who_searches_analysis import (
    R1, R3, SEEDS, Part, all_predictions, best_design_map, country_table, cross_part_checks,
    crossover_table, level_table, p3_table, prediction_verdicts, three_step_split)

TABLE_PATH = ROOT / "reports" / "tables" / "who_searches.csv"


def build_summary() -> dict[str, pd.DataFrame]:
    """Every table, keyed by name (the CSV stacks them with a
    `table` column)."""
    preds = all_predictions()
    out = {"prediction_cells": preds, "predictions": prediction_verdicts(preds)}
    maps, cross, cross_fair, split, p3, p3_fair, countries, levels = ([] for _ in range(8))
    for seed in SEEDS:
        a = Part("A", seed)
        maps.append(best_design_map(seed, a))
        cross.append(crossover_table(seed, a))
        cross_fair.append(crossover_table(seed, a, cap_for_m4=True))
        split.append(three_step_split(seed, a))
        p3.append(p3_table(seed))
        p3_fair.append(p3_table(seed, "M4cap"))
        countries.append(country_table(seed))
        for part in "ABCE":
            levels.append(level_table(part, seed))
    out.update(best_design_map=pd.concat(maps), crossover=pd.concat(cross),
               crossover_fair=pd.concat(cross_fair), three_step_split=pd.concat(split),
               p3=pd.concat(p3), p3_fair=pd.concat(p3_fair), countries=pd.concat(countries),
               levels=pd.concat(levels))
    return out


def save_summary(tables: dict[str, pd.DataFrame]) -> None:
    frames = []
    for name, t in tables.items():
        t = t.copy()
        t.insert(0, "table", name)
        frames.append(t)
    TABLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(frames, ignore_index=True).to_csv(TABLE_PATH, index=False, float_format="%.5f")


def load_summary() -> dict[str, pd.DataFrame]:
    full = pd.read_csv(TABLE_PATH, low_memory=False)
    return {name: g.dropna(axis=1, how="all").drop(columns="table")
            for name, g in full.groupby("table", sort=False)}


def shock_curves(seed: int, k: int = 4, sigma: float = 0.05) -> dict:
    d = Part("D", seed)
    out = {}
    for structure in ("block", "random"):
        for r in (R1, R3):
            ci = d.index(structure=structure, k=k, sigma=sigma)
            out[(structure, r)] = {
                "C12": d.curves[ci, d.labels.index("C12")],
                "C4": d.curves[ci, d.labels.index("C4")],
                "D": d.curves[ci, d.labels.index(f"D@{r}")],
                "M4": d.curves[ci, d.labels.index(f"M4@{r}")]}
    return out


def draw_figures(tables: dict[str, pd.DataFrame], seed: int = SEEDS[0]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    from src.visualization.who_searches_plots import (plot_best_design_map, plot_gap_against_rho,
                                                plot_shock)

    REPORT_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    best = tables["best_design_map"]
    cross = tables["crossover"]
    figs = {
        "best_design_map.png": plot_best_design_map(best[best.seed == seed]),
        "gap_against_rho.png": plot_gap_against_rho(cross[cross.seed == seed]),
        "shock_under_noise.png": plot_shock(shock_curves(seed)),
    }
    for name, fig in figs.items():
        fig.savefig(REPORT_FIGURES_DIR / name, dpi=150, bbox_inches="tight")


def main() -> None:
    for seed in SEEDS:
        print(seed, cross_part_checks(seed))
    tables = build_summary()
    save_summary(tables)
    draw_figures(tables)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(tables["predictions"].to_string(index=False))


if __name__ == "__main__":
    main()
