"""Who should search, head office or the units, when feedback is
poor (P2 and P3). Plan Amendment 4, section 13.

The architectures of organization_designs.py with the perfect, free,
whole-firm information taken away. N = 12 decisions in three units of four.

Scale
-----
`SearchTables.unit_payoff` is the *sum* of a unit's four contributions, but
firm performance F is the *mean* of all twelve. Here a unit's payoff is its
*share* of F, the sum divided by N, so the three shares add up to F. Without
this, unit noise would be N times too small relative to the unit's stakes.

Noise
-----
Every option an actor studies is seen as its true value plus fresh Normal
noise; the actor adopts its best seen option if the seen change is above 0.
- Head office sees F(option) + sigma z and compares it with the true current F.
- A unit sees share(option) + rho sigma z and compares it with its true
  current share.
Draws, per firm and period, in fixed shapes whatever the design: a random
permutation of the 12 decisions and 12 standard normals (exactly the human's
draws in hybrid_coupling.simulate), plus 7 normals and 7 uniforms for the
modular head office. Head office's i-th option, in increasing decision
order, gets the i-th normal (as `human_only`); a unit studying decision j
gets the j-th normal. Recorded performance is always true performance.

Designs (`ArchDesign`)
----------------------
- centralized(A): head office studies the first A decisions of the period's
  permutation (A distinct single flips) on whole-firm F. A = 12, sigma = 0
  is the centralized firm of organization_designs.py; A = B is `human_only` draw for draw.
- decentralized: every unit studies its own flips on its share; all units
  move at once.
- modular(tau, cap): units move as decentralized; on periods t % tau == 0
  units propose and head office compares the non-empty combinations of the
  proposals on F with noise sigma, one look each; "no change" is known
  exactly and costs no look; ties go to no change. cap = 12 looks at every
  combination (at most 7); cap = A < 7 looks at the full set of proposals
  first, then others in random order, at most A looks.
- turn_taking: units as decentralized, but only unit (t - 1) mod 3 may move
  in period t.
- central_recheck(A) (`CR`, plan 14.3): head office studies the
  first A - 1 decisions of the permutation (as centralized(A - 1)), and if
  its best seen option looks like a gain it looks at that option a second
  time; it adopts only if both looks are gains. At most A looks.
- decentral_recheck (`DR`): decentralized, but each unit looks a
  second time at its own pick (noise rho sigma) and moves only if both looks
  are gains.

The second look (plan Amendment 5, section 14)
-------------------------
Second error = r x first error + sqrt(1 - r^2) x fresh error (`recheck_r`).
The fresh error of CR is head office's A-th normal of the period (unused by
its A - 1 options); that of DR comes from a sixth child stream of each firm's
sequence, one normal per unit and period. No earlier stream changes, so every
earlier design gives exactly its earlier results. With r = 1, CR(A) is
centralized(A - 1) and DR is decentralized, path for path.

The bar (plan Amendment 8, 17.2)
------------------------------------------
`ArchDesign.bar` = m is a setting of every design, not a design. An actor
changes something only if the gain it sees, net of the move cost, is above m
times the sd of the noise in the number it judges: sigma for head office,
rho sigma for a unit, the same for each look of a recheck design. In the
modular firm a unit's proposal must pass the unit's bar and head office's
choice head office's. The best option is picked first, on the net gain. m = 0
is every earlier result, path for path.

Memory (plan Amendment 10, section 19)
-----------------------------------------------
`ArchDesign.memory` is a setting of the two head-office designs, off in every
other result. Head office then keeps every look it has taken at each
configuration and rates an option by the average of all of them, the new one
included. The bar is m sigma / sqrt(number of looks at that option). With a
second look it studies A - 1 options, looks again at the one with the best
rating, adds that look to the average and applies the bar once. Old looks stay
after turbulence or a shock: the firm does not know that something changed. It
knows its current performance exactly, as always, but does not store it as a look.
`ArchDesign.learner` = alpha replaces the average by a belief: a normal prior
with the mean and variance of the starting landscape, updated as if the noise
were alpha sigma. It changes if the belief beats current performance by more
than the bar, m sigma / sqrt(looks at that option), with the true sigma.
`ArchDesign.prior_shift` moves the prior mean by so many sds of the landscape.

A firm that finds its own bar (plan Amendment 12, section 21)
----------------------------------------------------------------------
`ArchDesign.own_bar` is a setting of `centralized` without memory. The bar is
then a gain in F, not a multiple of sigma, which the firm does not know.
- "disappointment": the mean of (gain seen - gain got) over all its changes so
  far, never below zero; zero before the first change.
- "test": in periods 1 to TEST_PERIODS the last of the A looks goes to the
  current configuration, whose performance is known. The bar is the root mean
  square of these errors, from the second one on; before, there is none.
`ArchDesign.unit_options` sets how many own options each unit studies for one
design. None: `NoiseParams.unit_attention`, as in every earlier result.

Delay
-----
After an actor changes something it cannot change anything for the next d
periods. Actors: head office (centralized; modular coordination) and each
unit. A unit's clock is set whenever its decisions change, by its own move
or by head office adopting a combination that includes its proposal. A
blocked unit makes no proposal; a blocked head office makes no coordination
decision. A simple form of slow feedback, not a model of planning.

Turbulence and shock
--------------------
Turbulence as in the human-AI model: each period, with probability `turb`,
one random decision's table is redrawn, separately for each firm, before
the firm acts. Shock as in organization_designs.py: after `shock_after`, the tables of
`n_shocked` random decisions are redrawn for every firm on the landscape;
performance is normalized by the current landscape's optimum.

Move cost (Part E)
------------------
Plan 12.3: whoever decides counts h c for an h-flip change, and realized
performance in the period of a change is (F - h c) / max F.

All designs are vectorized over firms; firms from several landscapes can be
run together. Every design faces the same landscapes, turbulence and draws.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.simulation.nk_landscape import NKLandscape
from src.simulation.organization_designs import make_units, shock_landscape

KINDS = ("centralized", "decentralized", "modular", "turn_taking", "central_recheck",
         "decentral_recheck")
N_COMBOS = 7          # non-empty combinations of three unit proposals
ERROR_KINDS = ("normal", "t3")
OWN_BARS = ("disappointment", "test")
TEST_PERIODS = 10     # periods in which a firm with own_bar "test" spends a look on itself
RHO_LEVELS = (1.0, 0.8, 1 / np.sqrt(3), 0.4)


def rho_label(rho: float) -> str:
    return f"{rho:.3g}"


@dataclass(frozen=True)
class ArchDesign:
    """kind: centralized, decentralized, modular or turn_taking.
    attention: A, head office's looks per period (centralized) or the cap on
    the modular head office's looks (12 = every combination).
    tau: modular coordination interval. rho: unit noise / head-office noise.
    bar: m, how large a seen gain must be, in sds of the noise in it.
    memory, learner, prior_shift: head office remembers its looks (see Memory above).
    own_bar: head office finds its own bar. unit_options: own options per unit."""
    kind: str
    attention: int = 12
    tau: int | None = None
    rho: float = 1.0
    bar: float = 0.0
    memory: bool = False
    learner: float | None = None     # alpha
    prior_shift: float = 0.0
    own_bar: str | None = None
    unit_options: int | None = None

    def __post_init__(self):
        if self.memory and self.uses_units:
            raise ValueError("memory is a setting of the head-office designs only")
        if self.learner is not None and (not self.memory or self.learner <= 0):
            raise ValueError("a learner needs memory and alpha > 0")
        if self.prior_shift and self.learner is None:
            raise ValueError("only a learner has a prior")
        if self.own_bar is not None:
            if self.own_bar not in OWN_BARS:
                raise ValueError(f"own_bar must be one of {OWN_BARS}")
            if self.kind != "centralized" or self.memory or self.bar:
                raise ValueError("own_bar belongs to head office with one look, no memory and no m")
            if self.own_bar == "test" and self.attention < 2:
                raise ValueError("a firm that tests its data needs attention >= 2")
        if self.unit_options is not None and not (self.uses_units and self.unit_options >= 1):
            raise ValueError("unit_options is a positive setting of the designs with units")
        if self.bar < 0:
            raise ValueError("bar must be non-negative")
        if self.kind not in KINDS:
            raise ValueError(f"unknown design kind {self.kind!r}")
        if self.kind == "modular" and not (self.tau and self.tau >= 1):
            raise ValueError("modular design needs tau >= 1")
        if not 1 <= self.attention <= 12:
            raise ValueError("attention must lie in 1..12")
        if self.kind == "central_recheck" and self.attention < 2:
            raise ValueError("central_recheck needs attention >= 2")
        if self.rho < 0:
            raise ValueError("rho must be non-negative")

    @property
    def uses_units(self) -> bool:
        return self.kind not in ("centralized", "central_recheck")

    @property
    def name(self) -> str:
        memory = "" if not self.memory else "+mem" if self.learner is None \
            else f"+learn{self.learner:g}"
        shift = f"+prior{self.prior_shift:+g}" if self.prior_shift else ""
        options = f"+u{self.unit_options}" if self.unit_options is not None else ""
        own = f"+{self.own_bar}" if self.own_bar else ""
        return self.base_name + options + memory + shift + own + (f"+m{self.bar:g}" if self.bar else "")

    @property
    def base_name(self) -> str:
        """The name without the bar."""
        if self.kind == "centralized":
            return f"C{self.attention}"
        if self.kind == "central_recheck":
            return f"CR{self.attention}"
        suffix = f"@{rho_label(self.rho)}"
        if self.kind == "decentralized":
            return "D" + suffix
        if self.kind == "decentral_recheck":
            return "DR" + suffix
        if self.kind == "turn_taking":
            return "TT" + suffix
        cap = "" if self.attention >= N_COMBOS else f"cap{self.attention}"
        return f"M{self.tau}{cap}" + suffix


def centralized(a: int = 12) -> ArchDesign:
    return ArchDesign("centralized", attention=a)


def decentralized(rho: float = 1.0) -> ArchDesign:
    return ArchDesign("decentralized", rho=rho)


def modular(tau: int = 4, rho: float = 1.0, cap: int = 12) -> ArchDesign:
    return ArchDesign("modular", attention=cap, tau=tau, rho=rho)


def turn_taking(rho: float = 1.0) -> ArchDesign:
    return ArchDesign("turn_taking", rho=rho)


def central_recheck(a: int = 12) -> ArchDesign:
    return ArchDesign("central_recheck", attention=a)


def decentral_recheck(rho: float = 1.0) -> ArchDesign:
    return ArchDesign("decentral_recheck", rho=rho)


@dataclass(frozen=True)
class NoiseParams:
    """Condition-level settings shared by every design in a run."""
    sigma: float = 0.0           # head office's noise sd, F units
    turb: float = 0.0            # per-period probability of one table redraw
    delay: int = 0               # d
    move_cost: float = 0.0       # c per changed decision (Part E)
    unit_attention: int = 4      # own options each unit studies per period (Part E)
    periods: int = 60
    measure_from: int = 21
    shock_after: int | None = None
    n_shocked: int = 4
    recheck_r: float = 0.0       # r: correlation of a person's first and second error
    errors: str = "normal"       # or "t3": heavy-tailed errors of the same sd

    def validate(self, n: int, unit_size: int) -> None:
        if self.sigma < 0 or self.move_cost < 0 or self.delay < 0:
            raise ValueError("sigma, move_cost and delay must be non-negative")
        if not 0.0 <= self.turb <= 1.0:
            raise ValueError("turb is a probability")
        if not 0.0 <= self.recheck_r <= 1.0:
            raise ValueError("recheck_r must lie in [0, 1]")
        if self.errors not in ERROR_KINDS:
            raise ValueError(f"errors must be one of {ERROR_KINDS}")
        if not 1 <= self.unit_attention <= unit_size:
            raise ValueError(f"unit_attention must lie in 1..{unit_size}")
        if not 1 <= self.measure_from <= self.periods:
            raise ValueError("measure_from must lie in 1..periods")
        if self.shock_after is not None and not 1 <= self.shock_after < self.periods:
            raise ValueError("shock_after must lie in 1..periods - 1")


# ------------------------------------------------------------ environment

def _contributions(tables: np.ndarray, keys: np.ndarray) -> np.ndarray:
    """(2^n, n) contributions of every configuration (as NKLandscape._enumerate)."""
    return tables[np.arange(tables.shape[0]), keys]


class ArchEnvironments:
    """The firms' landscapes as they change: true F and each unit's share of
    F for every configuration, per firm. Firms of several landscapes (same K)
    can be held together; firm f belongs to landscape `land[f]`."""

    def __init__(self, landscapes: list[NKLandscape], firms_per_landscape: int,
                 units: np.ndarray):
        n = landscapes[0].n
        self.n, self.units = n, units
        configs = np.arange(2 ** n)
        bits = (configs[:, None] >> np.arange(n)) & 1
        self.keys = np.stack([ls._local_keys(bits) for ls in landscapes])     # (L, 2^n, n)
        self.land = np.repeat(np.arange(len(landscapes)), firms_per_landscape)
        self.tables = np.repeat(np.stack([ls.contribution_tables for ls in landscapes]),
                                firms_per_landscape, axis=0)                   # (F, n, 2^(K+1))
        n_firms = len(self.land)
        self.unit_of = np.array([next(i for i, u in enumerate(units) if d in u) for d in range(n)])
        self.fitness = np.empty((n_firms, 2 ** n))
        self.share = np.empty((n_firms, 2 ** n, len(units)))
        self.global_max = np.empty(n_firms)
        for li, ls in enumerate(landscapes):
            rows = self.land == li
            self.fitness[rows] = ls.fitness_table
            self.share[rows] = self._shares(_contributions(ls.contribution_tables, self.keys[li]))
            self.global_max[rows] = ls.global_max

    def _shares(self, contrib: np.ndarray) -> np.ndarray:
        """Each unit's share of F: the sum of its contributions over N."""
        return np.stack([contrib[:, u].sum(axis=1) for u in self.units], axis=1) / self.n

    def _recompute(self, f: int) -> None:
        contrib = _contributions(self.tables[f], self.keys[self.land[f]])
        self.fitness[f] = contrib.mean(axis=1)
        self.share[f] = self._shares(contrib)
        self.global_max[f] = self.fitness[f].max()

    def redraw(self, firms, decisions, new_tables) -> None:
        """Turbulence: redraw decision decisions[i]'s table for firm firms[i]."""
        for f, d, table in zip(firms, decisions, new_tables):
            # only the unit that holds decision d sees its share change
            self.tables[f, d] = table
            contrib = _contributions(self.tables[f], self.keys[self.land[f]])
            self.fitness[f] = contrib.mean(axis=1)
            i = self.unit_of[d]
            self.share[f, :, i] = contrib[:, self.units[i]].sum(axis=1) / self.n
            self.global_max[f] = self.fitness[f].max()

    def shock(self, firms, decisions, new_tables) -> None:
        """Replace the tables of `decisions` for every firm in `firms`."""
        for f in firms:
            self.tables[f, decisions] = new_tables
            self._recompute(f)


# ------------------------------------------------------------------ draws

@dataclass
class Draws:
    """One period's draws, shared by every design."""
    flip_order: np.ndarray   # (F, n) permutation of the decisions
    z: np.ndarray            # (F, n) standard normal
    z_combo: np.ndarray      # (F, 7) standard normal, modular head office
    u_combo: np.ndarray      # (F, 7) uniform, order of the capped head office's looks
    z_recheck: np.ndarray | None = None   # (F, U) standard normal, the units' second looks


def _fresh(seq: np.random.SeedSequence) -> np.random.SeedSequence:
    """An unspawned copy, so the children do not depend on earlier spawns."""
    return np.random.SeedSequence(seq.entropy, spawn_key=seq.spawn_key, pool_size=seq.pool_size)


def firm_streams(seq: np.random.SeedSequence):
    """(environment, human, extra) generators. The first two are exactly the
    environment and human streams of hybrid_coupling.firm_streams for the
    same sequence; the extra stream is a fifth child, so it changes neither."""
    env_seq, _train, human_seq, _adviser, extra_seq = _fresh(seq).spawn(5)
    return (np.random.default_rng(env_seq), np.random.default_rng(human_seq),
            np.random.default_rng(extra_seq))


def recheck_stream(seq: np.random.SeedSequence) -> np.random.Generator:
    """The units' second-look stream: a sixth child of the firm's
    sequence, so the five streams above are unchanged."""
    return np.random.default_rng(_fresh(seq).spawn(6)[5])


def heavy_tailed(z: np.ndarray) -> np.ndarray:
    """Plan 16.5: standard normal draws turned into Student t draws
    with 3 degrees of freedom, divided by sqrt(3) so that their sd is 1, by
    matching quantiles. The order of the draws is kept."""
    from scipy.special import ndtr, stdtrit          # here, so other runs do not load scipy
    return np.sign(z) * -stdtrit(3, ndtr(-np.abs(z))) / np.sqrt(3.0)


def second_error(first: np.ndarray, fresh: np.ndarray, r: float) -> np.ndarray:
    """Standard normal second error with correlation r to the first. With
    r = 1 it is the first error exactly."""
    if r == 1.0:
        return first
    return r * first + np.sqrt(1.0 - r * r) * fresh


# ------------------------------------------------------------- decisions

def _head_options(current: np.ndarray, flip_order: np.ndarray, a: int) -> np.ndarray:
    """The first `a` flips of the permutation, in increasing decision index
    (hybrid_coupling._own_options), applied to the current configurations."""
    flips = np.sort(flip_order[:, :a], axis=1)
    return current[:, None] ^ (np.int64(1) << flips)


@dataclass
class State:
    """One design's state across periods."""
    current: np.ndarray       # (F,) configuration
    last_head: np.ndarray     # (F,) period of head office's last change
    last_unit: np.ndarray     # (F, U) period of each unit's last change
    unit_looks: np.ndarray | None = None   # (F,) the units' looks in the last step
    look_sum: np.ndarray | None = None     # (F, 2^n) sum of the looks at each configuration
    look_count: np.ndarray | None = None   # (F, 2^n) their number
    prior: tuple | None = None             # (F, 1) mean and variance of the starting landscape
    error_sum: np.ndarray | None = None    # (F,) sum of the errors (own_bar; "test": squared)
    error_count: np.ndarray | None = None  # (F,) their number
    own_bar: np.ndarray | None = None      # (F,) the bar used in the last step


def head_seen(env: ArchEnvironments, current: np.ndarray, draws: Draws, a: int,
              sigma: float) -> tuple[np.ndarray, np.ndarray]:
    """Head office's A options (F, A) and how it sees them: F + sigma z."""
    rows = np.arange(len(current))
    options = _head_options(current, draws.flip_order, a)
    return options, env.fitness[rows[:, None], options] + sigma * draws.z[:, :a]


def central_step(env: ArchEnvironments, s: State, draws: Draws, design: ArchDesign,
                 p: NoiseParams, t: int):
    """Head office studies A single flips on noisy F (centralized), or A - 1
    and then a second look at its pick (central_recheck). Returns (new
    configs, head-office looks per firm)."""
    rows = np.arange(len(s.current))
    recheck = design.kind == "central_recheck"
    m = design.attention - 1 if recheck else design.attention
    options, seen = head_seen(env, s.current, draws, m, p.sigma)
    score = seen - p.move_cost if p.move_cost else seen
    best = score.argmax(axis=1)
    current_f = env.fitness[rows, s.current]
    needed = current_f + design.bar * p.sigma
    adopt = score[rows, best] > needed
    free = t - s.last_head > p.delay
    adopt &= free
    looks = np.where(free, m, 0)
    if recheck:
        looks = looks + adopt
        pick = options[rows, best]
        z2 = second_error(draws.z[rows, best], draws.z[:, m], p.recheck_r)
        second = env.fitness[rows, pick] + p.sigma * z2
        if p.move_cost:
            second = second - p.move_cost
        adopt &= second > needed
    new = np.where(adopt, options[rows, best], s.current)
    s.last_head = np.where(adopt, t, s.last_head)
    s.unit_looks = np.zeros(len(s.current), dtype=int)
    return new, looks


def own_bar_step(env: ArchEnvironments, s: State, draws: Draws, design: ArchDesign,
                 p: NoiseParams, t: int):
    """central_step for a firm that does not know its noise and finds its own
    bar from its errors (plan 21.3)."""
    rows = np.arange(len(s.current))
    testing = design.own_bar == "test" and t <= TEST_PERIODS
    m = design.attention - testing
    if testing:                                            # the last look: the known current position
        s.error_sum += (p.sigma * draws.z[:, m]) ** 2
        s.error_count += 1
    mean = s.error_sum / np.maximum(s.error_count, 1)
    if design.own_bar == "test":
        s.own_bar = np.where(s.error_count >= 2, np.sqrt(mean), 0.0)
    else:
        s.own_bar = np.maximum(mean, 0.0)
    options, seen = head_seen(env, s.current, draws, m, p.sigma)
    best = seen.argmax(axis=1)
    pick, top = options[rows, best], seen[rows, best]
    adopt = top > env.fitness[rows, s.current] + s.own_bar
    if design.own_bar == "disappointment":                 # gain seen - gain got
        s.error_sum += np.where(adopt, top - env.fitness[rows, pick], 0.0)
        s.error_count += adopt
    s.last_head = np.where(adopt, t, s.last_head)
    s.unit_looks = np.zeros(len(s.current), dtype=int)
    return np.where(adopt, pick, s.current), np.full(len(s.current), design.attention)


def _rating(s: State, rows: np.ndarray, options: np.ndarray, design: ArchDesign,
            sigma: float) -> tuple[np.ndarray, np.ndarray]:
    """What head office thinks of `options` (F, x) after all its looks, and the
    number of looks at each."""
    total, count = s.look_sum[rows, options], s.look_count[rows, options]
    if design.learner is None or sigma == 0:
        return total / count, count
    mean, var = s.prior
    weight = var / (design.learner * sigma) ** 2           # of one look, relative to the prior
    return (mean + weight * total) / (1 + weight * count), count


def memory_step(env: ArchEnvironments, s: State, draws: Draws, design: ArchDesign,
                p: NoiseParams, t: int):
    """central_step for a head office that remembers its looks (plan 19.2)."""
    rows = np.arange(len(s.current))[:, None]
    recheck = design.kind == "central_recheck"
    m = design.attention - recheck
    options, seen = head_seen(env, s.current, draws, m, p.sigma)
    s.look_sum[rows, options] += seen                      # the options of a firm are distinct
    s.look_count[rows, options] += 1
    rating, count = _rating(s, rows, options, design, p.sigma)
    best = rating.argmax(axis=1)[:, None]
    pick = options[rows, best]
    if recheck:
        z2 = second_error(draws.z[rows, best], draws.z[:, m:m + 1], p.recheck_r)
        s.look_sum[rows, pick] += env.fitness[rows, pick] + p.sigma * z2
        s.look_count[rows, pick] += 1
        rating, count = _rating(s, rows, pick, design, p.sigma)
        best = np.zeros_like(best)
    needed = env.fitness[rows, s.current[:, None]] + design.bar * p.sigma / np.sqrt(count[rows, best])
    adopt = (rating[rows, best] > needed)[:, 0]
    s.last_head = np.where(adopt, t, s.last_head)
    s.unit_looks = np.zeros(len(s.current), dtype=int)
    return np.where(adopt, pick[:, 0], s.current), np.full(len(s.current), design.attention)


def _unit_studied(flip_order: np.ndarray, units: np.ndarray, m: int) -> np.ndarray | None:
    """(F, U, size) mask of the own options each unit studies: the first m of
    its decisions in the period's permutation. None if every option is studied."""
    if m >= units.shape[1]:
        return None
    position = np.argsort(flip_order, axis=1)                  # position of each decision
    pos_u = position[:, units]                                 # (F, U, size)
    rank = np.argsort(np.argsort(pos_u, axis=2), axis=2)
    return rank < m


def unit_seen(env: ArchEnvironments, current: np.ndarray, draws: Draws,
              unit_sigma: float) -> np.ndarray:
    """How each unit sees its own single flips (F, U, size): its share of F
    after the flip plus unit_sigma z, with decision j's normal."""
    units = env.units
    unit_idx = np.arange(len(units))
    neighbors = current[:, None, None] ^ (np.int64(1) << units)[None]  # (F, U, size)
    rows = np.arange(len(current))
    payoff = env.share[rows[:, None, None], neighbors, unit_idx[None, :, None]]
    return payoff + unit_sigma * draws.z[:, units] if unit_sigma else payoff


def unit_choices(env: ArchEnvironments, current: np.ndarray, draws: Draws, rho: float,
                 p: NoiseParams, allowed: np.ndarray, recheck: bool = False, bar: float = 0.0,
                 options: int | None = None):
    """Each allowed unit's best seen own flip as a bit mask, if its seen
    change exceeds the move cost and, beyond it, the bar (0 = none), shape
    (F, U); with recheck, the unit looks at its pick a second time and keeps it
    only if that look also does. `options`: how many own options a unit studies
    (None: p.unit_attention). Also returns the units' looks per firm (F,)."""
    options = p.unit_attention if options is None else options
    units = env.units
    unit_idx = np.arange(len(units))
    flip_bits = np.int64(1) << units                                  # (U, size)
    rows = np.arange(len(current))
    seen = unit_seen(env, current, draws, rho * p.sigma)
    score = seen - p.move_cost if p.move_cost else seen
    studied = _unit_studied(draws.flip_order, units, options)
    if studied is not None:
        score = np.where(studied, score, -np.inf)
    best = score.argmax(axis=2)
    top = np.take_along_axis(score, best[..., None], axis=2)[..., 0]
    current_share = env.share[rows, current]                          # (F, U)
    needed = current_share + bar * rho * p.sigma
    improves = (top > needed) & allowed
    looks = allowed.sum(axis=1) * min(options, units.shape[1])
    if recheck:
        looks = looks + improves.sum(axis=1)
        decision = units[unit_idx[None, :], best]                     # (F, U)
        z1 = np.take_along_axis(draws.z, decision, axis=1)
        z2 = second_error(z1, draws.z_recheck, p.recheck_r)
        pick = current[:, None] ^ (np.int64(1) << decision)
        second = env.share[rows[:, None], pick, unit_idx[None, :]] + rho * p.sigma * z2
        if p.move_cost:
            second = second - p.move_cost
        improves &= second > needed
    return np.where(improves, flip_bits[unit_idx[None, :], best], 0), looks


def unit_proposals(env: ArchEnvironments, current: np.ndarray, draws: Draws, rho: float,
                   p: NoiseParams, allowed: np.ndarray) -> np.ndarray:
    """Each allowed unit's best seen own flip as a bit mask, if its seen
    change exceeds the move cost (0 = no proposal). Shape (F, U)."""
    return unit_choices(env, current, draws, rho, p, allowed)[0]


def _units_free(s: State, p: NoiseParams, t: int) -> np.ndarray:
    return t - s.last_unit > p.delay


def unit_step(env: ArchEnvironments, s: State, draws: Draws, design: ArchDesign,
              p: NoiseParams, t: int, only: int | None = None):
    """Units move at once (decentralized), or only unit `only` (turn-taking)."""
    allowed = _units_free(s, p, t)
    if only is not None:
        allowed = allowed & (np.arange(allowed.shape[1]) == only)[None, :]
    masks, s.unit_looks = unit_choices(env, s.current, draws, design.rho, p, allowed,
                                       recheck=design.kind == "decentral_recheck", bar=design.bar,
                                       options=design.unit_options)
    s.last_unit = np.where(masks != 0, t, s.last_unit)
    return s.current ^ masks.sum(axis=1), np.zeros(len(s.current), dtype=int)


# (7, U) the non-empty subsets of three units, in increasing bit order
SUBSETS = ((np.arange(1, 2 ** 3)[:, None] >> np.arange(3)) & 1).astype(np.int64)
SUBSET_BITS = np.arange(1, 2 ** 3)


def coordinate_step(env: ArchEnvironments, s: State, draws: Draws, design: ArchDesign,
                    p: NoiseParams, t: int):
    """Head office compares the non-empty combinations of the unit proposals
    on noisy F; no change is known exactly. Capped: the full set first, then
    the others in random order, at most `attention` looks."""
    rows = np.arange(len(s.current))
    head_free = t - s.last_head > p.delay
    allowed = _units_free(s, p, t) & head_free[:, None]
    proposals, s.unit_looks = unit_choices(env, s.current, draws, design.rho, p, allowed,
                                           bar=design.bar, options=design.unit_options)
    has = proposals != 0
    has_bits = (has * (1 << np.arange(has.shape[1]))).sum(axis=1)                # (F,)
    valid = (SUBSET_BITS[None, :] & ~has_bits[:, None]) == 0                     # (F, 7)
    candidates = s.current[:, None] ^ (proposals @ SUBSETS.T)                    # (F, 7)
    seen = env.fitness[rows[:, None], candidates] + p.sigma * draws.z_combo
    if p.move_cost:
        seen = seen - p.move_cost * SUBSETS.sum(axis=1)[None, :]
    looked = valid
    if design.attention < N_COMBOS:
        priority = np.where(SUBSET_BITS[None, :] == has_bits[:, None], -1.0, draws.u_combo)
        priority = np.where(valid, priority, np.inf)
        rank = np.argsort(np.argsort(priority, axis=1, kind="stable"), axis=1)
        looked = valid & (rank < design.attention)
    score = np.where(looked, seen, -np.inf)
    best = score.argmax(axis=1)
    adopt = score[rows, best] > env.fitness[rows, s.current] + design.bar * p.sigma
    new = np.where(adopt, candidates[rows, best], s.current)
    s.last_head = np.where(adopt, t, s.last_head)
    in_combo = adopt[:, None] & (SUBSETS[best] == 1) & has
    s.last_unit = np.where(in_combo, t, s.last_unit)
    return new, looked.sum(axis=1)


def design_step(env, s, draws, design: ArchDesign, p: NoiseParams, t: int):
    """One period of one design. Returns (new configs, head-office looks);
    the units' looks are left in s.unit_looks."""
    if design.memory:
        return memory_step(env, s, draws, design, p, t)
    if design.own_bar:
        return own_bar_step(env, s, draws, design, p, t)
    if design.kind in ("centralized", "central_recheck"):
        return central_step(env, s, draws, design, p, t)
    if design.kind in ("decentralized", "decentral_recheck"):
        return unit_step(env, s, draws, design, p, t)
    if design.kind == "turn_taking":
        return unit_step(env, s, draws, design, p, t, only=(t - 1) % len(env.units))
    if t % design.tau == 0:
        return coordinate_step(env, s, draws, design, p, t)
    return unit_step(env, s, draws, design, p, t)


# --------------------------------------------------------------- simulate

@dataclass
class ArchRun:
    """Result of the designs on a batch of landscapes, F = L x S firms."""
    performance: dict[str, np.ndarray]          # design -> (F, T + 1) true performance
    land: np.ndarray                            # (F,) landscape index of each firm
    configs: dict[str, np.ndarray] | None = None
    looks: dict[str, np.ndarray] | None = None  # design -> (F, T) head-office looks
    unit_looks: dict[str, np.ndarray] | None = None   # design -> (F, T) units' looks
    mean_head_looks: dict[str, np.ndarray] | None = None   # design -> (F,) per period, 1..T
    mean_unit_looks: dict[str, np.ndarray] | None = None
    own_bars: dict[str, np.ndarray] | None = None     # own_bar designs -> (F, T) the bar used

    def level(self, name: str, measure_from: int) -> np.ndarray:
        return self.performance[name][:, measure_from:].mean(axis=1)


def simulate(landscapes: list[NKLandscape], starts: np.ndarray, designs, params: NoiseParams,
             firm_seqs, shock_seqs=None, units: np.ndarray | None = None,
             keep: bool = False) -> ArchRun:
    """Run `designs` for len(landscapes) x S firms. starts: (L, S). Each
    landscape's firms draw from their own `firm_seqs[l]` (and, with a shock,
    `shock_seqs[l]`, used exactly as in the first design comparison).
    keep=True also returns configurations and looks (for tests)."""
    starts = np.asarray(starts, dtype=np.int64).reshape(len(landscapes), -1)
    n_land, n_start = starts.shape
    n = landscapes[0].n
    units = make_units(n) if units is None else units
    params.validate(n, units.shape[1])
    names = [d.name for d in designs]
    if len(set(names)) != len(names):
        raise ValueError("design names must be distinct")
    if any(d.memory for d in designs) and (params.delay or params.move_cost):
        raise ValueError("memory is defined without a delay or a move cost only")
    if any(d.own_bar for d in designs) and (params.delay or params.move_cost):
        raise ValueError("own_bar is defined without a delay or a move cost only")
    periods = params.periods
    env = ArchEnvironments(landscapes, n_start, units)
    n_firms = n_land * n_start
    rows = np.arange(n_firms)
    streams = [firm_streams(seq) for seq in firm_seqs]
    rechecks = [recheck_stream(seq) for seq in firm_seqs]
    n_units = len(units)
    shocked = None
    if params.shock_after is not None:
        shocked = [shock_landscape(ls, np.random.default_rng(_fresh(sq)), params.n_shocked)
                   for ls, sq in zip(landscapes, shock_seqs)]

    flat = starts.reshape(-1)
    states = {d.name: State(flat.copy(), np.full(n_firms, -10 ** 6),
                            np.full((n_firms, len(units)), -10 ** 6)) for d in designs}
    for d in designs:
        if d.memory:
            s = states[d.name]
            s.look_sum = np.zeros((n_firms, 2 ** n))
            s.look_count = np.zeros((n_firms, 2 ** n), dtype=np.int16)
            mean, var = (env.fitness.mean(axis=1, keepdims=True), env.fitness.var(axis=1, keepdims=True))
            s.prior = (mean + d.prior_shift * np.sqrt(var) if d.prior_shift else mean, var)
        if d.own_bar:
            states[d.name].error_sum = np.zeros(n_firms)
            states[d.name].error_count = np.zeros(n_firms, dtype=int)
    own_bars = {d.name: np.empty((n_firms, periods)) for d in designs if d.own_bar}
    perf = {d.name: np.empty((n_firms, periods + 1)) for d in designs}
    configs = {d.name: np.empty((n_firms, periods + 1), dtype=np.int64) for d in designs} \
        if keep else None
    looks = {d.name: np.zeros((n_firms, periods), dtype=int) for d in designs} if keep else None
    unit_looks = {d.name: np.zeros((n_firms, periods), dtype=int) for d in designs} \
        if keep else None
    head_total = {d.name: np.zeros(n_firms) for d in designs}
    unit_total = {d.name: np.zeros(n_firms) for d in designs}
    for d in designs:
        perf[d.name][:, 0] = env.fitness[rows, flat] / env.global_max
        if keep:
            configs[d.name][:, 0] = flat

    table_size = landscapes[0].contribution_tables.shape[1]
    for t in range(1, periods + 1):
        if shocked is not None and t == params.shock_after + 1:
            for li, sh in enumerate(shocked):
                dec = sh.shocked_decisions
                env.shock(np.flatnonzero(env.land == li), dec, sh.contribution_tables[dec])
        # turbulence, the human's draws and the head office's extra draws,
        # landscape by landscape in fixed shapes (as hybrid_coupling.simulate)
        hits, hit_dec, hit_tab = [], [], []
        flip_order = np.empty((n_firms, n), dtype=np.int64)
        z = np.empty((n_firms, n))
        z_combo = np.empty((n_firms, N_COMBOS))
        u_combo = np.empty((n_firms, N_COMBOS))
        z_recheck = np.empty((n_firms, n_units))
        for li, (env_rng, human_rng, extra_rng) in enumerate(streams):
            sl = slice(li * n_start, (li + 1) * n_start)
            u = env_rng.random(n_start)
            dec = env_rng.integers(n, size=n_start)
            tab = env_rng.random((n_start, table_size))
            hit = np.flatnonzero(u < params.turb)
            if hit.size:
                hits.append(hit + li * n_start)
                hit_dec.append(dec[hit])
                hit_tab.append(tab[hit])
            flip_order[sl] = np.argsort(human_rng.random((n_start, n)), axis=1)
            z[sl] = human_rng.standard_normal((n_start, n))
            z_combo[sl] = extra_rng.standard_normal((n_start, N_COMBOS))
            u_combo[sl] = extra_rng.random((n_start, N_COMBOS))
            z_recheck[sl] = rechecks[li].standard_normal((n_start, n_units))
        if hits:
            env.redraw(np.concatenate(hits), np.concatenate(hit_dec), np.concatenate(hit_tab))
        if params.errors == "t3":
            z, z_combo, z_recheck = (heavy_tailed(v) for v in (z, z_combo, z_recheck))
        draws = Draws(flip_order, z, z_combo, u_combo, z_recheck)
        for d in designs:
            s = states[d.name]
            previous = s.current
            s.current, spent = design_step(env, s, draws, d, params, t)
            head_total[d.name] += spent
            unit_total[d.name] += s.unit_looks
            if d.own_bar:
                own_bars[d.name][:, t - 1] = s.own_bar
            raw = env.fitness[rows, s.current]
            if params.move_cost:
                raw = raw - params.move_cost * np.bitwise_count(s.current ^ previous)
            perf[d.name][:, t] = raw / env.global_max
            if keep:
                configs[d.name][:, t] = s.current
                looks[d.name][:, t - 1] = spent
                unit_looks[d.name][:, t - 1] = s.unit_looks
    return ArchRun(perf, env.land, configs, looks, unit_looks,
                   {k: v / periods for k, v in head_total.items()},
                   {k: v / periods for k, v in unit_total.items()}, own_bars)


def landscape_streams(seed: int, structure: str, k: int, n_landscapes: int):
    """Per landscape: (landscape seq, start seq, firm seq, shock seq), from
    SeedSequence([seed, 5, structure index, K]) (plan 13.2)."""
    from src.simulation.nk_landscape import STRUCTURES
    cell = np.random.SeedSequence([seed, 5, STRUCTURES.index(structure), k])
    return [l_seq.spawn(4) for l_seq in cell.spawn(n_landscapes)]


def build_landscapes(seqs, n: int, k: int, structure: str, n_starts: int):
    """Landscapes and (L, S) starts from `landscape_streams` entries."""
    lands = [NKLandscape(n, k, structure, seed=s[0]) for s in seqs]
    starts = np.stack([np.random.default_rng(s[1]).integers(2 ** n, size=n_starts)
                       for s in seqs])
    return lands, starts
