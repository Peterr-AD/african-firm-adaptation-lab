"""Organizational architectures as allocations of search rights and
coordination: centralized, decentralized, modular, and temporarily
decentralized. Also the landscape shock.

The design (model design, section 3). The N = 12 decisions are split into
three units of four, (0-3), (4-7), (8-11). Every design evaluates the same 12
single flips per period; they differ in who judges a flip, on what signal,
and how moves are combined.

- Centralized: one unit judges all 12 flips on whole-firm performance and
  adopts the best strict improvement, one move per period. This is exactly
  the steepest-ascent agent of agents.py.
- Decentralized: each unit judges its own 4 flips on the sum of its own 4
  contributions and proposes its best strict improvement. All units move at
  once, each from last period's configuration, so up to 3 flips per period
  and a move that helps a unit can hurt the firm. No coordination.
- Modular(tau): units propose as in decentralized. On periods t with
  t % tau == 0, headquarters evaluates the 2^3 = 8 combinations of the unit
  proposals (including "no change") on whole-firm performance and adopts the
  best; ties go to no change. On other periods units move as decentralized.
  With tau = 1 every move is screened by headquarters.
- Temporarily decentralized(t0) (benchmark, after Siggelkow and Levinthal
  2003): decentralized for periods 1..t0, centralized afterwards.

Agents see true performance. Noise and delay enter in noisy_architectures.py.

Shock: the contribution tables of a few randomly chosen decisions are redrawn
and the dependency structure is kept. After the shock, performance is
normalized by the new landscape's global optimum.

All designs are vectorized over starting points: a run takes an array of S
starting configurations and returns an (S, T + 1) array of configurations.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass

import numpy as np

from src.simulation.nk_landscape import NKLandscape

N_UNITS = 3


def make_units(n: int, n_units: int = N_UNITS) -> np.ndarray:
    """Contiguous units of equal size: an (n_units, n // n_units) array of
    decision indices. For N = 12: (0-3), (4-7), (8-11)."""
    if n % n_units:
        raise ValueError(f"N={n} is not divisible into {n_units} units")
    return np.arange(n).reshape(n_units, n // n_units)


@dataclass(frozen=True)
class Design:
    """An organizational design. kind is one of "centralized",
    "decentralized", "modular" or "temporary"; tau is the modular
    coordination interval and t0 the length of the temporary decentralized
    phase."""
    kind: str
    tau: int | None = None
    t0: int | None = None

    def __post_init__(self):
        if self.kind not in ("centralized", "decentralized", "modular", "temporary"):
            raise ValueError(f"unknown design kind {self.kind!r}")
        if self.kind == "modular" and not (self.tau and self.tau >= 1):
            raise ValueError("modular design needs tau >= 1")
        if self.kind == "temporary" and not (self.t0 and self.t0 >= 1):
            raise ValueError("temporary design needs t0 >= 1")

    @property
    def name(self) -> str:
        if self.kind == "modular":
            return f"modular_tau{self.tau}"
        if self.kind == "temporary":
            return f"temporary_t0_{self.t0}"
        return self.kind

    def mode(self, t: int) -> str:
        """What the organization does in period t (t = 1, 2, ...):
        "central", "decentral" or "coordinate"."""
        if self.kind == "centralized":
            return "central"
        if self.kind == "decentralized":
            return "decentral"
        if self.kind == "modular":
            return "coordinate" if t % self.tau == 0 else "decentral"
        return "decentral" if t <= self.t0 else "central"


CENTRALIZED = Design("centralized")
DECENTRALIZED = Design("decentralized")
MODULAR_TAU4 = Design("modular", tau=4)
MODULAR_TAU1 = Design("modular", tau=1)
MAIN_DESIGNS = (CENTRALIZED, DECENTRALIZED, MODULAR_TAU4, MODULAR_TAU1)


class SearchTables:
    """Lookup tables one landscape needs for fast vectorized search:
    whole-firm fitness of every configuration and each unit's own payoff
    (sum of its members' contributions) for every configuration."""

    def __init__(self, landscape: NKLandscape, units: np.ndarray):
        self.landscape = landscape
        self.units = units
        self.fitness = landscape.fitness_table
        configs = np.arange(2 ** landscape.n)
        bits = (configs[:, None] >> np.arange(landscape.n)) & 1
        contrib = landscape.contribution_tables[np.arange(landscape.n),
                                                landscape._local_keys(bits)]
        self.unit_payoff = np.stack([contrib[:, u].sum(axis=1) for u in units], axis=1)
        self.flip_bits = 1 << units  # (n_units, unit_size)
        n_units = len(units)
        # Subsets of unit proposals, "no change" first so ties keep the status quo.
        self.subsets = ((np.arange(2 ** n_units)[:, None] >> np.arange(n_units)) & 1)


def central_step(tables: SearchTables, configs: np.ndarray) -> np.ndarray:
    """Steepest ascent: best strictly improving single flip, judged on
    whole-firm performance (first index wins ties, as in agents.py)."""
    neighbors = configs[:, None] ^ (1 << np.arange(tables.landscape.n))
    fit = tables.fitness[neighbors]
    best = fit.argmax(axis=1)
    candidate = neighbors[np.arange(len(configs)), best]
    return np.where(tables.fitness[candidate] > tables.fitness[configs], candidate, configs)


def unit_proposals(tables: SearchTables, configs: np.ndarray) -> np.ndarray:
    """Each unit's proposed flip as a bit mask (0 = no proposal): its best
    strictly improving own flip, judged on its own payoff. Shape (S, n_units)."""
    unit_idx = np.arange(len(tables.units))
    neighbors = configs[:, None, None] ^ tables.flip_bits[None]       # (S, U, m)
    payoff = tables.unit_payoff[neighbors, unit_idx[None, :, None]]   # (S, U, m)
    current = tables.unit_payoff[configs]                             # (S, U)
    best = payoff.argmax(axis=2)
    improves = np.take_along_axis(payoff, best[..., None], axis=2)[..., 0] > current
    masks = tables.flip_bits[unit_idx[None, :], best]
    return np.where(improves, masks, 0)


def decentral_step(tables: SearchTables, configs: np.ndarray) -> np.ndarray:
    """All units adopt their proposals at once (disjoint bits, so XOR = sum)."""
    return configs ^ unit_proposals(tables, configs).sum(axis=1)


def coordinate_step(tables: SearchTables, configs: np.ndarray) -> np.ndarray:
    """Headquarters adopts the combination of unit proposals with the best
    whole-firm performance; "no change" is one of the options."""
    proposals = unit_proposals(tables, configs)                    # (S, U)
    candidates = configs[:, None] ^ (proposals @ tables.subsets.T)  # (S, 2^U)
    best = tables.fitness[candidates].argmax(axis=1)
    return candidates[np.arange(len(configs)), best]


STEPS = {"central": central_step, "decentral": decentral_step,
         "coordinate": coordinate_step}


def shock_landscape(landscape: NKLandscape, rng: np.random.Generator,
                    n_decisions: int = 4) -> NKLandscape:
    """A copy of the landscape in which the contribution tables of
    `n_decisions` randomly chosen decisions are redrawn from Uniform(0, 1).
    Dependencies are kept. The copy's global optimum is recomputed; the
    redrawn decisions are stored in `shocked_decisions`."""
    shocked = copy.copy(landscape)
    decisions = np.sort(rng.choice(landscape.n, size=n_decisions, replace=False))
    tables = landscape.contribution_tables.copy()
    tables[decisions] = rng.random((n_decisions, tables.shape[1]))
    shocked.contribution_tables = tables
    shocked.fitness_table = shocked._enumerate()
    shocked.global_max = float(shocked.fitness_table.max())
    shocked.global_optimum = int(shocked.fitness_table.argmax())
    shocked.shocked_decisions = decisions
    return shocked


@dataclass
class DesignRun:
    """Result of one design on one landscape from S starting points."""
    configs: np.ndarray      # (S, T + 1) configuration at periods 0..T
    performance: np.ndarray  # (S, T + 1) fraction of the current global optimum


def run_design(landscape: NKLandscape, starts, periods: int, design: Design,
               units: np.ndarray | None = None,
               shocked: NKLandscape | None = None,
               shock_after: int | None = None) -> DesignRun:
    """Run `design` from each start for `periods` periods. If `shocked` is
    given, periods after `shock_after` are played on the shocked landscape and
    normalized by its optimum; the configuration is carried across the shock.
    """
    if (shocked is None) != (shock_after is None):
        raise ValueError("give both `shocked` and `shock_after`, or neither")
    units = make_units(landscape.n) if units is None else units
    before = SearchTables(landscape, units)
    after = SearchTables(shocked, units) if shocked is not None else None
    configs = np.empty((len(starts), periods + 1), dtype=np.int64)
    performance = np.empty((len(starts), periods + 1))
    current = np.asarray(starts, dtype=np.int64)
    configs[:, 0] = current
    performance[:, 0] = before.fitness[current] / landscape.global_max
    for t in range(1, periods + 1):
        tables = after if after is not None and t > shock_after else before
        current = STEPS[design.mode(t)](tables, current)
        configs[:, t] = current
        performance[:, t] = tables.fitness[current] / tables.landscape.global_max
    return DesignRun(configs, performance)
