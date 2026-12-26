"""A second, separate version of the core model, for checking the main one.

Written from the text of reports/technical_report.md (sections 4 and 5) and from
nothing else. It imports nothing from src/ and uses its own random draws, its
own data layout and plain loops: one firm at a time, one period at a time.

Where the technical report's text was not clear enough to write the code from, the line
is marked UNCLEAR with the reading chosen. Those points are listed in the
technical report, section 10, and the text has been corrected.
"""

import itertools
import math

import numpy as np

N = 12
UNITS = [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]]
PERIODS, FIRST_MEASURED = 60, 21
CODES = np.arange(2 ** N)
BITS = np.array([[(c >> d) & 1 for d in range(N)] for c in CODES])


# ------------------------------------------------------------- the landscape

def draw_links(k, structure, rng):
    """Which K other decisions each decision depends on."""
    links = []
    for d in range(N):
        others = [j for j in range(N) if j != d]
        if structure == "random":
            links.append([int(j) for j in rng.permutation(others)[:k]])
            continue
        unit = next(u for u in UNITS if d in u)
        mates = [int(j) for j in rng.permutation([j for j in unit if j != d])]
        outside = [int(j) for j in rng.permutation([j for j in range(N) if j not in unit])]
        links.append((mates + outside)[:k])              # own unit first, the rest spills over
    return links


class Landscape:
    """Each decision's contribution is a fixed uniform draw for every
    combination of its own state and the states of the K it depends on."""

    def __init__(self, k, structure, rng):
        self.links = draw_links(k, structure, rng)
        self.k = k
        self.parts = np.empty((2 ** N, N))               # contribution of d in every configuration
        for d in range(N):
            self.redraw(d, rng, refresh=False)
        self.refresh()

    def redraw(self, d, rng, refresh=True):
        table = rng.random(2 ** (self.k + 1))
        place = BITS[:, d].copy()
        for j in self.links[d]:
            place = 2 * place + BITS[:, j]
        self.parts[:, d] = table[place]
        if refresh:
            self.refresh()

    def refresh(self):
        self.value = self.parts.sum(axis=1) / N          # performance of every configuration
        self.best = self.value.max()

    def share(self, code, unit):
        """A unit's share of performance: its four contributions over twelve."""
        return sum(self.parts[code, d] for d in unit) / N

    def copy(self):
        new = object.__new__(Landscape)
        new.links, new.k, new.parts = self.links, self.k, self.parts.copy()
        new.value, new.best = self.value, self.best
        return new

    def count_peaks(self):
        better = np.zeros(2 ** N, dtype=bool)
        for d in range(N):
            better |= self.value[CODES ^ (1 << d)] > self.value
        return int((~better).sum())


# --------------------------------------------------------------- the AI adviser

PAIRS = list(itertools.combinations(range(N), 2))
PENALTIES = [0.3, 1, 3, 10, 30, 100, 300, 1000, 3000]    # UNCLEAR: the technical report gave no values


def features(coding="plus-minus"):
    """Twelve decisions and their 66 pairwise products. UNCLEAR: the technical report did
    not say whether a decision is coded 0/1 or -1/+1. With a penalty the two
    are different models."""
    x = BITS.astype(float) if coding == "zero-one" else 2.0 * BITS - 1.0
    return np.column_stack([x] + [x[:, i] * x[:, j] for i, j in PAIRS])


FEATURES = {c: features(c) for c in ("plus-minus", "zero-one")}


def train(landscape, cases, label_noise, rng, coding="plus-minus"):
    """Ridge regression on noisy observations of random configurations. The
    penalty is the one with the smallest mean squared leave-one-out error.
    UNCLEAR: whether the intercept is penalized (read: it is not).
    Returns the AI's rating of every configuration."""
    seen = rng.integers(2 ** N, size=cases)
    y = landscape.value[seen] + rng.normal(0, label_noise, cases)
    everything = FEATURES[coding]
    x = everything[seen]
    x_mean, y_mean = x.mean(axis=0), y.mean()
    a, b = x - x_mean, y - y_mean
    best = None
    for penalty in PENALTIES:
        inverse = np.linalg.inv(a.T @ a + penalty * np.eye(a.shape[1]))
        weights = inverse @ (a.T @ b)
        influence = 1 / cases + ((a @ inverse) * a).sum(axis=1)       # weight of a case on its own fit
        left_out = (b - a @ weights) / (1 - influence)                # error if the case is left out
        score = (left_out ** 2).mean()
        if best is None or score < best[0]:
            best = (score, weights)
    return y_mean + (everything - x_mean) @ best[1]


REACH = [sum(1 << d for d in c) for size in (1, 2, 3) for c in itertools.combinations(range(N), size)]
assert len(REACH) == 298


def ai_proposal(rating, code):
    """The best-rated configuration within three changes, or None if the AI
    does not rate it above the current one."""
    options = code ^ np.array(REACH)
    pick = int(options[rating[options].argmax()])
    return pick if rating[pick] > rating[code] else None


# ------------------------------------------------------------------- decisions

def best_seen(options, true, noise, rng):
    """(option, error) with the highest noisy evaluation. UNCLEAR: the technical report
    did not name the noise distribution (read: Normal)."""
    errors = [rng.normal(0, noise) for _ in options]
    seen = [true[o] + e for o, e in zip(options, errors)]
    i = max(range(len(options)), key=seen.__getitem__)
    return options[i], errors[i], seen[i]


def single_changes(code, how_many, rng, avoid=None):
    """Randomly chosen distinct single changes."""
    flips = [int(d) for d in rng.permutation(N) if code ^ (1 << int(d)) != avoid]
    return [code ^ (1 << d) for d in flips[:how_many]]


def one_person(code, land, options, noise, rng):
    """Adopts the option that looks best if it looks better than today."""
    option, _, seen = best_seen(options, land.value, noise, rng)
    return option if seen > land.value[code] else code


def one_person_twice(code, land, options, noise, r, rng):
    """Looks at the pick again; both looks must show a gain."""
    option, error, seen = best_seen(options, land.value, noise, rng)
    if seen <= land.value[code]:
        return code
    second = r * error + math.sqrt(1 - r * r) * rng.normal(0, noise)
    return option if land.value[option] + second > land.value[code] else code


def units_alone(code, land, noise, rng):
    """Every unit judges its own four changes on its own share; all move at once."""
    new = code
    for unit in UNITS:
        today = land.share(code, unit)
        seen = {d: land.share(code ^ (1 << d), unit) + rng.normal(0, noise) for d in unit}
        d = max(seen, key=seen.get)
        if seen[d] > today:
            new ^= 1 << d
    return new


def step(cell, code, land, rating, rng):
    design, noise = cell["design"], cell["noise"]
    if design == "centralized":
        return one_person(code, land, single_changes(code, cell["looks"], rng), noise, rng)
    if design == "centralized, rechecks":
        options = single_changes(code, cell["looks"] - 1, rng)
        return one_person_twice(code, land, options, noise, cell.get("r", 0.0), rng)
    if design == "decentralized":
        return units_alone(code, land, cell["rho"] * noise, rng)
    if design == "human only":
        return one_person(code, land, single_changes(code, cell["looks"], rng), noise, rng)
    if design == "AI advisory":
        proposal = ai_proposal(rating, code)
        if proposal is None:
            # UNCLEAR: what the manager does when the AI proposes nothing (read: one more own option)
            own = cell["looks"] if cell.get("fill", True) else cell["looks"] - 1
            options = single_changes(code, own, rng)
        else:
            # UNCLEAR: whether an own option may repeat the AI's (read: no)
            options = single_changes(code, cell["looks"] - 1, rng, avoid=proposal) + [proposal]
        return one_person(code, land, options, noise, rng)
    raise ValueError(design)


# ----------------------------------------------------------------------- a run

def run_firm(cell, start_land, code, rng):
    """Mean performance over periods 21-60, as a fraction of the best possible
    today. UNCLEAR: the order of events within a period (read: conditions
    change, then the firm decides, then performance is recorded; the AI is
    retrained at the end of periods 20 and 40)."""
    land = start_land.copy()
    rating = None
    uses_ai = cell["design"] == "AI advisory"
    ai = (cell.get("cases"), cell.get("label_noise"), rng, cell.get("coding", "plus-minus"))
    if uses_ai:
        rating = train(land, *ai)
    total = 0.0
    for t in range(1, PERIODS + 1):
        if rng.random() < cell["turbulence"]:
            land.redraw(int(rng.integers(N)), rng)
        code = step(cell, code, land, rating, rng)
        if t >= FIRST_MEASURED:
            total += land.value[code] / land.best
        if uses_ai and t % 20 == 0 and t < PERIODS:
            rating = train(land, *ai)
    return total / (PERIODS - FIRST_MEASURED + 1)


def run_cell(cell, landscapes, starts, seed):
    """Mean level of each landscape."""
    out = []
    for i in range(landscapes):
        rng = np.random.default_rng([seed, i])
        land = Landscape(cell["k"], cell["structure"], rng)
        out.append(np.mean([run_firm(cell, land, int(rng.integers(2 ** N)), rng)
                            for _ in range(starts)]))
    return np.array(out)


NARROW = 1 / math.sqrt(3)
CELLS = [
    dict(design="centralized", structure="random", k=4, noise=0.05, turbulence=0.05, looks=12),
    dict(design="centralized", structure="block", k=6, noise=0.10, turbulence=0.05, looks=4),
    dict(design="centralized", structure="random", k=2, noise=0.02, turbulence=0.05, looks=2),
    dict(design="centralized, rechecks", structure="random", k=4, noise=0.10, turbulence=0.05, looks=12),
    dict(design="centralized, rechecks", structure="block", k=4, noise=0.05, turbulence=0.05, looks=4),
    dict(design="centralized, rechecks", structure="random", k=6, noise=0.10, turbulence=0.05, looks=4,
         r=0.8),
    dict(design="decentralized", structure="random", k=4, noise=0.05, turbulence=0.05, rho=1.0),
    dict(design="decentralized", structure="block", k=2, noise=0.10, turbulence=0.05, rho=NARROW),
    dict(design="human only", structure="random", k=4, noise=0.07, turbulence=0.15, looks=4),
    dict(design="AI advisory", structure="random", k=2, noise=0.07, turbulence=0.15, looks=4, cases=450,
         label_noise=0.02),
    dict(design="AI advisory", structure="random", k=4, noise=0.05, turbulence=0.05, looks=4, cases=450,
         label_noise=0.02),
    dict(design="AI advisory", structure="random", k=6, noise=0.10, turbulence=0.05, looks=3, cases=100,
         label_noise=0.10),
]
