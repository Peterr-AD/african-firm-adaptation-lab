"""Voting with a second look: tests, and the simulations behind A2 (plan Amendment 6,
15.7), written before any run."""

import hashlib
from dataclasses import replace

import numpy as np
import pytest

from src.simulation import second_look_experiments as sl
from src.simulation import joint_second_look_experiments as jsl
from src.simulation import prediction_tools_first_experiments as tools_first
from src.simulation import prediction_tools_experiments as tools
from src.simulation.hybrid_coupling import (
    ADVISORY_RECHECK, AI_ONLY, HYBRID_VOTING, RECHECK_DESIGNS, SECOND_LOOK_DESIGNS,
    VOTING_RECHECK, DESIGNS_WITH_SUPPLY, DESIGNS_WITH_RECHECK, EVERY_DESIGN, AIState, PeriodDraws,
    _human_options, design_step, simulate)
from src.simulation.decision_rights_experiments import MID
from src.simulation.nk_landscape import NKLandscape
from tests.fingerprint import check_same
from tests.test_second_look import HYBRID_REFERENCE

N = 12


def _starts(n=12, seed=1):
    return np.random.default_rng(seed).integers(2 ** N, size=n)


# 1. the budget -------------------------------------------------------------------

@pytest.mark.parametrize("budget", [2, 3, 5])
def test_voting_recheck_never_uses_more_than_b_looks(budget):
    run = simulate(NKLandscape(N, 4, seed=11), _starts(), replace(MID, budget=budget,
                   move_cost=0.004, periods=30, sigma_h=0.1), 5, designs=(VOTING_RECHECK,))
    looks = run.looks[VOTING_RECHECK]
    assert looks.max() == budget and looks.min() == budget - 1
    assert np.bitwise_count(run.configs[VOTING_RECHECK][:, 1:]
                            ^ run.configs[VOTING_RECHECK][:, :-1]).max() <= 3


def test_voting_recheck_needs_budget_two():
    with pytest.raises(ValueError):
        simulate(NKLandscape(N, 2, seed=1), [0, 1], replace(MID, budget=1, periods=5), 1,
                 designs=(VOTING_RECHECK,))


# 2. a second look that repeats the first changes nothing --------------------------

@pytest.mark.parametrize("sigma,r", [(0.0, 0.0), (0.0, 0.6), (0.09, 1.0)])
@pytest.mark.parametrize("budget", [2, 4, 6])
def test_no_noise_or_r_one_equals_voting_with_one_look_less(sigma, r, budget):
    landscape, starts = NKLandscape(N, 5, seed=9), _starts(10, 3)
    p = replace(MID, sigma_h=sigma, budget=budget, move_cost=0.003, recheck_r=r, periods=30)
    second = simulate(landscape, starts, p, 21, designs=(VOTING_RECHECK,))
    first = simulate(landscape, starts, replace(p, budget=budget - 1), 21, designs=(HYBRID_VOTING,))
    assert np.array_equal(second.configs[VOTING_RECHECK], first.configs[HYBRID_VOTING])
    assert np.array_equal(second.performance[VOTING_RECHECK], first.performance[HYBRID_VOTING])


def test_fresh_noise_does_change_decisions():
    landscape, starts = NKLandscape(N, 5, seed=9), _starts(10, 3)
    p = replace(MID, sigma_h=0.09, budget=4, recheck_r=0.5, periods=30)
    second = simulate(landscape, starts, p, 21, designs=(VOTING_RECHECK,))
    first = simulate(landscape, starts, replace(p, budget=3), 21, designs=(HYBRID_VOTING,))
    assert not np.array_equal(second.configs[VOTING_RECHECK], first.configs[HYBRID_VOTING])


# 3. the decision rule, rebuilt from the draws ---------------------------------------

@pytest.mark.parametrize("r,cost", [(0.0, 0.0), (0.8, 0.0), (0.5, 0.01)])
def test_voting_recheck_decides_as_written(r, cost):
    n_firms, budget, w = 3000, 4, 0.5
    p = replace(MID, budget=budget, sigma_h=0.08, recheck_r=r, move_cost=cost)
    landscape = NKLandscape(N, 4, seed=6)
    fitness = np.repeat(landscape.fitness_table[None], n_firms, axis=0)
    rng = np.random.default_rng(7)
    ratings = fitness + 0.05 * rng.standard_normal((1, 2 ** N))
    ai = AIState(ratings, p.ai_radius, N)
    current = rng.integers(2 ** N, size=n_firms)
    draws = PeriodDraws(np.argsort(rng.random((n_firms, N)), axis=1),
                        rng.standard_normal((n_firms, N)))
    new, looks, has = design_step(VOTING_RECHECK, current, fitness, ai, draws, p)
    proposal, has2 = ai.propose(current, cost=cost)
    options = _human_options(current, draws, budget - 1, proposal, has2)
    assert np.array_equal(has, has2)
    for f in range(0, n_firms, 7):
        c, cur_f = current[f], fitness[f, current[f]]
        scores = []
        for j, o in enumerate(options[f]):
            human = fitness[f, o] + p.sigma_h * draws.noise[f, j] - cur_f
            scores.append((1 - w) * human + w * (ratings[f, o] - ratings[f, c])
                          - cost * bin(int(o) ^ int(c)).count("1"))
        j = int(np.argmax(scores))
        o = options[f, j]
        if scores[j] <= 0:
            assert new[f] == c and looks[f] == budget - 1
            continue
        assert looks[f] == budget
        z2 = r * draws.noise[f, j] + np.sqrt(1 - r * r) * draws.noise[f, budget - 1]
        human = fitness[f, o] + p.sigma_h * z2 - cur_f
        second = (1 - w) * human + w * (ratings[f, o] - ratings[f, c]) \
            - cost * bin(int(o) ^ int(c)).count("1")
        assert new[f] == (o if second > 0 else c)


def test_recheck_designs_see_the_same_options():
    """advisory_recheck and voting_recheck judge the same options (15.3)."""
    p = replace(MID, budget=4, sigma_h=0.0, ai_vote_weight=0.0, periods=25)
    run = simulate(NKLandscape(N, 4, seed=2), _starts(), p, 3,
                   designs=(ADVISORY_RECHECK, VOTING_RECHECK))
    assert np.array_equal(run.configs[ADVISORY_RECHECK], run.configs[VOTING_RECHECK])


@pytest.mark.parametrize("training", ["random", "own_history"])
def test_voting_recheck_alone_equals_joint(training):
    landscape = NKLandscape(N, 6, seed=13)
    p = replace(MID, move_cost=0.003, recheck_r=0.8, periods=25, training=training)
    joint = simulate(landscape, np.arange(8) * 300, p, 4, designs=EVERY_DESIGN)
    alone = simulate(landscape, np.arange(8) * 300, p, 4, designs=(VOTING_RECHECK,))
    assert np.array_equal(alone.configs[VOTING_RECHECK], joint.configs[VOTING_RECHECK])


# 4. existing designs are unchanged on old seeds --------------------------------------

@pytest.mark.parametrize("case", list(HYBRID_REFERENCE))
def test_supply_designs_unchanged_beside_voting_recheck(case):
    kw, (digest, level, looks) = HYBRID_REFERENCE[case]
    run = simulate(NKLandscape(N, case[1], seed=12), np.arange(10) * 409, replace(MID, **kw),
                   seed=31, designs=EVERY_DESIGN)
    got = hashlib.sha256(b"".join(run.configs[d].tobytes() for d in DESIGNS_WITH_SUPPLY)).hexdigest()
    assert got[:16] == digest
    assert float(sum(run.level(d, 21).sum() for d in DESIGNS_WITH_SUPPLY)) == level
    assert int(sum(run.looks[d].sum() for d in DESIGNS_WITH_SUPPLY)) == looks


# Recorded after Amendment 6 was stored and before any code change for it.
_COST = dict(move_cost=0.01, recheck_r=0.0)
_B2 = dict(budget=2, sigma_h=0.1, train_noise=0.08, move_cost=0.005, recheck_r=0.8)
_OWN = dict(training="own_history", recheck_r=0.5, periods=45)
RECHECK_REFERENCE = [
    (_COST, 2, RECHECK_DESIGNS, ("ab97dd51f90044bf", 18.374406568228473, 4325)),
    (_COST, 6, RECHECK_DESIGNS, ("585680c67c8eaef0", 17.500636835140803, 4008)),
    (_B2, 2, RECHECK_DESIGNS, ("a9b3158a6e4014b3", 17.246785833259523, 1696)),
    (_B2, 6, RECHECK_DESIGNS, ("74fb73ff85413796", 15.714054765955352, 1569)),
    (_OWN, 2, DESIGNS_WITH_RECHECK, ("f21aea1aa0411e3c", 114.93306088601445, 16571)),
    (_OWN, 6, DESIGNS_WITH_RECHECK, ("9c76d4d6349cb7bd", 105.89345172437334, 16936)),
]


@pytest.mark.parametrize("kw,k,designs,expected", RECHECK_REFERENCE)
def test_recheck_designs_unchanged(kw, k, designs, expected):
    run = simulate(NKLandscape(N, k, seed=12), np.arange(10) * 409, replace(MID, **kw), seed=31,
                   designs=EVERY_DESIGN)
    got = hashlib.sha256(b"".join(run.configs[d].tobytes() for d in designs)).hexdigest()[:16]
    check_same((got, float(sum(run.level(d, 21).sum() for d in designs)),
                int(sum(run.looks[d].sum() for d in designs))), expected,
               own_history=kw.get("training") == "own_history")


# the shared AI cache ------------------------------------------------------------------

def test_ai_cache_changes_nothing_and_is_guarded():
    landscape, starts = NKLandscape(N, 4, seed=5), _starts()
    p = replace(MID, move_cost=0.002)
    cache: dict = {}
    simulate(landscape, starts, p, 8, designs=(AI_ONLY,), ai_cache=cache)
    p8 = replace(p, recheck_r=0.8)
    cached = simulate(landscape, starts, p8, 8, designs=SECOND_LOOK_DESIGNS, ai_cache=cache)
    plain = simulate(landscape, starts, p8, 8, designs=SECOND_LOOK_DESIGNS)
    for d in SECOND_LOOK_DESIGNS:
        assert np.array_equal(cached.performance[d], plain.performance[d])
    for change in ({"n_train": 100}, {"turb": 0.0}):
        with pytest.raises(ValueError):
            simulate(landscape, starts, replace(p, **change), 8, designs=(AI_ONLY,), ai_cache=cache)
    with pytest.raises(ValueError):
        simulate(landscape, starts, p, 9, designs=(AI_ONLY,), ai_cache=cache)


def test_a_chunk_equals_the_second_look_runner():
    """The A1 worker gives what decision_rights_experiments' runner gives, at both r."""
    from src.simulation.decision_rights_experiments import run_conditions
    conds = [c for c in sl.h_conditions() if c.k == 4 and c.label in ("L03", "NGA")]
    assert len(conds) == 2
    _, _, _, out = jsl._h_chunk((77, 4, [c.params for c in conds], 0, 2))
    for r, designs in ((0.0, jsl.H_DESIGNS), (0.8, SECOND_LOOK_DESIGNS)):
        cs = [replace(c, params=replace(c.params, recheck_r=r)) for c in conds]
        # landscapes are children of the cell's sequence, so two of them suffice
        ref = run_conditions(cs, 77, designs=designs, n_landscapes=2, workers=1)
        for name in ("level", "looks", "silent"):
            assert np.array_equal(out[r][name], ref[name]), (r, name)


# 6. the settings: first version unchanged, new one as written ---------------------------

def _hash(b):
    return hashlib.sha256(b).hexdigest()[:16]


def test_first_version_settings_and_simulations_unchanged():
    for tool, digest in ((1, "b0f2607d4182bfcd"), (2, "ce82ebdbf431c188")):
        f = tools_first.tool_settings(tool).drop(columns="structure", errors="ignore").to_numpy(float)
        assert _hash(np.round(f, 12).tobytes()) == digest
    f1, f2 = tools_first.tool_settings(1), tools_first.tool_settings(2)
    assert _hash(tools_first._ml1_job((10010, 600, f1.iloc[600].to_dict(), 0, 10))[2].tobytes()) == "074db7bfaba3c11d"
    assert _hash(tools_first._ml2_job((10010, 17, f2.iloc[17].to_dict(), 0, 3))[2].tobytes()) == "921278eea8faf2d9"


def test_new_settings():
    f1, f2 = tools.tool_settings(1), tools.tool_settings(2)
    assert len(f1) == 1200 and len(f2) == 800
    assert f1.move_cost.between(0, 0.04).all() and f1.move_cost.max() > 0.039
    assert set(f1.unit_attention) == {2, 3, 4}
    assert f2.r.between(0, 0.95).all() and f2.r.max() > 0.94
    assert set(f1.k) == set(range(9)) and set(f2.budget) == set(range(2, 7))
    assert tools.TOOL2_V2_DESIGNS[:8] == tools_first.TOOL2_DESIGNS
    assert tools.TOOL2_V2_DESIGNS[8:] == ("human_recheck", "voting_recheck")
    assert not np.allclose(f1.sigma, tools_first.tool_settings(1).sigma)


def test_new_features_reach_the_simulation():
    f1, f2 = tools.tool_settings(1), tools.tool_settings(2)
    row = {**f1.iloc[5].to_dict(), "sigma": 0.06, "k": 4, "structure": "random"}
    seqs = lambda: tools_first.setting_seqs(77, 1, 5)[:2]
    base = tools.tool1_levels({**row, "move_cost": 0.0, "unit_attention": 4}, seqs())
    cost = tools.tool1_levels({**row, "move_cost": 0.03, "unit_attention": 4}, seqs())
    att = tools.tool1_levels({**row, "move_cost": 0.0, "unit_attention": 2}, seqs())
    assert (cost != base).all()
    assert np.array_equal(att[:2], base[:2]) and (att[2:] != base[2:]).all()   # units only
    row2 = {**f2.iloc[5].to_dict(), "sigma_h": 0.09}
    a, b = (tools.tool2_levels({**row2, "r": r}, tools_first.setting_seqs(77, 2, 5)[:1], n_starts=6)
            for r in (0.0, 0.9))
    changed = [d for d, x, y in zip(tools.TOOL2_V2_DESIGNS, a[:, 0], b[:, 0]) if x != y]
    assert set(changed) <= set(SECOND_LOOK_DESIGNS) and changed
