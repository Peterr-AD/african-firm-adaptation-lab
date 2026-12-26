"""Three objections (plan Amendment 12, 21.8), written before any run
of them."""

import hashlib
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from src.simulation import noisy_architectures as na
from src.simulation import thresholds_experiments as wb
from src.simulation import threshold_checks_experiments as chk
from src.simulation import objections_analysis as wa
from src.simulation import objections_experiments as obj
from tests.fingerprint import check_same

C4, C12 = na.centralized(4), na.centralized(12)
N_FIRMS = 12
RECORDS = [(4, ("9953018168c43c37", 355.64165818602993, 15876)),
           (2, ("e94583438d5450f9", 354.34166008725947, 14350))]


def _run(designs, sigma=0.1, turb=0.05, k=4, n_starts=10, **more):
    seqs = na.landscape_streams(77, "random", k, 200)[:2]
    lands, starts = na.build_landscapes(seqs, 12, k, "random", n_starts)
    return na.simulate(lands, starts, designs, na.NoiseParams(sigma=sigma, turb=turb, **more),
                       [s[2] for s in seqs], keep=True)


# 1. everything off -------------------------------------------------------------

@pytest.mark.parametrize("options, recorded", RECORDS)
def test_switched_off_gives_the_recorded_paths(options, recorded):
    """Recorded with the code as it was before the objection runs."""
    designs = [replace(d, bar=m) for d in (
        C12, C4, na.central_recheck(4), na.decentralized(.6), na.decentral_recheck(.6), na.modular(1, .6),
        na.modular(4, .6, cap=4), na.turn_taking(1.0)) for m in (0.0, 1.0)]
    designs += [replace(d, memory=True, **s) for d in (C4, na.central_recheck(12))
                for s in ({}, {"bar": 1.0}, {"learner": 0.5})]
    run = _run(designs, recheck_r=0.3, unit_attention=options)
    h = hashlib.sha256()
    for d in designs:
        h.update(run.configs[d.name].astype("<i8").tobytes())
    paths = [run.configs[d.name] for d in designs]
    check_same((h.hexdigest()[:16], float(sum(run.level(d.name, 21).sum() for d in designs)),
                sum(int((x[:, 1:] != x[:, :-1]).sum()) for x in paths)), recorded)


def test_options_per_unit_equal_the_setting_for_the_whole_run():
    units = (na.decentralized(.6), na.decentral_recheck(.6), na.modular(1, .6, cap=3))
    for n in (2, 3, 4):
        own = _run([replace(d, unit_options=n) for d in units])
        whole = _run(units, unit_attention=n)
        for a, b in zip(own.configs.values(), whole.configs.values()):
            assert np.array_equal(a, b)
        assert all(np.array_equal(a, b) for a, b in
                   zip(own.unit_looks.values(), whole.unit_looks.values()))


# 2. no noise -------------------------------------------------------------------

def test_without_noise_a_firm_that_finds_its_bar_has_none():
    for c in (C4, C12):
        run = _run([c] + [replace(c, own_bar=o) for o in na.OWN_BARS], sigma=0.0)
        assert all((b == 0).all() for b in run.own_bars.values())
        a, dis, _ = run.configs.values()
        assert np.array_equal(a, dis)                   # the other one spends looks on itself


# 3. the limit of 12 looks ---------------------------------------------------------

@pytest.mark.parametrize("sigma", [0.02, 0.15])
def test_no_arrangement_uses_more_than_twelve_looks(sigma):
    run = _run(obj.b2_designs(), sigma=sigma, n_starts=5)
    most = {n: int((run.looks[n] + run.unit_looks[n]).max()) for n in run.looks}
    assert max(most.values()) == obj.LIMIT
    for (arrangement, version), (d, _) in obj.b2_versions(1.0).items():
        looks = run.looks[d.name] + run.unit_looks[d.name]
        assert most[d.name] == 12, d.name               # each can use all of them
        assert (looks < 12).any() == ((arrangement, version) not in
                                      (("head", "one look"), ("units", "one look")))


# 4. the learner --------------------------------------------------------------------

def test_a_learner_without_a_bar_equals_the_memory_runs():
    new = obj.task_b3(77, "random", 4, 0.10, 0, 3)["level"]
    old = chk.task_m(77, "random", 4, 0.10, 0.05, 0, 3)["level"]
    names = [d.name for d in chk.memory_designs()]
    for ai, a in enumerate(obj.MEM_ATTENTION):
        for version, name in [("one look", f"C{a}"), ("learner 0.5 m0", f"C{a}+learn0.5"),
                              ("learner 1 m0", f"C{a}+learn1"), ("memory m0", f"C{a}+mem"),
                              ("memory m1.5", f"C{a}+mem+m1.5")]:
            assert np.array_equal(new[:, ai, obj.B3_VERSIONS.index(version)], old[:, names.index(name)])


def test_the_settings_change_something():
    learner = replace(C4, memory=True, learner=1.0)
    designs = [learner, replace(learner, bar=1.0), replace(learner, prior_shift=1.0),
               replace(learner, prior_shift=-1.0), C4, *(replace(C4, own_bar=o) for o in na.OWN_BARS)]
    paths = list(_run(designs).configs.values())
    assert len({p.tobytes() for p in paths}) == len(designs)


def test_wrong_settings_are_refused():
    learner = replace(C4, memory=True, learner=1.0)
    for d, wrong in ((C4, {"own_bar": "guess"}), (C4, {"own_bar": "test", "bar": 1.0}),
                     (C4, {"own_bar": "test", "memory": True}), (na.centralized(1), {"own_bar": "test"}),
                     (na.central_recheck(4), {"own_bar": "test"}), (C4, {"unit_options": 3}),
                     (na.decentralized(), {"unit_options": 0}), (C4, {"prior_shift": 1.0}),
                     (replace(C4, memory=True), {"prior_shift": 1.0}), (learner, {"own_bar": "test"})):
        with pytest.raises(ValueError):
            replace(d, **wrong)
    with pytest.raises(ValueError):
        _run([replace(C4, own_bar="test")], move_cost=0.01)


# 5. each new rule, written plainly -------------------------------------------------

LAND = na.build_landscapes(na.landscape_streams(77, "random", 4, 200)[:1], 12, 4, "random", 1)[0][0]


def _period(rng):
    order = np.argsort(rng.random((N_FIRMS, 12)), axis=1)
    return na.Draws(order, rng.standard_normal((N_FIRMS, 12)), rng.standard_normal((N_FIRMS, 7)),
                    rng.random((N_FIRMS, 7)), rng.standard_normal((N_FIRMS, 3)))


def _start(rng):
    env = na.ArchEnvironments([LAND], N_FIRMS, na.make_units(12))
    start = rng.integers(4096, size=N_FIRMS)
    return env, na.State(start.copy(), np.full(N_FIRMS, -9), np.full((N_FIRMS, 3), -9))


@pytest.mark.parametrize("a", [4, 12])
@pytest.mark.parametrize("rule", na.OWN_BARS)
def test_a_firm_that_finds_its_bar_by_hand(rule, a):
    rng, sigma = np.random.default_rng(6), 0.1
    env, s = _start(rng)
    s.error_sum, s.error_count = np.zeros(N_FIRMS), np.zeros(N_FIRMS, dtype=int)
    design, p = replace(na.centralized(a), own_bar=rule), na.NoiseParams(sigma=sigma)
    errors = [[] for _ in range(N_FIRMS)]
    moves, bars = 0, []
    for t in range(1, 41):
        if t % 8 == 0:                                                  # conditions change
            env.redraw(range(N_FIRMS), rng.integers(12, size=N_FIRMS), rng.random((N_FIRMS, 32)))
        draws, want, want_bar = _period(rng), [], []
        for i in range(N_FIRMS):
            f, c, z = env.fitness[i], int(s.current[i]), draws.z[i]
            n = a
            if rule == "test" and t <= 10:
                n = a - 1
                errors[i].append((f[c] + sigma * z[a - 1]) - f[c])
            if rule == "test":
                bar = (sum(e * e for e in errors[i]) / len(errors[i])) ** 0.5 if len(errors[i]) > 1 else 0.0
            else:
                bar = max(sum(errors[i]) / len(errors[i]), 0.0) if errors[i] else 0.0
            options = [c ^ (1 << int(d)) for d in sorted(draws.flip_order[i, :n])]
            seen = [f[o] + sigma * z[j] for j, o in enumerate(options)]
            j = seen.index(max(seen))
            change = seen[j] - f[c] > bar
            if change and rule == "disappointment":
                errors[i].append((seen[j] - f[c]) - (f[options[j]] - f[c]))
            want.append(options[j] if change else c)
            want_bar.append(bar)
        new, looks = na.design_step(env, s, draws, design, p, t)
        assert new.tolist() == want and (looks == a).all()
        assert s.own_bar == pytest.approx(want_bar, abs=1e-12)
        moves += (new != s.current).sum()
        s.current = new
        bars.append(want_bar)
    assert moves > 20 and np.max(bars) > 0
    assert rule == "disappointment" or (np.array(bars)[0] == 0).all() and (np.array(bars)[1] > 0).all()


@pytest.mark.parametrize("kind, n", [("one look", 4), ("second look", 3), ("more for units", 3),
                                     ("more for head office", 2)])
def test_arrangements_with_few_looks_by_hand(kind, n):
    arrangement_by_hand(kind, n, 12)


def arrangement_by_hand(kind, n, limit):
    """n: options per unit. Also used for the smaller limits (test_equal_looks)."""
    rho, m, sigma = 0.6, 0.5, 0.1
    design = replace(next(d for (_, v), (d, _) in obj.b2_versions(rho, limit).items()
                          if v == kind and d.uses_units), bar=m)
    rng = np.random.default_rng(8)
    env, s = _start(rng)
    p, changed, saved = na.NoiseParams(sigma=sigma), 0, 0
    for t in range(1, 31):
        draws, want, want_looks = _period(rng), [], []
        for i in range(N_FIRMS):
            c, order, z, looks, picks = int(s.current[i]), list(draws.flip_order[i]), draws.z[i], 0, {}
            for q in range(3):
                mine = sorted(range(4 * q, 4 * q + 4), key=order.index)[:n]      # first in the permutation
                share = env.share[i, :, q]
                seen = {d: share[c ^ (1 << d)] + rho * sigma * z[d] for d in mine}
                looks += n
                d = max(seen, key=seen.get)
                ok = seen[d] > share[c] + m * rho * sigma
                if ok and kind == "second look":
                    looks += 1
                    ok = share[c ^ (1 << d)] + rho * sigma * draws.z_recheck[i, q] > share[c] + m * rho * sigma
                if ok:
                    picks[q] = 1 << d
            new = c ^ sum(picks.values())
            if design.kind == "modular":
                combos = [g for g in range(1, 8) if all(q in picks for q in range(3) if g >> q & 1)]
                full = sum(1 << q for q in picks)
                combos.sort(key=lambda g: (g != full, draws.u_combo[i, g - 1]))
                combos = combos[:design.attention]
                looks += len(combos)
                rated = {g: env.fitness[i, c ^ sum(picks[q] for q in range(3) if g >> q & 1)]
                         + sigma * draws.z_combo[i, g - 1] for g in combos}
                new = c
                if rated:
                    g = max(rated, key=rated.get)
                    if rated[g] > env.fitness[i, c] + m * sigma:
                        new = c ^ sum(picks[q] for q in range(3) if g >> q & 1)
            want.append(new)
            want_looks.append(looks)
        new, head = na.design_step(env, s, draws, design, p, t)
        assert new.tolist() == want and (head + s.unit_looks).tolist() == want_looks
        changed += (new != s.current).sum()
        assert max(want_looks) <= limit
        saved += sum(x < limit for x in want_looks)
        s.current = new
    assert changed > 20 and (saved > 0) == (kind != "one look")


@pytest.mark.parametrize("setting", [{"learner": 1.0, "bar": 0.5}, {"learner": 0.5, "bar": 1.0},
                                     {"learner": 1.0, "prior_shift": 1.0}, {"learner": 1.0, "prior_shift": -1.0}],
                         ids=str)
def test_a_learner_by_hand(setting):
    rng, sigma = np.random.default_rng(9), 0.1
    env, s = _start(rng)
    f0 = LAND.fitness_table
    shift, bar, alpha = setting.get("prior_shift", 0.0), setting.get("bar", 0.0), setting["learner"]
    design = replace(C12, memory=True, **setting)
    # the prior as `simulate` sets it is checked in the next test
    mean, var = f0.mean() + shift * f0.std(), f0.var()
    s.look_sum, s.look_count = np.zeros((N_FIRMS, 4096)), np.zeros((N_FIRMS, 4096), np.int16)
    s.prior = (np.full((N_FIRMS, 1), mean), np.full((N_FIRMS, 1), var))
    looks = [{} for _ in range(N_FIRMS)]
    moves = 0
    for t in range(1, 41):
        draws, want = _period(rng), []
        for i in range(N_FIRMS):
            c, rated = int(s.current[i]), {}
            for d in range(12):
                o = c ^ (1 << d)
                x = looks[i].setdefault(o, [])
                x.append(env.fitness[i, o] + sigma * draws.z[i, d])
                trust = 1 / (alpha * sigma) ** 2
                rated[o] = (mean / var + trust * sum(x)) / (1 / var + trust * len(x))
            o = max(rated, key=rated.get)
            want.append(o if rated[o] > env.fitness[i, c] + bar * sigma / len(looks[i][o]) ** 0.5 else c)
        new, _ = na.design_step(env, s, draws, design, na.NoiseParams(sigma=sigma), t)
        assert new.tolist() == want
        moves += (new != s.current).sum()
        s.current = new
    assert moves > 10


def test_the_shifted_prior_is_one_sd_of_the_landscape_away(monkeypatch):
    seen = {}
    step = na.memory_step

    def spy(env, s, draws, design, p, t):
        seen.setdefault(design.prior_shift, s.prior)
        return step(env, s, draws, design, p, t)
    monkeypatch.setattr(na, "memory_step", spy)
    _run([replace(C4, memory=True, learner=1.0, prior_shift=x) for x in (0.0, 1.0, -1.0)], turb=0.0)
    mean, var = seen[0.0]
    for x in (1.0, -1.0):
        assert seen[x][0] == pytest.approx(mean + x * np.sqrt(var)) and np.array_equal(seen[x][1], var)


# 6. the runner and the tables --------------------------------------------------------

def test_no_earlier_run_used_the_seeds():
    for path in (obj.ROOT / "src" / "simulation").rglob("*.py"):
        if not path.name.startswith("objections"):
            text = path.read_text(encoding="utf-8")
            assert not any(str(s) in text for s in obj.SEEDS), path


def test_tasks_are_complete_and_named_apart():
    for part, cells in (("B1", 24), ("B2", 40), ("B3", 18)):
        tasks = obj.part_tasks(part)
        assert len(tasks) == 3 * cells * 8 == len({obj.task_path(part, t) for t in tasks})
        assert obj.TIMING_SEED not in {t[0] for t in tasks}
    names = [d.name for d in obj.b2_designs()]
    assert len(names) == 12 + 4 * (9 + 9 + 6 + 6)


def test_tasks_give_what_separate_runs_give():
    b1 = obj.task_b1(77, "random", 4, 0.10, 0, 2)
    old = wb.task_p1(77, "random", 4, 0, 2)["level"][wb.SIGMAS.index(0.10), 0]
    for ai, a in enumerate(obj.B1_ATTENTION):
        for mi, m in enumerate(wb.BARS):
            assert np.array_equal(b1["level"][0, ai, mi], old[wb.P1_DESIGNS.index(f"C{a}"), mi])
        assert np.array_equal(b1["level"][0, ai, obj.B1_VERSIONS.index("second look")],
                              old[wb.P1_DESIGNS.index(f"CR{a}"), 0])
    run = _run([replace(na.centralized(6), own_bar="test")], n_starts=20)
    name = "C6+test"
    i = obj.B1_VERSIONS.index("test")
    assert b1["level"][1, 1, i] == pytest.approx(
        run.performance[name][:, 1:21].mean(axis=1).reshape(2, 20).mean(axis=1), abs=1e-12)
    assert b1["bar"][1, 1, :, 1] == pytest.approx(run.own_bars[name][20:].mean(axis=0), abs=1e-12)
    b2 = obj.task_b2(77, "random", 4, 0.10, 0, 2)
    names = [d.name for d in obj.b2_designs()]
    d = replace(obj.b2_versions(0.4)["propose", "more for units"][0], bar=1.5)
    run = _run([d], n_starts=20)
    assert b2["level"][0, names.index(d.name)] == pytest.approx(
        run.performance[d.name][:, 21:].mean(axis=1).reshape(2, 20).mean(axis=1), abs=1e-12)
    assert b2["looks"][names.index(d.name)] == pytest.approx(
        (run.looks[d.name] + run.unit_looks[d.name]).mean(axis=1).reshape(2, 20).mean(axis=1), abs=1e-12)


def _fake(level):
    """load with level(part, name, seed, window) on top of landscape noise."""
    names = {"B1": obj.B1_VERSIONS, "B2": [d.name for d in obj.b2_designs()], "B3": obj.B3_VERSIONS}

    def load(part, seed, structure, k, sigma):
        noise = np.random.default_rng([seed, k, len(structure)]).normal(0, 0.02, 30)
        x = np.stack([[0.8 + level(part, n, seed, wi) + noise for n in names[part]] for wi in (0, 1)])
        if part == "B2":
            return {"level": x, "looks": np.full((len(names[part]), 30), 11.0)}
        out = {"level": np.repeat(x[:, None], 3 if part == "B1" else 2, axis=1)}
        return {**out, "bar": np.full((3, 2, 60, 30), 0.5 * sigma)} if part == "B1" else out
    return load


def _supported(part, name, seed, window):
    """Results in which every prediction holds."""
    if part == "B1":
        return {"m1.5": 0.04, "m1": 0.03, "second look": 0.045, "disappointment": 0.035,
                "test": 0.036}.get(name, 0.0)
    if part == "B2":
        return 0.03 * name.startswith("M1cap3") * name.endswith("m2") + 0.01 * name.startswith("CR")
    return {"memory m1": 0.03, "learner 1 m0": 0.03, "learner 1 m0.5": 0.033, "too hopeful": 0.02,
            "too gloomy": 0.018}.get(name, 0.0)


def test_tables_recover_known_results(monkeypatch):
    monkeypatch.setattr(obj, "load", _fake(_supported))
    t = wa.tables()
    v = t["verdicts"]
    assert len(v) == 16 and v["supported"].all()
    b1 = t["b1_table"].query("window == 'late' and seed == 14110 and sigma == 0.10").set_index("firm")
    assert b1.loc["tuned bar", "diff"] == pytest.approx(0.04)
    assert b1.loc["learns from disappointment", "share_of_tuned"] == pytest.approx(0.875)
    assert b1.loc["tests its own data", "minus_second_look_diff"] == pytest.approx(-0.009)
    assert set(t["b1_chosen"]["bar"]) == {1.5} and np.allclose(t["b1_bars"]["bar_over_noise"], 0.5)
    c = t["b2_counts"].query("bars == 'tuned' and window == 'late' and links == 'all'")
    assert c.set_index(["seed", "arrangement"]).loc[(14111, "propose"), ["first", "first_by_0.005"]].tolist() \
        == [160, 160]
    assert set(t["b2_counts"].query("links == 'many'")["conditions"]) == {96}
    cells = t["b2_cells"].query("bars == 'tuned'")
    assert set(cells["version_propose"]) == {"more for units"} and set(cells["bar_propose"]) == {2.0}
    assert set(cells["version_head"]) == {"second look"}
    b3 = t["b3_table"].query("window == 'late' and seed == 14110 and sigma == 0.10").set_index("version")
    assert b3.loc["bar for the learner 1", "diff"] == pytest.approx(0.003)
    assert b3.loc["too hopeful costs more by", "diff"] == pytest.approx(-0.002)


def test_opposite_results_are_not_supported(monkeypatch):
    def level(part, name, seed, window):
        if part == "B1":
            return {"m1": 0.04, "disappointment": 0.03, "second look": 0.01, "test": -0.02}.get(name, 0.0)
        if part == "B2":
            return 0.03 * name.startswith("D")
        return {"learner 1 m1": 0.03, "too hopeful": -0.02}.get(name, 0.0)
    monkeypatch.setattr(obj, "load", _fake(level))
    v = wa.tables()["verdicts"]
    assert not v["supported"].any()
    assert v.set_index("prediction")["outcome"].groupby(level=0).first().to_dict() == {
        "B1a": "Half to 80%", "B1b": "Under half", "B1c": "Yes", "B1d": "Yes", "B2a": "Units alone",
        "B2b": "Units alone", "B3a": "Yes", "B3b": "Too hopeful"}


def test_one_seed_is_not_enough(monkeypatch):
    monkeypatch.setattr(obj, "load", _fake(lambda part, name, seed, wi: _supported(part, name, seed, wi)
                                           - 0.05 * (seed == 14111 and name in ("disappointment", "too gloomy"))))
    v = wa.tables()["verdicts"].groupby("prediction")["supported"].first()
    assert not v[["B1a", "B1d", "B3b"]].any() and v[["B1b", "B2a", "B3a"]].all()


def test_the_choosing_seed_never_scores(monkeypatch):
    with pytest.raises(ValueError):
        wa.scored("B1", obj.SEED_CHOOSE, "block", 2, 0.05)
    # what is best only on the scoring seeds must not be found, neither a bar nor a version
    choosing = {"B1": "m1", "B3": "memory m1"}
    scoring = {"B1": "m2", "B3": "memory m2"}

    def level(part, name, seed, window):
        first = seed == obj.SEED_CHOOSE
        if part == "B2":
            return 0.05 * (name == ("CR12+m1" if first else "C12+m2"))
        return 0.05 * (name == (choosing if first else scoring)[part])
    monkeypatch.setattr(obj, "load", _fake(level))
    t = wa.tables()
    assert set(t["b1_chosen"]["bar"]) == {1.0}
    assert set(t["b3_chosen"].query("firm == 'memory, tuned bar'")["bar"]) == {1.0}
    cells = t["b2_cells"].query("bars == 'tuned'")
    assert set(cells["version_head"]) == {"second look"} and set(cells["bar_head"]) == {1.0}


# ------------------------------------- Amendment 11: the other 600 settings

def made_up_600(first=(0, 0), lead=(0.001, 0.002), moved=(400, 400)) -> dict:
    """Tables as `thresholds_analysis.part3` writes them, with invented numbers."""
    seeds = (12110, 12111)
    return {"p3_wins": pd.DataFrame([{"seed": s, "version": v, "group": "all", "design": d, "wins": n}
                                     for s, n in zip(seeds, first) for d in ("ai_only", "human_only")
                                     for v, n in (("tuned", n if d == "ai_only" else 9), ("none", 5))]),
            "p3_by_noise": pd.DataFrame([{"seed": s, "version": "tuned", "looks": k, "group": "all",
                                          "noise_low": low, "diff": -x if (k, low) == ("twice", .10) else -1}
                                         for s, x in zip(seeds, lead) for k in ("once", "twice") for low in (.08, .10)]),
            "p3_changes": pd.DataFrame([{"seed": s, "version": "tuned", "settings": 600, "best_changes": n}
                                        for s, n in zip(seeds, moved)])}


@pytest.mark.parametrize("numbers, expected", [
    ({}, [False, True, True]),
    ({"first": (0, 1)}, [True, True, True]),                    # one setting on one seed is enough
    ({"lead": (0.004, 0.006)}, [False, False, True]),           # the seeds disagree: not supported
    ({"lead": (-0.02, -0.03)}, [False, True, True]),            # being behind counts as below
    ({"moved": (300, 400)}, [False, True, False])])             # exactly half is not more than half
def test_verdicts_on_the_600_settings(numbers, expected):
    from src.simulation.thresholds_analysis import verdicts_a
    assert verdicts_a(made_up_600(**numbers))["supported"].tolist() == expected
