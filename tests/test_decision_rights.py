"""Tests for the controls, robustness options and experiment runner."""

import numpy as np
import pytest

from src.simulation.hybrid_coupling import (
    AI_ADVISORY, AI_ONLY, ALL_DESIGNS, CONTROL_DESIGNS, DESIGNS, HUMAN_ONLY,
    RANDOM_ADVISORY, SHORT_AI_ADVISORY, HybridParams, PeriodDraws, UnevennessDial,
    ai_prediction_error, design_step, interaction_features, simulate, train_ai)
from src.simulation.decision_rights_experiments import (
    MAIN_SETS, ROBUSTNESS, Condition, robustness_conditions, run_conditions, set_l, set_lc)
from src.simulation.nk_landscape import NKLandscape
from src.simulation.run_experiments import run_hybrid_comparison

STARTS = np.random.default_rng(1).integers(4096, size=10)
MID = UnevennessDial().params(0.5)


# ------------------------------------------------------------------ controls

@pytest.mark.parametrize("budget", [1, 2, 4, 6, 12])
def test_controls_respect_the_attention_budget(budget):
    land = NKLandscape(12, 4, seed=5)
    run = simulate(land, STARTS, HybridParams(budget=budget, turb=0.2), seed=3,
                   designs=ALL_DESIGNS)
    for design in CONTROL_DESIGNS:
        assert (run.looks[design] == budget).all()
    assert (run.proposals[RANDOM_ADVISORY]).all()


class _Forbidden:
    """An AI that fails the test if it is consulted."""
    def __getattr__(self, name):
        raise AssertionError(f"the random adviser consulted the AI ({name})")


def test_random_adviser_never_uses_the_learned_model():
    land = NKLandscape(12, 4, seed=2)
    rng = np.random.default_rng(0)
    current = rng.integers(4096, size=8)
    draws = PeriodDraws(flip_order=np.argsort(rng.random((8, 12)), axis=1),
                        noise=rng.standard_normal((8, 12)), adviser=rng.random(8))
    fitness = np.repeat(land.fitness_table[None], 8, axis=0)
    new, looks, has = design_step(RANDOM_ADVISORY, current, fitness, _Forbidden(), draws, MID)
    assert has.all() and (looks == MID.budget).all()
    # Behaviourally: changing everything about the AI changes AI-led designs
    # but leaves the random adviser's path exactly unchanged.
    runs = [simulate(land, STARTS, HybridParams(**{**MID.__dict__, **kw}), seed=7,
                     designs=(RANDOM_ADVISORY, AI_ONLY))
            for kw in ({}, {"n_train": 100}, {"ai_order": 3}, {"tune_ridge": False},
                       {"retrain_every": 5}, {"training": "own_history"})]
    for other in runs[1:]:
        assert np.array_equal(other.configs[RANDOM_ADVISORY], runs[0].configs[RANDOM_ADVISORY])
    assert any(not np.array_equal(o.configs[AI_ONLY], runs[0].configs[AI_ONLY]) for o in runs[1:])


def test_random_adviser_proposes_within_the_radius():
    land = NKLandscape(12, 2, seed=4)
    for radius in (1, 2, 3, 4):
        params = HybridParams(ai_radius=radius, sigma_h=0.0, turb=0.0, budget=1)
        run = simulate(land, STARTS, params, seed=1, designs=(RANDOM_ADVISORY,))
        # with B = 1 the only option looked at is the proposal
        moves = run.configs[RANDOM_ADVISORY][:, 1:] ^ run.configs[RANDOM_ADVISORY][:, :-1]
        flips = np.vectorize(lambda m: bin(int(m)).count("1"))(moves)
        assert flips.max() <= radius


def test_short_range_adviser_is_the_advisory_design_at_radius_one():
    land = NKLandscape(12, 4, seed=8)
    run = simulate(land, STARTS, HybridParams(ai_radius=1), seed=5,
                   designs=(AI_ADVISORY, SHORT_AI_ADVISORY))
    assert np.array_equal(run.configs[AI_ADVISORY], run.configs[SHORT_AI_ADVISORY])
    run3 = simulate(land, STARTS, HybridParams(), seed=5, designs=(SHORT_AI_ADVISORY,))
    moves = run3.configs[SHORT_AI_ADVISORY][:, 1:] ^ run3.configs[SHORT_AI_ADVISORY][:, :-1]
    assert np.vectorize(lambda m: bin(int(m)).count("1"))(moves).max() <= 1


def test_controls_do_not_change_the_registered_designs():
    land = NKLandscape(12, 6, seed=3)
    joint = simulate(land, STARTS, MID, seed=11, designs=ALL_DESIGNS)
    six = simulate(land, STARTS, MID, seed=11, designs=DESIGNS)
    for design in DESIGNS:
        assert np.array_equal(joint.configs[design], six.configs[design])
    for design in CONTROL_DESIGNS:
        alone = simulate(land, STARTS, MID, seed=11, designs=(design,))
        assert np.array_equal(alone.configs[design], joint.configs[design])


def test_same_seed_same_results_for_the_controls():
    land = NKLandscape(12, 4, seed=9)
    a = simulate(land, STARTS, MID, seed=21, designs=CONTROL_DESIGNS)
    b = simulate(land, STARTS, MID, seed=21, designs=CONTROL_DESIGNS)
    c = simulate(land, STARTS, MID, seed=22, designs=CONTROL_DESIGNS)
    for d in CONTROL_DESIGNS:
        assert np.array_equal(a.performance[d], b.performance[d])
    assert not np.array_equal(a.performance[RANDOM_ADVISORY], c.performance[RANDOM_ADVISORY])


# ------------------------------------------------------- robustness options

def test_three_way_features_represent_k2_exactly():
    """With K = 2 each contribution depends on three bits, so main,
    pairwise and three-way terms represent the landscape exactly."""
    assert interaction_features(12, 3).shape == (4096, 298)
    land = NKLandscape(12, 2, seed=1)
    truth = land.fitness_table[None]
    rngs = lambda: (np.random.default_rng(1), np.random.default_rng(2))  # noqa: E731
    exact = train_ai(truth, *rngs(), HybridParams(n_train=3000, train_noise=0.0,
                                                  ai_order=3, ridge_penalty=1e-6))
    pair = train_ai(truth, *rngs(), HybridParams(n_train=3000, train_noise=0.0,
                                                 ridge_penalty=1e-6))
    assert ai_prediction_error(truth, exact)[0] < 1e-4
    assert ai_prediction_error(truth, pair)[0] > 0.01


def test_own_history_training():
    land = NKLandscape(12, 4, seed=6)
    base = HybridParams(turb=0.1)
    own = HybridParams(turb=0.1, training="own_history")
    a = simulate(land, STARTS, base, seed=2, designs=ALL_DESIGNS)
    b = simulate(land, STARTS, own, seed=2, designs=ALL_DESIGNS)
    # identical until the first retraining (end of period 20)
    for d in ALL_DESIGNS:
        assert np.array_equal(a.configs[d][:, :21], b.configs[d][:, :21])
    assert any(not np.array_equal(a.configs[d], b.configs[d]) for d in (AI_ONLY, AI_ADVISORY))
    # designs without an AI are unaffected; a design run alone matches the joint run
    assert np.array_equal(a.configs[HUMAN_ONLY], b.configs[HUMAN_ONLY])
    for d in (AI_ONLY, SHORT_AI_ADVISORY):
        alone = simulate(land, STARTS, own, seed=2, designs=(d,))
        assert np.array_equal(alone.configs[d], b.configs[d])


def test_longer_horizon_extends_the_same_path():
    land = NKLandscape(12, 4, seed=10)
    short = simulate(land, STARTS, HybridParams(), seed=4, designs=ALL_DESIGNS)
    long = simulate(land, STARTS, HybridParams(periods=120), seed=4, designs=ALL_DESIGNS)
    for d in ALL_DESIGNS:
        assert np.array_equal(short.configs[d], long.configs[d][:, :61])


# -------------------------------------------------------------------- runner

def test_runner_matches_the_first_runner_and_is_reproducible():
    conds = [Condition("D", 4, "u=0.5", MID), Condition("D", 2, "u=1",
                                                        UnevennessDial().params(1.0))]
    serial = run_conditions(conds, seed=99, n_landscapes=4, n_starts=5, workers=1, chunk=3)
    again = run_conditions(conds, seed=99, n_landscapes=4, n_starts=5, workers=1, chunk=2)
    parallel = run_conditions(conds, seed=99, n_landscapes=4, n_starts=5, workers=2, chunk=1)
    for key in serial:
        assert np.array_equal(serial[key], again[key])
        assert np.array_equal(serial[key], parallel[key])
    first = run_hybrid_comparison([(c.k, c.label, c.params) for c in conds],
                                  n_landscapes=4, starts_per_landscape=5, seed=99)
    for ci, c in enumerate(conds):
        for design in DESIGNS:
            ref = first[(first.condition == c.label) & (first.design == design)] \
                .sort_values(["landscape", "start"])["level"].to_numpy()
            got = serial["level"][ci, ALL_DESIGNS.index(design)].ravel()
            assert np.allclose(got, ref, atol=1e-6)


def test_condition_sets():
    sizes = {name: len(build()) for name, build in MAIN_SETS.items()}
    assert sizes == {"D": 45, "O": 60, "MA": 75, "MB": 75, "L": 120, "LC": 120, "OB": 20}
    l_params = [c.params for c in set_l() if c.k == 2]
    assert all(0.02 <= p.sigma_h <= 0.12 and 100 <= p.n_train <= 800 and 0 <= p.turb <= 0.3
               and 2 <= p.budget <= 6 for p in l_params)
    lc_params = [c.params for c in set_lc() if c.k == 2]
    assert sorted(np.bincount([p.budget for p in lc_params])[1:]) == [10, 10, 10, 10]
    assert all(0.03 <= p.sigma_h <= 0.09 and 0 <= p.turb <= 0.05 for p in lc_params)
    assert len(robustness_conditions()) == 27 + 5 + 60 + 6 + 120
    assert set(ROBUSTNESS) >= {"block", "retrain5", "retrain_never", "flag0.20", "radius4",
                               "ai_order3", "own_history", "T120", "untuned"}


# ------------------------------------------------------------------ analysis

def _fake_results(boost: dict, seed=0):
    """Results for the main sets where each design's level is noise plus a
    fixed boost, so the right verdict is known."""
    from src.simulation.decision_rights_experiments import Results, conditions_frame
    conds = [c for build in MAIN_SETS.values() for c in build()]
    frame = conditions_frame(conds)
    frame.index.name = None
    rng = np.random.default_rng(seed)
    level = 0.8 + 0.01 * rng.standard_normal((len(conds), len(ALL_DESIGNS), 30, 4))
    for d, b in boost.items():
        level[:, ALL_DESIGNS.index(d)] += b
    level = level.astype(np.float32)
    return Results(frame, ALL_DESIGNS, level, level, level.mean(axis=3))


def test_verdicts_follow_the_registered_criteria():
    from src.simulation import decision_rights_analysis as A
    from src.simulation.hybrid_coupling import AI_AUTHORITY
    res = _fake_results({AI_AUTHORITY: 0.05})
    assert A.test_p4a(res)["verdict"] == A.SUPPORTED
    assert A.test_p6(res)["verdict"] == A.AGAINST      # authority beats advisory
    res = _fake_results({AI_ADVISORY: 0.05})
    assert A.test_p6(res)["verdict"] == A.SUPPORTED
    assert A.test_p4a(res)["verdict"] == A.AGAINST
    flat = _fake_results({})
    assert A.test_p6(flat)["verdict"] == A.NEITHER
    # split: information = advisory - random, breadth = random - human
    split = A.split_table(_fake_results({AI_ADVISORY: 0.03, RANDOM_ADVISORY: 0.01}))
    assert np.allclose(split.information, 0.02, atol=0.005)
    assert np.allclose(split.breadth, 0.01, atol=0.005)
