"""Decision rights, report: compute every table from the saved results, write the
committed summary (`reports/tables/decision_rights.csv`), detailed tables
(`outputs/decision_rights/tables/`) and the figures (`reports/figures/`).

Run after `python -m src.simulation.decision_rights_experiments all`:
    python -m src.simulation.decision_rights_report

Correction (plan Amendment 2): the main seeds are 8010 and 8011 with the tuned
AI. The first verdicts (seeds 8008 and 8009, penalty fixed at 1) are read
from `reports/tables/decision_rights_untuned_ai.csv`, kept in the new summary as
section "superseded verdict" and set against the new ones in
`outputs/decision_rights/tables/before_after.csv`.
"""

from __future__ import annotations

import pandas as pd

from src.simulation import decision_rights_analysis as A
from src.simulation.decision_rights_experiments import (
    RESULTS_DIR, ROBUSTNESS, SEED_MAIN, SEED_REP, SEED_UNTUNED_MAIN, SEED_UNTUNED_REP,
    load_main)
from src.simulation.run_experiments import ROOT

TABLES_DIR = ROOT / "reports" / "tables"
DETAIL_DIR = RESULTS_DIR / "tables"
FIG_DIR = ROOT / "reports" / "figures"
UNTUNED_SUMMARY = TABLES_DIR / "decision_rights_untuned_ai.csv"
VERDICT_ITEMS = ("P4a", "P4b", "P5", "P6", "P7", "C1", "C2", "C3")
SMALL_LEAD = 0.005   # Amendment 2, 11.9: chosen after seeing the first results


def _verdict_texts(summary: pd.DataFrame, seed: int) -> dict[str, str]:
    """Verdicts and C1-C3 of one seed from a summary table."""
    s = summary[(summary.seed == seed) & (summary.variant == "main")]
    out = dict(zip(s[s.section == "verdict"].item, s[s.section == "verdict"].text))
    checks = s[s.section == "prototype check"]
    out.update({r.item: r.text.split(":")[0] for r in checks.itertuples()})
    return out


def before_after(new_summary: pd.DataFrame) -> pd.DataFrame:
    """Every verdict and check: the first runs (untuned AI) against the corrected ones."""
    old = pd.read_csv(UNTUNED_SUMMARY)
    cols = {f"untuned {SEED_UNTUNED_MAIN}": _verdict_texts(old, SEED_UNTUNED_MAIN),
            f"untuned {SEED_UNTUNED_REP}": _verdict_texts(old, SEED_UNTUNED_REP),
            f"tuned {SEED_MAIN}": _verdict_texts(new_summary, SEED_MAIN),
            f"tuned {SEED_REP}": _verdict_texts(new_summary, SEED_REP)}
    return pd.DataFrame(cols).reindex(list(VERDICT_ITEMS)).rename_axis("item").reset_index()


def superseded_rows() -> list[dict]:
    """The first verdicts, kept in the new summary and marked superseded."""
    old = pd.read_csv(UNTUNED_SUMMARY)
    rows = []
    for seed in (SEED_UNTUNED_MAIN, SEED_UNTUNED_REP):
        for item, text in _verdict_texts(old, seed).items():
            rows.append(dict(section="superseded verdict", seed=seed, variant="untuned AI",
                             item=item, text=f"{text} (superseded by Amendment 2)"))
    return rows


def _long(rows, section, seed, variant="main"):
    return [dict(section=section, seed=seed, variant=variant, **r) for r in rows]


def analyse_seed(seed: int) -> dict:
    res = load_main(seed)
    out = A.verdicts(res, seed)
    out["P7_full"] = A.test_p7(res, seed)
    out["mechanism"] = A.p7_mechanism(res)
    out["map"] = A.decision_map(res)
    out["country"] = A.country_range(res)
    out["ob"] = A.one_factor(res, "OB")
    out["o"] = A.one_factor(res, "O")
    out["res"] = res
    return out


def summary_rows(seed: int, a: dict) -> list[dict]:
    rows = []
    for p in ("P4a", "P4b", "P5", "P6"):
        rows.append(dict(section="verdict", seed=seed, variant="main", item=p,
                         text=a[p]["verdict"]))
    rows.append(dict(section="verdict", seed=seed, variant="main", item="P7",
                     text=a["P7_full"]["verdict"]))
    for r in a["P4a"]["cells"].itertuples():
        rows.append(dict(section="P4a", seed=seed, variant="main", k=r.k, cell=r.cell,
                         item=f"authority - {A.SHORT[r.rival]} (strongest rival)",
                         value=r.diff, lo=r.lo, hi=r.hi, text=f"best: {A.SHORT[r.best]}"))
    for r in a["P4b"]["cells"].itertuples():
        rows.append(dict(section="P4b", seed=seed, variant="main", k=r.k,
                         cell="MB n_train 800, turb 0 vs 0.3",
                         item="degradation: authority - AI only", value=r.auth_minus_ai_only,
                         lo=r.auth_minus_ai_only_lo, hi=r.auth_minus_ai_only_hi,
                         text=f"largest: {A.SHORT[r.largest]} ({r.largest_deg:.4f}); "
                              f"authority {r.authority_deg:.4f}"))
    for r in a["P5"]["cells"].itertuples():
        rows.append(dict(section="P5", seed=seed, variant="main", k=r.k, cell="O turb 0.3",
                         item=f"P10: contestation - {A.SHORT[r.top_p10]} (top)",
                         value=r.contest_minus_top, lo=r.contest_minus_top_lo,
                         hi=r.contest_minus_top_hi,
                         text=f"P10 contestation {r.contestation_p10:.4f}, "
                              f"top {A.SHORT[r.top_p10]} {r.top_p10_value:.4f}"))
    for r in a["P6"]["cells"].itertuples():
        rows.append(dict(section="P6", seed=seed, variant="main", k=r.k, cell="L, 40 settings",
                         item=f"advisory - {A.SHORT[r.rival]} (strongest rival)",
                         value=r.diff, lo=r.lo, hi=r.hi,
                         text=f"best on average: {A.SHORT[r.best]}"))
    for r in a["P6"]["share"].itertuples():
        rows.append(dict(section="P6", seed=seed, variant="main", k=r.k, cell="L, 40 settings",
                         item="share of settings advisory best", value=r.advisory_best))
        rows.append(dict(section="P6", seed=seed, variant="main", k=r.k, cell="L, 40 settings",
                         item="share of settings advisory significantly worse than best",
                         value=r.advisory_sig_worse))
    for r in a["P7_full"]["shape"].itertuples():
        rows.append(dict(section="P7", seed=seed, variant="main", k=r.k,
                         cell=f"D, u* = {r.u_star:g}", item="synergy gap(u*) - gap(0), odd half",
                         value=r.gap_star_minus_u0, lo=r.lo0, hi=r.hi0))
        rows.append(dict(section="P7", seed=seed, variant="main", k=r.k,
                         cell=f"D, u* = {r.u_star:g}", item="synergy gap(u*) - gap(1), odd half",
                         value=r.gap_star_minus_u1, lo=r.lo1, hi=r.hi1))
    for r in a["P7_full"]["curve"].itertuples():
        rows.append(dict(section="P7 curve", seed=seed, variant="main", k=r.k, cell=f"u={r.u:g}",
                         item="synergy of best hybrid", value=r.synergy, lo=r.synergy_lo,
                         hi=r.synergy_hi, text=f"best hybrid {A.SHORT[r.best_hybrid]}"))
    for r in a["mechanism"]["corner"].itertuples():
        rows.append(dict(section="P7 mechanism", seed=seed, variant="main", k=r.k,
                         cell="MA corner sigma_h 0.12, n_train 100",
                         item="synergy: corner - mean of adjacent one-bad corners",
                         value=r.corner_minus_adjacent, lo=r.lo, hi=r.hi,
                         text=f"corner is the minimum cell: {r.corner_is_min}"))
    for r in a["split"].itertuples():
        for item in ("information", "breadth", "reach"):
            rows.append(dict(section="split", seed=seed, variant="main", k=r.k, cell=f"u={r.u:g}",
                             item=item, value=getattr(r, item), lo=getattr(r, f"{item}_lo"),
                             hi=getattr(r, f"{item}_hi")))
    for r in a["checks"].itertuples():
        rows.append(dict(section="prototype check", seed=seed, variant="main", item=r.check,
                         text=f"{'holds' if r.holds else 'fails'}: {r.detail}"))
    for r in a["map"].itertuples():
        rows.append(dict(section="map MA", seed=seed, variant="main", k=r.k,
                         cell=f"sigma_h={r.sigma_h:g}, n_train={r.n_train}",
                         item=f"winner {A.SHORT[r.winner]} - runner-up {A.SHORT[r.runner_up]}",
                         value=r.margin, lo=r.margin_lo, hi=r.margin_hi,
                         text="distinguishable" if r.distinguishable else "not distinguishable"))
    for r in a["country"]["summary"].itertuples():
        rows.append(dict(section="country range LC", seed=seed, variant="main", k=r.k,
                         cell=r.subset,
                         item=f"winner {A.SHORT[r.winner]} - runner-up {A.SHORT[r.runner_up]}",
                         value=r.margin, lo=r.lo, hi=r.hi,
                         text=f"{'distinguishable' if r.distinguishable else 'not distinguishable'};"
                              f" settings won: {r.wins}"))
    return rows


def main() -> None:
    import matplotlib
    matplotlib.use("Agg")
    from src.visualization.decision_rights_plots import (plot_breadth_information, plot_decision_map,
                                                plot_one_factor, plot_synergy)

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    DETAIL_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    analyses = {seed: analyse_seed(seed) for seed in (SEED_MAIN, SEED_REP)}
    rows = []
    for seed, a in analyses.items():
        rows += summary_rows(seed, a)
        for name in ("split", "checks", "map", "ob", "o"):
            a[name].to_csv(DETAIL_DIR / f"{name}_{seed}.csv", index=False)
        for p in ("P4a", "P4b", "P5", "P6"):
            a[p]["cells"].to_csv(DETAIL_DIR / f"{p}_{seed}.csv", index=False)
        a["P5"]["secondary"].to_csv(DETAIL_DIR / f"P5_secondary_{seed}.csv", index=False)
        a["P6"]["settings"].to_csv(DETAIL_DIR / f"P6_settings_{seed}.csv", index=False)
        a["P6"]["checks"].to_csv(DETAIL_DIR / f"P6_checks_{seed}.csv", index=False)
        a["P7_full"]["shape"].to_csv(DETAIL_DIR / f"P7_shape_{seed}.csv", index=False)
        a["P7_full"]["curve"].to_csv(DETAIL_DIR / f"P7_curve_{seed}.csv", index=False)
        a["mechanism"]["corner"].to_csv(DETAIL_DIR / f"P7_corner_{seed}.csv", index=False)
        a["mechanism"]["channels"].to_csv(DETAIL_DIR / f"P7_channels_{seed}.csv", index=False)
        a["country"]["summary"].to_csv(DETAIL_DIR / f"country_{seed}.csv", index=False)
        a["country"]["settings"].to_csv(DETAIL_DIR / f"country_settings_{seed}.csv", index=False)

    done = [n for n in ROBUSTNESS if (RESULTS_DIR / str(SEED_MAIN) / f"robust_{n}.npz").exists()]
    if done:
        rob = A.robustness_table(analyses[SEED_MAIN]["res"], SEED_MAIN, done)
        rob.to_csv(DETAIL_DIR / "robustness.csv", index=False)
        for r in rob.itertuples():
            for item in ("P4a", "P4b", "P5", "P6", "P7", "C1", "C2", "C3"):
                v = getattr(r, item)
                rows.append(dict(section="robustness", seed=SEED_MAIN, variant=r.variant,
                                 item=item, text=v if isinstance(v, str)
                                 else ("holds" if v else "fails")))
            for item in ("info_k2_u05", "info_k6_u1", "info_k8_u1", "breadth_k8_u0"):
                rows.append(dict(section="robustness", seed=SEED_MAIN, variant=r.variant,
                                 item=item, value=getattr(r, item)))
    if UNTUNED_SUMMARY.exists():
        rows += superseded_rows()
    summary = pd.DataFrame(rows, columns=["section", "seed", "variant", "k", "cell", "item",
                                          "value", "lo", "hi", "text"])
    for c in ("value", "lo", "hi"):
        summary[c] = summary[c].astype(float).round(5)
    summary.to_csv(TABLES_DIR / "decision_rights.csv", index=False)
    if UNTUNED_SUMMARY.exists():
        compare = before_after(summary)
        compare.to_csv(DETAIL_DIR / "before_after.csv", index=False)
        print(compare.to_string(index=False))

    main_a, rep_a = analyses[SEED_MAIN], analyses[SEED_REP]
    figs = {
        "decision_rights_map.png": plot_decision_map(main_a["map"], small=SMALL_LEAD),
        "breadth_information.png": plot_breadth_information(main_a["split"], rep_a["split"],
                                                            replication_seed=SEED_REP),
        "synergy_by_unevenness.png": plot_synergy(main_a["P7_full"]["curve"],
                                                  main_a["P7_full"]["shape"],
                                                  main_a["P7_full"]["verdict"]),
        "one_factor_sweeps.png": plot_one_factor(main_a["ob"], main_a["o"]),
    }
    for name, fig in figs.items():
        fig.savefig(FIG_DIR / name, dpi=150, bbox_inches="tight")
    print(summary[summary.section.isin(["verdict", "prototype check"])].to_string(index=False))


if __name__ == "__main__":
    main()
