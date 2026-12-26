"""Tests (plan Amendment 6, 15.7): the final version of the two
tools. Synthetic training tables are shaped like the committed ones."""

import numpy as np
import pandas as pd
import pytest

from src.models.explainability import exact_shapley
from src.models.recommend import _model, boosting_params, recommend
from src.models.train_predictor import (
    FINAL, TOOLS, ToolData, cross_validate, evaluate, fit_all, fit_picker, hand_rule,
    lead_function, learning_curve, range_test, score_values, split)
from src.models.prediction_tools_first import load
from src.models.prediction_tools import win_counts
from src.simulation.prediction_tools_experiments import ML_TABLES, tool_designs, tool_settings
from tests.test_prediction_tools_first import FAST

INSIDE = {1: {"structure": "random", "k": 4, "sigma": 0.06, "rho": 0.8, "A": 6, "turb": 0.1,
              "r": 0.3, "move_cost": 0.01, "unit_attention": 3},
          2: {"k": 4, "sigma_h": 0.05, "label_noise": 0.05, "budget": 4, "n_train": 400,
              "turb": 0.1, "move_cost": 0.01, "r": 0.4}}


def synthetic(tool: int, n: int = 160, seed: int = 0) -> pd.DataFrame:
    """Settings from the new hypercube, levels with a known pattern plus noise."""
    key = FINAL[tool]
    frame = tool_settings(tool).iloc[:n].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    designs = TOOLS[key]["designs"]
    noise = frame["sigma" if tool == 1 else "sigma_h"].to_numpy()
    effect = np.outer(noise, np.linspace(-0.3, 0.3, len(designs)))
    effect[:, 0] += 0.02 - frame["move_cost"].to_numpy()
    if tool == 2:
        effect[:, designs.index("voting_recheck")] += 0.03 * (0.5 - frame["r"].to_numpy())
        effect[:, designs.index("ai_advisory")] += 0.02
    for name in ("train", "score"):
        levels = 0.9 - 0.5 * noise[:, None] + effect + 0.002 * rng.standard_normal(effect.shape)
        for d, design in enumerate(designs):
            frame[f"{design}_{TOOLS[key]['seeds'][name]}"] = levels[:, d]
    return frame


def test_final_specification():
    assert TOOLS["1v2"]["designs"] == TOOLS[1]["designs"] == tool_designs(1)
    assert TOOLS["2v2"]["designs"] == tool_designs(2) and len(tool_designs(2)) == 10
    assert set(TOOLS["1v2"]["features"]) - set(TOOLS[1]["features"]) == {"move_cost", "unit_attention"}
    assert set(TOOLS["2v2"]["features"]) - set(TOOLS[2]["features"]) == {"r"}
    for tool in (1, 2):
        assert TOOLS[FINAL[tool]]["seeds"] == {"train": 11010, "score": 11011, "split": 11014,
                                               "model": 11015, "aux": 11015}
        assert TOOLS[tool]["seeds"]["train"] == 10010 and TOOLS[tool]["seeds"]["score"] == 10011
        x = ToolData.load(FINAL[tool], synthetic(tool)).x
        for name, (low, high) in TOOLS[FINAL[tool]]["ranges"].items():
            full = tool_settings(tool)[name]
            assert low <= full.min() and full.max() <= high, name
        assert list(x.columns) == list(TOOLS[FINAL[tool]]["features"])


# 5. the scoring seed is never read in training; training and test do not overlap ----------

@pytest.mark.parametrize("tool", [1, 2])
def test_training_never_reads_the_scoring_seed(tool):
    key, full = FINAL[tool], synthetic(tool)
    blind = full.drop(columns=[c for c in full.columns if c.endswith("_11011")])
    a, b = ToolData.load(key, full), ToolData.load(key, blind)
    assert not set(a.dev) & set(a.test) and len(a.dev) + len(a.test) == len(full)
    pa, pb = fit_all(a, params=FAST), fit_all(b, params=FAST)      # KeyError if 11011 is read
    x = a.x.iloc[a.test]
    for kind in pa:
        assert np.array_equal(pa[kind].pick(x, a.y[a.test]), pb[kind].pick(x, b.y[b.test])), kind
    with pytest.raises(KeyError):
        score_values(blind, key)
    # nor a column of the first version
    assert not any(c.endswith(("_10010", "_10011")) for c in full.columns)


@pytest.mark.parametrize("tool", [1, 2])
def test_range_tests_and_learning_curve_never_train_on_test(tool, monkeypatch):
    from src.models import train_predictor as tp
    data = ToolData.load(FINAL[tool], synthetic(tool))
    seen, original = [], tp.fit_all

    def spy(d, rows=None, params=None):
        seen.append(np.asarray(d.dev if rows is None else rows))
        return original(d, rows, params)

    monkeypatch.setattr(tp, "fit_all", spy)
    range_test(data, FAST)
    learning_curve(data, FAST, sizes=(60,))
    assert len(seen) == 5 and all(not set(rows) & set(data.test) for rows in seen)


# 6. the first version is unchanged -----------------------------------------------------------

@pytest.mark.parametrize("tool", [1, 2])
def test_first_version_reproduces_its_test_scores(tool):
    """The committed first table and hyperparameters, through the new code."""
    data = ToolData.load(tool)
    committed = load()["test"]
    committed = committed[committed.tool == tool].set_index("picker")
    chosen = {"boosting": boosting_params(tool), "logistic": {"C": 100.0 if tool == 1 else 10.0},
              "tree3": {"min_samples_leaf": 1}}
    x, y = data.x.iloc[data.dev], data.y[data.dev]
    pickers = {k: fit_picker(k, tool, x, y, chosen.get(k))
               for k in ("best_single", "hand_rule", "logistic", "tree3", "boosting")}
    table = evaluate(pickers, data, data.test)[0].set_index("picker")
    for kind in pickers:
        for col in ("mean_loss", "loss_lo", "loss_hi", "accuracy"):
            assert abs(table.loc[kind, col] - committed.loc[kind, col]) < 2e-6, (kind, col)


def test_hand_rules_are_the_same_in_both_versions():
    for tool in (1, 2):
        x = ToolData.load(FINAL[tool], synthetic(tool)).x
        names = [np.array(TOOLS[k]["designs"])[hand_rule(x, k)] for k in (tool, FINAL[tool])]
        assert np.array_equal(*names)


# 7. recommend() ---------------------------------------------------------------------------

@pytest.mark.parametrize("tool", [1, 2])
def test_recommend_flags_the_new_features(tool):
    frame, kw = synthetic(tool), dict(tool=tool, params=FAST["boosting"])
    out = recommend(INSIDE[tool], frame=frame, **kw)
    assert not out["out_of_range"] and set(out["predicted"]) == set(tool_designs(tool))
    changes = [("move_cost", 0.05), ("unit_attention", 1), ("unit_attention", 2.5)] if tool == 1 \
        else [("r", 0.99), ("move_cost", 0.05)]
    for name, value in changes:
        res = recommend({**INSIDE[tool], name: value}, frame=frame, **kw)
        assert res["out_of_range_features"] == [name]
    edges = {"move_cost": 0.0, "r": 0.95} if tool == 2 else {"move_cost": 0.04, "unit_attention": 4}
    assert not recommend({**INSIDE[tool], **edges}, frame=frame, **kw)["out_of_range"]


# more workers change only the time ----------------------------------------------------------

def test_workers_change_nothing():
    data = ToolData.load("2v2", synthetic(2, n=90))
    x, y = data.x.iloc[data.dev], data.y[data.dev]
    a = cross_validate("tree3", "2v2", x, y)
    b = cross_validate("tree3", "2v2", x, y, workers=2)
    assert a[0] == b[0] and a[1].equals(b[1])
    p = fit_picker("boosting", "2v2", x, y, FAST["boosting"])
    f = lead_function(p, "2v2")
    dev, d = p.predict_deviation(x), TOOLS["2v2"]["designs"]
    assert np.array_equal(f(x.to_numpy()), dev[:, d.index("hybrid_voting")]
                          - dev[:, d.index("ai_advisory")])
    xt, bg = x.to_numpy()[:5], x.to_numpy()[:6]
    np.testing.assert_allclose(exact_shapley(f, xt, bg, workers=2), exact_shapley(f, xt, bg),
                               rtol=0, atol=1e-15)


def test_tool1_lead_is_head_office_minus_units():
    data = ToolData.load("1v2", synthetic(1, n=90))
    p = fit_picker("boosting", "1v2", data.x, data.y, FAST["boosting"])
    dev = p.predict_deviation(data.x)
    want = dev[:, [0, 1]].max(axis=1) - dev[:, [2, 3]].max(axis=1)
    assert np.array_equal(lead_function(p, "1v2")(data.x.to_numpy()), want)


# win counts -----------------------------------------------------------------------------------

def test_win_counts_add_up():
    frame = synthetic(2)
    wins = win_counts(2, frame=frame)
    for (seed, group), g in wins.groupby(["seed", "group"]):
        assert g["wins"].sum() == g["settings"].iloc[0]
        assert (g["within_0.005"] >= g["wins"]).all()
    totals = wins[wins.seed == 11010].groupby("group")["settings"].first()
    assert totals["r < 0.5"] + totals["r >= 0.5"] == totals["all"] == len(frame)
    first = win_counts(2, version=1)
    first = first[(first.seed == 10010)].set_index("design")["wins"]
    assert first["ai_only"] == 0 and first["ai_authority"] == 0 and first["advisory_recheck"] == 359


@pytest.mark.skipif(not all(p.exists() for p in ML_TABLES.values()), reason="A2 not run yet")
@pytest.mark.parametrize("tool", [1, 2])
def test_committed_training_tables(tool):
    frame = pd.read_csv(ML_TABLES[tool])
    settings = tool_settings(tool)
    assert len(frame) == len(settings)
    for name in TOOLS[FINAL[tool]]["features"]:
        if name == "structure":
            assert (frame[name] == settings[name]).all()
        else:
            np.testing.assert_allclose(frame[name], settings[name], atol=1e-6)
    levels = frame[[f"{d}_{s}" for d in tool_designs(tool) for s in (11010, 11011)]].to_numpy()
    assert np.isfinite(levels).all() and (levels > 0.4).all() and (levels < 1).all()
    dev, test = split(len(frame), 11014)
    assert len(test) == len(frame) // 5
    if tool == 1:
        low, high = _model("1v2", None, None)[1:]
        assert low["unit_attention"] == 2 and high["move_cost"] == 0.04
