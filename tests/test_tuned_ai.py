"""The AI's ridge penalty chosen by leave-one-out cross-validation
(plan Amendment 2, section 11.7)."""

import hashlib
from dataclasses import replace

import numpy as np
import pytest

from src.simulation.hybrid_coupling import (
    ALL_DESIGNS, RIDGE_GRID, HybridParams, UnevennessDial, ai_prediction_error,
    fit_pairwise_ridge, interaction_features, loo_ridge, simulate, train_ai)
from src.simulation.nk_landscape import NKLandscape
from tests.fingerprint import check_same

MID = UnevennessDial().params(0.5)


# ------------------------------------------- 1. closed form vs brute force

def test_closed_form_leave_one_out_matches_brute_force():
    rng = np.random.default_rng(3)
    x = rng.choice([-1.0, 1.0], size=(2, 25, 6))
    y = 0.5 + x @ np.array([0.3, -0.2, 0.0, 0.1, 0.0, 0.05]) + 0.2 * rng.standard_normal((2, 25))
    fit = loo_ridge(x, y)
    for s in range(2):
        brute = []
        for lam in RIDGE_GRID:
            resid = []
            for i in range(25):
                keep = np.arange(25) != i
                coef, icpt = fit_pairwise_ridge(x[s:s + 1, keep], y[s:s + 1, keep], lam)
                resid.append(y[s, i] - (x[s, i] @ coef[0] + icpt[0]))
            brute.append(np.mean(np.square(resid)))
        assert fit["loo_mse"][s] == pytest.approx(brute, rel=1e-8)
        chosen = RIDGE_GRID[int(np.argmin(brute))]
        assert fit["penalty"][s] == chosen
        # the returned fit is the ordinary ridge fit at the chosen penalty
        coef, icpt = fit_pairwise_ridge(x[s:s + 1], y[s:s + 1], chosen)
        assert fit["coef"][s] == pytest.approx(coef[0], rel=1e-8, abs=1e-12)
        assert fit["intercept"][s] == pytest.approx(icpt[0], rel=1e-10)


def test_leave_one_out_works_with_fewer_observations_than_slopes():
    """Own-history training can have fewer rows (21) than slopes (78)."""
    rng = np.random.default_rng(5)
    features = interaction_features(12, 2)
    idx = rng.integers(4096, size=(3, 21))
    fit = loo_ridge(features[idx], rng.random((3, 21)))
    assert np.isfinite(fit["loo_mse"]).all() and np.isin(fit["penalty"], RIDGE_GRID).all()


# --------------------------------------------- 2. training data only

def test_penalty_is_chosen_from_the_training_data_only():
    """Two landscapes that agree on the training configurations, and differ
    everywhere else, give the same penalty and the same AI."""
    land = NKLandscape(12, 6, seed=4)
    params = HybridParams(n_train=200)
    seeds = (101, 202)
    idx = np.random.default_rng(seeds[0]).integers(4096, size=(1, params.n_train))
    truth = land.fitness_table[None].copy()
    other = np.random.default_rng(9).random((1, 4096))
    other[0, idx[0]] = truth[0, idx[0]]
    assert (other != truth).mean() > 0.9
    a, pen_a = train_ai(truth, *(np.random.default_rng(s) for s in seeds), params,
                        return_penalty=True)
    b, pen_b = train_ai(other, *(np.random.default_rng(s) for s in seeds), params,
                        return_penalty=True)
    assert np.array_equal(pen_a, pen_b)
    assert np.array_equal(a, b)


# --------------------------- 3. error does not rise with more training data

N_TRAIN = (25, 50, 100, 275, 450, 800)


def _rises(order: int, k: int, tune: bool, n_landscapes: int = 12) -> list[str]:
    """Steps of N_TRAIN where the mean normalized prediction error (RMSE / sd
    of F, across landscapes) rises by more than two paired standard errors."""
    truth = np.stack([NKLandscape(12, k, seed=700 + 20 * k + i).fitness_table
                      for i in range(n_landscapes)])
    sd = truth.std(axis=1)
    err = []
    for j, m in enumerate(N_TRAIN):
        params = HybridParams(n_train=m, ai_order=order, tune_ridge=tune)
        rngs = (np.random.default_rng(1000 * k + j), np.random.default_rng(5000 + 1000 * k + j))
        err.append(ai_prediction_error(truth, train_ai(truth, *rngs, params)) / sd)
    out = []
    for j in range(len(N_TRAIN) - 1):
        diff = err[j + 1] - err[j]
        se = diff.std(ddof=1) / np.sqrt(len(diff))
        if diff.mean() > 2 * se:
            out.append(f"{N_TRAIN[j]}->{N_TRAIN[j + 1]}: {err[j].mean():.2f} -> "
                       f"{err[j + 1].mean():.2f}")
    return out


@pytest.mark.parametrize("order", [2, 3])
@pytest.mark.parametrize("k", [2, 4, 6, 8])
def test_prediction_error_does_not_rise_with_more_data(order, k):
    """The test that would have caught the problem of the first runs."""
    assert _rises(order, k, tune=True) == []


@pytest.mark.parametrize("order", [2, 3])
def test_the_error_check_flags_the_untuned_ai(order):
    """The same check fails for the penalty-1 AI of the first runs."""
    assert _rises(order, 6, tune=False) != []


# ------------------------- 4. penalty fixed at 1 reproduces the old results

# Fingerprints of the simulation paths (every design's configurations) and
# the summed level, recorded with the code of the first runs, before
# the change. K = 6, ten starts, seed 31, dial midpoint.
UNTUNED_REFERENCE = {
    "pairwise": ({}, "01556e536eb7e1a9", 64.30283769343741),
    "three_way": ({"ai_order": 3}, "3e344636f2a8691d", 63.83117510872742),
    "own_history": ({"training": "own_history"}, "a2f18c28e1a00058", 64.398550105286),
    "n100": ({"n_train": 100}, "ee157ae5b6cc005d", 61.232755589708624),
}


@pytest.mark.parametrize("case", list(UNTUNED_REFERENCE))
def test_penalty_fixed_at_one_reproduces_the_untuned_ai_exactly(case):
    overrides, digest, level = UNTUNED_REFERENCE[case]
    starts = np.random.default_rng(1).integers(4096, size=10)
    params = replace(MID, tune_ridge=False, **overrides)
    run = simulate(NKLandscape(12, 6, seed=12), starts, params, seed=31, designs=ALL_DESIGNS)
    got = hashlib.sha256(b"".join(run.configs[d].tobytes() for d in ALL_DESIGNS)).hexdigest()
    check_same((got[:16], float(sum(run.level(d, 21).sum() for d in ALL_DESIGNS))),
               (digest, level), own_history=case == "own_history")


def test_tuning_changes_the_ai_but_not_the_human():
    starts = np.random.default_rng(1).integers(4096, size=10)
    land = NKLandscape(12, 6, seed=12)
    tuned = simulate(land, starts, replace(MID, n_train=100), seed=31, designs=ALL_DESIGNS)
    fixed = simulate(land, starts, replace(MID, n_train=100, tune_ridge=False), seed=31,
                     designs=ALL_DESIGNS)
    for d in ("human_only", "random_advisory"):
        assert np.array_equal(tuned.configs[d], fixed.configs[d])
    assert not np.array_equal(tuned.configs["ai_only"], fixed.configs["ai_only"])
