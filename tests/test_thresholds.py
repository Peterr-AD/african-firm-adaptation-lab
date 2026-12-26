"""The bar m (plan Amendment 8, 17.8), written before any run. Test 1
(m = 0 reproduces every earlier design) is also the job of the fingerprints in
test_who_searches, test_second_look and test_joint_second_look, which run with the new code."""

from dataclasses import replace

import numpy as np
import pytest

from src.simulation import hybrid_coupling as hc
from src.simulation import noisy_architectures as na
from src.simulation import thresholds_analysis as wa
from src.simulation import thresholds_experiments as wb
from src.simulation.nk_landscape import NKLandscape

LAND = NKLandscape(12, 5, "random", seed=77)
STARTS = np.arange(0, 4096, 500)
BASE = hc.HybridParams(sigma_h=0.08, budget=4, n_train=150, turb=0.2, move_cost=0.006,
                       recheck_r=0.4, periods=45)
ALL = hc.EVERY_DESIGN
WITH_BAR = tuple(d for d in ALL if d != hc.AI_AUTHORITY)
ARCH = [na.centralized(5), na.central_recheck(5), na.decentralized(0.6), na.decentral_recheck(0.6),
        na.modular(1, 0.6), na.modular(4, 0.6), na.modular(1, 0.6, cap=3), na.turn_taking(0.6)]
HUGE = 1e6


def hybrid(designs=ALL, seed=5, bars=None, cache=None, **changes):
    return hc.simulate(LAND, STARTS, replace(BASE, **changes), seed, designs=designs, bars=bars,
                       ai_cache=cache)


def arch(bar=0.0, k=5, **changes):
    seqs = na.landscape_streams(3, "random", k, 3)
    lands, starts = na.build_landscapes(seqs, 12, k, "random", 6)
    p = na.NoiseParams(**{"sigma": 0.08, "turb": 0.2, "move_cost": 0.004, "recheck_r": 0.4, **changes})
    designs = [replace(d, bar=bar) for d in ARCH]
    run = na.simulate(lands, starts, designs, p, [s[2] for s in seqs], keep=True)
    return [run.configs[d.name] for d in designs]


# 1. no bar ---------------------------------------------------------------------

def test_a_bar_of_zero_changes_nothing():
    old, new = hybrid(), hybrid(bar=0.0, bars=(0.0,))
    for d in ALL:
        assert np.array_equal(old.configs[d], new.configs[d]), d
        assert np.array_equal(old.performance[d], new.performance[d]), d
    seqs = na.landscape_streams(3, "random", 5, 3)
    lands, starts = na.build_landscapes(seqs, 12, 5, "random", 6)
    p = na.NoiseParams(sigma=0.08, turb=0.2, move_cost=0.004, recheck_r=0.4)
    plain = na.simulate(lands, starts, ARCH, p, [s[2] for s in seqs], keep=True)
    for d, configs in zip(ARCH, arch(0.0), strict=True):
        assert replace(d, bar=0.0).name == d.name
        assert np.array_equal(plain.configs[d.name], configs)


def test_bars_side_by_side_equal_separate_runs():
    bars = (0.0, 0.5, 2.0)
    cache: dict = {}
    joint, again = hybrid(bars=bars), hybrid(bars=bars, cache=cache)
    n = len(STARTS)
    for b, m in enumerate(bars):
        alone, cached = hybrid(bar=m), hybrid(bar=m, cache=cache)
        for d in ALL:
            block = slice(b * n, (b + 1) * n)
            for run in (joint, again):
                assert np.array_equal(run.performance[d][block], alone.performance[d]), (m, d)
                assert np.array_equal(run.looks[d][block], alone.looks[d]), (m, d)
            assert np.array_equal(cached.performance[d], alone.performance[d]), (m, d)


def test_a_bar_does_change_decisions():
    old, new = hybrid(), hybrid(bar=1.0)
    for d in ALL:
        assert np.array_equal(old.configs[d], new.configs[d]) == (d == hc.AI_AUTHORITY), d
    for before, after in zip(arch(0.0), arch(1.0), strict=True):
        assert not np.array_equal(before, after)


def test_bad_bars_are_refused():
    for bad in (lambda: hybrid(bar=-0.5), lambda: hybrid(bars=(0.0, -1.0)),
                lambda: hybrid(bars=(0.0,), ai_error=0.02), lambda: replace(ARCH[0], bar=-1.0)):
        with pytest.raises(ValueError):
            bad()


# 2. nobody can pass a very large bar ----------------------------------------------

def test_with_a_very_large_bar_nothing_ever_changes():
    run = hybrid(bar=HUGE)
    for d in WITH_BAR:
        assert (run.configs[d] == STARTS[:, None]).all(), d
    for configs in arch(HUGE):
        assert (configs == configs[:, :1]).all()


# 3. no noise, no bar ---------------------------------------------------------------

def test_without_noise_the_bar_has_no_effect():
    old, new = hybrid(sigma_h=0.0), hybrid(sigma_h=0.0, bar=2.0)
    for d in ALL:
        # ai_only judges with the AI's error, which does not vanish with sigma_h (17.2)
        assert np.array_equal(old.configs[d], new.configs[d]) == (d != hc.AI_ONLY), d
    for before, after in zip(arch(0.0, sigma=0.0), arch(2.0, sigma=0.0), strict=True):
        assert np.array_equal(before, after)


# 4. and 5. the rule, rebuilt from the draws -------------------------------------------

def _state(n_firms=4000, seed=7):
    rng = np.random.default_rng(seed)
    fitness = np.repeat(LAND.fitness_table[None], n_firms, axis=0)
    ratings = fitness + 0.03 * rng.standard_normal((1, 4096))
    ai = hc.AIState(ratings, 3, 12, loo_error=np.linspace(0.01, 0.05, n_firms))
    draws = hc.PeriodDraws(np.argsort(rng.random((n_firms, 12)), axis=1),
                           rng.standard_normal((n_firms, 12)), rng.random(n_firms))
    return fitness, ai, draws, rng.integers(4096, size=n_firms)


@pytest.mark.parametrize("design", [hc.HUMAN_ONLY, hc.AI_ADVISORY, hc.HYBRID_VOTING,
                                    hc.HUMAN_RECHECK, hc.ADVISORY_RECHECK, hc.VOTING_RECHECK,
                                    hc.SHORTLIST_ALWAYS, hc.HUMAN_CONTESTATION, hc.AI_ONLY])
def test_every_look_must_pass_the_bar_after_the_cost(design):
    """The cost first, the best option on the net gain, then the bar, look by look."""
    m, cost, sigma, budget, w = 1.0, 0.02, 0.06, 4, 0.3
    p = replace(BASE, bar=m, move_cost=cost, sigma_h=sigma, budget=budget, ai_vote_weight=w)
    fitness, ai, draws, current = _state()
    new, _, _ = hc.design_step(design, current, fitness, ai, draws, p)
    twice = design in hc.SECOND_LOOK_DESIGNS
    looks = budget - 1 if twice else budget
    proposal, has = ai.propose(current, cost=cost)
    if design == hc.SHORTLIST_ALWAYS:
        options = ai.top(current, budget, cost=cost)[0]
    elif design in (hc.HUMAN_ONLY, hc.HUMAN_RECHECK):
        options = hc._own_options(current, draws.flip_order, looks)
    else:
        options = hc._human_options(current, draws, looks, proposal, has)
    needed_alone = {hc.HUMAN_CONTESTATION: sigma / np.sqrt(budget)}
    vote = design in (hc.HYBRID_VOTING, hc.VOTING_RECHECK)
    f = fitness[0]
    first_failed = second_failed = order_matters = 0
    for i in range(0, len(current), 2):
        c = current[i]

        def net(option, error):
            human = f[option] + sigma * error - f[c]
            gain = (1 - w) * human + w * (ai.ratings[i, option] - ai.ratings[i, c]) if vote else human
            return gain, gain - cost * bin(int(option) ^ int(c)).count("1")

        if design in (hc.HUMAN_CONTESTATION, hc.AI_ONLY):
            option = proposal[i]
            flips = bin(int(option) ^ int(c)).count("1")
            if design == hc.AI_ONLY:
                gross, bar = ai.ratings[i, option] - ai.ratings[i, c], m * ai.loo_error[i]
            else:
                gross = f[option] + sigma * draws.noise[i, :budget].mean() - f[c]
                bar = m * needed_alone[design]
            ok = has[i] and gross - cost * flips > bar
            order_matters += bool(has[i] and gross > bar and 0 < gross - cost * flips <= bar)
        else:
            bar = m * sigma * ((1 - w) if vote else 1.0)
            gains = [net(o, draws.noise[i, j]) for j, o in enumerate(options[i])]
            j = int(np.argmax([g[1] for g in gains]))
            option, ok = options[i, j], gains[j][1] > bar
            order_matters += gains[j][0] > bar and 0 < gains[j][1] <= bar
            first_failed += 0 < gains[j][1] <= bar
            if ok and twice:
                r = p.recheck_r
                again = r * draws.noise[i, j] + np.sqrt(1 - r * r) * draws.noise[i, looks]
                second = net(option, again)[1]
                second_failed += 0 < second <= bar
                ok = second > bar
        assert new[i] == (option if ok else c), (design, i)
    assert order_matters > 5                 # bar before cost would have decided otherwise
    if twice:
        assert first_failed > 20 and second_failed > 5


@pytest.mark.parametrize("design", ARCH[:4], ids=lambda d: d.name)
def test_head_office_and_units_apply_the_bar_to_each_look(design):
    m, cost, sigma, rho = 1.0, 0.004, 0.05, 0.6
    design = replace(design, bar=m)
    p = na.NoiseParams(sigma=sigma, move_cost=cost, recheck_r=0.3)
    units = na.make_units(12)
    env = na.ArchEnvironments([LAND], 1500, units)
    rng = np.random.default_rng(4)
    start = rng.integers(4096, size=1500)
    draws = na.Draws(np.argsort(rng.random((1500, 12)), axis=1), rng.standard_normal((1500, 12)),
                     rng.standard_normal((1500, 7)), rng.random((1500, 7)),
                     rng.standard_normal((1500, 3)))
    s = na.State(start.copy(), np.full(1500, -9), np.full((1500, 3), -9))
    new, _ = na.design_step(env, s, draws, design, p, 1)
    twice = "recheck" in design.kind
    second_failed = 0
    for i in range(0, 1500, 3):
        c = int(start[i])
        if design.uses_units:
            groups = [(list(u), [draws.z[i, d] for d in u], draws.z_recheck[i, q],
                       env.share[i, :, q], rho * sigma) for q, u in enumerate(units)]
        else:
            a = design.attention - twice
            flips = sorted(draws.flip_order[i, :a])
            groups = [(flips, draws.z[i, :a], draws.z[i, a], env.fitness[i], sigma)]
        want = c
        for flips, z, fresh, value, sd in groups:
            gains = [value[c ^ (1 << int(d))] + sd * e - value[c] - cost for d, e in zip(flips, z)]
            j = int(np.argmax(gains))
            option = c ^ (1 << int(flips[j]))
            ok = gains[j] > m * sd
            if ok and twice:
                second = value[option] + sd * (0.3 * z[j] + np.sqrt(1 - 0.09) * fresh) - value[c] - cost
                second_failed += 0 < second <= m * sd
                ok = second > m * sd
            want ^= (1 << int(flips[j])) if ok else 0
        assert new[i] == want, i
    assert not twice or second_failed > 5


def test_units_and_head_office_both_have_a_bar_in_the_modular_firm():
    """A proposal that passes the unit's bar still has to pass head office's."""
    design = replace(na.modular(1, 0.6), bar=1.0)
    units = na.make_units(12)
    env = na.ArchEnvironments([LAND], 2000, units)
    rng = np.random.default_rng(4)
    start = rng.integers(4096, size=2000)
    draws = na.Draws(np.argsort(rng.random((2000, 12)), axis=1), rng.standard_normal((2000, 12)),
                     rng.standard_normal((2000, 7)), rng.random((2000, 7)))
    p = na.NoiseParams(sigma=0.05, move_cost=0.004)
    allowed = np.ones((2000, 3), dtype=bool)
    proposals, _ = na.unit_choices(env, start, draws, 0.6, p, allowed, bar=1.0)
    s = na.State(start.copy(), np.full(2000, -9), np.full((2000, 3), -9))
    new, _ = na.design_step(env, s, draws, design, p, 1)
    for i in range(0, 2000, 4):
        best, want = 0.05, start[i]                                     # the bar: 1 x sigma
        for q in range(7):
            members = [u for u in range(3) if (q + 1) >> u & 1]
            if all(proposals[i, u] for u in members):
                option = start[i] ^ sum(int(proposals[i, u]) for u in members)
                seen = env.fitness[i, option] + 0.05 * draws.z_combo[i, q] \
                    - 0.004 * len(members) - env.fitness[i, start[i]]
                if seen > best:
                    best, want = seen, option
        assert new[i] == want
    assert (new != start).any() and ((new == start) & (proposals != 0).any(axis=1)).any()


def test_the_leave_one_out_error_is_the_ais_own():
    """It equals refitting without each case, and is close to the error on new cases."""
    rng = np.random.default_rng(2)
    idx = rng.integers(4096, size=(1, 90))
    y = LAND.fitness_table[idx] + 0.03 * rng.standard_normal(idx.shape)
    p = hc.HybridParams(n_train=90, train_noise=0.03)
    ratings, penalty, loo = hc._fit_ai(idx, y, 12, p)
    x = hc.pairwise_features(12)
    errors = []
    for i in range(90):
        keep = np.arange(90) != i
        coef, const = hc.fit_pairwise_ridge(x[idx[:, keep]], y[:, keep], penalty[0])
        errors.append(y[0, i] - (x[idx[0, i]] @ coef[0] + const[0]))
    assert loo[0] == pytest.approx(np.sqrt(np.mean(np.square(errors))), rel=1e-8)
    with pytest.raises(ValueError):                  # an AI without one cannot have a bar
        hybrid(designs=(hc.AI_ONLY,), bar=1.0, tune_ridge=False)


# 6. choosing and scoring apart --------------------------------------------------------

def test_no_earlier_part_of_the_project_uses_the_seeds():
    assert wb.SEEDS == (12109, 12110, 12111)
    for path in (wb.ROOT / "src" / "simulation").rglob("*.py"):
        if not path.name.startswith("thresholds"):
            text = path.read_text(encoding="utf-8")
            assert not any(str(s) in text for s in wb.SEEDS), path


def test_the_choosing_seed_never_scores(monkeypatch):
    """Tuned results do not move when the levels of the choosing seed do,
    unless the choice itself does; and the scoring seeds never choose."""
    rng = np.random.default_rng(0)
    data = {s: rng.normal(0.8, 0.01, (3, len(wb.BARS), 50)) for s in wb.SEEDS}
    data[wb.SEED_CHOOSE][0, 3] += 0.1
    data[wb.SEED_CHOOSE][1, 1] += 0.1
    data[wb.SEED_CHOOSE][2] = 0.5                                    # all equal: the smallest bar
    data[wb.SEED_MAIN][:, 5] += 0.1                                  # best on the scoring seed
    monkeypatch.setattr(wb, "load_level", lambda part, seed, *cell: data[seed])
    chosen = wa.choose("P2", "cell")
    assert list(chosen) == [3, 1, 0]
    with pytest.raises(ValueError):
        wa.scored("P2", wb.SEED_CHOOSE, "cell")
    v = wa.versions(wa.scored("P2", wb.SEED_MAIN, "cell"), chosen)
    for d, m in enumerate((3, 1, 0)):
        assert np.array_equal(v["tuned"][d], data[wb.SEED_MAIN][d, m])
        assert np.array_equal(v["none"][d], data[wb.SEED_MAIN][d, 0])
        assert np.array_equal(v["simple"][d], data[wb.SEED_MAIN][d, 2])


# the runs --------------------------------------------------------------------------------

def test_tasks_are_complete_and_named_apart():
    counts = {"P1": 3 * 2 * 3 * 8, "P2": 3 * 2 * 5 * 4 * 8, "P3": 3 * 200 * 5}
    for part, n in counts.items():
        tasks = wb.part_tasks(part)
        assert len(set(tasks)) == n == len({wb.task_path(part, t) for t in tasks})
    assert wb.part_tasks("P3", 800)[:3000] == wb.part_tasks("P3")
    assert wb.MAX_WORKERS == 8 and len(wb.p2_labels()) == len(set(wb.p2_labels())) == 32


def test_tasks_give_what_the_earlier_runners_give(monkeypatch):
    """Without a bar, a task's levels are those of the earlier code."""
    from src.simulation import prediction_tools_first_experiments as tools_first
    from src.simulation import prediction_tools_experiments as tools
    level = wb.task_p2(77, "block", 4, 0.10, 0, 3)["level"]
    seqs = na.landscape_streams(77, "block", 4, 200)[:3]
    lands, starts = na.build_landscapes(seqs, 12, 4, "block", 20)
    designs = [na.centralized(4), na.decentral_recheck(0.8), na.modular(1, 0.4, cap=2)]
    run = na.simulate(lands, starts, designs, na.NoiseParams(sigma=0.10, turb=0.05),
                      [s[2] for s in seqs])
    for d in designs:
        assert np.array_equal(level[wb.p2_labels().index(d.name), 0],
                              run.level(d.name, 21).reshape(3, 20).mean(axis=1))
    first = wb.task_p1(77, "block", 4, 0, 3)["level"]                  # C and CR as in part 2
    for i, a in enumerate(wb.P1_ATTENTION):
        for shift, kind in ((0, "C"), (3, "CR")):
            assert np.array_equal(first[2, 0, i + shift], level[wb.p2_labels().index(f"{kind}{a}")])
    assert not np.array_equal(first[2, 0, 3:], first[2, 2, 3:])
    assert np.array_equal(first[2, 0, :3], first[2, 2, :3])
    row = tools.tool_settings(2).iloc[3].to_dict()
    old = tools.tool2_levels(row, tools_first.setting_seqs(77, 2, 3)[:2])
    np.testing.assert_array_equal(wb.task_p3(77, 3, 0, 2)["level"][:, 0], old)
