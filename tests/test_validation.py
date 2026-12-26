"""The accuracy dial, heavy-tailed errors, the larger firm and the
validation runs (plan 16.7)."""

from dataclasses import replace

import numpy as np
import pytest

from src.simulation import hybrid_coupling as hc
from src.simulation import validation_experiments as val
from src.simulation.nk_landscape import NKLandscape
from src.simulation.noisy_architectures import (
    ArchEnvironments, NoiseParams, build_landscapes, heavy_tailed, landscape_streams, simulate)
from src.simulation.organization_designs import make_units
from src.simulation.joint_second_look_experiments import H_DESIGNS

LAND = NKLandscape(12, 4, "random", seed=77)
STARTS = np.arange(0, 4096, 700)
DIAL = hc.HybridParams(sigma_h=0.05, budget=4, turb=0.3, periods=45, ai_error=0.0)


def traced(params, designs=(hc.AI_ONLY, hc.AI_AUTHORITY)):
    return hc.simulate(LAND, STARTS, params, 5, designs=designs, trace=True)


# ------------------------------------------------------------ the accuracy dial

def test_with_s_0_the_rating_is_true_performance_exactly():
    run = traced(DIAL)
    assert run.n_shocks.sum() > 20                       # the landscape did change
    assert np.array_equal(run.trace["ai"], run.trace["fitness"])


def test_with_s_0_ai_only_always_takes_the_best_option_within_reach():
    run = traced(DIAL)
    masks = np.append(0, hc.flip_masks(12, 3))
    rows = np.arange(len(STARTS))
    for t in range(1, 46):
        before, after = run.configs[hc.AI_ONLY][:, t - 1], run.configs[hc.AI_ONLY][:, t]
        f = run.trace["fitness"][:, t]
        assert np.array_equal(f[rows, after], f[rows[:, None], before[:, None] ^ masks].max(axis=1))


def test_dial_errors_have_sd_s_and_last_until_the_next_retraining():
    s = 0.03
    run, other = traced(replace(DIAL, ai_error=s)), traced(replace(DIAL, ai_error=2 * s))
    error = run.trace["ai"] - run.trace["fitness"]        # (firms, periods 0..T, configurations)
    # ratings of period t are those trained at the last multiple of 20 before t
    for first, last in ((0, 20), (21, 40), (41, 45)):
        block = error[:, first:last + 1]
        assert np.abs(block - block[:, :1]).max() < 1e-12
        assert block[:, 0].std() == pytest.approx(s, rel=0.02)
        assert abs(block[:, 0].mean()) < 0.001
    assert abs(np.corrcoef(error[:, 20].ravel(), error[:, 21].ravel())[0, 1]) < 0.03
    # the same draws at every s, only scaled
    np.testing.assert_allclose(other.trace["ai"] - other.trace["fitness"], 2 * error, atol=1e-12)


def test_dial_changes_no_design_that_does_not_use_the_ai():
    off = replace(DIAL, ai_error=None, n_train=100)
    a = hc.simulate(LAND, STARTS, off, 5, designs=H_DESIGNS)
    b = hc.simulate(LAND, STARTS, replace(off, ai_error=0.08), 5, designs=H_DESIGNS)
    for d in H_DESIGNS:
        same = np.array_equal(a.configs[d], b.configs[d])
        assert same == (d in (hc.HUMAN_ONLY, hc.HUMAN_RECHECK)), d


def test_dial_rejects_bad_settings():
    for bad in (dict(ai_error=-0.1), dict(ai_error=0.1, training="own_history")):
        with pytest.raises(ValueError):
            hc.HybridParams(**bad).validate(12)


# ---------------------------------------------------------- reused and batched AIs

def test_ais_reused_across_human_settings_equal_ais_trained_again():
    cache: dict = {}
    base = hc.HybridParams(n_train=120, turb=0.2, periods=45)
    for changes in (dict(sigma_h=0.02), dict(sigma_h=0.10, recheck_r=0.8), dict(budget=3)):
        p = replace(base, **changes)
        a = hc.simulate(LAND, STARTS, p, 5, designs=H_DESIGNS)
        b = hc.simulate(LAND, STARTS, p, 5, designs=H_DESIGNS, ai_cache=cache)
        for d in H_DESIGNS:
            assert np.array_equal(a.performance[d], b.performance[d]), (changes, d)
    with pytest.raises(ValueError):
        hc.simulate(LAND, STARTS, replace(base, n_train=121), 5, ai_cache=cache)


def test_fitting_a_few_firms_at_a_time_changes_nothing(monkeypatch):
    p = hc.HybridParams(ai_order=3, n_train=400, train_noise=0.01)
    rng = np.random.default_rng(0)
    idx = rng.integers(4096, size=(6, 400))
    y = LAND.fitness_table[idx] + 0.01 * rng.standard_normal(idx.shape)
    whole = hc.fit_ai(idx, y, 12, p)
    monkeypatch.setattr(hc, "FIT_BATCH", 2 * 400 * 298)
    parts = hc.fit_ai(idx, y, 12, p)
    assert np.array_equal(whole[0], parts[0]) and np.array_equal(whole[1], parts[1])


# ------------------------------------------------------------------ Part C

def test_heavy_tailed_errors_keep_the_sd_and_the_order():
    z = np.random.default_rng(1).standard_normal(400_000)
    t = heavy_tailed(z)
    assert np.array_equal(np.argsort(z), np.argsort(t))
    assert heavy_tailed(np.array([0.0]))[0] == 0 and np.isfinite(heavy_tailed(np.array([-9., 9.]))).all()
    # the sd of a t(3) sample converges slowly, so check quantiles against scipy and the exact sd
    from scipy import stats
    for q in (0.6, 0.9, 0.99):
        assert np.quantile(t, q) == pytest.approx(stats.t.ppf(q, 3) / np.sqrt(3), rel=0.03)
    assert stats.t(3, scale=1 / np.sqrt(3)).std() == pytest.approx(1.0)
    assert (np.abs(t) > 4).mean() > 20 * (np.abs(z) > 4).mean()


def small_run(n=12, structure="random", k=4, **params):
    seqs = landscape_streams(3, structure, k, 4)
    lands, starts = build_landscapes(seqs, n, k, structure, 5)
    fresh, _ = val.c_designs()
    return simulate(lands, starts, fresh, NoiseParams(sigma=0.05, turb=0.2, **params),
                    [s[2] for s in seqs])


def test_error_kinds_differ_only_when_there_is_noise():
    normal, t3 = small_run(), small_run(errors="t3")
    assert not np.array_equal(normal.performance["C4"], t3.performance["C4"])
    with pytest.raises(ValueError):
        small_run(errors="cauchy")


@pytest.mark.parametrize("structure,k,crossing", [("block", 2, 0), ("block", 4, 0), ("block", 6, 2),
                                                  ("random", 4, None)])
def test_the_larger_firm(structure, k, crossing):
    seqs = landscape_streams(3, structure, k, 2)
    lands, _ = build_landscapes(seqs, 15, k, structure, 2)
    units = make_units(15)
    env = ArchEnvironments(lands, 2, units)
    env.redraw([1], [7], [np.random.default_rng(0).random(2 ** (k + 1))])
    np.testing.assert_allclose(env.share.sum(axis=2), env.fitness, atol=1e-12)
    if crossing is not None:
        outside = (lands[0].dependencies // 5 != (np.arange(15) // 5)[:, None]).sum(axis=1)
        assert (outside == crossing).all()
    run = small_run(15, structure, k, unit_attention=5)
    assert all(v.max() <= 1 + 1e-12 for v in run.performance.values())


# ----------------------------------------------------------------- the runs

def test_tasks_are_complete_and_named_apart():
    counts = {"A": 106 * 5 * 3, "B1": 2 * 40 * 3, "B2": 2 * 40 * 2 * 3, "BE": 2 * 11 * 3 * 5,
              "C": 2 * 2 * 3 * (5 * 8 + 40)}
    for part, n in counts.items():
        tasks = val.part_tasks(part)
        assert len(tasks) == len(set(tasks)) == n
        assert len({val.task_path(part, t) for t in tasks}) == n
    assert set(val.SEEDS) == {12009, 12010} and val.MAX_WORKERS == 8


def test_prediction_errors_on_the_dial_recover_s():
    params = replace(val.error_ai_params("dial 0.03"), turb=0.3)
    run = hc.simulate(LAND, STARTS, params, 5, designs=val.ERROR_PATHS, trace=True)
    e = dict(zip(val.ERROR_COLUMNS, val.prediction_errors(run, "ai_only", params)))
    assert np.sqrt(e["near_mse"]) == pytest.approx(0.03, rel=0.05)
    assert np.sqrt(e["near_var"]) == pytest.approx(0.03, rel=0.05)
    assert e["proposal_mean"] > 0.03                    # it picks options it overrates
