"""Equal looks at smaller limits (plan Amendment 13, 22.5), written
before the run."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from src.simulation import noisy_architectures as na
from src.simulation import objections_experiments as obj
from src.simulation import equal_looks_analysis as wa
from src.simulation import equal_looks_experiments as eql
from tests.test_objections import _run, arrangement_by_hand

ONE_LOOK = (("head", "one look"), ("units", "one look"))


# 1. the limits -------------------------------------------------------------------

@pytest.mark.parametrize("limit", [6, 9])
@pytest.mark.parametrize("sigma", [0.02, 0.15])
def test_no_arrangement_uses_more_than_its_limit(limit, sigma):
    run = _run(obj.b2_designs(limit), sigma=sigma, n_starts=5)
    most = {n: int((run.looks[n] + run.unit_looks[n]).max()) for n in run.looks}
    assert max(most.values()) == limit
    for key, (d, _) in obj.b2_versions(1.0, limit).items():
        looks = run.looks[d.name] + run.unit_looks[d.name]
        assert most[d.name] == limit, d.name             # each can use all of them
        assert (looks < limit).any() == (key not in ONE_LOOK)


def test_the_designs_are_those_of_the_plan():
    def looks(limit):
        return {k: (d.attention, d.unit_options) for k, (d, _) in obj.b2_versions(0.8, limit).items()}
    nine, six = looks(9), looks(6)
    assert nine["head", "one look"][0] == nine["head", "second look"][0] == 9
    assert six["head", "one look"][0] == six["head", "second look"][0] == 6
    assert [nine["units", v][1] for v in ("one look", "second look")] == [3, 2]
    assert [six["units", v][1] for v in ("one look", "second look")] == [2, 1]
    assert nine["propose", "more for units"] == (3, 2) and nine["propose", "more for head office"] == (6, 1)
    assert six["propose", "more for units"] == (3, 1) and ("propose", "more for head office") not in six
    assert all(bars == (obj.UNIT_BARS if a == "units" else obj.BARS)
               for limit in (6, 9) for (a, _), (_, bars) in obj.b2_versions(1.0, limit).items())


# 2. twelve looks are unchanged ---------------------------------------------------

def test_twelve_looks_give_the_designs_of_the_objection_runs():
    want = {("head", "one look"): na.centralized(12), ("head", "second look"): na.central_recheck(12),
            ("units", "one look"): replace(na.decentralized(.6), unit_options=4),
            ("units", "second look"): replace(na.decentral_recheck(.6), unit_options=3),
            ("propose", "more for units"): replace(na.modular(1, .6, cap=3), unit_options=3),
            ("propose", "more for head office"): replace(na.modular(1, .6, cap=6), unit_options=2)}
    assert {k: d for k, (d, _) in obj.b2_versions(0.6).items()} == want
    assert obj.b2_designs() == obj.b2_designs(12)


# 3. written plainly ----------------------------------------------------------------

@pytest.mark.parametrize("kind, n, limit", [
    ("one look", 3, 9), ("second look", 2, 9), ("more for units", 2, 9), ("more for head office", 1, 9),
    ("one look", 2, 6), ("second look", 1, 6), ("more for units", 1, 6)])
def test_arrangements_at_smaller_limits_by_hand(kind, n, limit):
    arrangement_by_hand(kind, n, limit)


@pytest.mark.parametrize("second", [False, True])
@pytest.mark.parametrize("limit", [6, 9])
def test_head_office_at_smaller_limits_by_hand(limit, second):
    from tests.test_objections import N_FIRMS, _period, _start
    m, sigma = 0.5, 0.1
    design = replace(obj.b2_versions(1.0, limit)["head", "second look" if second else "one look"][0], bar=m)
    rng = np.random.default_rng(10)
    env, s = _start(rng)
    changed = 0
    for t in range(1, 31):
        draws, want, want_looks = _period(rng), [], []
        for i in range(N_FIRMS):
            f, c, n = env.fitness[i], int(s.current[i]), limit - second
            options = [c ^ (1 << int(d)) for d in sorted(draws.flip_order[i, :n])]
            seen = [f[o] + sigma * draws.z[i, j] for j, o in enumerate(options)]
            o = options[seen.index(max(seen))]
            ok, looks = max(seen) > f[c] + m * sigma, n
            if ok and second:
                looks += 1
                ok = f[o] + sigma * draws.z[i, n] > f[c] + m * sigma      # the draw left over
            want.append(o if ok else c)
            want_looks.append(looks)
        new, looks = na.design_step(env, s, draws, design, na.NoiseParams(sigma=sigma), t)
        assert new.tolist() == want and looks.tolist() == want_looks
        changed += (new != s.current).sum()
        s.current = new
    assert changed > 20


# 4. the runner and the choosing seed ----------------------------------------------

def test_no_earlier_run_used_the_seeds():
    for path in (obj.ROOT / "src" / "simulation").rglob("*.py"):
        if not path.name.startswith("equal_looks"):
            text = path.read_text(encoding="utf-8")
            assert not any(str(s) in text for s in eql.SEEDS), path


def test_tasks_are_complete_and_named_apart():
    tasks = eql.part_tasks()
    assert len(tasks) == 3 * 40 * 8 and obj.TIMING_SEED not in {t[0] for t in tasks}
    assert len({eql.task_path(p, t) for p in eql.LIMITS for t in tasks}) == 2 * len(tasks)
    assert len(obj.b2_designs(9)) == 12 + 4 * (9 + 9 + 6 + 6)
    assert len(obj.b2_designs(6)) == 12 + 4 * (9 + 9 + 6)


def test_a_saved_task_gives_what_a_separate_run_gives(tmp_path, monkeypatch):
    monkeypatch.setattr(eql, "TASK_DIR", tmp_path)
    args = (77, "random", 4, 0.10, 0, 2)
    for part, limit in eql.LIMITS.items():
        eql.run_task(part, args)
        out = np.load(eql.task_path(part, args))
        names = [d.name for d in obj.b2_designs(limit)]
        d = replace(obj.b2_versions(0.4, limit)["propose", "more for units"][0], bar=1.5)
        run = _run([d], n_starts=20)
        assert out["level"][0, names.index(d.name)] == pytest.approx(
            run.performance[d.name][:, 21:].mean(axis=1).reshape(2, 20).mean(axis=1), abs=1e-12)
        assert out["looks"][names.index(d.name)] == pytest.approx(
            (run.looks[d.name] + run.unit_looks[d.name]).mean(axis=1).reshape(2, 20).mean(axis=1), abs=1e-12)


def _fake(level):
    """load with level(limit, design name, seed) on top of landscape noise."""
    names = {p: [d.name for d in obj.b2_designs(n)] for p, n in eql.LIMITS.items()}

    def load(part, seed, structure, k, sigma):
        noise = np.random.default_rng([seed, k, len(structure)]).normal(0, 0.02, 30)
        x = np.array([0.8 + level(eql.LIMITS[part], n, seed) + noise for n in names[part]])
        return {"level": np.stack([x, x]), "looks": np.full((len(names[part]), 30), 5.0)}
    return load


def _supported(limit, name, seed):
    """Results in which every prediction holds."""
    return 0.03 * (name.startswith("CR9") and name.endswith("m1") if limit == 9
                   else name.startswith("M1cap3") and name.endswith("m2"))


# 5. verdicts ------------------------------------------------------------------------

def test_tables_recover_known_results(monkeypatch):
    monkeypatch.setattr(eql, "load", _fake(_supported))
    t = wa.tables()
    v = t["verdicts"]
    assert len(v) == 6 and v["supported"].all() and set(v["prediction"]) == {"E1", "E2", "E3"}
    c = t["counts"].query("bars == 'tuned' and window == 'late'").set_index(["limit", "links", "arrangement"]).sort_index()
    assert set(c.loc[(9, "all", "head"), "first"]) == {160} and set(c.loc[(6, "many", "propose"), "first"]) == {96}
    cells = t["cells"].query("bars == 'tuned'")
    assert set(cells.query("limit == 9")["version_head"]) == {"second look"}
    assert set(cells.query("limit == 6")["version_propose"]) == {"more for units"}
    assert set(cells.query("limit == 6")["bar_propose"]) == {2.0}
    assert len(t["edge"].query("limit == 9")) == 6 and len(t["edge"].query("limit == 6")) == 5


def test_opposite_results_are_not_supported(monkeypatch):
    monkeypatch.setattr(eql, "load", _fake(lambda limit, name, seed: 0.03 * name.startswith("D")))
    v = wa.tables()["verdicts"]
    assert not v["supported"].any() and set(v["outcome"]) == {"Units alone"}


def test_one_seed_is_not_enough_and_a_tie_supports_nothing(monkeypatch):
    monkeypatch.setattr(eql, "load", _fake(lambda limit, name, seed: _supported(limit, name, seed)
                                           + 0.05 * (seed == eql.SEED_REP and limit == 6 and name.startswith("D"))))
    v = wa.tables()["verdicts"].groupby("prediction")["supported"].first()
    assert v.to_dict() == {"E1": True, "E2": False, "E3": False}
    assert wa.most(pd.Series({"head": 70, "units": 20, "propose": 70})) == "Tie"


def test_the_choosing_seed_never_scores(monkeypatch):
    with pytest.raises(ValueError):
        wa.wa.scored("E9", eql.SEED_CHOOSE, "block", 2, 0.05, run=eql)

    def level(limit, name, seed):       # what is best only on the scoring seeds must not be found
        return 0.05 * (name == (f"CR{limit}+m1" if seed == eql.SEED_CHOOSE else f"C{limit}+m2"))
    monkeypatch.setattr(eql, "load", _fake(level))
    cells = wa.tables()["cells"].query("bars == 'tuned'")
    assert set(cells["version_head"]) == {"second look"} and set(cells["bar_head"]) == {1.0}


def test_the_three_limits_stand_side_by_side():
    twelve = wa.twelve_looks()
    late = twelve.query("window == 'late' and bars == 'tuned' and links == 'all'")
    assert late.query("arrangement == 'propose'")["first"].tolist() == [14, 14]
    counts = pd.concat([twelve.assign(limit=n, seed=twelve["seed"] + 1000) for n in (9, 6)])
    out = wa.by_limit(counts, twelve)
    assert len(out) == 3 * len(twelve) and set(out["run"]) == {"main", "replication"}
    assert out["limit"].drop_duplicates().tolist() == [6, 9, 12]
