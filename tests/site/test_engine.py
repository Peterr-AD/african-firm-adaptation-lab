"""The page says "This is the research model, running in your browser". So
site/engine.js must take every step that src/simulation/noisy_architectures.py
takes, and agree with the published table when it draws its own numbers."""

import itertools
import json
import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.simulation import noisy_architectures as na
from src.site.build import GAME_TABLE, SITE, data_js, play_games

HERE = Path(__file__).parent
CASES = [dict(zip(("k", "sigma", "options", "m", "r"), c)) for c in itertools.product(
    (0, 2, 4, 8), (0.02, 0.10, 0.15), (2, 4, 12), (0.5, 1.0, 1.5), (0.0, 0.5, 0.8))]
FIRMS, PERIODS, TURB = 2, 60, 0.10


def python_paths(number: int, case: dict, monkeypatch) -> tuple[dict, dict, dict]:
    """One landscape and two firms: the input for Node, and what Python did. The
    draws and the changes are recorded while the research code uses them."""
    rules = [("any", na.centralized(case["options"])),
             ("clear", replace(na.centralized(case["options"]), bar=case["m"])),
             ("twice", na.central_recheck(case["options"]))]
    p = na.NoiseParams(sigma=case["sigma"], turb=TURB, periods=PERIODS, recheck_r=case["r"])
    seqs = na.landscape_streams(16000 + number, "random", case["k"], 1)
    lands, starts = na.build_landscapes(seqs, 12, case["k"], "random", FIRMS)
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
        run = na.simulate(lands, starts, [d for _, d in rules], p, [s[2] for s in seqs], keep=True)
    land = lands[0]
    deps = np.column_stack([np.arange(12), land.dependencies]).tolist()
    given = {"k": case["k"], "deps": deps, "tables": land.contribution_tables.tolist(),
             "sigma": case["sigma"], "r": case["r"],
             "rules": [{"kind": n, "options": case["options"], "m": d.bar} for n, d in rules],
             "firms": [{"start": int(starts[0, f]), "periods": [
                 {"order": draws[t].flip_order[f].tolist(), "z": draws[t].z[f].tolist(),
                  "change": changes.get((f, t))} for t in range(1, PERIODS + 1)]} for f in range(FIRMS)]}
    names = [d.name for _, d in rules]
    return given, {n: run.configs[n] for n in names}, {n: run.performance[n] for n in names}


@pytest.mark.parametrize("part", range(4))
def test_every_step_is_the_research_models(part, node, tmp_path, monkeypatch, record_property):
    cases = [(i, c) for i, c in enumerate(CASES) if i % 4 == part]
    made = [python_paths(i, c, monkeypatch) for i, c in cases]
    file = tmp_path / "input.json"
    file.write_text(json.dumps([m[0] for m in made]))
    out = subprocess.run([node, str(HERE / "replay.js"), str(file)], capture_output=True, text=True, check=True)
    paths = moves = changed = 0
    for (_, case), (given, configs, values), back in zip(cases, made, json.loads(out.stdout), strict=True):
        for f, firm in enumerate(back):
            changed += sum(t["change"] is not None for t in given["firms"][f]["periods"])
            for g, name in enumerate(configs):
                assert firm["configs"][g] == configs[name][f].tolist(), (case, name)
                assert np.allclose(firm["values"][g], values[name][f], rtol=0, atol=1e-12), (case, name)
                paths += 1
                moves += int((np.diff(configs[name][f]) != 0).sum())
    record_property("paths", paths)
    print(f"{paths} paths of {PERIODS} periods, {moves} moves, {changed} changes of conditions: all equal")
    assert paths == len(cases) * FIRMS * 3 and moves > paths and changed > len(cases)


AVERAGES = [(k, a, s, r) for k, a, s, r in itertools.product((2, 4, 6), (4, 12), (0.05, 0.10, 0.15), (0.0, 0.8))]


def test_its_own_luck_gives_the_published_averages(node):
    """Points gained by a clear gain and by a second look, with engine.js's own
    random numbers, against bar_gains.csv: random links, main seed. Of 72
    comparisons, z values beyond 3.5 have a chance of about 1 in 30."""
    code = """
const F = require(process.argv[1]), MARKETS = 150;
console.log(JSON.stringify(JSON.parse(process.argv[2]).map(([k, options, sigma, r], c) => {
  const d = [[], []];
  for (let m = 0; m < MARKETS; m++) {
    const late = F.batch({ k, options, sigma, r, turb: 0.05 }, 1e6 * (c + 1) + m, 10).map(F.late);
    d[0].push(late[1] - late[0]); d[1].push(late[2] - late[0]);
  }
  return d.map((v) => { const a = v.reduce((x, y) => x + y) / MARKETS;
    return [a, Math.sqrt(v.reduce((x, y) => x + (y - a) ** 2, 0) / MARKETS / (MARKETS - 1))]; });
})));"""
    out = subprocess.run([node, "-e", code, str(SITE / "engine.js"), json.dumps(AVERAGES)],
                         capture_output=True, text=True, check=True)
    t = pd.read_csv(SITE.parent / "app" / "data" / "bar_gains.csv")
    t = t[(t["seed"] == 12110) & (t["structure"] == "random")].set_index(["k", "attention", "sigma", "r", "firm"])
    z, gap = [], []
    for case, pair in zip(AVERAGES, json.loads(out.stdout), strict=True):
        for (mean, se), firm in zip(pair, ("simple rule", "second look")):
            row = t.loc[(*case, firm)]
            table_se = 100 * (row["hi"] - row["lo"]) / (2 * 1.96)
            gap.append(mean - 100 * row["diff"])
            z.append(gap[-1] / np.hypot(se, table_se))
    print(f"{len(z)} averages: largest |z| {max(map(abs, z)):.2f}, mean gap {np.mean(gap):+.2f} points, "
          f"largest gap {max(map(abs, gap)):.2f} points")
    assert max(map(abs, z)) < 3.5
    assert np.mean(np.square(z)) < 1.6                       # about 1 if only luck separates them


def test_the_numbers_are_the_tables():
    assert (SITE / "data.js").read_text(encoding="utf-8") == data_js(), "run python -m src.site.build"


def test_the_games_can_be_repeated(node):
    assert GAME_TABLE.read_text(encoding="utf-8") == play_games(), "run python -m src.site.build --games"
