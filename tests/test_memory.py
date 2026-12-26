"""A head office that remembers its looks (plan Amendment 10, 19.6),
written before any run of it."""

from collections import defaultdict
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from src.simulation import noisy_architectures as na
from src.simulation import thresholds_experiments as wb
from src.simulation import threshold_checks_experiments as chk

C4, CR4, C12, CR12 = na.centralized(4), na.central_recheck(4), na.centralized(12), na.central_recheck(12)


def _run(designs, sigma=0.1, turb=0.05, k=4, seed=77, **more):
    seqs = na.landscape_streams(seed, "random", k, 200)[:2]
    lands, starts = na.build_landscapes(seqs, 12, k, "random", 10)
    return na.simulate(lands, starts, designs, na.NoiseParams(sigma=sigma, turb=turb, **more),
                       [s[2] for s in seqs], keep=True)


# 1. memory off -----------------------------------------------------------------

def test_memory_off_gives_the_old_paths():
    late = chk.task_m(77, "random", 4, 0.10, 0.05, 0, 3)["level"][0]
    old = wb.task_p1(77, "random", 4, 0, 3)["level"][wb.SIGMAS.index(0.10), 0]
    names = [d.name for d in chk.memory_designs()]
    for name in ("C4", "CR4", "C12", "CR12"):
        for m in wb.BARS:
            row = names.index(name + (f"+m{m:g}" if m else ""))
            assert np.array_equal(late[row], old[wb.P1_DESIGNS.index(name), wb.BARS.index(m)])


# 2. the rule itself, against a version with plain lists -------------------------

def _by_hand(design, f, prior, current, looks, order, z, sigma, r):
    """One firm, one period. looks: {configuration: list of what was seen}."""
    second = design.kind == "central_recheck"
    m = design.attention - (1 if second else 0)

    def rating(c):
        x = looks[c]
        if design.learner is None:
            return sum(x) / len(x)
        noise = (design.learner * sigma) ** 2
        return (prior[0] / prior[1] + sum(x) / noise) / (1 / prior[1] + len(x) / noise)

    flips = sorted(int(d) for d in order[:m])
    options = [current ^ (1 << d) for d in flips]
    for i, c in enumerate(options):
        looks[c].append(f[c] + sigma * z[i])
    i = max(range(m), key=lambda j: rating(options[j]))
    pick = options[i]
    if second:
        looks[pick].append(f[pick] + sigma * (r * z[i] + (1 - r * r) ** 0.5 * z[m]))
    bar = design.bar * sigma / len(looks[pick]) ** 0.5
    return pick if rating(pick) > f[current] + bar else current


@pytest.mark.parametrize("r", [0.0, 0.8])
@pytest.mark.parametrize("design", [
    replace(d, memory=True, **s) for d in (C4, CR4, C12, CR12)
    for s in ({}, {"bar": 1.0}, {"learner": 0.5}, {"learner": 2.0})], ids=lambda d: d.name)
def test_the_rule_equals_a_version_with_plain_lists(design, r):
    rng = np.random.default_rng(5)
    f, sigma, n_firms = rng.random((14, 4096)) * 0.3 + 0.4, 0.1, 14
    current = rng.integers(4096, size=n_firms)
    s = na.State(current.copy(), np.zeros(n_firms), np.zeros((n_firms, 3)),
                 look_sum=np.zeros((n_firms, 4096)), look_count=np.zeros((n_firms, 4096), np.int16),
                 prior=(f.mean(axis=1, keepdims=True), f.var(axis=1, keepdims=True)))
    looks = [defaultdict(list) for _ in range(n_firms)]
    prior = [(x.mean(), x.var()) for x in f]
    moves = 0
    for t in range(1, 80):
        if t == 40:
            f = np.clip(f + rng.normal(0, 0.05, f.shape), 0, 1)        # it changed, old looks stay
        draws = SimpleNamespace(flip_order=rng.permuted(np.tile(np.arange(12), (n_firms, 1)), axis=1),
                                z=rng.standard_normal((n_firms, 12)))
        want = [_by_hand(design, f[i], prior[i], int(s.current[i]), looks[i], draws.flip_order[i],
                         draws.z[i], sigma, r) for i in range(n_firms)]
        new, spent = na.memory_step(SimpleNamespace(fitness=f), s, draws, design,
                                    na.NoiseParams(sigma=sigma, recheck_r=r), t)
        assert new.tolist() == want and (spent == design.attention).all()
        moves += (new != s.current).sum()
        s.current = new
    assert moves > 20
    assert max(len(x) for firm in looks for x in firm.values()) > 2     # options do come back


# 3. simple cases with a known answer -----------------------------------------------

def test_the_first_period_is_the_same_and_later_ones_are_not():
    run = _run([C4, replace(C4, memory=True)])
    a, b = run.configs["C4"], run.configs["C4+mem"]
    assert np.array_equal(a[:, :2], b[:, :2]) and not np.array_equal(a, b)


def test_without_noise_and_change_memory_adds_nothing():
    for d in (C4, C12, CR4, CR12):
        run = _run([d, replace(d, memory=True), replace(d, memory=True, bar=2.0)], sigma=0.0, turb=0.0)
        paths = list(run.configs.values())
        assert np.array_equal(paths[0], paths[1]) and np.array_equal(paths[0], paths[2])


def test_a_very_large_bar_stops_every_change():
    run = _run([replace(d, memory=True, bar=1e6) for d in (C4, CR4)])
    assert all((c == c[:, :1]).all() for c in run.configs.values())


def test_a_learner_that_expects_no_noise_is_memory_without_a_bar():
    run = _run([replace(C4, memory=True), replace(C4, memory=True, learner=1e-7)])
    assert np.array_equal(*run.configs.values())


def test_a_learner_that_expects_huge_noise_only_leaves_a_poor_position():
    """Its belief stays at the prior mean, so it changes only from below it."""
    run = _run([replace(C12, memory=True, learner=1e6)], turb=0.0)
    path, = run.configs.values()
    seqs = na.landscape_streams(77, "random", 4, 200)[:2]
    lands, _ = na.build_landscapes(seqs, 12, 4, "random", 10)
    f = np.stack([lands[i].fitness_table for i in run.land])
    for t in range(60):
        moved = path[:, t] != path[:, t + 1]
        before = f[np.arange(len(f)), path[:, t]]
        assert np.array_equal(moved[np.abs(before - f.mean(axis=1)) > 1e-6],
                              (before < f.mean(axis=1))[np.abs(before - f.mean(axis=1)) > 1e-6])


def test_every_version_uses_the_same_number_of_looks_per_period():
    run = _run([replace(d, memory=True) for d in (C4, CR4)])
    assert all((x == 4).all() for x in run.looks.values())


def test_memory_belongs_to_head_office_designs_without_delay_or_cost():
    with pytest.raises(ValueError):
        na.ArchDesign("decentralized", memory=True)
    for wrong in ({"learner": 1.0}, {"memory": True, "learner": 0.0}):
        with pytest.raises(ValueError):
            replace(C4, **wrong)
    for wrong in ({"delay": 1}, {"move_cost": 0.01}):
        with pytest.raises(ValueError):
            _run([replace(C4, memory=True)], **wrong)


# 4. the runner --------------------------------------------------------------------

def test_the_runner_keeps_periods_seeds_and_groups_apart():
    designs = chk.memory_designs()
    assert len(designs) == 2 * 2 * (2 * 7 + 5) and len({d.name for d in designs}) == len(designs)
    args = (77, "block", 2, 0.05, 0.0)
    level = chk.task_m(*args, 0, 7)["level"]                 # two groups: 5 and 2 landscapes
    assert np.array_equal(level[:, :, 5:], chk.task_m(*args, 5, 7)["level"])
    seqs = na.landscape_streams(77, "block", 2, 200)[6:7]
    lands, starts = na.build_landscapes(seqs, 12, 2, "block", 20)
    d = replace(CR12, memory=True, bar=0.25)
    perf = na.simulate(lands, starts, [d], na.NoiseParams(sigma=0.05), [s[2] for s in seqs]
                       ).performance[d.name]
    row = [x.name for x in designs].index(d.name)
    assert level[0, row, 6] == pytest.approx(perf[:, 21:61].mean(), abs=1e-12)
    assert level[1, row, 6] == pytest.approx(perf[:, 1:21].mean(), abs=1e-12)
    tasks = chk.part_tasks("M")
    assert len(set(tasks)) == 3 * 2 * 3 * 3 * 2 * 8 == len({chk.task_path("M", t) for t in tasks})


def test_no_earlier_run_used_the_seeds():
    assert chk.MEM_SEEDS == (13209, 13210, 13211) and not set(chk.MEM_SEEDS) & set(chk.SEEDS)
    for path in (chk.ROOT / "src" / "simulation").rglob("*.py"):
        if not path.name.startswith("threshold_checks"):
            text = path.read_text(encoding="utf-8")
            assert not any(str(s) in text for s in chk.MEM_SEEDS), path


# 5. the tables, on made-up results ---------------------------------------------------

def _fake(gain):
    """load_m with level = 0.8 + gain(name, window, sigma) + landscape noise."""
    names = [d.name for d in chk.memory_designs()]

    def load_m(seed, structure, k, sigma, turb):
        rng = np.random.default_rng([seed, k, len(structure)])
        shared = rng.normal(0, 0.02, 40)
        out = np.empty((2, len(names), 40))
        for wi in (0, 1):
            for i, name in enumerate(names):
                out[wi, i] = 0.8 + shared + gain(name, wi, sigma, seed) + rng.normal(0, 1e-3, 40)
        return out
    return load_m


def _gain(name, window, sigma, seed):
    bar = float(name.split("+m")[-1]) if "+m" in name and not name.endswith("mem") else 0.0
    best = 0.5 if "mem" in name else 1.5
    if window == 1:
        return -0.01 * bar
    return (0.03 if "mem" in name else 0.05) * (bar == best) + 0.02 * ("mem" in name) \
        + 0.01 * name.startswith("CR") + (0.04 if "learn0.5" in name else 0.0)


def test_tables_recover_known_gains(monkeypatch):
    from src.simulation import memory_analysis as wm
    monkeypatch.setattr(chk, "load_m", _fake(_gain))
    out = wm.tables()
    t = out["m_table"].set_index(["version", "A", "window", "seed", "sigma", "turb"])["diff"]
    late = ("all", "late", 13210, 0.10, 0.05)
    for name, want in {"one look, bar": 0.05, "second look": 0.01, "memory": 0.02, "memory, bar": 0.05,
                       "memory, second look, bar": 0.06, "learner 0.5": 0.04,
                       "bar, with memory": 0.03, "bar, with memory minus without": -0.02,
                       "bar minus second look, with memory": 0.02}.items():
        assert t[(name, *late)] == pytest.approx(want, abs=1.5e-3), name
    early = ("all", "early", 13211, 0.15, 0.0)
    assert t[("one look, bar", *early)] == pytest.approx(-0.015, abs=1.5e-3)      # the late bar
    assert t[("one look, early bar", *early)] == pytest.approx(0, abs=1.5e-3)
    c = out["m_chosen"]
    assert set(c.loc[(c["chosen_on"] == "late") & c["firm"].str.startswith("memory"), "bar"]) == {0.5}
    v = out["m_verdicts"].set_index("prediction")
    assert v["supported"].all() and v.loc["Y1", ["holds_13210", "of_each"]].tolist() == [12, 12]
    assert (out["m_alpha"].query("window == 'late'")["alpha"] == 0.5).all()


def test_the_choosing_seed_never_scores(monkeypatch):
    from src.simulation import memory_analysis as wm
    with pytest.raises(ValueError):
        wm.cell_values(chk.MEM_CHOOSE, ("block", 2, 0.05, 0.0))
    # best on the scoring seeds only: the bar must not find it
    monkeypatch.setattr(chk, "load_m", _fake(
        lambda n, wi, s, seed: 0.1 * n.endswith("+m2.5" if seed != chk.MEM_CHOOSE else "+m1")))
    assert set(wm.tables()["m_chosen"]["bar"]) == {1.0}


def test_a_failed_prediction_is_not_supported(monkeypatch):
    from src.simulation import memory_analysis as wm
    monkeypatch.setattr(chk, "load_m", _fake(lambda n, wi, s, seed: 0.01 * n.endswith("+m1")))
    assert not wm.tables()["m_verdicts"]["supported"].any()
