"""Tests for the human-AI decision-rights model."""

import numpy as np
import pytest

from src.simulation.agents import steepest_ascent
from src.simulation.hybrid_coupling import (
    AI_ADVISORY, AI_AUTHORITY, AI_ONLY, DESIGNS, HUMAN_CONTESTATION, HUMAN_ONLY,
    HYBRID_VOTING, HybridParams, UnevennessDial, ai_prediction_error, fit_pairwise_ridge,
    flip_masks, pairwise_features, simulate, train_ai)
from src.simulation.nk_landscape import NKLandscape

STARTS = np.random.default_rng(0).integers(4096, size=12)
MID = UnevennessDial().params(0.5)


def _fresh_ai_rmse(k, n_train, seed, train_noise=0.02):
    land = NKLandscape(12, k, seed=seed)
    params = HybridParams(n_train=n_train, train_noise=train_noise)
    rngs = (np.random.default_rng(seed + 1000), np.random.default_rng(seed + 2000))
    truth = land.fitness_table[None]
    return float(ai_prediction_error(truth, train_ai(truth, *rngs, params))[0])


# ------------------------------------------------------------- building blocks

def test_feature_and_move_counts():
    assert pairwise_features(12).shape == (4096, 78)
    assert set(np.unique(pairwise_features(12))) == {-1.0, 1.0}
    masks = flip_masks(12, 3)
    assert len(masks) == 298 == len(set(masks.tolist()))
    assert all(1 <= bin(m).count("1") <= 3 for m in masks)


def test_ridge_leaves_intercept_unpenalized():
    """Against the explicit normal equations with a zero penalty on the
    intercept column."""
    rng = np.random.default_rng(4)
    x = rng.choice([-1.0, 1.0], size=(1, 60, 5))
    y = 3.0 + x[0] @ np.array([0.5, -0.2, 0.0, 0.1, 0.3]) + 0.1 * rng.standard_normal(60)
    coef, intercept = fit_pairwise_ridge(x, y[None], penalty=1.0)
    design = np.column_stack([np.ones(60), x[0]])
    penalty = np.diag([0.0, 1, 1, 1, 1, 1])
    full = np.linalg.solve(design.T @ design + penalty, design.T @ y)
    assert intercept[0] == pytest.approx(full[0])
    assert coef[0] == pytest.approx(full[1:])


# ------------------------------------------------------ the first set of tests

@pytest.mark.parametrize("k", [0, 2, 4, 6, 8])
def test_human_only_reproduces_steepest_ascent(k):
    """sigma_h = 0, B = 12, no turbulence: human only is the steepest-ascent agent."""
    land = NKLandscape(12, k, seed=200 + k)
    params = HybridParams(sigma_h=0.0, budget=12, turb=0.0)
    run = simulate(land, STARTS, params, seed=k, designs=(HUMAN_ONLY,))
    for s, start in enumerate(STARTS):
        agent = steepest_ascent(land, int(start), periods=params.periods)
        assert np.array_equal(run.performance[HUMAN_ONLY][s], agent.trajectory)
        assert run.configs[HUMAN_ONLY][s, -1] == agent.final_config


def test_learned_model_is_nearly_exact_at_k0_and_k1():
    """The pairwise model can represent K = 0 and K = 1 exactly, so with
    plenty of data only label noise and the ridge penalty remain."""
    for k in (0, 1):
        for seed in range(5):
            land = NKLandscape(12, k, seed=seed)
            rmse = _fresh_ai_rmse(k, n_train=2000, seed=seed)
            r_squared = 1 - rmse ** 2 / land.fitness_table.var()
            assert rmse < 0.006 and r_squared > 0.98, (k, seed, rmse, r_squared)
            assert _fresh_ai_rmse(k, n_train=2000, seed=seed, train_noise=0.0) < 1e-3


def test_learned_model_error_rises_with_k():
    errors = [np.mean([_fresh_ai_rmse(k, 800, seed) for seed in range(8)])
              for k in (0, 2, 4, 6, 8)]
    assert errors == sorted(errors), errors
    assert errors[-1] > 5 * errors[0]


def test_learned_model_error_falls_with_more_data():
    errors = [np.mean([_fresh_ai_rmse(4, m, seed) for seed in range(8)])
              for m in (100, 200, 400, 800)]
    assert errors == sorted(errors, reverse=True), errors


def test_ai_beliefs_stay_fixed_after_shocks_until_retraining():
    land = NKLandscape(12, 4, seed=7)
    params = HybridParams(turb=1.0, retrain_every=20, periods=60)
    run = simulate(land, STARTS[:4], params, seed=1, trace=True)
    fitness, ai = run.trace["fitness"], run.trace["ai"]  # (S, T + 1, 4096)
    assert run.n_shocks.sum() == 4 * 60  # a shock every period
    for t in range(1, 61):
        # the true landscape moves every period ...
        assert not np.array_equal(fitness[:, t], fitness[:, t - 1])
        # ... but the ratings used in period t are those of the model trained
        # at the end of period 20 * floor((t - 1) / 20), the first of which
        # is the initial model (trace index 0)
        first_period_of_epoch = 20 * ((t - 1) // 20) + 1
        assert np.array_equal(ai[:, t], ai[:, first_period_of_epoch])
    assert np.array_equal(ai[:, 1], ai[:, 0]) and np.array_equal(ai[:, 20], ai[:, 0])
    assert not np.array_equal(ai[:, 21], ai[:, 20])
    assert np.array_equal(ai[:, 40], ai[:, 21])
    assert not np.array_equal(ai[:, 41], ai[:, 40])
    # Retraining tracks the shocked landscape: the fresh model fits the
    # current landscape better than the stale one did just before.
    stale = ai_prediction_error(fitness[:, 20], ai[:, 20]).mean()
    fresh = ai_prediction_error(fitness[:, 20], ai[:, 21]).mean()
    assert fresh < stale


def test_all_designs_face_identical_landscapes_shocks_and_draws():
    """Running a design alone gives exactly what it gives in the joint run,
    and every design sees the same landscape path."""
    land = NKLandscape(12, 4, seed=3)
    joint = simulate(land, STARTS, MID, seed=11, trace=True)
    for design in DESIGNS:
        alone = simulate(land, STARTS, MID, seed=11, designs=(design,), trace=True)
        assert np.array_equal(alone.trace["fitness"], joint.trace["fitness"])
        assert np.array_equal(alone.trace["ai"], joint.trace["ai"])
        assert np.array_equal(alone.n_shocks, joint.n_shocks)
        assert np.array_equal(alone.configs[design], joint.configs[design])
        assert np.array_equal(alone.performance[design], joint.performance[design])
    assert joint.n_shocks.sum() > 0
    # Landscape path, training data and draws do not depend on B either.
    other_budget = simulate(land, STARTS, HybridParams(**{**MID.__dict__, "budget": 2}),
                            seed=11, designs=(AI_ONLY,), trace=True)
    assert np.array_equal(other_budget.trace["fitness"], joint.trace["fitness"])
    assert np.array_equal(other_budget.configs[AI_ONLY], joint.configs[AI_ONLY])


@pytest.mark.parametrize("budget", [1, 2, 4, 6, 12])
def test_no_design_exceeds_the_human_budget(budget):
    land = NKLandscape(12, 4, seed=5)
    params = HybridParams(budget=budget, turb=0.2, sigma_h=0.05)
    run = simulate(land, STARTS, params, seed=2)
    for design in DESIGNS:
        assert run.looks[design].max() <= budget
    assert (run.looks[HUMAN_ONLY] == budget).all()
    assert (run.looks[AI_ONLY] == 0).all()
    for design in (AI_ADVISORY, HYBRID_VOTING):
        assert (run.looks[design] == budget).all()
    for design in (AI_AUTHORITY, HUMAN_CONTESTATION):
        assert np.array_equal(run.looks[design] > 0, run.proposals[design])


def test_same_seed_same_results_and_different_seed_differs():
    land = NKLandscape(12, 4, seed=9)
    a = simulate(land, STARTS, MID, seed=21)
    b = simulate(land, STARTS, MID, seed=21)
    c = simulate(land, STARTS, MID, seed=22)
    for d in DESIGNS:
        assert np.array_equal(a.configs[d], b.configs[d])
        assert np.array_equal(a.performance[d], b.performance[d])
    assert any(not np.array_equal(a.performance[d], c.performance[d]) for d in DESIGNS)


# ----------------------------------------------------------- design wiring

def test_designs_coincide_where_they_should():
    """Without noise or turbulence: contestation with a perfect human adopts
    exactly the AI's true improvements; authority with an unreachable flag is
    AI only; voting with all weight on the human is advisory."""
    land = NKLandscape(12, 4, seed=13)
    base = HybridParams(sigma_h=0.0, turb=0.0, budget=4)
    runs = {
        "flag": simulate(land, STARTS, HybridParams(**{**base.__dict__, "flag": 10.0}), seed=4),
        "w0": simulate(land, STARTS, HybridParams(**{**base.__dict__, "ai_vote_weight": 0.0}),
                       seed=4),
    }
    assert np.array_equal(runs["flag"].configs[AI_AUTHORITY], runs["flag"].configs[AI_ONLY])
    assert np.array_equal(runs["w0"].configs[HYBRID_VOTING], runs["w0"].configs[AI_ADVISORY])
    # A noiseless contesting human never accepts a move that lowers F.
    perf = runs["flag"].performance[HUMAN_CONTESTATION]
    assert np.all(np.diff(perf, axis=1) >= 0)


def test_unevenness_dial_endpoints():
    dial = UnevennessDial()
    low, high = dial.params(0.0), dial.params(1.0)
    assert (low.sigma_h, low.n_train, low.turb, low.budget) == (0.02, 800, 0.0, 6)
    assert (high.sigma_h, high.n_train, high.turb, high.budget) == (0.12, 100, 0.3, 2)
    assert [dial.params(u).budget for u in (0, 0.25, 0.5, 0.75, 1)] == [6, 5, 4, 3, 2]
    with pytest.raises(ValueError):
        dial.params(1.5)
