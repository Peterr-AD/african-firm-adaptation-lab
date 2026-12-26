"""Who searches: tests (plan Amendment 4, 13.4), written before any run."""

import numpy as np
import pytest

from src.simulation.hybrid_coupling import HUMAN_ONLY, HybridParams
from src.simulation.hybrid_coupling import simulate as hybrid_simulate
from src.simulation.nk_landscape import NKLandscape
from src.simulation.noisy_architectures import (
    ArchEnvironments, Draws, NoiseParams, State, build_landscapes, centralized,
    coordinate_step, decentralized, head_seen, landscape_streams, make_units, modular,
    simulate, turn_taking, unit_proposals, unit_seen)
from src.simulation.organization_designs import (
    CENTRALIZED, DECENTRALIZED, MODULAR_TAU1, MODULAR_TAU4, SearchTables, run_design,
    shock_landscape)
from src.simulation.run_experiments import _cell_seed

N = 12
RHO = 1 / np.sqrt(3)


def _architecture_cell(structure, k, n_land=3, n_starts=20, seed=2026):
    """The architecture runs' landscapes, starts and shock sequences (run_design_comparison)."""
    out = []
    for l_seq in _cell_seed(seed, 0, structure, k).spawn(n_land):
        land_seq, start_seq, shock_seq = l_seq.spawn(3)
        landscape = NKLandscape(N, k, structure, seed=land_seq)
        starts = np.random.default_rng(start_seq).integers(2 ** N, size=n_starts)
        out.append((landscape, starts, shock_seq))
    return out


def _random_draws(rng, n_firms, n=N):
    return Draws(np.argsort(rng.random((n_firms, n)), axis=1), rng.standard_normal((n_firms, n)),
                 rng.standard_normal((n_firms, 7)), rng.random((n_firms, 7)))


# 1. zero noise reproduces the architecture runs exactly -----------------------------------

@pytest.mark.parametrize("structure", ["random", "block"])
@pytest.mark.parametrize("k", [0, 2, 4, 6, 8])
def test_zero_noise_reproduces_the_architecture_runs(structure, k):
    first = {"C12": CENTRALIZED, "D@1": DECENTRALIZED, "M4@1": MODULAR_TAU4, "M1@1": MODULAR_TAU1}
    ours = [centralized(12), decentralized(1.0), modular(4, 1.0), modular(1, 1.0)]
    params = NoiseParams(sigma=0.0, turb=0.0, delay=0, periods=100, shock_after=50)
    for li, (landscape, starts, shock_seq) in enumerate(_architecture_cell(structure, k)):
        shocked = shock_landscape(landscape, np.random.default_rng(shock_seq))
        run = simulate([landscape], starts[None], ours, params,
                       firm_seqs=[np.random.SeedSequence(li)], shock_seqs=[shock_seq], keep=True)
        for name, design in first.items():
            ref = run_design(landscape, starts, 100, design, shocked=shocked, shock_after=50)
            assert np.array_equal(run.configs[name], ref.configs), (name, li)
            assert np.array_equal(run.performance[name], ref.performance), (name, li)


def test_zero_noise_rho_has_no_effect():
    (landscape, starts, _), = _architecture_cell("random", 4, n_land=1)
    designs = [decentralized(r) for r in (1.0, 0.4)] + [modular(4, r) for r in (1.0, 0.4)]
    run = simulate([landscape], starts[None], designs, NoiseParams(sigma=0.0, turb=0.05),
                   firm_seqs=[np.random.SeedSequence(5)])
    assert np.array_equal(run.performance["D@1"], run.performance["D@0.4"])
    assert np.array_equal(run.performance["M4@1"], run.performance["M4@0.4"])


# 2. scale ----------------------------------------------------------------

@pytest.mark.parametrize("structure", ["random", "block"])
def test_unit_shares_add_up_to_f(structure):
    landscape = NKLandscape(N, 5, structure, seed=3)
    units = make_units(N)
    env = ArchEnvironments([landscape], 2, units)
    np.testing.assert_allclose(env.share.sum(axis=2), env.fitness, rtol=0, atol=1e-12)
    # the share is SearchTables' unit payoff (a sum of 4) divided by 12
    np.testing.assert_allclose(env.share[0], SearchTables(landscape, units).unit_payoff / N,
                               rtol=0, atol=1e-15)
    # still true after turbulence redraws a table
    rng = np.random.default_rng(0)
    env.redraw([1], [7], rng.random((1, 2 ** 6)))
    np.testing.assert_allclose(env.share.sum(axis=2), env.fitness, rtol=0, atol=1e-12)
    assert env.global_max[1] == env.fitness[1].max()


# 3. noise sd ---------------------------------------------------------------

def test_noise_has_requested_sd():
    landscape = NKLandscape(N, 4, "random", seed=4)
    n_firms, sigma = 20000, 0.07
    env = ArchEnvironments([landscape], n_firms, make_units(N))
    rng = np.random.default_rng(1)
    current = rng.integers(2 ** N, size=n_firms)
    draws = _random_draws(rng, n_firms)
    rows = np.arange(n_firms)
    # head office: F + sigma z, with the i-th normal on the i-th option
    options, seen = head_seen(env, current, draws, 6, sigma)
    err = seen - env.fitness[rows[:, None], options]
    np.testing.assert_allclose(err, sigma * draws.z[:, :6], atol=1e-14)
    assert abs(err.std() / sigma - 1) < 0.02
    # unit: share + rho sigma z, on the share scale (not the sum of four)
    seen_u = unit_seen(env, current, draws, RHO * sigma)
    true_u = unit_seen(env, current, draws, 0.0)
    err_u = seen_u - true_u
    np.testing.assert_allclose(err_u, RHO * sigma * draws.z[:, make_units(N)], atol=1e-14)
    assert abs(err_u.std() / (RHO * sigma) - 1) < 0.02
    # the true part is the share: the change in a unit's share is 1/12 of the
    # change in the sum of its contributions
    payoff = SearchTables(landscape, make_units(N)).unit_payoff
    flipped = current[:, None, None] ^ (1 << make_units(N))[None]
    np.testing.assert_allclose(true_u, payoff[flipped, np.arange(3)[None, :, None]] / N,
                               atol=1e-15)


# 4. head-office options -------------------------------------------------

@pytest.mark.parametrize("a", [1, 2, 4, 6, 12])
def test_head_options_distinct_and_at_most_a(a):
    landscape = NKLandscape(N, 2, "random", seed=5)
    env = ArchEnvironments([landscape], 500, make_units(N))
    rng = np.random.default_rng(a)
    current = rng.integers(2 ** N, size=500)
    options, _ = head_seen(env, current, _random_draws(rng, 500), a, 0.05)
    assert options.shape == (500, a)
    moves = options ^ current[:, None]
    assert (np.bitwise_count(moves) == 1).all()
    assert all(len(set(r)) == a for r in moves)
    # in a run: at most a looks and at most one flip per period
    run = simulate([landscape], current[None, :20], [centralized(a)],
                   NoiseParams(sigma=0.05, turb=0.05), [np.random.SeedSequence(a)], keep=True)
    name = f"C{a}"
    assert run.looks[name].max() <= a
    assert np.bitwise_count(run.configs[name][:, 1:] ^ run.configs[name][:, :-1]).max() <= 1


# 5. delay ----------------------------------------------------------------

def _change_periods(configs, mask):
    changed = ((configs[:, 1:] ^ configs[:, :-1]) & mask) != 0      # (F, T), period t = col + 1
    return changed


@pytest.mark.parametrize("d", [1, 3])
def test_delay_no_actor_moves_twice_within_d(d):
    lands = [NKLandscape(N, 4, s, seed=6) for s in ("random", "block")]
    starts = np.random.default_rng(0).integers(2 ** N, size=(2, 20))
    designs = [centralized(12), centralized(4), decentralized(1.0), turn_taking(1.0),
               modular(4, RHO), modular(1, 1.0), modular(4, 1.0, cap=2)]
    run = simulate(lands, starts, designs, NoiseParams(sigma=0.05, turb=0.05, delay=d),
                   [np.random.SeedSequence(i) for i in range(2)], keep=True)
    unit_masks = [sum(1 << j for j in u) for u in make_units(N)]

    def gaps_ok(changed):
        for row in changed:
            t = np.flatnonzero(row)
            if len(t) > 1 and np.diff(t).min() <= d:
                return False
        return True

    for design in designs:
        c = run.configs[design.name]
        # every unit is an actor in every design (in the centralized firm a
        # unit's decisions change only through head office, which is stricter)
        for m in unit_masks:
            assert gaps_ok(_change_periods(c, m)), design.name
        if design.kind == "centralized" or (design.kind == "modular" and design.tau == 1):
            assert gaps_ok(_change_periods(c, (1 << N) - 1)), design.name
    # and a delay really bites: the firm moves less often
    base = simulate(lands, starts, designs[:1], NoiseParams(sigma=0.05, turb=0.05),
                    [np.random.SeedSequence(i) for i in range(2)], keep=True)
    moves = lambda r: (r.configs["C12"][:, 1:] != r.configs["C12"][:, :-1]).sum()  # noqa: E731
    assert moves(run) < moves(base)


# 6. turn-taking ------------------------------------------------------------

def test_turn_taking_one_unit_per_period_in_rotation():
    lands = [NKLandscape(N, 6, "random", seed=7)]
    starts = np.random.default_rng(1).integers(2 ** N, size=(1, 50))
    run = simulate(lands, starts, [turn_taking(1.0), decentralized(1.0)],
                   NoiseParams(sigma=0.05, turb=0.05), [np.random.SeedSequence(3)], keep=True)
    c = run.configs["TT@1"]
    units = make_units(N)
    changed = np.stack([_change_periods(c, sum(1 << j for j in u)) for u in units])  # (U, F, T)
    assert changed.sum(axis=0).max() <= 1
    for t in range(1, 61):
        others = [u for u in range(3) if u != (t - 1) % 3]
        assert not changed[others, :, t - 1].any()
    # decentralized does move several units at once
    cd = run.configs["D@1"]
    changed_d = np.stack([_change_periods(cd, sum(1 << j for j in u)) for u in units])
    assert changed_d.sum(axis=0).max() > 1


# 7. capped modular head office ---------------------------------------------

@pytest.mark.parametrize("cap", [1, 2, 4, 6])
def test_capped_modular_respects_attention(cap):
    lands = [NKLandscape(N, 4, "random", seed=8)]
    starts = np.random.default_rng(2).integers(2 ** N, size=(1, 40))
    design = modular(4, 1.0, cap=cap)
    run = simulate(lands, starts, [design, modular(4, 1.0)],
                   NoiseParams(sigma=0.05, turb=0.05), [np.random.SeedSequence(4)], keep=True)
    assert run.looks[design.name].max() <= cap
    assert run.looks["M4@1"].max() <= 7
    assert run.looks["M4@1"].max() > cap or cap >= 6


def test_capped_modular_looks_at_full_set_first():
    landscape = NKLandscape(N, 2, "random", seed=9)
    n_firms = 400
    env = ArchEnvironments([landscape], n_firms, make_units(N))
    rng = np.random.default_rng(3)
    current = rng.integers(2 ** N, size=n_firms)
    draws = _random_draws(rng, n_firms)
    p = NoiseParams(sigma=0.0)
    proposals = unit_proposals(env, current, draws, 1.0, p, np.ones((n_firms, 3), dtype=bool))
    s = State(current.copy(), np.full(n_firms, -99), np.full((n_firms, 3), -99))
    new, looks = coordinate_step(env, s, draws, modular(4, 1.0, cap=1), p, 4)
    full = current ^ proposals.sum(axis=1)
    assert np.all((new == current) | (new == full))
    assert np.array_equal(looks, (proposals != 0).any(axis=1).astype(int))
    # with every look allowed and no noise, the capped and full versions agree
    s2 = State(current.copy(), np.full(n_firms, -99), np.full((n_firms, 3), -99))
    s3 = State(current.copy(), np.full(n_firms, -99), np.full((n_firms, 3), -99))
    assert np.array_equal(coordinate_step(env, s2, draws, modular(4, 1.0, cap=7), p, 4)[0],
                          coordinate_step(env, s3, draws, modular(4, 1.0), p, 4)[0])


# 8. centralized with A = B is human_only -----------------------------------

@pytest.mark.parametrize("budget,sigma,turb,cost", [(4, 0.07, 0.15, 0.0), (2, 0.1, 0.3, 0.0),
                                                    (6, 0.03, 0.05, 0.01), (12, 0.0, 0.0, 0.0)])
def test_centralized_matches_human_only(budget, sigma, turb, cost):
    landscape = NKLandscape(N, 4, "random", seed=10)
    starts = np.random.default_rng(5).integers(2 ** N, size=20)
    hp = HybridParams(sigma_h=sigma, budget=budget, turb=turb, move_cost=cost, periods=30,
                      n_train=60, tune_ridge=False)
    ref = hybrid_simulate(landscape, starts, hp, np.random.SeedSequence(77), designs=(HUMAN_ONLY,))
    run = simulate([landscape], starts[None], [centralized(budget)],
                   NoiseParams(sigma=sigma, turb=turb, move_cost=cost, periods=30),
                   [np.random.SeedSequence(77)], keep=True)
    name = f"C{budget}"
    assert np.array_equal(run.configs[name], ref.configs[HUMAN_ONLY])
    assert np.array_equal(run.performance[name], ref.performance[HUMAN_ONLY])


# 9. reproducibility and pairing ---------------------------------------------

def test_same_seed_same_results_and_alone_equals_joint():
    seqs = landscape_streams(9109, "block", 4, 3)
    lands, starts = build_landscapes(seqs, N, 4, "block", 20)
    firm = [s[2] for s in seqs]
    designs = [centralized(12), centralized(4), decentralized(RHO), modular(4, RHO),
               modular(4, RHO, cap=4), modular(1, RHO), turn_taking(RHO)]
    p = NoiseParams(sigma=0.05, turb=0.05, delay=1)
    a = simulate(lands, starts, designs, p, firm)
    b = simulate(lands, starts, designs, p, firm)
    for d in designs:
        assert np.array_equal(a.performance[d.name], b.performance[d.name])
    alone = simulate(lands, starts, [designs[3]], p, firm)
    assert np.array_equal(alone.performance["M4@0.577"], a.performance["M4@0.577"])
    # a batch of landscapes gives what each landscape gives alone
    single = simulate(lands[1:2], starts[1:2], designs, p, firm[1:2])
    for d in designs:
        assert np.array_equal(single.performance[d.name], a.performance[d.name][20:40])


def test_landscape_streams_are_fresh():
    """Rebuilding the streams gives the same landscapes and starts."""
    a = build_landscapes(landscape_streams(9110, "random", 2, 4), N, 2, "random", 20)
    b = build_landscapes(landscape_streams(9110, "random", 2, 4), N, 2, "random", 20)
    assert np.array_equal(a[1], b[1])
    assert all(np.array_equal(x.fitness_table, y.fitness_table) for x, y in zip(a[0], b[0]))


def test_noise_lowers_centralized_level_and_move_cost_is_charged():
    seqs = landscape_streams(1, "random", 4, 4)
    lands, starts = build_landscapes(seqs, N, 4, "random", 20)
    firm = [s[2] for s in seqs]
    clean = simulate(lands, starts, [centralized(12)], NoiseParams(sigma=0.0, turb=0.05), firm)
    noisy = simulate(lands, starts, [centralized(12)], NoiseParams(sigma=0.15, turb=0.05), firm)
    assert noisy.level("C12", 21).mean() < clean.level("C12", 21).mean()
    huge = simulate(lands, starts, [centralized(12), decentralized(1.0), modular(4, 1.0)],
                    NoiseParams(sigma=0.05, move_cost=1.0), firm, keep=True)
    for name, c in huge.configs.items():
        assert (c == c[:, :1]).all(), name


def test_unit_attention_limits_unit_options():
    landscape = NKLandscape(N, 2, "block", seed=11)
    n_firms = 300
    env = ArchEnvironments([landscape], n_firms, make_units(N))
    rng = np.random.default_rng(6)
    current = rng.integers(2 ** N, size=n_firms)
    draws = _random_draws(rng, n_firms)
    p = NoiseParams(sigma=0.0, unit_attention=2)
    proposals = unit_proposals(env, current, draws, 1.0, p, np.ones((n_firms, 3), dtype=bool))
    position = np.argsort(draws.flip_order, axis=1)
    for f in range(n_firms):
        for u, members in enumerate(make_units(N)):
            if proposals[f, u]:
                j = int(np.log2(proposals[f, u]))
                ranks = np.argsort(np.argsort(position[f, members]))
                assert ranks[list(members).index(j)] < 2


# analysis helpers ---------------------------------------------------------

def test_crossover_interpolates_in_rho():
    from src.simulation.who_searches_analysis import crossover
    labels = ("1", "0.8", "0.577", "0.4")
    text, value = crossover(dict(zip(labels, (-0.02, 0.02, 0.05, 0.08))))
    assert value == pytest.approx(0.9) and text == "0.90"
    assert crossover(dict(zip(labels, (0.01, 0.02, 0.03, 0.04))))[0] == "localized at all rho"
    assert crossover(dict(zip(labels, (-0.04, -0.03, -0.02, -0.01))))[0] == "none in range"
    # between 0.8 and 1/sqrt(3)
    v = crossover(dict(zip(labels, (-0.03, -0.01, 0.01, 0.02))))[1]
    assert v == pytest.approx(0.8 + (1 / np.sqrt(3) - 0.8) * 0.5)


def test_shock_metrics_recovery_and_never():
    from src.simulation.who_searches_analysis import shock_metrics
    curves = np.full((3, 101), 0.9)
    curves[:, 51:] = 0.5                  # nobody back by default
    curves[0, 53:] = 0.9                  # back in the third period after the shock
    curves[1, 51:] = 0.86                 # 0.86 >= 0.95 * 0.9: back at once
    m = shock_metrics(curves)
    assert list(m["recovery"]) == [3, 1, 51]
    assert list(m["never"]) == [0, 0, 1]
    assert m["drop"][2] == pytest.approx(0.4) and m["post"][2] == pytest.approx(0.5)
