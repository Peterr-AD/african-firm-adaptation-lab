"""Human-AI decision rights: a human manager, a learned AI system, and six
allocations of proposal and decision rights between them. The core
contribution of the project (model design, section 6).

Setting
-------
One firm on an NK landscape (N = 12) makes one decision per period. It knows
the raw performance F of its current configuration from operating, but not
the performance of alternatives. Each period, with probability `turb`, one
randomly chosen decision has its contribution table redrawn (turbulence);
the dependency structure is kept.

Timing of period t = 1..T:
  1. turbulence may redraw one decision's table (the landscape for period t);
  2. the design proposes and decides on that landscape;
  3. performance is recorded as F_t(config) / max F_t (normalized by the
     current landscape's optimum);
  4. if t is a multiple of `retrain_every` (and t < T), the AI is retrained
     on the landscape as it stands. The AI is first trained at t = 0.

Human manager
-------------
Generates `budget` (B) randomly chosen distinct single flips per period
(limited attention). Evaluates an option as its true F plus fresh noise,
Normal(0, sigma_h): the manager sees today's landscape, imprecisely. Each
evaluation is one "look"; no design spends more than B looks per period.

AI system
---------
A ridge regression (intercept not penalized) on the 12 main effects and 66
pairwise interactions of the decisions, coded -1/+1. It is trained on
`n_train` configurations drawn uniformly at random (with replacement) whose
F is observed with Normal(0, `train_noise`) noise. At every training the
ridge penalty is chosen from `RIDGE_GRID` by leave-one-out cross-validation
on that training's data only (plan Amendment 2; `tune_ridge=False` gives
the first AI with the penalty fixed at `ridge_penalty` = 1). It
considers every configuration within `ai_radius` flips of the current one
(298 options for radius 3) and proposes the one it rates highest, if that
beats its own rating of the current configuration. Its two failure modes
come out of the model itself: it cannot represent interactions above pairs
(misspecified when K >= 2), and it keeps its beliefs after the landscape
moves until it is retrained.

Designs (all with the same human budget B)
------------------------------------------
- human_only: the human evaluates B own options and adopts the best noisy
  evaluation if it beats current F.
- ai_only: the AI's proposal is adopted.
- ai_advisory: the human evaluates B - 1 own options plus the AI proposal and
  decides as in human_only. If the AI has no proposal the human looks at B
  own options. If the AI proposal is a single flip, the human's own options
  are drawn from the other flips, so the B options are always distinct.
- ai_authority: the AI decides; the human spends all B looks on the proposal
  (noise averaged over B draws) and blocks it only if they see a loss
  larger than `flag`.
- human_contestation: the AI proposes; the human spends all B looks on the
  proposal and lets it go ahead only if they see a gain.
- hybrid_voting: the options of ai_advisory; the firm picks the option with
  the largest weighted average of the human's estimated gain (noisy
  evaluation minus current F) and the AI's estimated gain (its rating of the
  option minus its rating of the current configuration), with weight
  `ai_vote_weight` on the AI (0.5 = equal weights), and adopts it if that
  average is positive.

Controls (plan Amendment 1)
-----------------------------------
Two advisory designs that change only the adviser. Both follow the
ai_advisory rule with the same budget B: the human evaluates B - 1 own
single flips plus the adviser's proposal and adopts the best noisy
evaluation if it beats current F.
- random_advisory: the adviser proposes a configuration drawn uniformly from
  the moves of 1..ai_radius flips (298 options at radius 3), every period.
  It never consults the learned model. It isolates breadth: the value of
  seeing any distant option.
- short_ai_advisory: the adviser is the same trained AI, restricted to
  single flips (its best-rated neighbour, if rated above the current
  configuration). It isolates information without breadth.
Breadth effect = random_advisory - human_only; information effect =
ai_advisory - random_advisory.

Option-supply designs (plan Amendment 3, 12.2)
------------------------------------------------------
The human brings no options of their own and judges options the AI supplies,
one look each, adopting the best noisy evaluation if it beats current F.
- shortlist_stops: the AI's B highest-rated configurations within ai_radius
  flips, keeping only those it rates above the current one (supply stops
  when it sees nothing better; looks = options shown).
- shortlist_always: the AI's B highest-rated configurations within
  ai_radius, whatever their rating (always B looks).
- ranked_single: the B single flips the AI rates highest (always B looks).
They separate "the manager must bring their own ideas" from "the firm needs
a steady supply of options to judge".

Second-look designs (plan Amendment 5, 14.3)
-----------------------------------------------------
The human looks at their own pick a second time and adopts it only if both
looks are gains (net of cost), within the same budget B:
- human_recheck: B - 1 own options (the first B - 1 of the permutation, with
  the first B - 1 normals), then a second look at the pick.
- advisory_recheck: the advisory options with B - 1 looks (the AI's proposal
  and B - 2 own options; B - 1 own options if the AI proposes nothing), then a
  second look at the pick.
Second error = r x first + sqrt(1 - r^2) x fresh (`recheck_r`); the fresh
normal is the period's B-th, which the B - 1 options do not use. Looks:
B - 1, plus 1 when the pick looked like a gain. Both need B >= 2.

Voting with a second look (plan Amendment 6, 15.3)
-----------------------------------------------------------
- voting_recheck: the options of advisory_recheck, scored as in
  hybrid_voting. If the best score is above 0 the human looks at that option
  a second time, with the error above, and the score is recomputed with the
  second evaluation in place of the first (the AI's rating and the cost do
  not change). Adopted only if this score is also above 0. At most B looks.

Move cost (plan Amendment 3, 12.3)
------------------------------------------
Changing one decision costs `move_cost` (c), paid once in the period of the
change; a move of h flips costs h c. Whoever decides counts it: the AI ranks
options by rating minus cost and proposes only if that beats its rating of
the current configuration; the human adopts the option with the largest
noisy evaluation minus cost if that beats current F; authority blocks if
the perceived loss including the cost exceeds `flag`; voting subtracts the
cost from the weighted gain. Realized performance in the period of a change
is (F - h c) / max F. With c = 0 every path is exactly as before.

Accuracy dial (plan Amendment 7, 16.4)
-----------------------------------------------
A test mode, not a design. With `ai_error` = s the learned model is replaced
by the true F of every configuration plus an error: Normal(0, s), independent
across configurations, fixed per firm and configuration, redrawn at each
retraining. The rating follows the landscape when it changes, so this AI
never goes stale. The error's standard normals come from the training stream
in a fixed shape, so they are the same at every s. `ai_error` = None (the
default) is the learned AI, exactly as before.

The bar (plan Amendment 8, 17.2)
------------------------------------------
A setting of every design, not a design. With `bar` = m whoever makes a change
makes it only if the gain they see, net of the move cost, is above m times the
sd of the noise in the number they judge: sigma_h for one look, and for each
look of a recheck design; (1 - ai_vote_weight) sigma_h for voting;
sigma_h / sqrt(B) for contestation; the AI's own leave-one-out error for
ai_only. The cost comes off first and the best option is picked on the net
gain. The AI's proposals to a human have no bar, and ai_authority keeps its
loss flag whatever m is. m = 0 is every earlier result, path for path.
`simulate(..., bars=...)` runs several bars side by side on the same draws.

Robustness options
---------------------------
- ai_order = 3 adds the 220 three-way interactions to the AI's features.
- training = "own_history": the first training uses n_train random draws as
  in the main specification; every retraining uses only the firm's own
  history, the configuration it occupied in each period 0..t (duplicates
  kept) labelled with the raw F realized in that period plus label noise.
  Each design then has its own AI, trained on its own trajectory.

Pairing
-------
All randomness is drawn per firm from four independent streams (landscape
changes, AI training data, the human's flip choices and noise, the random
adviser's draws) in fixed
shapes that do not depend on the design, on B or on which designs are run.
Every design therefore faces the same landscapes, shocks, training data and
noise draws, and a design run alone gives exactly what it gives when run
with the others. With sigma_h = 0, B = N and turb = 0, human_only is the
steepest-ascent agent.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import combinations

import numpy as np

from src.simulation.nk_landscape import NKLandscape

HUMAN_ONLY = "human_only"
AI_ONLY = "ai_only"
AI_ADVISORY = "ai_advisory"
AI_AUTHORITY = "ai_authority"
HUMAN_CONTESTATION = "human_contestation"
HYBRID_VOTING = "hybrid_voting"
SINGLE_AGENT_DESIGNS = (HUMAN_ONLY, AI_ONLY)
HYBRID_DESIGNS = (AI_ADVISORY, AI_AUTHORITY, HUMAN_CONTESTATION, HYBRID_VOTING)
DESIGNS = SINGLE_AGENT_DESIGNS + HYBRID_DESIGNS
RANDOM_ADVISORY = "random_advisory"
SHORT_AI_ADVISORY = "short_ai_advisory"
CONTROL_DESIGNS = (RANDOM_ADVISORY, SHORT_AI_ADVISORY)
ALL_DESIGNS = DESIGNS + CONTROL_DESIGNS          # the designs and their controls
SHORTLIST_STOPS = "shortlist_stops"
SHORTLIST_ALWAYS = "shortlist_always"
RANKED_SINGLE = "ranked_single"
SUPPLY_DESIGNS = (SHORTLIST_STOPS, SHORTLIST_ALWAYS, RANKED_SINGLE)
ALWAYS_ON_DESIGNS = (SHORTLIST_ALWAYS, RANKED_SINGLE)
DESIGNS_WITH_SUPPLY = ALL_DESIGNS + SUPPLY_DESIGNS      # with the option-supply designs
HUMAN_RECHECK = "human_recheck"
ADVISORY_RECHECK = "advisory_recheck"
RECHECK_DESIGNS = (HUMAN_RECHECK, ADVISORY_RECHECK)
DESIGNS_WITH_RECHECK = DESIGNS_WITH_SUPPLY + RECHECK_DESIGNS  # with the designs that look twice
VOTING_RECHECK = "voting_recheck"
SECOND_LOOK_DESIGNS = RECHECK_DESIGNS + (VOTING_RECHECK,)   # the designs that depend on r
EVERY_DESIGN = DESIGNS_WITH_RECHECK + (VOTING_RECHECK,)         # every design; the list is closed
SHORT_RADIUS = 1
FIT_BATCH = 2_500_000        # feature values per fitting batch, to limit memory (same results)
# Amendment 2: the ridge penalty is chosen from this grid by leave-one-out
# cross-validation at every training (ascending, so ties go to the smaller).
RIDGE_GRID = (0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0)
TRAINING_MODES = ("random", "own_history")
DESIGN_LABELS = {
    HUMAN_ONLY: "Human only", AI_ONLY: "AI only", AI_ADVISORY: "AI advisory",
    AI_AUTHORITY: "AI authority", HUMAN_CONTESTATION: "Human contestation",
    HYBRID_VOTING: "Hybrid voting", RANDOM_ADVISORY: "Random adviser",
    SHORT_AI_ADVISORY: "Short-range AI adviser",
    SHORTLIST_STOPS: "Shortlist, stops", SHORTLIST_ALWAYS: "Shortlist, always on",
    RANKED_SINGLE: "Ranked single, always on",
    HUMAN_RECHECK: "Human, rechecks", ADVISORY_RECHECK: "Advisory, rechecks",
    VOTING_RECHECK: "Voting, rechecks",
}


@dataclass(frozen=True)
class HybridParams:
    """Every parameter of the human-AI model. Defaults are the midpoint
    (unevenness 0.5) of `UnevennessDial` for the four varied parameters and
    the settled design values for the rest."""
    # Varied by institutional conditions
    sigma_h: float = 0.07        # sd of the human's evaluation noise, raw F units
    budget: int = 4              # B: human evaluations ("looks") per period
    n_train: int = 450           # configurations the AI is trained on, per (re)training
    turb: float = 0.15           # per-period probability that one decision's table is redrawn
    # Fixed design choices
    train_noise: float = 0.02    # sd of observation noise on the AI's training labels
    tune_ridge: bool = True      # choose the ridge penalty from RIDGE_GRID by leave-one-out CV
    ridge_penalty: float = 1.0   # the fixed penalty used when tune_ridge is False (the first runs)
    ai_radius: int = 3           # the AI searches every configuration within this many flips
    retrain_every: int = 20      # periods between AI retrainings
    flag: float = 0.10           # authority: the human blocks a proposal seen to lose more than this
    ai_vote_weight: float = 0.5  # voting: weight on the AI's estimated gain
    move_cost: float = 0.0       # c: cost per changed decision, paid in the period of the change
    periods: int = 60            # T
    measure_from: int = 21       # performance is averaged over periods measure_from..T
    # Robustness options
    ai_order: int = 2            # highest interaction order in the AI's features (2 or 3)
    training: str = "random"     # "random" draws or the firm's "own_history"
    # correlation between the human's first and second error on an option
    recheck_r: float = 0.0
    # the accuracy dial. None = the learned AI; s >= 0 = true F plus an error of sd s
    ai_error: float | None = None
    # the bar m, in multiples of the sd of the noise in the number judged
    bar: float = 0.0

    def validate(self, n: int) -> None:
        if self.bar < 0:
            raise ValueError("bar must be non-negative")
        if self.ai_error is not None and (self.ai_error < 0 or self.training != "random"):
            raise ValueError("ai_error must be non-negative and needs training='random'")
        if self.ai_order not in (2, 3):
            raise ValueError(f"ai_order must be 2 or 3, got {self.ai_order}")
        if self.training not in TRAINING_MODES:
            raise ValueError(f"training must be one of {TRAINING_MODES}")
        if not 1 <= self.budget <= n:
            raise ValueError(f"budget must lie in 1..{n}, got {self.budget}")
        if self.move_cost < 0:
            raise ValueError("move_cost must be non-negative")
        if self.sigma_h < 0 or self.train_noise < 0:
            raise ValueError("noise sds must be non-negative")
        if not 0.0 <= self.turb <= 1.0:
            raise ValueError("turb is a probability")
        if self.ridge_penalty <= 0:
            raise ValueError("ridge_penalty must be positive")
        if self.n_train < 1 or self.retrain_every < 1:
            raise ValueError("n_train and retrain_every must be positive")
        if not 1 <= self.ai_radius <= n:
            raise ValueError(f"ai_radius must lie in 1..{n}")
        if not 0.0 <= self.ai_vote_weight <= 1.0:
            raise ValueError("ai_vote_weight must lie in [0, 1]")
        if not 0.0 <= self.recheck_r <= 1.0:
            raise ValueError("recheck_r must lie in [0, 1]")
        if not 1 <= self.measure_from <= self.periods:
            raise ValueError("measure_from must lie in 1..periods")


@dataclass(frozen=True)
class UnevennessDial:
    """The prototype's single unevenness dial u in [0, 1]: moves the four
    varied parameters together, linearly from their u = 0 to their u = 1
    values (budget rounded to an integer, n_train too). A convenience
    diagonal through the parameter space, not the project's measure of
    institutions, which keeps the four channels separate."""
    sigma_h: tuple[float, float] = (0.02, 0.12)
    n_train: tuple[int, int] = (800, 100)
    turb: tuple[float, float] = (0.0, 0.3)
    budget: tuple[int, int] = (6, 2)

    def params(self, u: float, base: HybridParams = HybridParams()) -> HybridParams:
        if not 0.0 <= u <= 1.0:
            raise ValueError(f"unevenness must lie in [0, 1], got {u}")

        def lerp(pair):
            return pair[0] + (pair[1] - pair[0]) * u

        return replace(base, sigma_h=lerp(self.sigma_h), turb=lerp(self.turb),
                       n_train=int(round(lerp(self.n_train))),
                       budget=int(round(lerp(self.budget))))


# ------------------------------------------------------------------ the AI

@lru_cache(maxsize=None)
def pairwise_features(n: int) -> np.ndarray:
    """Design matrix of every configuration: n main effects and n(n-1)/2
    pairwise products, inputs coded -1/+1. Shape (2^n, n + n(n-1)/2)."""
    configs = np.arange(2 ** n)
    x = 2.0 * ((configs[:, None] >> np.arange(n)) & 1) - 1.0
    pairs = list(combinations(range(n), 2))
    inter = np.stack([x[:, i] * x[:, j] for i, j in pairs], axis=1)
    features = np.concatenate([x, inter], axis=1)
    features.setflags(write=False)
    return features


@lru_cache(maxsize=None)
def interaction_features(n: int, order: int) -> np.ndarray:
    """Features up to `order`: order 2 is `pairwise_features`; order 3 adds
    the n(n-1)(n-2)/6 three-way products (220 for n = 12)."""
    if order == 2:
        return pairwise_features(n)
    if order != 3:
        raise ValueError("order must be 2 or 3")
    configs = np.arange(2 ** n)
    x = 2.0 * ((configs[:, None] >> np.arange(n)) & 1) - 1.0
    triples = np.stack([x[:, i] * x[:, j] * x[:, k]
                        for i, j, k in combinations(range(n), 3)], axis=1)
    features = np.concatenate([pairwise_features(n), triples], axis=1)
    features.setflags(write=False)
    return features


@lru_cache(maxsize=None)
def flip_masks(n: int, radius: int) -> np.ndarray:
    """Bit masks of every move of 1..radius flips, fewest flips first, so
    ties in the AI's ratings go to the smallest move."""
    masks = [sum(1 << j for j in combo)
             for r in range(1, radius + 1) for combo in combinations(range(n), r)]
    out = np.array(masks, dtype=np.int64)
    out.setflags(write=False)
    return out


def fit_pairwise_ridge(x: np.ndarray, y: np.ndarray,
                       penalty: float) -> tuple[np.ndarray, np.ndarray]:
    """Ridge regression with an unpenalized intercept, batched over firms.
    x: (S, m, p) features, y: (S, m) labels. Returns (coef (S, p),
    intercept (S,)). Centering x and y and solving
    (Xc'Xc + penalty I) b = Xc'yc gives exactly the ridge solution in which
    the intercept is not penalized."""
    x_mean = x.mean(axis=1, keepdims=True)
    y_mean = y.mean(axis=1, keepdims=True)
    xc, yc = x - x_mean, y - y_mean
    xt = xc.transpose(0, 2, 1)
    gram = xt @ xc + penalty * np.eye(x.shape[2])
    coef = np.linalg.solve(gram, xt @ yc[..., None])[..., 0]
    intercept = y_mean[:, 0] - (x_mean[:, 0, :] * coef).sum(axis=1)
    return coef, intercept


def loo_ridge(x: np.ndarray, y: np.ndarray, grid=RIDGE_GRID) -> dict[str, np.ndarray]:
    """Ridge regression with an unpenalized intercept and the penalty chosen
    by leave-one-out cross-validation, batched over firms (Amendment 2).

    x: (S, m, p) features, y: (S, m) labels; only these enter the choice.
    For each penalty in `grid`, the leave-one-out residual of observation i
    is e_i / (1 - h_ii) (exact for ridge), with e_i the in-sample residual
    and h_ii = 1/m + xc_i'(Xc'Xc + penalty I)^-1 xc_i the leverage of the
    model with an unpenalized intercept (xc: centred features). The penalty
    with the smallest mean squared leave-one-out residual is used; a tie
    goes to the earlier (smaller) penalty. One eigendecomposition of Xc'Xc
    per firm serves every penalty.

    Returns coef (S, p), intercept (S,), penalty (S,) chosen, and loo_mse
    (S, len(grid))."""
    grid = np.asarray(grid, dtype=float)
    n_obs = x.shape[1]
    x_mean = x.mean(axis=1, keepdims=True)
    y_mean = y.mean(axis=1, keepdims=True)
    xc, yc = x - x_mean, y - y_mean
    eig, vec = np.linalg.eigh(xc.transpose(0, 2, 1) @ xc)           # (S, p), (S, p, p)
    eig = np.maximum(eig, 0.0)
    xv = xc @ vec                                                    # (S, m, p)
    proj = np.einsum("smp,sm->sp", xv, yc)                           # V'Xc'yc
    inv = 1.0 / (eig[:, :, None] + grid)                             # (S, p, G)
    fitted = xv @ (proj[:, :, None] * inv)                           # (S, m, G)
    leverage = 1.0 / n_obs + (xv ** 2) @ inv                         # (S, m, G)
    with np.errstate(divide="ignore", invalid="ignore"):
        loo = (yc[:, :, None] - fitted) / (1.0 - leverage)
    loo_mse = np.nan_to_num((loo ** 2).mean(axis=1), nan=np.inf)     # (S, G)
    best = loo_mse.argmin(axis=1)
    rows = np.arange(x.shape[0])
    coef = np.einsum("spq,sq->sp", vec, proj * inv[rows, :, best])
    intercept = y_mean[:, 0] - (x_mean[:, 0, :] * coef).sum(axis=1)
    return {"coef": coef, "intercept": intercept, "penalty": grid[best], "loo_mse": loo_mse}


def train_ai(fitness: np.ndarray, rng_configs: np.random.Generator,
             rng_noise: np.random.Generator, params: HybridParams,
             return_penalty: bool = False, return_loo: bool = False):
    """Train one AI per firm on its current landscape and return its rating
    of every configuration. fitness: (S, 2^n) true raw F per firm.
    Returns (S, 2^n), and with return_penalty=True also the penalty used
    per firm (S,), or with return_loo=True its leave-one-out error (S,)."""
    n_firms, n_configs = fitness.shape
    idx = rng_configs.integers(n_configs, size=(n_firms, params.n_train))
    noise = rng_noise.standard_normal((n_firms, params.n_train))
    y = np.take_along_axis(fitness, idx, axis=1) + params.train_noise * noise
    ratings, penalty, loo = _fit_ai(idx, y, int(np.log2(n_configs)), params)
    if return_loo:
        return ratings, loo
    return (ratings, penalty) if return_penalty else ratings


def fit_ai(idx: np.ndarray, y: np.ndarray, n: int,
           params: HybridParams) -> tuple[np.ndarray, np.ndarray]:
    """Fit the AI on configurations idx (S, m) with labels y (S, m). Returns
    its rating of every configuration (S, 2^n) and the penalty used (S,).
    The features are those of order `params.ai_order`. With tune_ridge the
    penalty is chosen by `loo_ridge`; otherwise it is `ridge_penalty`,
    fitted exactly as in the first runs."""
    return _fit_ai(idx, y, n, params)[:2]


def _fit_ai(idx: np.ndarray, y: np.ndarray, n: int, params: HybridParams):
    """`fit_ai`, and as a third result the root mean squared leave-one-out
    error of the chosen penalty (S,): the AI's own estimate of how far off its
    predictions of new cases are (nan with a fixed penalty)."""
    features = interaction_features(n, params.ai_order)
    n_firms, batch = len(idx), max(1, FIT_BATCH // (idx.shape[1] * features.shape[1]))
    if params.tune_ridge and n_firms > batch:      # large models: a few firms at a time
        parts = [_fit_ai(idx[i:i + batch], y[i:i + batch], n, params)
                 for i in range(0, n_firms, batch)]
        return tuple(np.concatenate(p) for p in zip(*parts))
    x = features[idx]
    if params.tune_ridge:
        fit = loo_ridge(x, y)
        coef, intercept, penalty = fit["coef"], fit["intercept"], fit["penalty"]
        loo = np.sqrt(fit["loo_mse"].min(axis=1))
    else:
        coef, intercept = fit_pairwise_ridge(x, y, params.ridge_penalty)
        penalty = np.full(len(idx), params.ridge_penalty)
        loo = np.full(len(idx), np.nan)
    return coef @ features.T + intercept[:, None], penalty, loo


def fit_ratings(idx: np.ndarray, y: np.ndarray, n: int, params: HybridParams) -> np.ndarray:
    """Fit the AI on configurations idx (S, m) with labels y (S, m) and
    return its rating of every configuration, (S, 2^n)."""
    return fit_ai(idx, y, n, params)[0]


def ai_prediction_error(landscape_fitness: np.ndarray, predicted: np.ndarray) -> np.ndarray:
    """Root mean squared error of the AI's ratings against true raw F over
    all configurations, per firm. Inputs (S, 2^n) or (2^n,)."""
    return np.sqrt(np.mean((predicted - landscape_fitness) ** 2, axis=-1))


# ------------------------------------------------------- the environment

class FirmEnvironments:
    """The S firms' landscapes as they change. Every firm starts on the same
    NK landscape and receives its own turbulence; dependencies are fixed, so
    each decision's lookup key for every configuration is precomputed."""

    def __init__(self, landscape: NKLandscape, n_firms: int):
        self.n, self.k = landscape.n, landscape.k
        configs = np.arange(2 ** self.n)
        bits = (configs[:, None] >> np.arange(self.n)) & 1
        self.keys = landscape._local_keys(bits)                      # (2^n, n)
        self.tables = np.repeat(landscape.contribution_tables[None], n_firms, axis=0)
        self.fitness = np.repeat(landscape.fitness_table[None], n_firms, axis=0)
        self.global_max = np.full(n_firms, landscape.global_max)
        # each firm's (2^n, n) contributions, so a redraw changes one column.
        # Copies keep the array's memory layout, on which the last digit of
        # the row means depends.
        first = landscape.contribution_tables[np.arange(self.n), self.keys]
        self.contrib = [first.copy(order="K") for _ in range(n_firms)]

    def redraw(self, firms: np.ndarray, decisions: np.ndarray, new_tables: np.ndarray) -> None:
        """Redraw decision `decisions[i]`'s contribution table for firm
        `firms[i]` and recompute that firm's fitness exactly (the same
        operations as NKLandscape._enumerate)."""
        for f, d, table in zip(firms, decisions, new_tables):
            self.tables[f, d] = table
            self.contrib[f][:, d] = table[self.keys[:, d]]
            self.fitness[f] = self.contrib[f].mean(axis=1)
            self.global_max[f] = self.fitness[f].max()


@dataclass
class PeriodDraws:
    """The human's random draws for one period, shared by every design."""
    flip_order: np.ndarray  # (S, n) a random permutation of the decisions per firm
    noise: np.ndarray       # (S, n) standard normal; the first B are used
    adviser: np.ndarray | None = None  # (S,) uniform [0, 1): the random adviser's pick


def _random_proposal(current: np.ndarray, draws: PeriodDraws, n: int,
                     radius: int) -> np.ndarray:
    """The random adviser's proposal: a move drawn uniformly from the
    moves of 1..radius flips. Uses only its own uniform draw, never the AI."""
    masks = flip_masks(n, radius)
    pick = np.minimum((draws.adviser * len(masks)).astype(np.int64), len(masks) - 1)
    return current ^ masks[pick]


def _own_options(current: np.ndarray, order: np.ndarray, count: int) -> np.ndarray:
    """The first `count` flips of `order`, in increasing decision index,
    applied to the current configurations. Shape (S, count)."""
    flips = np.sort(order[:, :count], axis=1)
    return current[:, None] ^ (np.int64(1) << flips)


def _human_options(current: np.ndarray, draws: PeriodDraws, budget: int,
                   proposal: np.ndarray, has_proposal: np.ndarray) -> np.ndarray:
    """Options the human evaluates in ai_advisory and hybrid_voting, shape
    (S, budget). With an AI proposal: B - 1 own single flips (avoiding the
    proposal if it is itself a single flip) and the proposal last. Without
    one: B own single flips."""
    without = _own_options(current, draws.flip_order, budget)
    move = proposal ^ current
    single = has_proposal & (move > 0) & ((move & (move - 1)) == 0)
    flip_of_proposal = np.where(single, np.log2(np.maximum(move, 1)).astype(np.int64), -1)
    is_dup = draws.flip_order == flip_of_proposal[:, None]
    reordered = np.take_along_axis(draws.flip_order,
                                   np.argsort(is_dup, axis=1, kind="stable"), axis=1)
    with_ai = np.concatenate([_own_options(current, reordered, budget - 1),
                              proposal[:, None]], axis=1)
    return np.where(has_proposal[:, None], with_ai, without)


def n_flips(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Number of decisions that differ between configurations a and b."""
    return np.bitwise_count(np.bitwise_xor(a, b)).astype(np.int64)


def _cost(params: "HybridParams", options: np.ndarray, current: np.ndarray) -> np.ndarray | float:
    """Move cost of reaching each option (S, m) from current (S,); 0 if c = 0."""
    if not params.move_cost:
        return 0.0
    return params.move_cost * n_flips(options, current[:, None])


class AIState:
    """The AI's current beliefs: its rating of every configuration for each
    firm, fixed between retrainings. loo_error: its leave-one-out error, one
    per row of `current` below, where one is known. firms: the row of `ratings`
    that each row of `current` uses (its own, unless several copies of a firm
    share one AI)."""

    def __init__(self, ratings: np.ndarray, radius: int, n: int,
                 loo_error: np.ndarray | None = None, firms: np.ndarray | None = None):
        self.ratings = ratings
        self.loo_error = loo_error
        self.firms = np.arange(len(ratings)) if firms is None else firms
        self.n = n
        self.masks = flip_masks(n, radius)

    def _rated(self, current: np.ndarray, radius: int | None, cost: float):
        """Candidates within the radius (S, M) and their rating net of the
        move cost (S, M), in the order of flip_masks."""
        masks = self.masks if radius is None else flip_masks(self.n, radius)
        rows = self.firms[:, None]
        candidates = current[:, None] ^ masks[None, :]
        # ratings[rows, candidates], faster
        rated = self.ratings.ravel().take(candidates + self.ratings.shape[1] * rows)
        if cost:
            rated = rated - cost * np.bitwise_count(masks)[None, :]
        return candidates, rated

    def propose(self, current: np.ndarray, radius: int | None = None,
                cost: float = 0.0, margin=0.0) -> tuple[np.ndarray, np.ndarray]:
        """(proposal (S,), has_proposal (S,)): the configuration within the
        radius (the AI's own, unless given) with the best rating net of the
        move cost, if that beats its rating of the current configuration (by
        more than `margin`, the bar of ai_only)."""
        rows = np.arange(len(current))[:, None]
        candidates, rated = self._rated(current, radius, cost)
        best = rated.argmax(axis=1)
        proposal = candidates[rows[:, 0], best]
        has = rated[rows[:, 0], best] > self.ratings[self.firms, current] + margin
        return np.where(has, proposal, current), has

    def top(self, current: np.ndarray, count: int, radius: int | None = None,
            cost: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
        """The `count` configurations within the radius with the highest
        rating net of cost, best first (ties to the earlier move in
        flip_masks order), and whether each is rated above the current
        configuration. Shapes (S, count)."""
        rows = np.arange(len(current))[:, None]
        candidates, rated = self._rated(current, radius, cost)
        # the first `count` of a stable sort: argmax takes the earliest of equals
        left, order = rated.copy(), np.empty((len(current), count), dtype=np.int64)
        for i in range(count):
            order[:, i] = left.argmax(axis=1)
            left[rows[:, 0], order[:, i]] = -np.inf
        above = rated[rows, order] > self.ratings[self.firms, current][:, None]
        return candidates[rows, order], above

    def rating(self, configs: np.ndarray) -> np.ndarray:
        """Ratings of configs (S, ...) by each firm's AI."""
        rows = self.firms.reshape((-1,) + (1,) * (configs.ndim - 1))
        return self.ratings[rows, configs]


def _human_choice(options: np.ndarray, seen: np.ndarray, current: np.ndarray,
                  current_f: np.ndarray, params: HybridParams, bar) -> np.ndarray:
    """The human decides by noisy evaluation: the option with the largest
    evaluation net of the move cost, if that beats current F by more than the
    bar."""
    rows = np.arange(len(current))
    score = seen - _cost(params, options, current)
    best = score.argmax(axis=1)
    adopt = score[rows, best] > current_f + bar * params.sigma_h
    return np.where(adopt, options[rows, best], current)


def _recheck_choice(options: np.ndarray, current: np.ndarray, fitness: np.ndarray,
                    draws: PeriodDraws, params: HybridParams, ai: "AIState | None" = None,
                    bar=0.0):
    """Second look: the human evaluates `options` (S, m), m = B - 1, with the first
    m normals, takes the best evaluation net of cost and, if that beats
    current F, looks at it again (second error r x first + sqrt(1 - r^2) x
    the m-th normal); adopts only if the second look also beats current F.
    With `ai` (voting_recheck) both decisions use the voting score,
    the weighted average of the human's and the AI's estimated gains net of
    cost, against 0; the second look replaces the first evaluation in it.
    Each look must pass the bar.
    Returns (new configurations, looks)."""
    rows = np.arange(len(current))
    m = options.shape[1]
    sigma, r = params.sigma_h, params.recheck_r
    current_f = fitness[rows, current]
    seen = fitness[rows[:, None], options] + sigma * draws.noise[:, :m]
    if ai is None:
        score, threshold = seen - _cost(params, options, current), current_f + bar * sigma
    else:
        w = params.ai_vote_weight
        ai_gain = ai.rating(options) - ai.rating(current)[:, None]
        score = (1 - w) * (seen - current_f[:, None]) + w * ai_gain \
            - _cost(params, options, current)
        threshold = np.zeros(len(current)) + bar * (1 - w) * sigma
    best = score.argmax(axis=1)
    adopt = score[rows, best] > threshold
    pick = options[rows, best]
    first = draws.noise[rows, best]
    z2 = first if r == 1.0 else r * first + np.sqrt(1.0 - r * r) * draws.noise[:, m]
    second = fitness[rows, pick] + sigma * z2
    if ai is not None:
        second = (1 - w) * (second - current_f) + w * ai_gain[rows, best]
    if params.move_cost:
        second = second - params.move_cost * n_flips(pick, current)
    looks = m + adopt.astype(int)
    adopt &= second > threshold
    return np.where(adopt, pick, current), looks


def design_step(design: str, current: np.ndarray, fitness: np.ndarray, ai: AIState,
                draws: PeriodDraws, params: HybridParams, bar=None
                ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """One period of one design for S firms. `bar`: the bar m of each firm
    (S,), if not the same `params.bar` for all. Returns (new configurations,
    human looks spent per firm, whether the AI made a proposal)."""
    bar = params.bar if bar is None else bar
    rows = np.arange(len(current))
    budget, sigma, cost = params.budget, params.sigma_h, params.move_cost
    current_f = fitness[rows, current]
    noise = sigma * draws.noise[:, :budget]                           # (S, B)
    n_firms = len(current)

    if design in SECOND_LOOK_DESIGNS:
        if budget < 2:
            raise ValueError("the recheck designs need budget >= 2")
        if design == HUMAN_RECHECK:
            options = _own_options(current, draws.flip_order, budget - 1)
            has = np.zeros(n_firms, dtype=bool)
        else:
            proposal, has = ai.propose(current, cost=cost)
            options = _human_options(current, draws, budget - 1, proposal, has)
        new, looks = _recheck_choice(options, current, fitness, draws, params,
                                     ai if design == VOTING_RECHECK else None, bar)
        return new, looks, has

    if design == HUMAN_ONLY:
        options = _own_options(current, draws.flip_order, budget)
        seen = fitness[rows[:, None], options] + noise
        return (_human_choice(options, seen, current, current_f, params, bar),
                np.full(n_firms, budget), np.zeros(n_firms, dtype=bool))

    if design in CONTROL_DESIGNS:
        if design == RANDOM_ADVISORY:
            n = int(np.log2(fitness.shape[1]))
            proposal = _random_proposal(current, draws, n, params.ai_radius)
            has = np.ones(n_firms, dtype=bool)
        else:
            proposal, has = ai.propose(current, radius=SHORT_RADIUS, cost=cost)
        options = _human_options(current, draws, budget, proposal, has)
        seen = fitness[rows[:, None], options] + noise
        return (_human_choice(options, seen, current, current_f, params, bar),
                np.full(n_firms, budget), has)

    if design in SUPPLY_DESIGNS:
        radius = SHORT_RADIUS if design == RANKED_SINGLE else params.ai_radius
        options, above = ai.top(current, budget, radius=radius, cost=cost)
        seen = fitness[rows[:, None], options] + noise
        if design == SHORTLIST_STOPS:
            # only options the AI rates above the current one are shown; they
            # are a prefix of the ranked list, so they use the first looks
            seen = np.where(above, seen, -np.inf)
            looks, has = above.sum(axis=1), above.any(axis=1)
        else:
            looks, has = np.full(n_firms, budget), np.ones(n_firms, dtype=bool)
        return _human_choice(options, seen, current, current_f, params, bar), looks, has

    if design == AI_ONLY:
        margin = 0.0
        if np.any(bar):
            if ai.loo_error is None:
                raise ValueError("this AI has no leave-one-out error, so ai_only has no bar")
            margin = bar * ai.loo_error
        proposal, has = ai.propose(current, cost=cost, margin=margin)
        return proposal, np.zeros(n_firms, dtype=int), has

    proposal, has = ai.propose(current, cost=cost)
    if design in (AI_AUTHORITY, HUMAN_CONTESTATION):
        seen = fitness[rows, proposal] + noise.mean(axis=1)           # B looks, one option
        move_cost = _cost(params, proposal[:, None], current)
        move_cost = move_cost[:, 0] if cost else 0.0
        if design == AI_AUTHORITY:
            loss = current_f - seen + move_cost if cost else current_f - seen
            adopt = has & ~(loss > params.flag)
        else:
            adopt = has & (seen - move_cost > current_f + bar * sigma / np.sqrt(budget))
        return np.where(adopt, proposal, current), np.where(has, budget, 0), has

    options = _human_options(current, draws, budget, proposal, has)
    seen = fitness[rows[:, None], options] + noise
    if design == AI_ADVISORY:
        return _human_choice(options, seen, current, current_f, params, bar), \
            np.full(n_firms, budget), has
    if design != HYBRID_VOTING:
        raise ValueError(f"unknown design {design!r}")
    human_gain = seen - current_f[:, None]
    ai_gain = ai.rating(options) - ai.rating(current)[:, None]
    w = params.ai_vote_weight
    score = (1 - w) * human_gain + w * ai_gain - _cost(params, options, current)
    best = score.argmax(axis=1)
    adopt = score[rows, best] > bar * (1 - w) * sigma
    return np.where(adopt, options[rows, best], current), np.full(n_firms, budget), has


@dataclass
class HybridRun:
    """Result of the designs on one landscape for S firms."""
    configs: dict[str, np.ndarray]      # design -> (S, T + 1) configuration at periods 0..T
    performance: dict[str, np.ndarray]  # design -> (S, T + 1) F / current optimum
    looks: dict[str, np.ndarray]        # design -> (S, T) human evaluations per period
    proposals: dict[str, np.ndarray]    # design -> (S, T) whether the AI made a proposal
    global_max: np.ndarray              # (S, T + 1) raw optimum of each firm's landscape
    n_shocks: np.ndarray                # (S, T) table redraws in each period
    trace: dict[str, np.ndarray] | None = None  # optional full tables, for tests

    def level(self, design: str, measure_from: int) -> np.ndarray:
        """Mean normalized performance over periods measure_from..T, per firm."""
        return self.performance[design][:, measure_from:].mean(axis=1)


def firm_streams(seed: np.random.SeedSequence | int):
    """The independent random streams of a group of firms. Returns
    (environment, training seed sequence, human, random adviser)
    generators/sequences. The first three are the original streams: adding the
    fourth does not change them (SeedSequence children are numbered)."""
    seq = seed if isinstance(seed, np.random.SeedSequence) else np.random.SeedSequence(seed)
    env_seq, train_seq, human_seq, adviser_seq = seq.spawn(4)
    return (np.random.default_rng(env_seq), train_seq, np.random.default_rng(human_seq),
            np.random.default_rng(adviser_seq))


def _ai_side(params: HybridParams) -> HybridParams:
    """`params` with everything that does not enter the AI's random training
    set to a constant."""
    return replace(params, recheck_r=0.0, sigma_h=0.0, budget=1, move_cost=0.0, flag=0.0,
                   ai_vote_weight=0.5, bar=0.0)


USES_AI = tuple(d for d in EVERY_DESIGN if d not in (HUMAN_ONLY, RANDOM_ADVISORY, HUMAN_RECHECK))


def _train_on_history(configs: np.ndarray, raw_f: np.ndarray, noise: np.ndarray, n: int,
                      params: HybridParams) -> np.ndarray:
    """Own-history training: the configurations occupied in periods 0..t
    (S, t + 1), labelled with the raw F realized then plus label noise."""
    return fit_ratings(configs, raw_f + params.train_noise * noise, n, params)


def simulate(landscape: NKLandscape, starts, params: HybridParams,
             seed: np.random.SeedSequence | int, designs=DESIGNS,
             trace: bool = False, ai_cache: dict | None = None, bars=None) -> HybridRun:
    """Run `designs` for S = len(starts) firms that all begin on `landscape`,
    each with its own turbulence, AI training data and human draws taken from
    `seed`. With trace=True the true fitness and AI ratings of every firm at
    every period are kept (memory heavy; for tests; with own-history
    training the ratings traced are those of the first design that uses the
    AI).

    ai_cache: an empty dict to be filled with the trained AIs' ratings, or
    one filled by an earlier call on the same landscape, starts, seed and
    parameters except those of the human side (`recheck_r`, `sigma_h`,
    `budget`, `move_cost`, `flag`, `ai_vote_weight`, `bar`), whose AIs are then
    reused instead of being trained again (they do not depend on these). Results
    are identical either way.

    bars: several values of the bar m, run side by side in place of
    `params.bar`. The S firms are then repeated once per bar, on the same
    landscapes, draws and AIs: rows b S to (b + 1) S - 1 of every result have
    the bar bars[b], and equal a separate run with it. Not with own-history
    training, the accuracy dial or trace."""
    params.validate(landscape.n)
    if bars is not None and (trace or params.training == "own_history" or min(bars) < 0
                             or params.ai_error is not None):
        raise ValueError("bars must be non-negative and need the learned AI, random training "
                         "and no trace")
    for d in designs:
        if d not in EVERY_DESIGN:
            raise ValueError(f"unknown design {d!r}")
    n, periods = landscape.n, params.periods
    starts = np.asarray(starts, dtype=np.int64)
    n_firms = len(starts)
    env_rng, train_seq, human_rng, adviser_rng = firm_streams(seed)
    n_epochs = (periods - 1) // params.retrain_every + 1
    train_rngs = [tuple(np.random.default_rng(s) for s in e.spawn(2))
                  for e in train_seq.spawn(n_epochs)]
    own_history = params.training == "own_history"

    env = FirmEnvironments(landscape, n_firms)
    if ai_cache is not None:
        same = (env_rng.bit_generator.state["state"]["state"], id(landscape), n_firms,
                own_history, _ai_side(params))
        if ai_cache.setdefault("key", same) != same:
            raise ValueError("ai_cache was filled under other settings")

    dial = params.ai_error is not None
    dial_error = None

    def dial_ai(epoch: int) -> AIState:
        nonlocal dial_error
        dial_error = params.ai_error * train_rngs[epoch][1].standard_normal(env.fitness.shape)
        return AIState(env.fitness + dial_error, params.ai_radius, n)

    def shared_ai(epoch: int) -> AIState:
        if dial:
            return dial_ai(epoch)
        if ai_cache is not None and epoch in ai_cache:
            return ai_cache[epoch]
        ratings, loo = train_ai(env.fitness, *train_rngs[epoch], params, return_loo=True)
        ai = AIState(ratings, params.ai_radius, n, loo if params.tune_ridge else None)
        if ai_cache is not None:
            ai_cache[epoch] = ai
        return ai

    copies = 1 if bars is None else len(bars)

    def spread(x):
        """The firms' values (S, ...) repeated once per bar; x itself without `bars`."""
        return x if bars is None or x is None else np.concatenate([x] * copies)

    def spread_ai(ai: AIState) -> AIState:
        return ai if bars is None else AIState(ai.ratings, params.ai_radius, n,
                                               spread(ai.loo_error), spread(ai.firms))

    shared = shared_ai(0)
    wide = spread_ai(shared)
    ais = {d: wide for d in designs}
    traced_design = next((d for d in designs if d in USES_AI), designs[0])
    bar = None if bars is None else np.repeat(np.asarray(bars, dtype=float), n_firms)
    fitness, optimum, starts = spread(env.fitness), spread(env.global_max), spread(starts)
    n_rows = n_firms * copies
    rows = np.arange(n_rows)

    configs = {d: np.empty((n_rows, periods + 1), dtype=np.int64) for d in designs}
    perf = {d: np.empty((n_rows, periods + 1)) for d in designs}
    looks = {d: np.zeros((n_rows, periods), dtype=int) for d in designs}
    proposals = {d: np.zeros((n_rows, periods), dtype=bool) for d in designs}
    paid = {d: np.zeros((n_rows, periods + 1)) for d in designs} if params.move_cost else None
    global_max = np.empty((n_firms, periods + 1))
    n_shocks = np.zeros((n_firms, periods), dtype=int)
    traced = {"fitness": [], "ai": []} if trace else None

    current = {d: starts.copy() for d in designs}
    for d in designs:
        configs[d][:, 0] = starts
        perf[d][:, 0] = fitness[rows, starts] / optimum
    global_max[:, 0] = env.global_max
    if trace:
        traced["fitness"].append(env.fitness.copy())
        traced["ai"].append(ais[traced_design].ratings.copy())

    table_size = 2 ** (landscape.k + 1)
    for t in range(1, periods + 1):
        # 1. turbulence (drawn in fixed shapes whatever turb is)
        u = env_rng.random(n_firms)
        decisions = env_rng.integers(n, size=n_firms)
        new_tables = env_rng.random((n_firms, table_size))
        hit = np.flatnonzero(u < params.turb)
        if hit.size:
            env.redraw(hit, decisions[hit], new_tables[hit])
            n_shocks[hit, t - 1] = 1
            if dial:            # the dial's AI follows the landscape
                shared.ratings[hit] = env.fitness[hit] + dial_error[hit]
            if bars is not None:
                optimum = spread(env.global_max)
                for b in range(copies):
                    fitness[hit + b * n_firms] = env.fitness[hit]
        # 2. the human's and the random adviser's draws for this period
        draws = PeriodDraws(
            flip_order=spread(np.argsort(human_rng.random((n_firms, n)), axis=1)),
            noise=spread(human_rng.standard_normal((n_firms, n))),
            adviser=spread(adviser_rng.random(n_firms)))
        # 3. every design moves on the same landscape with the same draws
        for d in designs:
            previous = current[d]
            current[d], spent, proposed = design_step(d, current[d], fitness, ais[d],
                                                      draws, params, bar)
            looks[d][:, t - 1] = spent
            proposals[d][:, t - 1] = proposed
            configs[d][:, t] = current[d]
            if paid is None:
                perf[d][:, t] = fitness[rows, current[d]] / optimum
            else:   # the move cost is paid once, in the period of the change
                paid[d][:, t] = params.move_cost * n_flips(current[d], previous)
                perf[d][:, t] = (fitness[rows, current[d]] - paid[d][:, t]) / optimum
        global_max[:, t] = env.global_max
        if trace:
            traced["fitness"].append(env.fitness.copy())
            traced["ai"].append(ais[traced_design].ratings.copy())
        # 4. retraining on the landscape as it now stands
        if t % params.retrain_every == 0 and t < periods:
            epoch = t // params.retrain_every
            if not own_history:
                shared = shared_ai(epoch)
                wide = spread_ai(shared)
                ais = {d: wide for d in designs}
            else:
                # one noise block per design in ALL_DESIGNS order, so a design
                # run alone gets the same labels as in a joint run
                # (later designs come after the first eight, so the
                # earlier blocks are unchanged)
                noise = train_rngs[epoch][1].standard_normal(
                    (len(EVERY_DESIGN), n_firms, t + 1))
                for d in designs:
                    if d not in USES_AI:
                        continue
                    raw_f = perf[d][:, :t + 1] * global_max[:, :t + 1]
                    if paid is not None:   # labels are F itself, not F net of cost
                        raw_f = raw_f + paid[d][:, :t + 1]
                    ratings = _train_on_history(configs[d][:, :t + 1], raw_f,
                                                noise[EVERY_DESIGN.index(d)], n, params)
                    ais[d] = AIState(ratings, params.ai_radius, n)

    trace_out = {k: np.stack(v, axis=1) for k, v in traced.items()} if trace else None
    return HybridRun(configs, perf, looks, proposals, global_max, n_shocks, trace_out)
