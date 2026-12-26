"""Option supply and countries, report: compute every table from the saved results, write the
committed tables (`option_supply.csv`, `country_profiles.csv`, `country_sensitivity.csv`), detailed tables
(`outputs/supply_and_countries/tables/`) and the figures (`reports/figures/`), and print a
plain-text summary.

Run after `python -m src.simulation.supply_and_countries_experiments` (A, A-variants, C, D):
    python -m src.simulation.supply_and_countries_report
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import pandas as pd  # noqa: E402

from src.data.calibration import calibrate_all  # noqa: E402
from src.simulation import supply_and_countries_analysis as A  # noqa: E402
from src.simulation.supply_and_countries_experiments import (  # noqa: E402
    PART_A_VARIANTS, RESULTS_DIR, SENS_DIR, SEED_MAIN, SEED_REP, load_index, load_part,
    load_sensitivity)
from src.simulation.run_experiments import ROOT  # noqa: E402
from src.visualization import supply_and_countries_plots as P  # noqa: E402

TABLES_DIR = ROOT / "reports" / "tables"
DETAIL_DIR = RESULTS_DIR / "tables"
FIG_DIR = ROOT / "reports" / "figures"
UNSHOWN_DIR = ROOT / "outputs" / "figures"       # figures that no text shows


def part_a_rows(a: dict, seed: int, variant: str) -> list[dict]:
    base = dict(seed=seed, variant=variant)
    rows = [dict(base, item="S1", text=a["S1"]["verdict"]),
            dict(base, item="S2", text=f"{a['S2']['verdict']}: advisory - {a['S2']['better']} = "
                 f"{A._fmt(a['S2']['diff'], a['S2']['lo'], a['S2']['hi'], 4)}"),
            dict(base, item="S3", text=a["S3"]["verdict"]),
            dict(base, item="own ideas claim", text=a["claim"])]
    for r in a["S1"]["table"].itertuples():
        if r.u != "cells CI>0":
            rows.append(dict(base, item=f"S1 K={r.k} u={r.u}", value=r.diff, lo=r.lo, hi=r.hi))
    for r in a["S3"]["table"].itertuples():
        rows.append(dict(base, item=f"S3 u={r.u} adv-{r.versus}", value=r.diff, lo=r.lo, hi=r.hi))
    for r in a["supply"].itertuples():
        rows.append(dict(base, item=f"level K={r.k} u={r.u} {r.design}", value=r.level))
        if r.silent == r.silent:
            rows.append(dict(base, item=f"silent K={r.k} u={r.u} {r.design}", value=r.silent))
    for r in a["share"].itertuples():
        rows.append(dict(base, item=f"supply share K={r.k} u={r.u}", value=r.supply_share,
                         text=r.better_always_on))
    for r in a["L"].itertuples():
        rows.append(dict(base, item=f"L K={r.k} adv - better always-on ({r.better_always_on})",
                         value=r.adv_vs_better_always_on, lo=r.adv_vs_better_always_on_lo,
                         hi=r.adv_vs_better_always_on_hi, text=f"best overall {r.best_overall}"))
    return rows


def main() -> None:
    DETAIL_DIR.mkdir(parents=True, exist_ok=True)
    rows, analyses = [], {}
    # ---- Part A
    for seed in (SEED_MAIN, SEED_REP):
        a = A.part_a(load_part("A", seed))
        analyses[("A", seed)] = a
        rows += part_a_rows(a, seed, "main")
        a["supply"].to_csv(DETAIL_DIR / f"supply_{seed}.csv", index=False)
        a["L"].to_csv(DETAIL_DIR / f"setL_{seed}.csv", index=False)
    for variant in PART_A_VARIANTS:
        try:
            a = A.part_a(load_part(f"A_{variant}", SEED_MAIN))
        except FileNotFoundError:
            continue
        analyses[(variant, SEED_MAIN)] = a
        rows += part_a_rows(a, SEED_MAIN, variant)
        a["supply"].to_csv(DETAIL_DIR / f"supply_{variant}.csv", index=False)
    pd.DataFrame(rows).to_csv(TABLES_DIR / "option_supply.csv", index=False,
                              float_format="%.5f")
    fig = P.plot_option_supply(analyses[("A", SEED_MAIN)]["supply"])
    fig.savefig(FIG_DIR / "who_supplies_the_options.png", dpi=150, bbox_inches="tight")

    # ---- Part C
    countries, channels = [], []
    for seed in (SEED_MAIN, SEED_REP):
        res = load_part("countries", seed)
        t = A.country_table(res, seed)
        countries.append(t)
        channels.append(A.channel_table(res, t, seed))
    countries, channels = pd.concat(countries), pd.concat(channels)
    drv = A.drivers(channels)
    out = countries.copy()
    out.insert(0, "table", "country")
    ch = channels.copy()
    ch.insert(0, "table", "channel")
    dv = drv.copy()
    dv.insert(0, "table", "driver")
    pd.concat([out, ch, dv], ignore_index=True).to_csv(
        TABLES_DIR / "country_profiles.csv", index=False, float_format="%.5f")
    params = calibrate_all(load_index())
    P.plot_country_profiles(params).savefig(FIG_DIR / "country_profiles.png", dpi=150,
                                            bbox_inches="tight")
    P.plot_country_results(countries[countries.seed == SEED_MAIN]).savefig(
        UNSHOWN_DIR / "country_results.png", dpi=150, bbox_inches="tight")

    # ---- Part D
    sens = None
    if SENS_DIR.exists() and any(SENS_DIR.glob("draw*.npz")):
        long = load_sensitivity()
        long.to_csv(DETAIL_DIR / "sensitivity_long.csv", index=False)
        sens = A.sensitivity_table(long)
        sens.to_csv(TABLES_DIR / "country_sensitivity.csv", index=False, float_format="%.4f")
        P.plot_sensitivity(sens).savefig(UNSHOWN_DIR / "sensitivity.png", dpi=150,
                                         bbox_inches="tight")
    print_summary(analyses, countries, drv, sens)


def print_summary(analyses, countries, drv, sens) -> None:
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 40)
    for key, a in analyses.items():
        print(f"\n=== Part A {key}: S1 {a['S1']['verdict']} | S2 {a['S2']['verdict']} "
              f"({a['S2']['better']}, {A._fmt(a['S2']['diff'], a['S2']['lo'], a['S2']['hi'], 4)})"
              f" | S3 {a['S3']['verdict']} | claim: {a['claim']}")
        print(a["S1"]["table"].round(4).to_string(index=False))
        print(a["S3"]["table"].round(4).to_string(index=False))
        sup = a["supply"].pivot_table(index=["k", "u"], columns="design", values="level")
        print(sup[["human_only", "ai_advisory", "human_contestation", "hybrid_voting",
                   "shortlist_stops", "shortlist_always", "ranked_single"]].round(3))
        sil = a["supply"].pivot_table(index=["k", "u"], columns="design", values="silent")
        print((100 * sil[["human_contestation", "shortlist_stops", "ai_advisory"]]).round(0))
        print(a["share"].round(3).to_string(index=False))
        cols = ["k", "best_registered", "best_overall", "better_always_on",
                "adv_vs_better_always_on", "adv_vs_better_always_on_lo",
                "adv_vs_better_always_on_hi", "adv_vs_contestation"]
        print(a["L"][cols].round(4).to_string(index=False))
    cols = ["seed", "country", "k", "sigma_h", "budget", "n_train", "move_cost", "turb",
            "mean_human_only", "mean_ai_only", "mean_ai_advisory", "mean_human_contestation",
            "mean_hybrid_voting", "mean_shortlist_always", "mean_ranked_single", "winner",
            "lead", "lead_lo", "told_apart", "tied_with"]
    print("\n=== Countries")
    print(countries[cols].round(4).to_string(index=False))
    print("\n=== Drivers")
    print(drv.round(4).to_string(index=False))
    if sens is not None:
        cols = ["country", "k", "n_draws", "top", "top_share", "verdict", "lead_ge_small_share",
                "always_on_best_of_nine"] + [c for c in sens.columns if c.startswith("win_")
                                             and not c.startswith("win_clear")]
        cols += [c for c in sens.columns if c.endswith("_winner")]
        print("\n=== Sensitivity")
        print(sens[cols].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
