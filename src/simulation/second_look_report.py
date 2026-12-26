"""Second look, report: the committed table
`reports/tables/second_look.csv` and the two second-look figures, from
the saved results in outputs/second_look/<seed>/.

    python -m src.simulation.second_look_report
"""

from __future__ import annotations

import pandas as pd

from src.simulation.run_experiments import REPORT_FIGURES_DIR, ROOT
from src.simulation.second_look_analysis import (
    SEEDS, HPart, Part, all_predictions, country_table, crossover_units_head, gain_against_r,
    gain_against_sigma, level_table, looks_summary, map_counts, nigeria_question,
    prediction_verdicts, profile_table, r_reference_check, second_look_map, set_l_table)

TABLE_PATH = ROOT / "reports" / "tables" / "second_look.csv"


def build_summary(with_h: bool = True) -> dict[str, pd.DataFrame]:
    preds = all_predictions()
    out = {"prediction_cells": preds, "predictions": prediction_verdicts(preds)}
    maps, levels, gs, gr, countries = [], [], [], [], []
    for seed in SEEDS:
        maps.append(second_look_map(seed, Part("A", seed)))
        for part in "ARE":
            levels.append(level_table(part, seed))
        gs.append(gain_against_sigma(seed))
        gr.append(gain_against_r(seed))
        countries.append(country_table(seed))
    maps = pd.concat(maps, ignore_index=True)
    levels = pd.concat(levels, ignore_index=True)
    from src.simulation.who_searches_report import load_summary as earlier
    out.update(second_look_map=maps, map_counts=map_counts(maps, earlier()["best_design_map"]),
               crossover=crossover_units_head(maps), levels=levels,
               looks=looks_summary(levels), gain_sigma=pd.concat(gs), gain_r=pd.concat(gr),
               countries=pd.concat(countries))
    if with_h:
        hs = [HPart(s) for s in SEEDS] + [HPart(SEEDS[0], r08=True)]
        out.update(h_nigeria=pd.concat([nigeria_question(h) for h in hs]),
                   h_profiles=pd.concat([profile_table(h) for h in hs]),
                   h_set_l=pd.concat([set_l_table(h) for h in hs]))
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


def draw_figures(tables: dict[str, pd.DataFrame], seed: int = SEEDS[0]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    from src.visualization.second_look_plots import plot_gain_against_r, plot_gain_against_sigma
    REPORT_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    gs, gr = tables["gain_sigma"], tables["gain_r"]
    figs = {"second_look_by_noise.png": plot_gain_against_sigma(gs[gs.seed == seed]),
            "second_look_by_r.png": plot_gain_against_r(gr[gr.seed == seed])}
    for name, fig in figs.items():
        fig.savefig(REPORT_FIGURES_DIR / name, dpi=150, bbox_inches="tight")


def main() -> None:
    import sys
    for seed in SEEDS:
        print(seed, "R references equal A:", r_reference_check(seed))
    tables = build_summary(with_h="--no-h" not in sys.argv)
    save_summary(tables)
    draw_figures(tables)
    with pd.option_context("display.width", 220, "display.max_columns", 20,
                           "display.max_colwidth", 90):
        print(tables["predictions"].to_string(index=False))


if __name__ == "__main__":
    main()
