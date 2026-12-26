"""Core tests for the NK landscape and baseline search agents.
Fuller simulation tests are in the other files; these lock seed determinism
and correctness on hand-checkable cases."""

import numpy as np
import pytest

from src.simulation.agents import random_mutation, steepest_ascent
from src.simulation.nk_landscape import NKLandscape, bits_to_config, config_to_bits


def test_same_seed_gives_identical_landscape():
    a, b = NKLandscape(12, 4, seed=11), NKLandscape(12, 4, seed=11)
    assert np.array_equal(a.dependencies, b.dependencies)
    assert np.array_equal(a.fitness_table, b.fitness_table)
    assert not np.array_equal(a.fitness_table, NKLandscape(12, 4, seed=12).fitness_table)


def test_fitness_matches_hand_calculation_on_tiny_landscape():
    """N=3, K=1: decision i depends on decision (i+1) mod 3. Contribution
    tables are set by hand; key = own bit + 2 * dependency bit."""
    land = NKLandscape(3, 1, seed=0)
    land.dependencies = np.array([[1], [2], [0]])
    land.contribution_tables = np.array([
        [0.1, 0.2, 0.3, 0.4],
        [0.5, 0.6, 0.7, 0.8],
        [0.9, 0.0, 0.4, 0.6],
    ])
    land.fitness_table = land._enumerate()
    # Config bits (1, 0, 1): keys d0 = 1 + 2*0 = 1, d1 = 0 + 2*1 = 2, d2 = 1 + 2*1 = 3
    config = bits_to_config([1, 0, 1])
    assert land.fitness(config) == pytest.approx((0.2 + 0.7 + 0.6) / 3)
    # Global optimum by brute force over all 8 configurations
    best = max(range(8), key=lambda c: np.mean([
        land.contribution_tables[i, config_to_bits(c, 3)[i]
                                 + 2 * config_to_bits(c, 3)[land.dependencies[i, 0]]]
        for i in range(3)]))
    assert int(land.fitness_table.argmax()) == best


def test_global_optimum_and_normalization():
    land = NKLandscape(12, 6, seed=3)
    assert land.fitness(land.global_optimum) == land.global_max == land.fitness_table.max()
    assert land.normalized(land.global_optimum) == 1.0
    assert 0 < land.fitness_table.min() and land.fitness_table.max() <= 1


@pytest.mark.parametrize("structure", ["random", "block"])
def test_dependencies_are_valid(structure):
    land = NKLandscape(12, 6, structure=structure, seed=5)
    for i, deps in enumerate(land.dependencies):
        assert len(set(deps)) == 6 and i not in deps


def test_block_dependencies_stay_within_module_when_k_fits():
    land = NKLandscape(12, 2, structure="block", n_blocks=3, seed=5)
    for i, deps in enumerate(land.dependencies):
        assert all(d // 4 == i // 4 for d in deps)


def test_k0_has_single_peak_that_steepest_ascent_always_finds():
    land = NKLandscape(12, 0, seed=8)
    assert list(land.local_optima()) == [land.global_optimum]
    rng = np.random.default_rng(1)
    for start in rng.integers(4096, size=20):
        assert steepest_ascent(land, int(start), periods=20).final == 1.0


def test_local_optima_increase_with_k():
    counts = [np.mean([len(NKLandscape(12, k, seed=s).local_optima()) for s in range(10)])
              for k in (0, 2, 4, 8)]
    assert counts == sorted(counts) and counts[0] == 1


def test_search_never_moves_downhill_and_ends_on_a_peak():
    land = NKLandscape(12, 6, seed=9)
    sa = steepest_ascent(land, 0, periods=30)
    rm = random_mutation(land, 0, periods=500, rng=np.random.default_rng(2))
    for result in (sa, rm):
        assert np.all(np.diff(result.trajectory) >= 0)
    assert sa.at_local_peak and sa.final_config in land.local_optima()


def test_stochastic_search_is_reproducible_from_seed():
    land = NKLandscape(12, 4, seed=4)
    a = random_mutation(land, 7, 100, rng=np.random.default_rng(3), long_jump_prob=0.2)
    b = random_mutation(land, 7, 100, rng=np.random.default_rng(3), long_jump_prob=0.2)
    assert np.array_equal(a.trajectory, b.trajectory)
