"""Tests for the organizational designs and the landscape shock."""

import numpy as np
import pytest

from src.simulation.agents import steepest_ascent
from src.simulation.nk_landscape import NKLandscape
from src.simulation.organization_designs import (
    CENTRALIZED, DECENTRALIZED, MAIN_DESIGNS, MODULAR_TAU4, Design, make_units,
    run_design, shock_landscape)
from src.simulation.run_experiments import run_design_comparison, run_temporary_decentralization

STARTS = np.random.default_rng(0).integers(4096, size=20)


@pytest.mark.parametrize("structure", ["random", "block"])
@pytest.mark.parametrize("k", [0, 2, 4, 6, 8])
def test_centralized_reproduces_the_baseline_agent_exactly(structure, k):
    land = NKLandscape(12, k, structure, seed=100 + k)
    run = run_design(land, STARTS, 40, CENTRALIZED)
    for s, start in enumerate(STARTS):
        agent = steepest_ascent(land, int(start), periods=40)
        assert np.array_equal(run.performance[s], agent.trajectory)
        assert run.configs[s, -1] == agent.final_config


@pytest.mark.parametrize("structure", ["random", "block"])
@pytest.mark.parametrize("design", MAIN_DESIGNS + (Design("temporary", t0=5),),
                         ids=lambda d: d.name)
def test_every_design_reaches_the_optimum_at_k0(structure, design):
    for seed in range(5):
        land = NKLandscape(12, 0, structure, seed=seed)
        run = run_design(land, STARTS, 30, design)
        assert np.all(run.performance[:, -1] == 1.0)


@pytest.mark.parametrize("design", MAIN_DESIGNS[1:], ids=lambda d: d.name)
def test_all_designs_reach_the_same_level_on_separable_block_landscapes(design):
    """Block K = 2: units are fully separable, so every design ends on the
    same configuration as centralized search from the same start."""
    for seed in range(10):
        land = NKLandscape(12, 2, "block", seed=seed)
        central = run_design(land, STARTS, 40, CENTRALIZED)
        other = run_design(land, STARTS, 40, design)
        assert np.array_equal(other.configs[:, -1], central.configs[:, -1])


def test_decentralized_is_faster_on_separable_block_landscapes():
    land = NKLandscape(12, 2, "block", seed=3)
    central = run_design(land, STARTS, 40, CENTRALIZED)
    decentral = run_design(land, STARTS, 40, DECENTRALIZED)
    settled = lambda r: (r.configs != r.configs[:, -1:]).sum(axis=1)  # noqa: E731
    assert np.all(settled(decentral) <= settled(central))
    assert settled(decentral).mean() < settled(central).mean()


def test_decentralized_moves_up_to_one_flip_per_unit_and_centralized_one():
    land = NKLandscape(12, 6, "random", seed=4)
    for design, max_flips in ((CENTRALIZED, 1), (DECENTRALIZED, 3), (MODULAR_TAU4, 3)):
        configs = run_design(land, STARTS, 30, design).configs
        changed = configs[:, 1:] ^ configs[:, :-1]
        flips = np.vectorize(lambda x: bin(int(x)).count("1"))(changed)
        assert flips.max() <= max_flips
        units = make_units(12)
        for u in units:  # never more than one flip inside a unit per period
            unit_mask = int(sum(1 << int(j) for j in u))
            per_unit = np.vectorize(lambda x: bin(int(x) & unit_mask).count("1"))(changed)
            assert per_unit.max() <= 1


def test_modular_coordination_never_lowers_performance_on_coordination_periods():
    land = NKLandscape(12, 8, "random", seed=6)
    perf = run_design(land, STARTS, 40, MODULAR_TAU4).performance
    coordinated = np.arange(4, 41, 4)
    assert np.all(perf[:, coordinated] >= perf[:, coordinated - 1])
    tau1 = run_design(land, STARTS, 40, Design("modular", tau=1)).performance
    assert np.all(np.diff(tau1, axis=1) >= 0)


def test_temporary_design_switches_to_centralized_after_t0():
    land = NKLandscape(12, 6, "random", seed=7)
    temp = run_design(land, STARTS, 30, Design("temporary", t0=5))
    decentral = run_design(land, STARTS, 5, DECENTRALIZED)
    assert np.array_equal(temp.configs[:, :6], decentral.configs)
    resumed = run_design(land, temp.configs[:, 5], 25, CENTRALIZED)
    assert np.array_equal(temp.configs[:, 5:], resumed.configs)


def test_shock_redraws_only_chosen_tables_and_keeps_dependencies():
    land = NKLandscape(12, 6, "block", seed=8)
    shocked = shock_landscape(land, np.random.default_rng(1), n_decisions=4)
    changed = np.where((shocked.contribution_tables != land.contribution_tables).any(axis=1))[0]
    assert np.array_equal(changed, shocked.shocked_decisions) and len(changed) == 4
    assert np.array_equal(shocked.dependencies, land.dependencies)
    assert shocked.global_max == shocked.fitness_table.max()
    assert not np.array_equal(shocked.fitness_table, land.fitness_table)
    # the original landscape is untouched
    assert np.array_equal(land.fitness_table, land._enumerate())


def test_run_with_shock_switches_landscape_and_normalization():
    land = NKLandscape(12, 4, "random", seed=9)
    shocked = shock_landscape(land, np.random.default_rng(2))
    run = run_design(land, STARTS, 20, CENTRALIZED, shocked=shocked, shock_after=10)
    plain = run_design(land, STARTS, 10, CENTRALIZED)
    assert np.array_equal(run.performance[:, :11], plain.performance)
    expected = shocked.fitness_table[run.configs[:, 11:]] / shocked.global_max
    assert np.allclose(run.performance[:, 11:], expected)


def test_experiments_are_identical_for_the_same_seed():
    kwargs = dict(k_values=(4,), structures=("random",), n_landscapes=3,
                  starts_per_landscape=4, periods=60, shock_after=30)
    a, b = run_design_comparison(seed=5, **kwargs), run_design_comparison(seed=5, **kwargs)
    for x, y in zip(a, b):
        assert x.equals(y)
    c = run_design_comparison(seed=6, **kwargs)
    assert not a[0].equals(c[0])
    t1 = run_temporary_decentralization(k_values=(4,), structures=("block",),
                                        n_landscapes=3, starts_per_landscape=4, seed=5)
    t2 = run_temporary_decentralization(k_values=(4,), structures=("block",),
                                        n_landscapes=3, starts_per_landscape=4, seed=5)
    assert t1.equals(t2)
