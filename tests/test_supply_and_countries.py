"""Option-supply designs, move cost, repaired calibration and the
sensitivity draws (plan Amendment 3, section 12.8). Written before any
of these runs."""

import hashlib
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from src.data.build_index import INDEX_VARIANTS, INDICATORS_PATH, build_index
from src.data.calibration import (
    CHANNELS, INDEX_PATH, SHAPES, Magnitudes, calibrate, calibrate_all, sensitivity_draws)
from src.simulation.hybrid_coupling import (
    ALL_DESIGNS, ALWAYS_ON_DESIGNS, HUMAN_CONTESTATION, SHORTLIST_STOPS, SUPPLY_DESIGNS, USES_AI,
    DESIGNS_WITH_SUPPLY, AIState, PeriodDraws, UnevennessDial, design_step, flip_masks, n_flips,
    simulate, train_ai)
from src.simulation.decision_rights_experiments import run_conditions
from src.simulation.nk_landscape import NKLandscape
from src.simulation.supply_and_countries_experiments import (
    COUNTRY_DESIGNS, channel_conditions, country_conditions, hybrid_params, part_a_conditions,
    sensitivity_specs)
from tests.fingerprint import check_same

MID = UnevennessDial().params(0.5)
STARTS = np.random.default_rng(1).integers(4096, size=10)


# ---------------------------------------- 1. the new designs and the budget

@pytest.mark.parametrize("budget", [1, 2, 4, 6, 12])
def test_supply_designs_respect_the_budget(budget):
    run = simulate(NKLandscape(12, 4, seed=5), STARTS, replace(MID, budget=budget, turb=0.2),
                   seed=3, designs=DESIGNS_WITH_SUPPLY)
    for d in ALWAYS_ON_DESIGNS:
        assert (run.looks[d] == budget).all() and run.proposals[d].all()
    stops = run.looks[SHORTLIST_STOPS]
    assert (stops >= 0).all() and (stops <= budget).all()
    assert np.array_equal(stops > 0, run.proposals[SHORTLIST_STOPS])
    for d in DESIGNS_WITH_SUPPLY:
        assert (run.looks[d] <= budget).all()


def _ai_and_draws(k=4, n_firms=8, seed=0, budget=4):
    land = NKLandscape(12, k, seed=seed)
    rng = np.random.default_rng(seed)
    fitness = land.fitness_table[None].repeat(n_firms, axis=0)
    ratings = train_ai(fitness, np.random.default_rng(1), np.random.default_rng(2), MID)
    ai = AIState(ratings, 3, 12)
    current = rng.integers(4096, size=n_firms)
    draws = PeriodDraws(np.argsort(rng.random((n_firms, 12)), axis=1),
                        rng.standard_normal((n_firms, 12)), rng.random(n_firms))
    return ai, fitness, current, draws


def test_supply_options_are_the_ais_top_rated_moves():
    ai, fitness, current, draws = _ai_and_draws()
    for radius, count in ((3, 4), (1, 5)):
        options, above = ai.top(current, count, radius=radius)
        assert options.shape == (len(current), count)
        assert (n_flips(options, current[:, None]) <= radius).all()
        assert (n_flips(options, current[:, None]) >= 1).all()
        for f in range(len(current)):
            assert len(set(options[f])) == count
            cands = current[f] ^ flip_masks(12, radius)
            best = np.sort(ai.ratings[f, cands])[::-1][:count]
            assert np.allclose(ai.ratings[f, options[f]], best)
            assert np.array_equal(above[f], ai.ratings[f, options[f]] > ai.ratings[f, current[f]])
        # the first option is the AI's usual proposal when it has one
        proposal, has = ai.propose(current, radius=radius)
        assert np.array_equal(options[has, 0], proposal[has])
        assert np.array_equal(has, above[:, 0])


def test_shortlist_stops_is_silent_exactly_when_contestation_is():
    ai, fitness, current, draws = _ai_and_draws(k=6)
    p = replace(MID, budget=4)
    _, looks, has_stop = design_step(SHORTLIST_STOPS, current, fitness, ai, draws, p)
    _, _, has_cont = design_step(HUMAN_CONTESTATION, current, fitness, ai, draws, p)
    assert np.array_equal(has_stop, has_cont)
    new, looks, _ = design_step(SHORTLIST_STOPS, current, fitness, ai, draws, p)
    assert np.array_equal(new[looks == 0], current[looks == 0])


def test_supply_designs_are_counted_as_using_the_ai():
    assert set(SUPPLY_DESIGNS) <= set(USES_AI)
    assert set(COUNTRY_DESIGNS) == set(ALL_DESIGNS[:6]) | {"random_advisory"} | set(ALWAYS_ON_DESIGNS)


# ------------------- 2. cost 0 reproduces the decision-rights runs exactly

# Fingerprints of every decision-rights design's configurations, the summed level and
# the number of AI proposals, recorded with the code of the corrected decision-rights runs (tuned
# AI), before any change for these runs. Dial midpoint, ten starts, landscape seed 12,
# firm seed 31.
TUNED_REFERENCE = {
    ("pairwise", 2): ({}, "564aae2bb3486c26", 72.70565598072164, 2096),
    ("pairwise", 6): ({}, "65abee262f9adddf", 64.01599219427831, 2775),
    ("three_way", 2): ({'ai_order': 3}, "fb53214dc8bd75d8", 73.43422487959123, 1934),
    ("three_way", 6): ({'ai_order': 3}, "48c12c00e0a5b664", 65.12532273653399, 2322),
    ("own_history", 2): ({'training': 'own_history'}, "422e8923f2ebb7b7", 69.00864621921926, 2054),
    ("own_history", 6): ({'training': 'own_history'}, "12cf46d09170bddb", 64.19191000952563, 2232),
    ("n100_b2", 2): ({'n_train': 100, 'budget': 2}, "4ab1c09458153007", 69.6991832371707, 2056),
    ("n100_b2", 6): ({'n_train': 100, 'budget': 2}, "be4142405e5710d5", 64.04037725420231, 2655),
    ("retrain5", 2): ({'retrain_every': 5}, "20d14e4980c20aef", 73.7089441920856, 2507),
    ("retrain5", 6): ({'retrain_every': 5}, "2d0ce1618209a7de", 65.74834205217635, 3186),
}


@pytest.mark.parametrize("case", list(TUNED_REFERENCE))
@pytest.mark.parametrize("designs", ["decision rights", "with option supply"])
def test_zero_cost_reproduces_the_runs_without_a_cost_exactly(case, designs):
    overrides, digest, level, n_prop = TUNED_REFERENCE[case]
    run_designs = ALL_DESIGNS if designs == "decision rights" else DESIGNS_WITH_SUPPLY
    params = replace(MID, move_cost=0.0, **overrides)
    run = simulate(NKLandscape(12, case[1], seed=12), STARTS, params, seed=31,
                   designs=run_designs)
    got = hashlib.sha256(b"".join(run.configs[d].tobytes() for d in ALL_DESIGNS)).hexdigest()
    check_same((got[:16], float(sum(run.level(d, 21).sum() for d in ALL_DESIGNS)),
                int(sum(run.proposals[d].sum() for d in ALL_DESIGNS))), (digest, level, n_prop),
               own_history=case[0] == "own_history")


# ------------------------------------------------------- 3. the move cost

def test_cost_is_paid_once_in_the_period_of_the_change():
    land = NKLandscape(12, 4, seed=7)
    c = 0.004
    run = simulate(land, STARTS, replace(MID, move_cost=c, turb=0.1), seed=5,
                   designs=DESIGNS_WITH_SUPPLY)
    raw = run.performance  # (S, T+1)
    for d in DESIGNS_WITH_SUPPLY:
        flips = n_flips(run.configs[d][:, 1:], run.configs[d][:, :-1])
        # recompute F from a cost-free view: performance + cost / max = F / max
        f_norm = raw[d][:, 1:] + c * flips / run.global_max[:, 1:]
        assert (f_norm <= 1 + 1e-12).all()
        moved = flips > 0
        assert moved.any()
        # where the firm did not move, nothing is charged: perf equals F/max at
        # the same configuration as the period before, on that period's landscape
        assert np.allclose(raw[d][:, 1:][~moved], f_norm[~moved])


def test_prohibitive_cost_stops_every_design():
    run = simulate(NKLandscape(12, 4, seed=7), STARTS, replace(MID, move_cost=1.0), seed=5,
                   designs=DESIGNS_WITH_SUPPLY)
    for d in DESIGNS_WITH_SUPPLY:
        assert (run.configs[d] == run.configs[d][:, :1]).all(), d


def test_cost_lowers_moves_and_only_through_decisions():
    land = NKLandscape(12, 4, seed=8)
    free = simulate(land, STARTS, MID, seed=6, designs=DESIGNS_WITH_SUPPLY)
    costly = simulate(land, STARTS, replace(MID, move_cost=0.01), seed=6, designs=DESIGNS_WITH_SUPPLY)
    for d in DESIGNS_WITH_SUPPLY:
        moves_free = (np.diff(free.configs[d], axis=1) != 0).sum()
        moves_costly = (np.diff(costly.configs[d], axis=1) != 0).sum()
        assert moves_costly <= moves_free, d
    assert np.array_equal(free.global_max, costly.global_max)   # same landscapes


def test_ai_proposal_counts_the_cost():
    ai, fitness, current, draws = _ai_and_draws()
    c = 0.01
    proposal, has = ai.propose(current, cost=c)
    gain = ai.rating(proposal) - ai.rating(current) - c * n_flips(proposal, current)
    assert (gain[has] > 0).all()
    assert np.array_equal(proposal[~has], current[~has])


# --------------------------------------------- 4. label noise follows sigma

def test_label_noise_follows_sigma_for_every_country():
    index = pd.read_csv(INDEX_PATH)
    for c in country_conditions(index) + channel_conditions(index):
        assert c.params.train_noise == c.params.sigma_h
    table = calibrate_all(index)
    assert (table.train_noise == table.sigma_h).all()
    hp = hybrid_params(calibrate(index.iloc[0]))
    assert hp.train_noise == hp.sigma_h and hp.move_cost > 0


def test_country_profiles_match_the_mapping():
    table = calibrate_all(pd.read_csv(INDEX_PATH)).set_index("country_iso3")
    assert table.loc["NGA", "budget"] == 3 and table.loc["NGA", "n_train"] == 242
    assert table.loc["ETH", "budget"] == 2 and table.loc["ETH", "n_train"] == 100
    assert table.loc["ZAF", "n_train"] == 800
    assert table.sigma_h.between(0.01, 0.10).all() and table.turb.between(0.005, 0.05).all()


# ------------------------------------------- 5. every map is monotonic

def _grid_params(m, shape):
    xs = np.linspace(0, 1, 101)
    rows = [{"country_iso3": "X", **{ch: x for ch in CHANNELS}} for x in xs]
    return pd.DataFrame([vars(calibrate(r, m, shape)) for r in rows])


@pytest.mark.parametrize("shape", SHAPES)
def test_every_map_is_monotonic_under_every_draw(shape):
    draws = [Magnitudes()] + (sensitivity_draws() if shape == "linear" else [])
    for m in draws:
        t = _grid_params(m, shape)
        for col in ("sigma_h", "train_noise", "move_cost", "turb"):
            assert (np.diff(t[col]) >= 0).all(), col
        for col in ("budget", "n_train"):
            assert (np.diff(t[col]) <= 0).all(), col


def test_sensitivity_draws_lie_in_their_ranges():
    draws = sensitivity_draws()
    assert len(draws) == 100
    frame = pd.DataFrame([vars(m) for m in draws])
    assert frame.noise_sd_low.between(0.005, 0.03).all()
    assert frame.noise_sd_high.between(0.05, 0.15).all()
    assert frame.budget_low.between(4, 8).all() and frame.budget_high.between(2, 3).all()
    assert frame.turb_high.between(0.02, 0.30).all()
    assert sensitivity_draws()[17] == draws[17]           # reproducible
    specs = sensitivity_specs()
    assert len(specs) == 106 and len({s.name for s in specs}) == 106


# ------------------------------------------- 6. no country gets B below 2

def test_no_country_gets_budget_below_two():
    wide = pd.read_csv(INDICATORS_PATH)
    for variant in INDEX_VARIANTS:
        index = build_index(wide, variant)
        assert index[list(CHANNELS)].stack().between(0, 1).all()
        for shape in SHAPES:
            assert (calibrate_all(index, shape=shape).budget >= 2).all()
        for m in sensitivity_draws():
            assert (calibrate_all(index, m).budget >= 2).all()
    with pytest.raises(ValueError):
        calibrate({"country_iso3": "X", **{ch: 1.0 for ch in CHANNELS}},
                  Magnitudes(budget_high=1))


# ------------------------------------------------- the runner and conditions

def test_part_a_conditions_and_silent_share():
    conds = part_a_conditions()
    assert len(conds) == 20 + 120
    assert all(c.params.move_cost == 0 and c.params.train_noise == 0.02 for c in conds)
    order3 = part_a_conditions({"ai_order": 3})
    assert all(c.params.ai_order == 3 for c in order3)
    small = [conds[0], conds[7]]
    out = run_conditions(small, seed=99, designs=DESIGNS_WITH_SUPPLY, n_landscapes=2, n_starts=4,
                         workers=1, chunk=1)
    s = out["silent"]
    assert s.shape == (2, len(DESIGNS_WITH_SUPPLY), 2)
    for d in ALWAYS_ON_DESIGNS:
        assert (s[:, DESIGNS_WITH_SUPPLY.index(d)] == 0).all()
    assert (s[:, DESIGNS_WITH_SUPPLY.index("human_only")] == 1).all()   # never proposes
    stops, cont = DESIGNS_WITH_SUPPLY.index(SHORTLIST_STOPS), DESIGNS_WITH_SUPPLY.index(HUMAN_CONTESTATION)
    assert ((s[:, stops] >= 0) & (s[:, stops] <= 1)).all() and (s[:, cont] > 0).any()
