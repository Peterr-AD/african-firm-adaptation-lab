"""Predict which design the simulation favours from a firm's
setting (plan Amendment 5, 14.8).

The models learn **what the simulation favours, not what real firms should
do**. Each training table (`data/processed/ml_architectures.csv`,
`ml_human_ai.csv`) holds the features of every Latin-hypercube setting and
each design's mean level on two seeds: 10010 (training labels) and 10011
(scores).

Separation of the seeds. Training functions receive only `train_values`,
the seed-10010 columns. Seed 10011 is read only by `score_values`, which the
evaluation code calls after a picker is fitted. A test removes the 10011
columns and requires identical models and picks.

Pickers, in the order of the plan: best single design, the hand rule,
logistic regression, a depth-3 tree, a random forest, gradient boosting
(LightGBM regressors predicting each design's level), and the "best
possible given sampling noise" (the seed-10010 winner of the same setting).
The score is performance lost: the best design's level minus the picked
design's level, both on seed 10011.

Two versions (plan Amendment 6, 15.4). `TOOLS[1]` and `TOOLS[2]` are
the first version. `TOOLS["1v2"]` and `TOOLS["2v2"]` are the final
version: new settings and seeds (11010 for labels, 11011 for scores), move
cost and units' attention as features of Tool 1, and `r`, `human_recheck` and
`voting_recheck` in Tool 2. Models, grids, scores and tests are the same.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from src.simulation.workers import worker_pool

# LightGBM is fitted and used on plain arrays in one fixed column order;
# scikit-learn warns about the missing names at every call.
warnings.filterwarnings("ignore", message="X does not have valid feature names")

ROOT = Path(__file__).resolve().parents[2]
SEED_TRAIN, SEED_SCORE = 10010, 10011
SPLIT_SEED, MODEL_SEED, AUX_SEED = 10014, 10010, 10015
TOOLS = {
    1: {"name": "architectures",
        "designs": ("C", "CR", "D", "DR", "M4cap", "M1cap"),
        "features": ("structure", "k", "sigma", "rho", "A", "turb", "r", "crossing"),
        "integer": ("k", "A"),
        # the closed ranges the Latin hypercube samples (14.8); the sampled
        # minimum and maximum fall just inside them
        "ranges": {"k": (0, 8), "sigma": (0.0, 0.15), "rho": (0.4, 1.0), "A": (2, 12),
                   "turb": (0.0, 0.3), "r": (0.0, 0.95), "crossing": (0.0, 64 / 11)},
        "head": ("C", "CR"), "units": ("D", "DR")},
    2: {"name": "human_ai",
        "designs": ("human_only", "ai_only", "ai_advisory", "ai_authority", "human_contestation",
                    "hybrid_voting", "shortlist_always", "advisory_recheck"),
        "features": ("k", "sigma_h", "label_noise", "budget", "n_train", "turb", "move_cost"),
        "integer": ("k", "budget", "n_train"),
        "ranges": {"k": (2, 8), "sigma_h": (0.01, 0.15), "label_noise": (0.01, 0.15),
                   "budget": (2, 6), "n_train": (60, 800), "turb": (0.0, 0.3),
                   "move_cost": (0.0, 0.04)},
        "lead": ("hybrid_voting", "ai_advisory")},
}
for _t in (1, 2):
    TOOLS[_t].update(tool=_t, version=1, seeds={
        "train": SEED_TRAIN, "score": SEED_SCORE, "split": SPLIT_SEED, "model": MODEL_SEED,
        "aux": AUX_SEED})
SEEDS_V2 = {"train": 11010, "score": 11011, "split": 11014, "model": 11015, "aux": 11015}
TOOLS["1v2"] = {
    **TOOLS[1], "version": 2, "seeds": SEEDS_V2,
    "features": TOOLS[1]["features"] + ("move_cost", "unit_attention"),
    "integer": TOOLS[1]["integer"] + ("unit_attention",),
    "ranges": {**TOOLS[1]["ranges"], "move_cost": (0.0, 0.04), "unit_attention": (2, 4)}}
TOOLS["2v2"] = {
    **TOOLS[2], "version": 2, "seeds": SEEDS_V2,
    "designs": TOOLS[2]["designs"] + ("human_recheck", "voting_recheck"),
    "features": TOOLS[2]["features"] + ("r",),
    "ranges": {**TOOLS[2]["ranges"], "r": (0.0, 0.95)}}
FINAL = {1: "1v2", 2: "2v2"}      # the version `recommend()` uses
PICKERS = ("best_single", "hand_rule", "logistic", "tree3", "forest", "boosting", "oracle")
PICKER_LABELS = {"best_single": "Best single design", "hand_rule": "Hand rule",
                 "logistic": "Logistic regression", "tree3": "Tree, depth 3",
                 "forest": "Random forest", "boosting": "Gradient boosting",
                 "oracle": "Best possible (training-seed winner)"}
GRIDS = {
    "logistic": [{"C": c} for c in (0.01, 0.1, 1.0, 10.0, 100.0)],
    "tree3": [{"min_samples_leaf": m} for m in (1, 5, 20)],
    "forest": [{"max_features": f, "min_samples_leaf": m}
               for f in ("sqrt", 0.5, 1.0) for m in (1, 3, 10)],
    "boosting": [{"n_estimators": n, "num_leaves": l, "min_child_samples": c}
                 for n in (200, 500, 1000) for l in (7, 15, 31) for c in (10, 30)],
}
NEAR_TIE = 0.005


# ------------------------------------------------------------------ data

def load_table(tool) -> pd.DataFrame:
    names = {1: "ml_architectures", 2: "ml_human_ai", "1v2": "ml_architectures_v2",
             "2v2": "ml_human_ai_v2"}
    return pd.read_csv(ROOT / "data" / "processed" / f"{names[tool]}.csv")


def features(frame: pd.DataFrame, tool) -> pd.DataFrame:
    """The model inputs: numeric, structure coded 0 block / 1 random."""
    x = frame[list(TOOLS[tool]["features"])].copy()
    if "structure" in x:
        x["structure"] = (x["structure"] == "random").astype(float)
    return x.astype(float)


def train_values(frame: pd.DataFrame, tool) -> np.ndarray:
    """(S, D) each design's mean level on the training seed (10010, 11010)."""
    seed = TOOLS[tool]["seeds"]["train"]
    return frame[[f"{d}_{seed}" for d in TOOLS[tool]["designs"]]].to_numpy(float)


def score_values(frame: pd.DataFrame, tool) -> np.ndarray:
    """(S, D) each design's mean level on the scoring seed (10011, 11011).
    Used only by evaluation code, never by a picker's fit."""
    seed = TOOLS[tool]["seeds"]["score"]
    return frame[[f"{d}_{seed}" for d in TOOLS[tool]["designs"]]].to_numpy(float)


def split(n: int, seed: int = SPLIT_SEED, test_share: float = 0.2):
    """(development indices, test indices), disjoint, covering 0..n-1."""
    perm = np.random.default_rng(seed).permutation(n)
    n_test = int(round(test_share * n))
    return np.sort(perm[n_test:]), np.sort(perm[:n_test])


def performance_lost(values: np.ndarray, picks: np.ndarray) -> np.ndarray:
    """Best design's level minus the picked design's level, per setting."""
    rows = np.arange(len(values))
    return values.max(axis=1) - values[rows, picks]


# --------------------------------------------------------------- pickers

def hand_rule(x: pd.DataFrame, tool) -> np.ndarray:
    """The rules fixed in 14.8, as design indices."""
    designs = TOOLS[tool]["designs"]
    if TOOLS[tool]["tool"] == 1:
        out = np.where(x["sigma"] < 0.035, designs.index("C"),
                       np.where((x["crossing"] <= 1) & ((x["rho"] < 0.7) | (x["A"] <= 6)),
                                designs.index("M1cap"), designs.index("CR")))
    else:
        out = np.where((x["k"] <= 2) | (x["sigma_h"] >= 0.08), designs.index("hybrid_voting"),
                       designs.index("ai_advisory"))
    return out.astype(int)


@dataclass
class Picker:
    """A fitted picker. kind in PICKERS; params its hyperparameters."""
    kind: str
    tool: object              # a key of TOOLS
    params: dict = field(default_factory=dict)
    model: object = None

    def fit(self, x: pd.DataFrame, y: np.ndarray) -> "Picker":
        """x: features; y: (S, D) seed-10010 levels of the same settings."""
        n_d, seed = y.shape[1], TOOLS[self.tool]["seeds"]["model"]
        if self.kind == "best_single":
            self.model = int(y.mean(axis=0).argmax())
        elif self.kind in ("hand_rule", "oracle"):
            self.model = None
        elif self.kind in ("logistic", "tree3", "forest"):
            label = y.argmax(axis=1)
            self.model = _classifier(self.kind, self.params, seed).fit(x.to_numpy(), label)
        elif self.kind == "boosting":
            mean = y.mean(axis=1)
            self.model = {"mean": _booster(self.params, seed).fit(x.to_numpy(), mean),
                          "dev": [_booster(self.params, seed).fit(x.to_numpy(), y[:, d] - mean)
                                  for d in range(n_d)]}
        else:
            raise ValueError(self.kind)
        self.n_designs = n_d
        return self

    def predict_values(self, x: pd.DataFrame) -> np.ndarray:
        """Boosting only: predicted level of every design (S, D)."""
        xa = x.to_numpy()
        mean = self.model["mean"].predict(xa)
        return mean[:, None] + self.predict_deviation(x)

    def predict_deviation(self, x: pd.DataFrame, designs=None) -> np.ndarray:
        """(S, D) predicted level minus the setting's mean level; `designs`
        (indices) limits it to those columns."""
        xa = x.to_numpy() if hasattr(x, "to_numpy") else x
        models = self.model["dev"] if designs is None else [self.model["dev"][d] for d in designs]
        return np.stack([m.predict(xa) for m in models], axis=1)

    def pick(self, x: pd.DataFrame, y_train_same: np.ndarray | None = None) -> np.ndarray:
        """Design index per setting. The oracle needs the seed-10010 levels
        of the same settings (y_train_same)."""
        n = len(x)
        if self.kind == "best_single":
            return np.full(n, self.model, dtype=int)
        if self.kind == "hand_rule":
            return hand_rule(x, self.tool)
        if self.kind == "oracle":
            return y_train_same.argmax(axis=1)
        if self.kind == "boosting":
            return self.predict_deviation(x).argmax(axis=1)
        proba = self.model.predict_proba(x.to_numpy())
        return np.asarray(self.model.classes_)[proba.argmax(axis=1)].astype(int)


def _classifier(kind: str, params: dict, seed: int = MODEL_SEED):
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier
    if kind == "logistic":
        return make_pipeline(StandardScaler(),
                             LogisticRegression(C=params["C"], max_iter=5000))
    if kind == "tree3":
        return DecisionTreeClassifier(max_depth=3, random_state=seed, **params)
    return RandomForestClassifier(n_estimators=500, random_state=seed, n_jobs=1, **params)


def _booster(params: dict, seed: int = MODEL_SEED):
    from lightgbm import LGBMRegressor
    return LGBMRegressor(learning_rate=0.05, random_state=seed, deterministic=True,
                         force_row_wise=True, n_jobs=1, verbose=-1, **params)


def fit_picker(kind: str, tool, x: pd.DataFrame, y: np.ndarray, params=None) -> Picker:
    return Picker(kind, tool, dict(params or {})).fit(x, y)


# ------------------------------------------------------- cross-validation

def _cv_loss(job) -> float:
    kind, tool, x, y, folds, params = job
    losses = []
    for tr, va in folds:
        p = fit_picker(kind, tool, x.iloc[tr], y[tr], params)
        losses.append(performance_lost(y[va], p.pick(x.iloc[va], y[va])))
    return float(np.concatenate(losses).mean())


def cross_validate(kind: str, tool, x: pd.DataFrame, y: np.ndarray, n_folds: int = 5,
                   workers: int = 1):
    """Choose the hyperparameters by 5-fold CV on mean performance lost,
    computed from the training-seed levels of each held-out fold. Returns
    (best params, table of every candidate's CV loss). The candidates are
    independent, so `workers` > 1 changes nothing but the time."""
    from sklearn.model_selection import KFold
    grid = GRIDS.get(kind, [{}])
    seed = TOOLS[tool]["seeds"]["model"]
    folds = list(KFold(n_folds, shuffle=True, random_state=seed).split(x))
    jobs = [(kind, tool, x, y, folds, params) for params in grid]
    if workers > 1 and len(jobs) > 1:
        with worker_pool(min(workers, len(jobs))) as pool:
            losses = list(pool.map(_cv_loss, jobs))
    else:
        losses = [_cv_loss(job) for job in jobs]
    rows = [{"picker": kind, "params": repr(params), "cv_loss": loss}
            for params, loss in zip(grid, losses)]
    table = pd.DataFrame(rows)
    best = grid[int(table["cv_loss"].to_numpy().argmin())]
    return best, table


# -------------------------------------------------------------- scoring

def summarize(loss: np.ndarray, picks: np.ndarray, score: np.ndarray) -> dict:
    return {"mean_loss": float(loss.mean()), "p95_loss": float(np.percentile(loss, 95)),
            "near_best": float((loss <= NEAR_TIE).mean()),
            "accuracy": float((picks == score.argmax(axis=1)).mean()), "n": int(len(loss))}


def bootstrap_ci(loss: np.ndarray, n_boot: int = 2000, seed: int = AUX_SEED):
    """Percentile 95% interval of the mean over resampled settings."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(len(loss), size=(n_boot, len(loss)))
    boot = loss[idx].mean(axis=1)
    return float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))


def paired_bootstrap(a: np.ndarray, b: np.ndarray, n_boot: int = 2000, seed: int = AUX_SEED):
    """Mean of a - b with a percentile 95% interval (same resamples for both)."""
    d = a - b
    lo, hi = bootstrap_ci(d, n_boot, seed)
    return float(d.mean()), lo, hi


# ------------------------------------------------------------ pipeline

@dataclass
class ToolData:
    tool: object           # a key of TOOLS
    frame: pd.DataFrame
    x: pd.DataFrame
    y: np.ndarray          # training seed
    dev: np.ndarray
    test: np.ndarray

    @classmethod
    def load(cls, tool, frame: pd.DataFrame | None = None) -> "ToolData":
        frame = load_table(tool) if frame is None else frame
        dev, test = split(len(frame), TOOLS[tool]["seeds"]["split"])
        return cls(tool, frame, features(frame, tool), train_values(frame, tool), dev, test)


def fit_all(data: ToolData, rows=None, params: dict | None = None) -> dict[str, Picker]:
    """Every picker fitted on `rows` (default: the development set), with the
    given hyperparameters (default: chosen by CV on those rows)."""
    rows = data.dev if rows is None else rows
    x, y = data.x.iloc[rows], data.y[rows]
    chosen = dict(params or {})
    out = {}
    for kind in PICKERS:
        if kind not in chosen:
            chosen[kind] = cross_validate(kind, data.tool, x, y)[0] if kind in GRIDS else {}
        out[kind] = fit_picker(kind, data.tool, x, y, chosen[kind])
    return out


def evaluate(pickers: dict[str, Picker], data: ToolData, rows: np.ndarray) -> tuple:
    """Scores on `rows` (scoring seed): a table, and the per-setting losses."""
    aux = TOOLS[data.tool]["seeds"]["aux"]
    x = data.x.iloc[rows]
    score = score_values(data.frame, data.tool)[rows]
    losses, table = {}, []
    for kind, p in pickers.items():
        picks = p.pick(x, data.y[rows])
        loss = performance_lost(score, picks)
        losses[kind] = loss
        lo, hi = bootstrap_ci(loss, seed=aux)
        table.append({"picker": kind, **summarize(loss, picks, score), "loss_lo": lo,
                      "loss_hi": hi})
    return pd.DataFrame(table), losses


RANGE_TESTS = {
    1: {"sigma > 0.10": lambda f: f["sigma"] > 0.10, "A <= 3": lambda f: f["A"] <= 3,
        "K >= 7": lambda f: f["k"] >= 7},
    2: {"sigma_h > 0.10": lambda f: f["sigma_h"] > 0.10, "budget = 2": lambda f: f["budget"] == 2,
        "K >= 7": lambda f: f["k"] >= 7},
}


def range_test(data: ToolData, params: dict) -> pd.DataFrame:
    """Retrain on development settings inside each range, score on every
    setting outside it (development and test), seed 10011."""
    out = []
    for name, rule in RANGE_TESTS[TOOLS[data.tool]["tool"]].items():
        outside = rule(data.frame).to_numpy()
        train = np.array([i for i in data.dev if not outside[i]])
        left = np.flatnonzero(outside)
        pickers = fit_all(data, train, params)
        table, _ = evaluate(pickers, data, left)
        table.insert(0, "left_out", name)
        table["n_train"] = len(train)
        out.append(table)
    return pd.concat(out, ignore_index=True)


def learning_curve(data: ToolData, params: dict, sizes=(100, 200, 400)) -> pd.DataFrame:
    perm = np.random.default_rng(TOOLS[data.tool]["seeds"]["aux"]).permutation(data.dev)
    out = []
    for size in list(sizes) + [len(perm)]:
        rows = np.sort(perm[:size])
        table, _ = evaluate(fit_all(data, rows, params), data, data.test)
        table.insert(0, "n_train", size)
        out.append(table)
    return pd.concat(out, ignore_index=True)


class lead_function:
    """f(X) -> the boosting model's predicted lead: best head-office design
    minus best units-only design (Tool 1), voting minus advisory (Tool 2).
    A class, so that it can be sent to worker processes."""

    def __init__(self, picker: Picker, tool):
        spec = TOOLS[tool]
        groups = (spec["head"], spec["units"]) if spec["tool"] == 1 else \
            tuple((d,) for d in spec["lead"])
        self.picker, self.n_first = picker, len(groups[0])
        self.columns = [spec["designs"].index(d) for g in groups for d in g]

    def __call__(self, xa) -> np.ndarray:
        dev = self.picker.predict_deviation(xa, self.columns)
        return dev[:, :self.n_first].max(axis=1) - dev[:, self.n_first:].max(axis=1)
