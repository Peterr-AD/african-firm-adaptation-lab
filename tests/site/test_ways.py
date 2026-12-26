"""The other two questions a visitor can run: head office, departments or a mix
(src/simulation/noisy_architectures.py), and the manager and the AI
(src/simulation/hybrid_coupling.py). On the same markets, changes and draws
site/engine.js must take every step that the research code takes. For the AI the
ratings of the ways to run a company are compared as well."""

import itertools
import json
import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.simulation import hybrid_coupling as hc
from src.simulation import noisy_architectures as na
from src.simulation.nk_landscape import NKLandscape

HERE = Path(__file__).parent
PERIODS, FIRMS, BARS, PARTS = 60, 2, (0.0, 1.0), 4
RULES = 3                                      # any gain, a clear gain, checks twice (engine.js, ACTS)
# limit of looks -> the departments' own options, and those of departments that propose or look twice (objections_experiments.UNIT_LOOKS)
OPTIONS = {6: (2, 1), 9: (3, 2), 12: (4, 3)}
SEARCH = [dict(zip(("k", "sigma", "looks", "rho", "structure"), c)) for c in itertools.product(
    (2, 4, 6, 8), (0.02, 0.10, 0.15), (6, 9, 12), (0.4, 1 / np.sqrt(3), 1.0), ("block",))]
DECIDE = [dict(zip(("k", "sigma", "cases", "turb"), c)) for c in itertools.product(
    (2, 4, 6, 8), (0.02, 0.10, 0.15), (60, 100, 400, 800), (0.0, 0.10, 0.30))]


def from_node(node, tmp_path, given: list) -> list:
    file = tmp_path / "input.json"
    file.write_text(json.dumps(given))
    done = subprocess.run([node, str(HERE / "replay_ways.js"), str(file)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


def market(land: NKLandscape) -> dict:
    return {"k": land.k, "deps": np.column_stack([np.arange(12), land.dependencies]).tolist(),
            "tables": land.contribution_tables.tolist()}


def same_paths(case, given, back, configs, values) -> tuple[int, int]:
    """configs, values: (way, firm, period). The number of paths and of moves."""
    moves = 0
    for f, firm in enumerate(back):
        for w in range(len(configs)):
            assert [row[w] for row in firm["configs"]] == configs[w][f].tolist(), (case, w)
            assert np.allclose([row[w] for row in firm["values"]], values[w][f], rtol=0, atol=1e-12), (case, w)
            moves += int((np.diff(configs[w][f]) != 0).sum())
    return len(back) * len(configs), moves


def search_case(number: int, case: dict, monkeypatch) -> tuple:
    own, less = OPTIONS[case["looks"]]
    ways = [na.centralized(case["looks"]), replace(na.decentralized(case["rho"]), unit_options=own),
            replace(na.modular(1, case["rho"], cap=3), unit_options=less)]
    twice = [na.central_recheck(case["looks"]), replace(na.decentral_recheck(case["rho"]), unit_options=less), ways[2]]
    ruled = [replace(d, bar=m) for m in BARS for d in ways] + twice                      # the mix has two judges already
    designs = list(dict.fromkeys(ruled))
    p = na.NoiseParams(sigma=case["sigma"], turb=0.10, periods=PERIODS)
    seqs = na.landscape_streams(17000 + number, case["structure"], case["k"], 1)
    lands, starts = na.build_landscapes(seqs, 12, case["k"], case["structure"], FIRMS)
    given = {"question": "search", **market(lands[0]),
             "p": {k: case[k] for k in ("sigma", "looks", "rho")}}
    draws, changes = {}, {}
    step, redraw = na.design_step, na.ArchEnvironments.redraw

    def spy_step(env, s, d, design, params, t):
        draws[t] = d
        return step(env, s, d, design, params, t)

    def spy_redraw(env, firms, decisions, tables):
        for f, i, table in zip(firms, decisions, tables):
            changes[int(f), len(draws) + 1] = {"decision": int(i), "table": table.tolist()}
        return redraw(env, firms, decisions, tables)

    with monkeypatch.context() as m:
        m.setattr(na, "design_step", spy_step)
        m.setattr(na.ArchEnvironments, "redraw", spy_redraw)
        run = na.simulate(lands, starts, designs, p, [s[2] for s in seqs], keep=True)
    given["firms"] = [{"start": int(starts[0, f]), "periods": [
        {"order": draws[t].flip_order[f].tolist(), "z": draws[t].z[f].tolist(), "zc": draws[t].z_combo[f].tolist(),
         "u": draws[t].u_combo[f].tolist(), "again": draws[t].z_recheck[f].tolist(), "change": changes.get((f, t))} for t in range(1, PERIODS + 1)]} for f in range(FIRMS)]
    return given, [run.configs[d.name] for d in ruled], [run.performance[d.name] for d in ruled]


@pytest.mark.parametrize("part", range(PARTS))
def test_who_looks_for_changes(part, node, tmp_path, monkeypatch):
    cases = SEARCH[part::PARTS]
    made = [search_case(PARTS * i + part, c, monkeypatch) for i, c in enumerate(cases)]
    paths = moves = 0
    for case, m, back in zip(cases, made, from_node(node, tmp_path, [m[0] for m in made]), strict=True):
        n, moved = same_paths(case, m[0], back, m[1], m[2])
        paths, moves = paths + n, moves + moved
    print(f"{paths} paths of {PERIODS} periods, {moves} moves: all equal")
    assert paths == len(cases) * FIRMS * RULES * 3 and moves > paths


ONCE = (hc.HUMAN_ONLY, hc.AI_ADVISORY, hc.HYBRID_VOTING, hc.AI_ONLY)
TWICE = (hc.HUMAN_RECHECK, hc.ADVISORY_RECHECK, hc.VOTING_RECHECK)       # nobody checks the AI alone


def decide_case(number: int, case: dict, monkeypatch) -> tuple:
    rng = np.random.default_rng(18000 + number)
    land = NKLandscape(12, case["k"], "random", seed=18000 + number)
    p = hc.HybridParams(sigma_h=case["sigma"], train_noise=case["sigma"], budget=4, n_train=case["cases"],
                        turb=case["turb"], periods=PERIODS)
    starts, look = rng.integers(4096, size=FIRMS), rng.integers(4096, size=40)
    draws, changes, lessons, brains = [], {}, [], []
    period, redraw, train, fit = hc.PeriodDraws, hc.FirmEnvironments.redraw, hc.train_ai, hc._fit_ai

    def spy_draws(**d):
        draws.append(d)
        return period(**d)

    def spy_redraw(env, firms, decisions, tables):
        for f, i, table in zip(firms, decisions, tables):
            changes[int(f), len(draws) + 1] = {"decision": int(i), "table": table.tolist()}
        return redraw(env, firms, decisions, tables)

    def spy_train(fitness, rng_configs, rng_noise, params, **more):
        import copy
        a, b = copy.deepcopy(rng_configs), copy.deepcopy(rng_noise)
        lessons.append((a.integers(4096, size=(FIRMS, params.n_train)), b.standard_normal((FIRMS, params.n_train))))
        return train(fitness, rng_configs, rng_noise, params, **more)

    def spy_fit(*a):
        brains.append(fit(*a))
        return brains[-1]

    with monkeypatch.context() as m:
        m.setattr(hc, "PeriodDraws", spy_draws)
        m.setattr(hc.FirmEnvironments, "redraw", spy_redraw)
        m.setattr(hc, "train_ai", spy_train)
        m.setattr(hc, "_fit_ai", spy_fit)
        run = hc.simulate(land, starts, p, 18000 + number, designs=ONCE + TWICE, bars=BARS)
    rows = lambda x, b: x[b * FIRMS:(b + 1) * FIRMS]                                     # noqa: E731
    ruled = [(w, b) for b in range(2) for w in ONCE] + [(w, 0) for w in TWICE] + [(hc.AI_ONLY, 0)]
    given = {"question": "decide", **market(land), "p": {"sigma": case["sigma"], "options": 4},
             "firms": [{"start": int(starts[f]), "look": look.tolist(),
                        "lessons": [{"cases": c[f].tolist(), "errors": e[f].tolist()} for c, e in lessons],
                        "periods": [{"order": d["flip_order"][f].tolist(), "z": d["noise"][f].tolist(),
                                     "change": changes.get((f, t))} for t, d in enumerate(draws, 1)]} for f in range(FIRMS)]}
    assert len(draws) == PERIODS and len(lessons) == len(brains) == 3
    return (given, [rows(run.configs[w], b) for w, b in ruled],
            [rows(run.performance[w], b) for w, b in ruled], brains, look)


@pytest.mark.parametrize("part", range(PARTS))
def test_human_or_ai(part, node, tmp_path, monkeypatch):
    cases = DECIDE[part::PARTS]
    made = [decide_case(PARTS * i + part, c, monkeypatch) for i, c in enumerate(cases)]
    paths = moves = ratings = 0
    worst, penalties = 0.0, set()
    for case, m, back in zip(cases, made, from_node(node, tmp_path, [m[0] for m in made]), strict=True):
        n, moved = same_paths(case, m[0], back, m[1], m[2])
        paths, moves = paths + n, moves + moved
        for f, firm in enumerate(back):
            for (rated, penalty, error), mine in zip(m[3], firm["brains"], strict=True):
                assert mine["penalty"] == penalty[f], case
                gap = max(np.abs(np.array(mine["rating"]) - rated[f, m[4]]).max(), abs(mine["error"] - error[f]))
                worst, ratings = max(worst, gap), ratings + len(m[4])
                penalties.add(mine["penalty"])
    print(f"{paths} paths of {PERIODS} periods, {moves} moves: all equal. {ratings} ratings, largest gap {worst:.1e}, "
          f"penalties {sorted(penalties)}")
    assert paths == len(cases) * FIRMS * RULES * 4 and moves > paths
    assert worst < 1e-9 and len(penalties) > 5


# ----------------------------------------------- with the page's own random numbers

def own_luck(node, question: str, settings: list[dict], markets: int, firms: int) -> np.ndarray:
    """(setting, market, rule, way): average of periods 21 to 60, in points."""
    code = """const F = require(process.argv[1] + "/engine.js"), run = require(process.argv[1] + "/worker.js")(F);
      const [question, settings, to, firms] = JSON.parse(process.argv[2]);
      console.log(JSON.stringify(settings.map((p, i) => run({ question, p, seed: 4e9 + 1e4 * i, from: 0, to, firms }).late)));"""
    done = subprocess.run([node, "-e", code, str(HERE.parents[1] / "site"), json.dumps([question, settings, markets, firms])],
                          capture_output=True, text=True, check=True)
    return np.array(json.loads(done.stdout))


def test_the_mix_has_the_levels_of_the_study(node):
    """Any gain, 6 and 9 looks: the levels in equal_looks.csv."""
    t = pd.read_csv(HERE.parents[1] / "reports" / "tables" / "equal_looks.csv", low_memory=False)
    t = t[(t["table"] == "cells") & (t["bars"] == "none") & (t["window"] == "late") & (t["seed"] == 15110)
          & (t["structure"] == "block") & t["k"].isin((2, 4, 6)) & (t["version_propose"] == "more for units")]
    t = t.iloc[::5]
    found = own_luck(node, "search", [{"sigma": r["sigma"], "k": int(r["k"]), "looks": int(r["limit"]), "rho": r["rho"], "turb": 0.05}
                                      for _, r in t.iterrows()], 80, 10)[:, :, 0, 2]
    gap = found.mean(axis=1) - 100 * t["mean_propose"].astype(float).to_numpy()
    z = gap / (np.sqrt(1.5) * found.std(axis=1, ddof=1) / np.sqrt(found.shape[1]))       # the table's own error is smaller
    print(f"{len(gap)} levels: mean gap {gap.mean():+.2f} points, largest {np.abs(gap).max():.2f}, largest |z| {np.abs(z).max():.2f}")
    assert len(gap) > 15 and np.abs(z).max() < 3.5 and abs(gap.mean()) < 0.25


@pytest.mark.parametrize("k, sigma, cases, turb", ((4, 0.10, 400, 0.10), (2, 0.05, 800, 0.05), (6, 0.15, 100, 0.20)))
def test_human_and_ai_have_the_levels_of_the_research_code(node, k, sigma, cases, turb):
    p = hc.HybridParams(sigma_h=sigma, train_noise=sigma, budget=4, n_train=cases, turb=turb)
    python = []
    for i in range(60):
        run = hc.simulate(NKLandscape(12, k, "random", seed=19000 + i), np.random.default_rng(19000 + i).integers(4096, size=4), p,
                          19000 + i, designs=ONCE + TWICE, bars=BARS)
        level = lambda w, b: 100 * run.level(w, 21)[4 * b:4 * b + 4].mean()              # noqa: E731
        python.append([[level(w, b) for w in ONCE] for b in range(2)] + [[level(w, 0) for w in (*TWICE, hc.AI_ONLY)]])
    mine = own_luck(node, "decide", [{"sigma": sigma, "k": k, "options": 4, "cases": cases, "turb": turb}], 200, 1)[0]
    a, b = np.array(python), mine
    z = (b.mean(0) - a.mean(0)) / np.sqrt(a.var(0, ddof=1) / len(a) + b.var(0, ddof=1) / len(b))
    print(f"K {k}, noise {sigma}: gaps {np.round(b.mean(0) - a.mean(0), 2).tolist()}, largest |z| {np.abs(z).max():.2f}")
    assert np.abs(z).max() < 3.8
