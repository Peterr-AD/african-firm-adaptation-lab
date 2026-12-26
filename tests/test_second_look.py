"""The second look: tests (plan Amendment 5, 14.10), written before any run."""

import hashlib
from dataclasses import replace

import numpy as np
import pytest

from src.simulation.hybrid_coupling import (
    ADVISORY_RECHECK, AI_ADVISORY, HUMAN_ONLY, HUMAN_RECHECK, DESIGNS_WITH_SUPPLY, DESIGNS_WITH_RECHECK,
    HybridParams)
from src.simulation.hybrid_coupling import simulate as hybrid_simulate
from src.simulation.decision_rights_experiments import MID
from src.simulation.nk_landscape import NKLandscape
from src.simulation.noisy_architectures import (
    ArchEnvironments, Draws, NoiseParams, State, build_landscapes, central_recheck,
    central_step, centralized, decentral_recheck, decentralized, landscape_streams,
    make_units, modular, second_error, simulate, unit_choices)
from src.simulation.who_searches_experiments import designs_a, designs_bcd

N = 12
RHO = 1 / np.sqrt(3)


def _cell(structure="random", k=4, n_land=3, n_starts=20, seed=10):
    seqs = landscape_streams(seed, structure, k, n_land)
    lands, starts = build_landscapes(seqs, N, k, structure, n_starts)
    return lands, starts, [s[2] for s in seqs]


def _draws(rng, n_firms, z_recheck=None):
    return Draws(np.argsort(rng.random((n_firms, N)), axis=1), rng.standard_normal((n_firms, N)),
                 rng.standard_normal((n_firms, 7)), rng.random((n_firms, 7)),
                 rng.standard_normal((n_firms, 3)) if z_recheck is None else z_recheck)


# 1. attention ----------------------------------------------------------------

@pytest.mark.parametrize("a", [2, 4, 12])
def test_cr_never_uses_more_than_a_looks(a):
    lands, starts, firm = _cell()
    run = simulate(lands, starts, [central_recheck(a), centralized(a)],
                   NoiseParams(sigma=0.08, turb=0.05, move_cost=0.002), firm, keep=True)
    looks = run.looks[f"CR{a}"]
    assert looks.max() <= a and looks.min() >= a - 1
    assert (looks == a).any() and (looks == a - 1).any()      # the recheck is not always used
    assert (run.unit_looks[f"CR{a}"] == 0).all()
    assert np.isclose(run.mean_head_looks[f"C{a}"], a).all()
    np.testing.assert_allclose(run.mean_head_looks[f"CR{a}"], looks.mean(axis=1))


def test_dr_never_uses_more_than_five_looks_per_unit():
    landscape = NKLandscape(N, 4, "random", seed=4)
    env = ArchEnvironments([landscape], 3000, make_units(N))
    rng = np.random.default_rng(2)
    current = rng.integers(2 ** N, size=3000)
    allowed = rng.random((3000, 3)) < 0.8
    p = NoiseParams(sigma=0.08)
    masks, looks = unit_choices(env, current, _draws(rng, 3000), 1.0, p, allowed, recheck=True)
    _, looks_d = unit_choices(env, current, _draws(np.random.default_rng(2), 3000), 1.0, p,
                              allowed)
    assert (looks <= 5 * allowed.sum(axis=1)).all()
    assert (looks >= 4 * allowed.sum(axis=1)).all()
    assert (looks_d == 4 * allowed.sum(axis=1)).all()
    assert (masks[~allowed] == 0).all()
    lands, starts, firm = _cell("block", 2)
    run = simulate(lands, starts, [decentral_recheck(1.0), decentralized(1.0)],
                   NoiseParams(sigma=0.08, turb=0.05), firm, keep=True)
    assert run.unit_looks["DR@1"].max() <= 15
    assert (run.unit_looks["D@1"] == 12).all()
    assert (run.looks["DR@1"] == 0).all()


# 2. no noise: a second look never rejects -----------------------------------

@pytest.mark.parametrize("structure,k", [("random", 4), ("block", 2), ("block", 6)])
def test_zero_noise_dr_equals_d_and_cr_equals_c_minus_one(structure, k):
    lands, starts, firm = _cell(structure, k)
    designs = [decentralized(1.0), decentral_recheck(1.0), centralized(5), central_recheck(6)]
    run = simulate(lands, starts, designs, NoiseParams(sigma=0.0, turb=0.1, move_cost=0.003),
                   firm, keep=True)
    assert np.array_equal(run.configs["DR@1"], run.configs["D@1"])
    assert np.array_equal(run.performance["DR@1"], run.performance["D@1"])
    assert np.array_equal(run.configs["CR6"], run.configs["C5"])


# 3. r = 1 repeats the first look ---------------------------------------------

@pytest.mark.parametrize("a", [2, 6, 12])
def test_r_one_gives_the_one_look_decision(a):
    lands, starts, firm = _cell("block", 4)
    p = NoiseParams(sigma=0.1, turb=0.05, move_cost=0.004, recheck_r=1.0)
    designs = [central_recheck(a), centralized(a - 1), decentral_recheck(RHO), decentralized(RHO)]
    run = simulate(lands, starts, designs, p, firm, keep=True)
    assert np.array_equal(run.configs[f"CR{a}"], run.configs[f"C{a - 1}"])
    assert np.array_equal(run.performance[f"CR{a}"], run.performance[f"C{a - 1}"])
    assert np.array_equal(run.configs["DR@0.577"], run.configs["D@0.577"])
    # and with r < 1 the recheck does change decisions
    run0 = simulate(lands, starts, designs, replace(p, recheck_r=0.5), firm, keep=True)
    assert not np.array_equal(run0.configs[f"CR{a}"], run0.configs[f"C{a - 1}"])
    assert not np.array_equal(run0.configs["DR@0.577"], run0.configs["D@0.577"])


def test_r_one_recheck_designs_equal_their_one_look_versions():
    landscape = NKLandscape(N, 4, "random", seed=9)
    starts = np.random.default_rng(3).integers(2 ** N, size=10)
    hp = replace(MID, budget=4, move_cost=0.005, recheck_r=1.0, periods=30)
    rec = hybrid_simulate(landscape, starts, hp, 21, designs=(HUMAN_RECHECK, ADVISORY_RECHECK))
    one = hybrid_simulate(landscape, starts, replace(hp, budget=3), 21,
                          designs=(HUMAN_ONLY, AI_ADVISORY))
    assert np.array_equal(rec.configs[HUMAN_RECHECK], one.configs[HUMAN_ONLY])
    assert np.array_equal(rec.configs[ADVISORY_RECHECK], one.configs[AI_ADVISORY])


# 4. the measured correlation matches r ---------------------------------------

@pytest.mark.parametrize("r", [0.0, 0.5, 0.8, 0.95])
def test_second_error_has_correlation_r_and_unit_sd(r):
    rng = np.random.default_rng(int(r * 100))
    first, fresh = rng.standard_normal((2, 200_000))
    second = second_error(first, fresh, r)
    assert abs(np.corrcoef(first, second)[0, 1] - r) < 0.006
    assert abs(second.std() - 1) < 0.006


@pytest.mark.parametrize("r", [0.0, 0.5, 0.8])
def test_models_use_the_stated_second_error(r):
    """Recover the second look's error from the decisions: with crafted draws
    the step's second look must use r x first + sqrt(1 - r^2) x fresh."""
    landscape = NKLandscape(N, 2, "random", seed=6)
    n_firms, sigma = 4000, 0.05
    env = ArchEnvironments([landscape], n_firms, make_units(N))
    rng = np.random.default_rng(7)
    current = rng.integers(2 ** N, size=n_firms)
    draws = _draws(rng, n_firms)
    p = NoiseParams(sigma=sigma, recheck_r=r)
    rows = np.arange(n_firms)
    a = 6
    s = State(current.copy(), np.full(n_firms, -99), np.full((n_firms, 3), -99))
    new, looks = central_step(env, s, draws, central_recheck(a), p, 1)
    # rebuild the first look and the expected second look
    flips = np.sort(draws.flip_order[:, :a - 1], axis=1)
    options = current[:, None] ^ (1 << flips)
    seen = env.fitness[rows[:, None], options] + sigma * draws.z[:, :a - 1]
    best = seen.argmax(axis=1)
    cur = env.fitness[rows, current]
    gain1 = seen[rows, best] > cur
    z2 = r * draws.z[rows, best] + np.sqrt(1 - r * r) * draws.z[:, a - 1]
    gain2 = env.fitness[rows, options[rows, best]] + sigma * z2 > cur
    assert np.array_equal(new != current, gain1 & gain2)
    assert np.array_equal(looks, a - 1 + gain1)
    # the errors actually used have correlation r across firms that rechecked
    e1, e2 = draws.z[rows, best][gain1], z2[gain1]
    if r > 0:
        assert abs(np.corrcoef(e1, e2)[0, 1] - r) < 0.08
    # units: an extreme fresh normal decides when r = 0
    for sign, moves in ((-50.0, False), (50.0, True)):
        d2 = _draws(np.random.default_rng(8), n_firms, z_recheck=np.full((n_firms, 3), sign))
        allowed = np.ones((n_firms, 3), dtype=bool)
        m_d, _ = unit_choices(env, current, d2, 1.0, NoiseParams(sigma=sigma), allowed)
        m_r, _ = unit_choices(env, current, d2, 1.0, NoiseParams(sigma=sigma, recheck_r=0.0),
                              allowed, recheck=True)
        if moves:
            assert np.array_equal(m_r, m_d)
        else:
            assert (m_r == 0).all() and (m_d != 0).any()


# 5. the human-AI recheck designs respect the budget ---------------------------

@pytest.mark.parametrize("budget", [2, 3, 5])
def test_recheck_designs_respect_budget(budget):
    landscape = NKLandscape(N, 4, "random", seed=11)
    starts = np.random.default_rng(1).integers(2 ** N, size=12)
    hp = replace(MID, budget=budget, move_cost=0.004, periods=30)
    run = hybrid_simulate(landscape, starts, hp, 5, designs=(HUMAN_RECHECK, ADVISORY_RECHECK))
    for d in (HUMAN_RECHECK, ADVISORY_RECHECK):
        assert run.looks[d].max() <= budget
        assert run.looks[d].min() >= budget - 1
        assert (run.looks[d] == budget).any()
        assert np.bitwise_count(run.configs[d][:, 1:] ^ run.configs[d][:, :-1]).max() <= 3
    assert not run.proposals[HUMAN_RECHECK].any()
    assert run.proposals[ADVISORY_RECHECK].any()


def test_recheck_designs_need_budget_two():
    landscape = NKLandscape(N, 2, "random", seed=1)
    with pytest.raises(ValueError):
        hybrid_simulate(landscape, [0, 1], replace(MID, budget=1, periods=5), 1,
                        designs=(HUMAN_RECHECK,))


def test_recheck_designs_alone_equal_joint():
    landscape = NKLandscape(N, 6, "random", seed=13)
    starts = np.arange(8) * 300
    hp = replace(MID, move_cost=0.003, recheck_r=0.8, periods=25)
    joint = hybrid_simulate(landscape, starts, hp, 4, designs=DESIGNS_WITH_RECHECK)
    for d in (HUMAN_RECHECK, ADVISORY_RECHECK):
        alone = hybrid_simulate(landscape, starts, hp, 4, designs=(d,))
        assert np.array_equal(alone.configs[d], joint.configs[d])


# 6. existing designs are unchanged on an old seed -------------------------------

# Fingerprints recorded after Amendment 5 was stored and before any code
# change for the second look: every design's
# configurations (sha256 prefix), summed performance and head-office looks.
ARCH_REFERENCE = {
    "A_random4": ("random", 4, dict(sigma=0.05, turb=0.05), "a",
                  ("8230892bb0c709b0", 23267.616011549206, 47067)),
    "A_block2": ("block", 2, dict(sigma=0.10, turb=0.05), "a",
                 ("7e9c8c350377b918", 25405.769247975204, 43108)),
    "delay_cost_att": ("random", 6, dict(sigma=0.05, turb=0.1, delay=1, move_cost=0.01,
                                         unit_attention=2), "bcd",
                       ("68b6a4ab19195f74", 8417.599657535195, 12481)),
    "shock": ("block", 6, dict(sigma=0.02, turb=0.0, periods=100, shock_after=50), "bcd",
              ("ae4f803857f30845", 16168.918046690455, 29522)),
}


@pytest.mark.parametrize("case", list(ARCH_REFERENCE))
def test_who_searches_designs_unchanged(case):
    structure, k, kw, which, (digest, perf, looks) = ARCH_REFERENCE[case]
    seqs = landscape_streams(9109, structure, k, 3)
    lands, starts = build_landscapes(seqs, N, k, structure, 5)
    designs = designs_a() if which == "a" else designs_bcd()
    # run beside the new designs: they must not disturb the old ones
    extra = [central_recheck(6), decentral_recheck(RHO), modular(1, 1.0, cap=4)]
    run = simulate(lands, starts, designs + extra, NoiseParams(**kw, recheck_r=0.0),
                   [s[2] for s in seqs], shock_seqs=[s[3] for s in seqs], keep=True)
    names = [d.name for d in designs]
    got = hashlib.sha256(b"".join(run.configs[n].tobytes() for n in names)).hexdigest()[:16]
    assert got == digest
    assert float(sum(run.performance[n].sum() for n in names)) == perf
    assert int(sum(run.looks[n].sum() for n in names)) == looks


HYBRID_REFERENCE = {
    ("mid_cost", 2): (dict(move_cost=0.01), ("7356caacc64b6108", 99.66120411175044, 17378)),
    ("mid_cost", 6): (dict(move_cost=0.01), ("82425678d6e4a7fc", 89.07293889140189, 18538)),
    ("b2_noisy", 2): (dict(budget=2, sigma_h=0.1, train_noise=0.08, move_cost=0.005),
                      ("69bb88826d568d1e", 97.50495333742506, 8917)),
    ("b2_noisy", 6): (dict(budget=2, sigma_h=0.1, train_noise=0.08, move_cost=0.005),
                      ("828a817093dfdbed", 84.05299996685042, 9105)),
    ("b6_turb", 2): (dict(budget=6, turb=0.3), ("ee8edd2c59bea962", 99.45009567379819, 26989)),
    ("b6_turb", 6): (dict(budget=6, turb=0.3), ("a41f3afc206ed4e7", 91.03357736984233, 28720)),
}


@pytest.mark.parametrize("case", list(HYBRID_REFERENCE))
def test_human_ai_designs_unchanged(case):
    kw, (digest, level, looks) = HYBRID_REFERENCE[case]
    run = hybrid_simulate(NKLandscape(N, case[1], seed=12), np.arange(10) * 409,
                          replace(MID, **kw), seed=31, designs=DESIGNS_WITH_RECHECK)
    got = hashlib.sha256(b"".join(run.configs[d].tobytes() for d in DESIGNS_WITH_SUPPLY)).hexdigest()
    assert got[:16] == digest
    assert float(sum(run.level(d, 21).sum() for d in DESIGNS_WITH_SUPPLY)) == level
    assert int(sum(run.looks[d].sum() for d in DESIGNS_WITH_SUPPLY)) == looks


# 7. CR(A) is human_recheck with B = A -------------------------------------------

@pytest.mark.parametrize("budget,sigma,turb,cost,r", [(4, 0.07, 0.15, 0.0, 0.0),
                                                      (2, 0.1, 0.3, 0.0, 0.5),
                                                      (6, 0.03, 0.05, 0.01, 0.0),
                                                      (12, 0.05, 0.0, 0.004, 0.8)])
def test_cr_matches_human_recheck(budget, sigma, turb, cost, r):
    landscape = NKLandscape(N, 4, "random", seed=10)
    starts = np.random.default_rng(5).integers(2 ** N, size=20)
    hp = HybridParams(sigma_h=sigma, budget=budget, turb=turb, move_cost=cost, periods=30,
                      n_train=60, tune_ridge=False, recheck_r=r)
    ref = hybrid_simulate(landscape, starts, hp, np.random.SeedSequence(77),
                          designs=(HUMAN_RECHECK,))
    run = simulate([landscape], starts[None], [central_recheck(budget)],
                   NoiseParams(sigma=sigma, turb=turb, move_cost=cost, periods=30, recheck_r=r),
                   [np.random.SeedSequence(77)], keep=True)
    name = f"CR{budget}"
    assert np.array_equal(run.configs[name], ref.configs[HUMAN_RECHECK])
    assert np.array_equal(run.performance[name], ref.performance[HUMAN_RECHECK])
    assert np.array_equal(run.looks[name], ref.looks[HUMAN_RECHECK])


# reproducibility, validation ------------------------------------------------------

def test_same_seed_same_results_and_alone_equals_joint():
    lands, starts, firm = _cell("block", 4)
    designs = [centralized(12), central_recheck(12), central_recheck(4), decentralized(RHO),
               decentral_recheck(RHO), modular(1, RHO, cap=4)]
    p = NoiseParams(sigma=0.05, turb=0.05, recheck_r=0.5)
    a = simulate(lands, starts, designs, p, firm)
    b = simulate(lands, starts, designs, p, firm)
    for d in designs:
        assert np.array_equal(a.performance[d.name], b.performance[d.name])
    for d in (designs[2], designs[4]):
        alone = simulate(lands, starts, [d], p, firm)
        assert np.array_equal(alone.performance[d.name], a.performance[d.name])
        np.testing.assert_array_equal(alone.mean_unit_looks[d.name], a.mean_unit_looks[d.name])


def test_validation_and_names():
    with pytest.raises(ValueError):
        central_recheck(1)
    with pytest.raises(ValueError):
        NoiseParams(recheck_r=1.2).validate(N, 4)
    assert central_recheck(4).name == "CR4"
    assert decentral_recheck(RHO).name == "DR@0.577"
    assert not central_recheck(4).uses_units and decentral_recheck(1).uses_units
