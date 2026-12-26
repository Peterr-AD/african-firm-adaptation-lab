"""Experiment runner: parameter sweeps, design comparisons, shocks, and seed
management for reproducible runs.

Baseline: the K sweep. For each K, many random landscapes; on each,
several random starting configurations; one search per start.

Architectures: the design comparison. On each landscape, centralized,
decentralized and modular designs start from the same 20 configurations, so
every comparison is paired. After period 50 the landscape is shocked (the
tables of 4 random decisions are redrawn) and the firms keep adapting until
period 100. A separate benchmark tests temporary decentralization against
Siggelkow and Levinthal (2003).

Human and AI: the first decision-rights comparison (src/simulation/
hybrid_coupling.py). Six designs run on the same landscapes, starts,
turbulence, AI training data and human noise. Landscapes, starts and firm
streams depend on (seed, structure, K) only, not on the condition, so
comparisons across conditions (e.g. along the unevenness dial) are paired
as well.

All randomness flows from a master seed through numpy SeedSequence. Each
(experiment, structure, K) cell has its own seed derived from the master
seed, so a run restricted to some cells reproduces those cells of the full
run exactly.

Run: python -m src.simulation.run_experiments
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src.simulation.agents import SEARCH_RULES
from src.simulation.nk_landscape import STRUCTURES, NKLandscape
from src.simulation.organization_designs import (
    CENTRALIZED, MAIN_DESIGNS, Design, run_design, shock_landscape)

N = 12
K_VALUES = (0, 2, 4, 6, 8)
T0_VALUES = (1, 2, 5, 10, 20)
ROOT = Path(__file__).resolve().parents[2]
OUTPUTS_DIR = ROOT / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
REPORT_FIGURES_DIR = ROOT / "reports" / "figures"

# Firm-level metrics and how each is aggregated to a landscape.
METRICS = {
    "level": "Performance level, mean of periods 41-50",
    "speed": "Period reaching 95% of the climb from start to level",
    "variance": "SD of landscape-mean level across landscapes",
    "recovery": "Mean performance in the 5 periods after the shock",
    "level_end": "Performance level, mean of periods 91-100",
    "instability": "Share of firms still changing at period 50",
    # Supplementary: modular tau 4 oscillates between coordination steps, so
    # its level depends on which periods are read. This reads only the
    # periods right after a tau-4 coordination step (44 and 48).
    "level_coord": "Supplementary: mean of periods 44 and 48 (just after a tau-4 coordination)",
}


def run_baseline(k_values=K_VALUES, n: int = N, n_landscapes: int = 200,
                 starts_per_landscape: int = 10, periods: int = 30,
                 rule: str = "steepest_ascent", structure: str = "random",
                 seed: int = 2026, **search_kwargs) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sweep K. Returns (curves, runs):

    curves: mean and sd of normalized performance by K and period.
    runs: one row per search with final performance, convergence period,
          whether it ended on a local peak, and landscape diagnostics.
    """
    search = SEARCH_RULES[rule]
    root = np.random.SeedSequence(seed)
    curve_rows, run_rows = [], []
    for k, k_seq in zip(k_values, root.spawn(len(k_values))):
        trajectories = []
        for li, l_seq in enumerate(k_seq.spawn(n_landscapes)):
            land_seq, start_seq = l_seq.spawn(2)
            landscape = NKLandscape(n, k, structure, seed=land_seq)
            n_optima = len(landscape.local_optima())
            rng = np.random.default_rng(start_seq)
            for si in range(starts_per_landscape):
                start = int(rng.integers(2 ** n))
                result = search(landscape, start, periods, rng=rng, **search_kwargs)
                trajectories.append(result.trajectory)
                run_rows.append({
                    "k": k, "landscape": li, "start": si,
                    "initial": result.trajectory[0], "final": result.final,
                    "converged_period": result.converged_period,
                    "at_local_peak": result.at_local_peak,
                    "reached_global": result.final_config == landscape.global_optimum,
                    "global_max_raw": landscape.global_max,
                    "n_local_optima": n_optima,
                })
        trajectories = np.array(trajectories)
        for t in range(periods + 1):
            curve_rows.append({"k": k, "period": t,
                               "mean": trajectories[:, t].mean(),
                               "sd": trajectories[:, t].std()})
    return pd.DataFrame(curve_rows), pd.DataFrame(run_rows)


def k_diagnostics(runs: pd.DataFrame) -> pd.DataFrame:
    """Achievable performance and landscape ruggedness by K."""
    per_landscape = runs.groupby(["k", "landscape"]).agg(
        n_local_optima=("n_local_optima", "first"),
        global_max_raw=("global_max_raw", "first"))
    landscape_stats = per_landscape.groupby("k").mean()
    run_stats = runs.groupby("k").agg(
        final_mean=("final", "mean"), final_sd=("final", "std"),
        share_reached_global=("reached_global", "mean"),
        converged_period_mean=("converged_period", "mean"),
        initial_mean=("initial", "mean"))
    return landscape_stats.join(run_stats).reset_index()


# --------------------------------------------------------- architectures

def _cell_seed(seed: int, experiment: int, structure: str, k: int) -> np.random.SeedSequence:
    return np.random.SeedSequence([seed, experiment, STRUCTURES.index(structure), k])


def _speed(performance: np.ndarray, level: np.ndarray, share: float = 0.95) -> np.ndarray:
    """First period at which each firm has covered `share` of the climb from
    its starting performance to its level (0 if there is no climb)."""
    target = performance[:, 0] + share * (level - performance[:, 0])
    reached = performance >= target[:, None] - 1e-12
    return np.where(level > performance[:, 0], reached.argmax(axis=1), 0)


def firm_metrics(performance: np.ndarray, configs: np.ndarray,
                 shock_after: int) -> dict[str, np.ndarray]:
    """Per-firm metrics from (S, T + 1) performance and configurations."""
    level = performance[:, shock_after - 9:shock_after + 1].mean(axis=1)
    coord = [t for t in range(shock_after - 9, shock_after + 1) if t % 4 == 0]
    return {
        "initial": performance[:, 0],
        "level": level,
        "level_coord": performance[:, coord].mean(axis=1),
        "speed": _speed(performance[:, :shock_after + 1], level),
        "recovery": performance[:, shock_after + 1:shock_after + 6].mean(axis=1),
        "level_end": performance[:, -10:].mean(axis=1),
        "changing": configs[:, shock_after] != configs[:, shock_after - 1],
    }


def run_design_comparison(k_values=K_VALUES, structures=STRUCTURES, designs=MAIN_DESIGNS,
                          n: int = N, n_landscapes: int = 200,
                          starts_per_landscape: int = 20, periods: int = 100,
                          shock_after: int = 50, n_shocked: int = 4,
                          seed: int = 2026) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All designs on the same landscapes, starts and shocks.

    Returns (firms, curves):
    firms: one row per landscape, start and design with the firm metrics,
           plus the performance of the period-50 configuration right after
           the shock (`shock_hit`).
    curves: by structure, K, design and period, the mean performance across
            firms and the standard error across landscape means.
    """
    firm_rows, curve_rows = [], []
    for structure in structures:
        for k in k_values:
            cell = _cell_seed(seed, 0, structure, k)
            landscape_curves = {d.name: [] for d in designs}
            for li, l_seq in enumerate(cell.spawn(n_landscapes)):
                land_seq, start_seq, shock_seq = l_seq.spawn(3)
                landscape = NKLandscape(n, k, structure, seed=land_seq)
                starts = np.random.default_rng(start_seq).integers(2 ** n, size=starts_per_landscape)
                shocked = shock_landscape(landscape, np.random.default_rng(shock_seq), n_shocked)
                for design in designs:
                    run = run_design(landscape, starts, periods, design,
                                     shocked=shocked, shock_after=shock_after)
                    metrics = firm_metrics(run.performance, run.configs, shock_after)
                    metrics["shock_hit"] = (shocked.fitness_table[run.configs[:, shock_after]]
                                            / shocked.global_max)
                    frame = pd.DataFrame(metrics)
                    frame.insert(0, "start", np.arange(starts_per_landscape))
                    frame.insert(0, "landscape", li)
                    frame.insert(0, "design", design.name)
                    frame.insert(0, "k", k)
                    frame.insert(0, "structure", structure)
                    firm_rows.append(frame)
                    landscape_curves[design.name].append(run.performance.mean(axis=0))
            for name, curves in landscape_curves.items():
                curves = np.array(curves)  # (landscapes, T + 1)
                curve_rows.append(pd.DataFrame({
                    "structure": structure, "k": k, "design": name,
                    "period": np.arange(periods + 1), "mean": curves.mean(axis=0),
                    "se": curves.std(axis=0, ddof=1) / np.sqrt(len(curves))}))
    return pd.concat(firm_rows, ignore_index=True), pd.concat(curve_rows, ignore_index=True)


def landscape_means(firms: pd.DataFrame) -> pd.DataFrame:
    """Average the firm metrics over starts: one row per structure, K,
    design and landscape. The landscape is the unit of analysis for CIs."""
    agg = firms.groupby(["structure", "k", "design", "landscape"], sort=False).agg(
        level=("level", "mean"), level_coord=("level_coord", "mean"),
        speed=("speed", "mean"), recovery=("recovery", "mean"),
        level_end=("level_end", "mean"), instability=("changing", "mean"),
        shock_hit=("shock_hit", "mean"))
    return agg.reset_index()


def _mean_ci(x: np.ndarray, level: float = 0.95) -> tuple[float, float, float]:
    mean = float(np.mean(x))
    if len(x) < 2 or np.all(x == x[0]):
        return mean, mean, mean
    half = stats.t.ppf(0.5 + level / 2, len(x) - 1) * np.std(x, ddof=1) / np.sqrt(len(x))
    return mean, mean - half, mean + half


def _bootstrap_sd_diff(a: np.ndarray, b: np.ndarray, rng: np.random.Generator,
                       n_boot: int = 2000) -> tuple[float, float, float]:
    """SD(a) - SD(b) across paired landscapes with a percentile bootstrap CI."""
    idx = rng.integers(len(a), size=(n_boot, len(a)))
    boot = a[idx].std(axis=1, ddof=1) - b[idx].std(axis=1, ddof=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(np.std(a, ddof=1) - np.std(b, ddof=1)), float(lo), float(hi)


def paired_difference(by_landscape: pd.DataFrame, metric: str, design: str,
                      baseline: str = CENTRALIZED.name, seed: int = 0) -> pd.DataFrame:
    """design minus baseline on `metric`, per structure and K, with 95% CIs
    computed across landscapes (t interval; bootstrap for `variance`)."""
    rows = []
    rng = np.random.default_rng(seed)
    column = "level" if metric == "variance" else metric
    for (structure, k), cell in by_landscape.groupby(["structure", "k"], sort=False):
        wide = cell.pivot(index="landscape", columns="design", values=column)
        a, b = wide[design].to_numpy(), wide[baseline].to_numpy()
        if metric == "variance":
            diff, lo, hi = _bootstrap_sd_diff(a, b, rng)
        else:
            diff, lo, hi = _mean_ci(a - b)
        rows.append({"structure": structure, "k": k, "metric": metric, "design": design,
                     "baseline": baseline, "diff": diff, "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(rows)


def summarize_designs(firms: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    """Long table: one row per structure, K, design and metric with the
    value, its 95% CI across landscapes, and the paired difference from
    centralized with its 95% CI."""
    by_landscape = landscape_means(firms)
    rows = []
    rng = np.random.default_rng(seed)
    designs = list(dict.fromkeys(by_landscape["design"]))
    for (structure, k, design), cell in by_landscape.groupby(
            ["structure", "k", "design"], sort=False):
        for metric in METRICS:
            if metric == "variance":
                x = cell["level"].to_numpy()
                value = float(np.std(x, ddof=1))
                boot = x[rng.integers(len(x), size=(2000, len(x)))].std(axis=1, ddof=1)
                lo, hi = (float(v) for v in np.percentile(boot, [2.5, 97.5]))
            else:
                value, lo, hi = _mean_ci(cell[metric].to_numpy())
            rows.append({"structure": structure, "k": k, "design": design, "metric": metric,
                         "value": value, "ci_low": lo, "ci_high": hi,
                         "n_landscapes": len(cell)})
    summary = pd.DataFrame(rows)
    diffs = pd.concat([paired_difference(by_landscape, m, d, seed=seed)
                       for m in METRICS for d in designs if d != CENTRALIZED.name])
    diffs = diffs.rename(columns={"diff": "diff_vs_centralized", "ci_low": "diff_ci_low",
                                  "ci_high": "diff_ci_high"}).drop(columns="baseline")
    summary = summary.merge(diffs, on=["structure", "k", "design", "metric"], how="left")
    central = summary["design"] == CENTRALIZED.name
    summary.loc[central, ["diff_vs_centralized", "diff_ci_low", "diff_ci_high"]] = 0.0
    return summary


def run_temporary_decentralization(k_values=K_VALUES, structures=STRUCTURES,
                                   t0_values=T0_VALUES, n: int = N,
                                   n_landscapes: int = 400, starts_per_landscape: int = 20,
                                   central_periods: int = 40,
                                   seed: int = 2026) -> pd.DataFrame:
    """Siggelkow and Levinthal (2003) benchmark. Each firm is decentralized
    for t0 periods and then centralized for `central_periods` periods. It is
    compared with permanent centralization from the same start at the same
    horizon (t0 + central_periods). One row per structure, K, landscape and
    t0 with the landscape means over starts."""
    rows = []
    horizon = max(t0_values) + central_periods
    for structure in structures:
        for k in k_values:
            cell = _cell_seed(seed, 1, structure, k)
            for li, l_seq in enumerate(cell.spawn(n_landscapes)):
                land_seq, start_seq = l_seq.spawn(2)
                landscape = NKLandscape(n, k, structure, seed=land_seq)
                starts = np.random.default_rng(start_seq).integers(2 ** n, size=starts_per_landscape)
                central = run_design(landscape, starts, horizon, CENTRALIZED).performance
                for t0 in t0_values:
                    end = t0 + central_periods
                    temp = run_design(landscape, starts, end, Design("temporary", t0=t0))
                    rows.append({
                        "structure": structure, "k": k, "landscape": li, "t0": t0,
                        "centralized": central[:, end].mean(),
                        "temporary": temp.performance[:, end].mean(),
                        "after_decentral_phase": temp.performance[:, t0].mean()})
    out = pd.DataFrame(rows)
    out["gain"] = out["temporary"] - out["centralized"]
    return out


def summarize_temporary(temp: pd.DataFrame) -> pd.DataFrame:
    """Mean gain over permanent centralization with a 95% CI across
    landscapes, per structure, K and t0."""
    rows = []
    for (structure, k, t0), cell in temp.groupby(["structure", "k", "t0"], sort=False):
        gain, lo, hi = _mean_ci(cell["gain"].to_numpy())
        rows.append({"structure": structure, "k": k, "t0": t0,
                     "centralized": cell["centralized"].mean(),
                     "temporary": cell["temporary"].mean(),
                     "gain": gain, "ci_low": lo, "ci_high": hi,
                     "share_landscapes_gain": float((cell["gain"] > 0).mean()),
                     "n_landscapes": len(cell)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------- human and AI

def run_hybrid_comparison(conditions, structure: str = "random", n: int = N,
                          n_landscapes: int = 100, starts_per_landscape: int = 20,
                          seed: int = 2026) -> pd.DataFrame:
    """The six human-AI designs under each condition.

    conditions: iterable of (k, label, HybridParams).
    Returns one row per condition, design, landscape and start with the
    firm's mean normalized performance over periods measure_from..T
    (`level`), the share of periods with an AI proposal and the mean human
    looks per period.
    """
    from src.simulation.hybrid_coupling import DESIGNS, simulate

    frames = []
    for k, label, params in conditions:
        cell = _cell_seed(seed, 2, structure, k)
        for li, l_seq in enumerate(cell.spawn(n_landscapes)):
            land_seq, start_seq, firm_seq = l_seq.spawn(3)
            landscape = NKLandscape(n, k, structure, seed=land_seq)
            starts = np.random.default_rng(start_seq).integers(2 ** n, size=starts_per_landscape)
            run = simulate(landscape, starts, params, firm_seq)
            for design in DESIGNS:
                frames.append(pd.DataFrame({
                    "structure": structure, "k": k, "condition": label, "design": design,
                    "landscape": li, "start": np.arange(starts_per_landscape),
                    "level": run.level(design, params.measure_from),
                    "proposal_rate": run.proposals[design].mean(axis=1),
                    "looks": run.looks[design].mean(axis=1),
                    "sigma_h": params.sigma_h, "budget": params.budget,
                    "n_train": params.n_train, "turb": params.turb}))
    return pd.concat(frames, ignore_index=True)


def _cluster_bootstrap_p10(levels: dict[str, np.ndarray], rng: np.random.Generator,
                           pairs=(), n_boot: int = 2000, q: float = 10):
    """Percentile q across firms with a bootstrap CI that resamples
    landscapes (each array is (landscapes, starts)). Returns a dict
    design -> (value, lo, hi) and, for each (a, b) in pairs, the difference
    P_q(a) - P_q(b) with its paired CI."""
    n_land = next(iter(levels.values())).shape[0]
    idx = rng.integers(n_land, size=(n_boot, n_land))
    out = {}
    boot = {}
    for d, x in levels.items():
        boot[d] = np.percentile(x[idx].reshape(n_boot, -1), q, axis=1)
        lo, hi = np.percentile(boot[d], [2.5, 97.5])
        out[d] = (float(np.percentile(x, q)), float(lo), float(hi))
    for a, b in pairs:
        diff = boot[a] - boot[b]
        lo, hi = np.percentile(diff, [2.5, 97.5])
        out[(a, b)] = (out[a][0] - out[b][0], float(lo), float(hi))
    return out


def summarize_hybrid(firms: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    """Per structure, K, condition and design: the mean level with its 95%
    CI across landscapes, the 10th percentile across firms with a landscape
    bootstrap CI, and, for each hybrid design, the paired gaps

      augmentation = hybrid - human only
      synergy      = hybrid - the better of human only and AI only

    where "better" is chosen by the cell mean. Rows with design
    "best_hybrid" give the gaps of the hybrid with the highest cell mean;
    their CIs redo that choice in each bootstrap resample, so they include
    the selection."""
    from src.simulation.hybrid_coupling import AI_ONLY, DESIGNS, HUMAN_ONLY, HYBRID_DESIGNS

    rng = np.random.default_rng(seed)
    rows = []
    keys = ["structure", "k", "condition"]
    for key, cell in firms.groupby(keys, sort=False):
        wide = cell.pivot_table(index="landscape", columns="design", values="level")
        by_firm = {d: cell[cell.design == d].sort_values(["landscape", "start"])["level"]
                   .to_numpy().reshape(len(wide), -1) for d in DESIGNS}
        means = wide.mean()
        better = HUMAN_ONLY if means[HUMAN_ONLY] >= means[AI_ONLY] else AI_ONLY
        p10 = _cluster_bootstrap_p10(by_firm, rng, pairs=[(d, HUMAN_ONLY) for d in DESIGNS])
        params = cell.iloc[0][["sigma_h", "budget", "n_train", "turb"]].to_dict()
        for d in DESIGNS:
            value, lo, hi = _mean_ci(wide[d].to_numpy())
            row = dict(zip(keys, key), design=d, **params, level=value, level_lo=lo,
                       level_hi=hi, p10=p10[d][0], p10_lo=p10[d][1], p10_hi=p10[d][2],
                       better_single=better,
                       proposal_rate=cell.loc[cell.design == d, "proposal_rate"].mean(),
                       looks=cell.loc[cell.design == d, "looks"].mean())
            if d in HYBRID_DESIGNS:
                for gap, base in (("augmentation", wide[HUMAN_ONLY]), ("synergy", wide[better])):
                    g, glo, ghi = _mean_ci((wide[d] - base).to_numpy())
                    row.update({gap: g, f"{gap}_lo": glo, f"{gap}_hi": ghi})
            rows.append(row)
        # The best hybrid, with the choice redone in each resample.
        hyb = wide[list(HYBRID_DESIGNS)].to_numpy()
        single = wide[[HUMAN_ONLY, AI_ONLY]].to_numpy()
        best = int(hyb.mean(axis=0).argmax())
        idx = rng.integers(len(wide), size=(2000, len(wide)))
        boot_h = hyb[idx].mean(axis=1)                    # (boot, 4)
        boot_s = single[idx].mean(axis=1)                 # (boot, 2)
        boot_best = boot_h.max(axis=1)
        row = dict(zip(keys, key), design="best_hybrid", **params,
                   level=float(hyb[:, best].mean()), best_hybrid=HYBRID_DESIGNS[best],
                   better_single=better)
        for gap, point, boot in (
                ("augmentation", hyb[:, best].mean() - single[:, 0].mean(),
                 boot_best - boot_s[:, 0]),
                ("synergy", hyb[:, best].mean() - single.mean(axis=0).max(),
                 boot_best - boot_s.max(axis=1))):
            lo, hi = np.percentile(boot, [2.5, 97.5])
            row.update({gap: float(point), f"{gap}_lo": float(lo), f"{gap}_hi": float(hi)})
        rows.append(row)
    return pd.DataFrame(rows)


# The prototype's check cells: (K, unevenness).
VERIFICATION_CELLS = ((2, 0.5), (4, 0.0), (4, 0.25), (4, 0.5), (4, 0.75), (4, 1.0), (6, 1.0))
VERIFICATION_SEED = 7007


def run_hybrid_verification(cells=VERIFICATION_CELLS, n_landscapes: int = 100,
                            starts_per_landscape: int = 20,
                            seed: int = VERIFICATION_SEED) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The first check of the human-AI model: the prototype's seven cells on the
    unevenness dial, on a seed the prototype did not use. Returns (firms,
    summary)."""
    from src.simulation.hybrid_coupling import UnevennessDial

    dial = UnevennessDial()
    conditions = [(k, f"u={u:g}", dial.params(u)) for k, u in cells]
    firms = run_hybrid_comparison(conditions, n_landscapes=n_landscapes,
                                  starts_per_landscape=starts_per_landscape, seed=seed)
    return firms, summarize_hybrid(firms)


def ai_error_by_k_and_ntrain(k_values=(0, 1, 2, 3, 4, 5, 6, 7, 8),
                             n_train_values=(100, 200, 300, 450, 600, 800, 1600),
                             n: int = N, n_landscapes: int = 100, structure: str = "random",
                             seed: int = 2026, tune_ridge: bool = True,
                             ai_order: int = 2) -> pd.DataFrame:
    """RMSE of a freshly trained AI's ratings against true raw F over all
    2^N configurations, for every K and n_train (no turbulence). One row per
    K, n_train and landscape, with the ridge penalty used. tune_ridge=False
    gives the first AI (penalty fixed at 1); the training data are the
    same either way. Other AI settings are the HybridParams defaults."""
    from src.simulation.hybrid_coupling import HybridParams, ai_prediction_error, train_ai

    rows = []
    for k in k_values:
        cell = _cell_seed(seed, 3, structure, k)
        for li, l_seq in enumerate(cell.spawn(n_landscapes)):
            land_seq, data_seq = l_seq.spawn(2)
            landscape = NKLandscape(n, k, structure, seed=land_seq)
            truth = landscape.fitness_table[None]
            for m, m_seq in zip(n_train_values, data_seq.spawn(len(n_train_values))):
                params = HybridParams(n_train=m, tune_ridge=tune_ridge, ai_order=ai_order)
                a, b = (np.random.default_rng(s) for s in m_seq.spawn(2))
                pred, penalty = train_ai(truth, a, b, params, return_penalty=True)
                rows.append({"k": k, "n_train": m, "landscape": li, "ai_order": ai_order,
                             "tuned": tune_ridge, "penalty": float(penalty[0]),
                             "rmse": float(ai_prediction_error(truth, pred)[0]),
                             "sd_f": float(landscape.fitness_table.std())})
    return pd.DataFrame(rows)


def ai_error_after_shocks(k: int = 4, n_train: int = 450, max_shocks: int = 8, n: int = N,
                          n_landscapes: int = 100, structure: str = "random",
                          seed: int = 2026) -> pd.DataFrame:
    """Staleness: RMSE of an AI trained on the original landscape against
    the landscape after 0..max_shocks turbulence events (each redraws one
    random decision's table), without retraining. One row per landscape and
    number of shocks."""
    from src.simulation.hybrid_coupling import (FirmEnvironments, HybridParams,
                                                ai_prediction_error, train_ai)

    rows = []
    cell = _cell_seed(seed, 4, structure, k)
    for li, l_seq in enumerate(cell.spawn(n_landscapes)):
        land_seq, data_seq, shock_seq = l_seq.spawn(3)
        landscape = NKLandscape(n, k, structure, seed=land_seq)
        a, b = (np.random.default_rng(s) for s in data_seq.spawn(2))
        pred = train_ai(landscape.fitness_table[None], a, b, HybridParams(n_train=n_train))
        env = FirmEnvironments(landscape, 1)
        rng = np.random.default_rng(shock_seq)
        for s in range(max_shocks + 1):
            if s:
                env.redraw(np.array([0]), rng.integers(n, size=1),
                           rng.random((1, 2 ** (k + 1))))
            rows.append({"k": k, "n_train": n_train, "landscape": li, "shocks": s,
                         "rmse": float(ai_prediction_error(env.fitness, pred)[0])})
    return pd.DataFrame(rows)


def redraw_ai_error_figure() -> None:
    """Plan Amendment 2: the AI error figure with the tuned AI,
    and the penalty-1 AI of the first runs for comparison on the same data.
        python -m src.simulation.run_experiments ai_error"""
    import matplotlib
    matplotlib.use("Agg")
    from src.visualization.plots import plot_ai_error

    REPORT_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    errors, untuned = ai_error_by_k_and_ntrain(), ai_error_by_k_and_ntrain(tune_ridge=False)
    stale = ai_error_after_shocks()
    pd.concat([errors, untuned]).to_csv(OUTPUTS_DIR / "ai_prediction_error.csv", index=False)
    stale.to_csv(OUTPUTS_DIR / "ai_prediction_error_stale.csv", index=False)
    plot_ai_error(errors, stale, untuned=untuned).savefig(
        REPORT_FIGURES_DIR / "ai_prediction_error.png", dpi=150, bbox_inches="tight")


def main() -> None:
    
    import matplotlib
    matplotlib.use("Agg")
    from src.visualization.plots import (plot_adaptation_by_k, plot_level_by_design,
                                         plot_shock_timeline, plot_temporary_gain)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # baseline
    sa_curves, sa_runs = run_baseline()
    rm_curves, _ = run_baseline(rule="random_mutation", periods=150)
    print(k_diagnostics(sa_runs).round(3).to_string(index=False))
    fig = plot_adaptation_by_k(sa_curves, rm_curves)
    fig.savefig(FIGURES_DIR / "adaptation_by_k.png", dpi=150, bbox_inches="tight")

    # design comparison
    firms, curves = run_design_comparison()
    summary = summarize_designs(firms)
    summary.to_csv(OUTPUTS_DIR / "simulation_results.csv", index=False)
    landscape_means(firms).to_csv(OUTPUTS_DIR / "simulation_landscapes.csv", index=False)
    curves.to_csv(OUTPUTS_DIR / "simulation_curves.csv", index=False)
    levels = summary[summary.metric == "level"].pivot_table(
        index=["structure", "k"], columns="design", values="value")
    print(levels.round(3).to_string())

    # check against published work
    temp = run_temporary_decentralization()
    temp_summary = summarize_temporary(temp)
    temp_summary.to_csv(OUTPUTS_DIR / "temporary_decentralization.csv", index=False)
    print(temp_summary.round(4).to_string(index=False))

    # first check of the human-AI model and the AI error figure
    hybrid_firms, hybrid_summary = run_hybrid_verification()
    hybrid_summary.to_csv(OUTPUTS_DIR / "hybrid_verification.csv", index=False)
    redraw_ai_error_figure()

    for name, fig in (("level_by_design.png", plot_level_by_design(summary)),
                      ("shock_timeline_k6.png", plot_shock_timeline(curves, k=6)),
                      ("temporary_decentralization.png", plot_temporary_gain(temp_summary))):
        fig.savefig(REPORT_FIGURES_DIR / name, dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["ai_error"]:
        redraw_ai_error_figure()
    else:
        main()
