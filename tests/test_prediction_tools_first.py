"""The first prediction tools: tests (plan Amendment 5, 14.10), written before any Part B
run. They use synthetic training tables shaped like the committed ones."""

import numpy as np
import pandas as pd
import pytest

from src.models.explainability import exact_shapley, permutation_importance_loss
from src.models.recommend import recommend
from src.models.train_predictor import (
    SEED_SCORE, SEED_TRAIN, TOOLS, ToolData, cross_validate, evaluate, features, fit_all,
    fit_picker, hand_rule, performance_lost, score_values, split)
from src.simulation.second_look_experiments import crossing_links
from src.simulation.prediction_tools_first_experiments import tool_settings

FAST = {"logistic": {"C": 1.0}, "tree3": {"min_samples_leaf": 5},
        "forest": {"max_features": "sqrt", "min_samples_leaf": 3},
        "boosting": {"n_estimators": 60, "num_leaves": 7, "min_child_samples": 10}}


def synthetic_table(tool: int, n: int = 160, seed: int = 0) -> pd.DataFrame:
    """Settings from the real hypercube; design levels with a known pattern
    plus independent noise on each seed."""
    frame = tool_settings(tool).iloc[:n].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    designs = TOOLS[tool]["designs"]
    if tool == 1:
        s, c = frame["sigma"].to_numpy(), frame["crossing"].to_numpy()
        base = 0.95 - 0.6 * s
        effect = np.stack([-0.3 * s, 0.2 * s - 0.05 * (s < 0.035), -0.03 * c, -0.03 * c + 0.1 * s,
                           -0.01 * c, 0.02 - 0.02 * c], axis=1)
    else:
        s, k = frame["sigma_h"].to_numpy(), frame["k"].to_numpy()
        base = 0.9 - 0.5 * s
        effect = np.zeros((n, len(designs)))
        effect[:, designs.index("hybrid_voting")] = 0.2 * s
        effect[:, designs.index("ai_advisory")] = 0.015 - 0.002 * k
    for sd in (SEED_TRAIN, SEED_SCORE):
        noisy = base[:, None] + effect + 0.002 * rng.standard_normal((n, len(designs)))
        for d, name in enumerate(designs):
            frame[f"{name}_{sd}"] = noisy[:, d]
    return frame


# 1. no setting in both training and test ------------------------------------

@pytest.mark.parametrize("n", [600, 1200, 157])
def test_split_is_disjoint_and_complete(n):
    dev, test = split(n)
    assert len(set(dev) & set(test)) == 0
    assert sorted(set(dev) | set(test)) == list(range(n))
    assert len(test) == round(0.2 * n)
    again = split(n)
    assert np.array_equal(again[1], test)


def test_range_tests_and_learning_curve_never_train_on_test():
    data = ToolData.load(1, synthetic_table(1))
    from src.models import train_predictor as tp
    seen = []
    original = tp.fit_all

    def spy(d, rows=None, params=None):
        seen.append(np.asarray(d.dev if rows is None else rows))
        return original(d, rows, params)

    tp.fit_all = spy
    try:
        tp.range_test(data, FAST)
        tp.learning_curve(data, FAST, sizes=(40, 80))
    finally:
        tp.fit_all = original
    assert seen and all(len(set(rows) & set(data.test)) == 0 for rows in seen)


# 2. training never reads seed 10011 ------------------------------------------

@pytest.mark.parametrize("tool", [1, 2])
def test_training_never_reads_the_scoring_seed(tool):
    full = synthetic_table(tool)
    blind = full.drop(columns=[c for c in full.columns if c.endswith(f"_{SEED_SCORE}")])
    a, b = ToolData.load(tool, full), ToolData.load(tool, blind)
    pa, pb = fit_all(a, params=FAST), fit_all(b, params=FAST)      # KeyError if 10011 is read
    x = a.x.iloc[a.test]
    for kind in pa:
        assert np.array_equal(pa[kind].pick(x, a.y[a.test]), pb[kind].pick(x, b.y[b.test])), kind
    # cross-validation too
    assert cross_validate("tree3", tool, b.x.iloc[b.dev], b.y[b.dev])[0] == \
        cross_validate("tree3", tool, a.x.iloc[a.dev], a.y[a.dev])[0]
    with pytest.raises(KeyError):
        score_values(blind, tool)


# 3. performance lost ------------------------------------------------------------

def test_loss_never_negative_and_zero_for_perfect_picker():
    rng = np.random.default_rng(3)
    values = rng.random((500, 6))
    assert (performance_lost(values, values.argmax(axis=1)) == 0).all()
    for _ in range(5):
        assert (performance_lost(values, rng.integers(6, size=500)) >= 0).all()
    data = ToolData.load(1, synthetic_table(1))
    table, losses = evaluate(fit_all(data, params=FAST), data, data.test)
    assert all((l >= 0).all() for l in losses.values())
    assert (table["mean_loss"] >= 0).all()
    # the oracle on a noise-free table loses nothing
    frame = synthetic_table(1)
    for d in TOOLS[1]["designs"]:
        frame[f"{d}_{SEED_SCORE}"] = frame[f"{d}_{SEED_TRAIN}"]
    clean = ToolData.load(1, frame)
    _, losses = evaluate({"oracle": fit_picker("oracle", 1, clean.x, clean.y)}, clean, clean.test)
    assert (losses["oracle"] == 0).all()


# 4. same seed, same model, same picks ---------------------------------------------

@pytest.mark.parametrize("kind", ["logistic", "tree3", "forest", "boosting"])
def test_same_seed_same_model_and_picks(kind):
    data = ToolData.load(1, synthetic_table(1))
    x, y = data.x.iloc[data.dev], data.y[data.dev]
    p1 = fit_picker(kind, 1, x, y, FAST.get(kind))
    p2 = fit_picker(kind, 1, x, y, FAST.get(kind))
    xt = data.x.iloc[data.test]
    assert np.array_equal(p1.pick(xt), p2.pick(xt))
    if kind == "boosting":
        assert np.array_equal(p1.predict_values(xt), p2.predict_values(xt))
    else:
        assert np.array_equal(p1.model.predict_proba(xt.to_numpy()),
                              p2.model.predict_proba(xt.to_numpy()))


# 5. out-of-range flag ------------------------------------------------------------

def test_recommend_flags_settings_outside_the_training_ranges():
    frame = synthetic_table(1)
    inside = {"structure": "random", "k": 4, "sigma": 0.06, "rho": 0.8, "A": 6, "turb": 0.1,
              "r": 0.3}
    out = recommend(inside, tool=1, frame=frame, params=FAST["boosting"], version=1)
    assert not out["out_of_range"] and out["pick"] in TOOLS[1]["designs"]
    assert set(out["predicted"]) == set(TOOLS[1]["designs"])
    assert out["pick"] not in out["near_ties"]
    best = max(out["predicted"].values())
    assert all(best - out["predicted"][d] <= 0.005 for d in out["near_ties"])
    # the hypercube's own endpoints (rho 1, r 0) are inside, though never sampled exactly
    edge = recommend({**inside, "rho": 1.0, "r": 0.0}, tool=1, frame=frame, params=FAST["boosting"], version=1)
    assert not edge["out_of_range"], edge["out_of_range_features"]
    for change, name in (({"sigma": 0.3}, "sigma"), ({"A": 14}, "A"), ({"k": 4.5}, "k"),
                         ({"structure": "ring"}, "structure"), ({"rho": 0.1}, "rho")):
        res = recommend({**inside, **change}, tool=1, frame=frame, params=FAST["boosting"], version=1)
        assert res["out_of_range"] and name in res["out_of_range_features"], change
    frame2 = synthetic_table(2)
    ok = {"k": 4, "sigma_h": 0.05, "label_noise": 0.05, "budget": 4, "n_train": 400,
          "turb": 0.1, "move_cost": 0.01}
    assert not recommend(ok, tool=2, frame=frame2, params=FAST["boosting"], version=1)["out_of_range"]
    res = recommend({**ok, "budget": 1}, tool=2, frame=frame2, params=FAST["boosting"], version=1)
    assert res["out_of_range_features"] == ["budget"]


# 6. exact Shapley values -------------------------------------------------------------

def test_exact_shapley_linear_and_efficiency():
    rng = np.random.default_rng(4)
    w = np.array([0.5, -1.0, 2.0, 0.0, 0.3])
    x, bg = rng.random((7, 5)), rng.random((30, 5))
    phi = exact_shapley(lambda a: a @ w, x, bg)
    np.testing.assert_allclose(phi, w * (x - bg.mean(axis=0)), atol=1e-12)

    def f(a):
        return np.maximum(a[:, 0] * a[:, 1], a[:, 2]) - a[:, 3] ** 2

    phi = exact_shapley(f, x, bg)
    np.testing.assert_allclose(phi.sum(axis=1), f(x) - f(bg).mean(), atol=1e-12)
    assert np.allclose(phi[:, 4], 0)                       # a feature f ignores gets zero


# hand rule and features ------------------------------------------------------------------

def test_hand_rules_as_fixed():
    d1, d2 = TOOLS[1]["designs"], TOOLS[2]["designs"]
    x1 = pd.DataFrame({"sigma": [0.02, 0.05, 0.05, 0.05, 0.05], "crossing": [3, 1, 1, 1, 2],
                       "rho": [1, 0.6, 0.9, 0.9, 0.5], "A": [12, 12, 6, 12, 4]})
    assert [d1[i] for i in hand_rule(x1, 1)] == ["C", "M1cap", "M1cap", "CR", "CR"]
    x2 = pd.DataFrame({"k": [2, 4, 4], "sigma_h": [0.02, 0.09, 0.05]})
    assert [d2[i] for i in hand_rule(x2, 2)] == ["hybrid_voting", "hybrid_voting", "ai_advisory"]


def test_settings_and_crossing_links():
    f1, f2 = tool_settings(1), tool_settings(2)
    assert len(f1) == 1200 and len(f2) == 600
    assert f1.k.between(0, 8).all() and f1.A.between(2, 12).all() and f1.sigma.between(0, 0.15).all()
    assert f1.rho.between(0.4, 1).all() and f1.r.between(0, 0.95).all()
    assert set(f1.structure) == {"block", "random"}
    assert f2.k.between(2, 8).all() and f2.budget.between(2, 6).all()
    assert f2.n_train.between(60, 800).all() and f2.move_cost.between(0, 0.04).all()
    assert crossing_links("block", 2) == 0 and crossing_links("block", 6) == 3
    assert np.isclose(crossing_links("random", 11), 8)
    # every integer level appears
    assert set(f1.k) == set(range(9)) and set(f1.A) == set(range(2, 13))
    assert set(f2.k) == set(range(2, 9)) and set(f2.budget) == set(range(2, 7))
    x = features(synthetic_table(1), 1)
    assert list(x.columns) == list(TOOLS[1]["features"]) and set(x.structure) <= {0.0, 1.0}


def test_permutation_importance_finds_the_signal():
    data = ToolData.load(2, synthetic_table(2, n=300))
    p = fit_picker("tree3", 2, data.x.iloc[data.dev], data.y[data.dev], FAST["tree3"])
    imp = permutation_importance_loss(p, data.x.iloc[data.test],
                                      score_values(data.frame, 2)[data.test], repeats=5)
    assert imp.iloc[0]["feature"] in ("sigma_h", "k")
    assert np.isclose(imp.set_index("feature").loc["move_cost", "importance"], 0, atol=1e-3)
