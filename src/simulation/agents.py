"""Search agents: local search, occasional long jumps, and the human
and AI agent types used by the hybrid architecture.

Baseline rules, both myopic hill-climbers (model design, section 2):

- Steepest-ascent local search (the default reported rule): each period,
  evaluate all N one-bit neighbors and move to the best strictly improving
  one; stop at a local peak. Deterministic given landscape and start.
- Random-mutation hill climbing (robustness variant): each period, try one
  random one-bit neighbor and adopt it if strictly better. Stochastic.

Long jumps (both rules): with probability `long_jump_prob` per period, the
agent instead tries a random configuration `long_jump_size` bits away and
adopts it if strictly better. This is how a searcher can escape a local
peak. Off by default and not tuned.

Agents see true fitness here; noisy feedback enters in the later models.

The human manager and the learned AI system live in
src/simulation/hybrid_coupling.py.
"""

from dataclasses import dataclass

import numpy as np

from src.simulation.nk_landscape import NKLandscape


@dataclass
class SearchResult:
    trajectory: np.ndarray  # normalized fitness at periods 0..T
    final_config: int
    converged_period: int   # period of the last adopted move (0 if none)
    at_local_peak: bool     # no strictly better one-bit neighbor at the end

    @property
    def final(self) -> float:
        return float(self.trajectory[-1])


def _long_jump(landscape: NKLandscape, config: int, size: int,
               rng: np.random.Generator) -> int:
    flips = rng.choice(landscape.n, size=size, replace=False)
    return config ^ int(sum(1 << int(j) for j in flips))


def _search(landscape: NKLandscape, start: int, periods: int, rule: str,
            rng: np.random.Generator | None, long_jump_prob: float,
            long_jump_size: int) -> SearchResult:
    if (rule == "random_mutation" or long_jump_prob > 0) and rng is None:
        raise ValueError("a seeded rng is required for stochastic search")
    fit = landscape.fitness_table
    config, last_move = start, 0
    trajectory = np.empty(periods + 1)
    trajectory[0] = fit[config]
    for t in range(1, periods + 1):
        if long_jump_prob > 0 and rng.random() < long_jump_prob:
            candidate = _long_jump(landscape, config, long_jump_size, rng)
        elif rule == "steepest_ascent":
            neighbors = landscape.neighbors(config)
            candidate = int(neighbors[fit[neighbors].argmax()])
        else:
            candidate = config ^ (1 << int(rng.integers(landscape.n)))
        if fit[candidate] > fit[config]:
            config, last_move = candidate, t
        elif rule == "steepest_ascent" and long_jump_prob == 0:
            trajectory[t:] = fit[config]  # converged: nothing will change
            break
        trajectory[t] = fit[config]
    at_peak = bool((fit[landscape.neighbors(config)] <= fit[config]).all())
    return SearchResult(trajectory / landscape.global_max, config, last_move, at_peak)


def steepest_ascent(landscape: NKLandscape, start: int, periods: int,
                    rng: np.random.Generator | None = None,
                    long_jump_prob: float = 0.0, long_jump_size: int = 3) -> SearchResult:
    """Steepest-ascent local search for up to `periods` periods."""
    return _search(landscape, start, periods, "steepest_ascent", rng,
                   long_jump_prob, long_jump_size)


def random_mutation(landscape: NKLandscape, start: int, periods: int,
                    rng: np.random.Generator, long_jump_prob: float = 0.0,
                    long_jump_size: int = 3) -> SearchResult:
    """Random-mutation hill climbing for `periods` periods."""
    return _search(landscape, start, periods, "random_mutation", rng,
                   long_jump_prob, long_jump_size)


SEARCH_RULES = {"steepest_ascent": steepest_ascent, "random_mutation": random_mutation}
