"""Every page of the dashboard, run with Streamlit's AppTest."""

import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
ENTRY = str(ROOT / "app" / "streamlit_app.py")
PAGES = ["overview", "test_a_firm", "second_check", "who_decides", "country_profiles", "method"]
DISCLAIMER = "Simulated firms. Not estimates, and not advice to real firms or governments."
TABS = {1: "Who should search?", 2: "Who should decide, human or AI?"}


@pytest.fixture(autouse=True)
def small_simulation(monkeypatch):
    monkeypatch.chdir(ROOT)
    monkeypatch.setenv("DASHBOARD_FRESH_LANDSCAPES", "6")


def open_page(name, **state):
    at = AppTest.from_file(ENTRY, default_timeout=120)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    if name != "overview":
        at.switch_page(f"views/{name}.py").run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def words(at) -> str:
    kinds = (at.markdown, at.caption, at.title, at.header, at.subheader, at.warning, at.success, at.info,
             at.error)
    html = [str(getattr(e.proto, "body", "")) for e in at.get("html")]
    return "\n".join([e.value for kind in kinds for e in kind] + html)


@pytest.mark.parametrize("name", PAGES)
def test_page_loads_and_carries_the_disclaimer(name):
    at = open_page(name)
    assert len(at.title) == 1
    assert DISCLAIMER in words(at)
    assert not re.search(r"\bnan\b|\d\.0 of \d", words(at))


def test_overview_shows_four_findings_word_for_word():
    from components import findings
    text = words(open_page("overview"))
    for i, f in enumerate(findings.all_findings(), 1):
        assert f"### {i}. {f['headline']}" in text and f["plain"] in text
        assert f["text"] in text                              # in full, below the charts
        assert "?" not in f["plain"]                          # a sentence that its table no longer supports
    assert "What the model cannot say" in text


@pytest.mark.parametrize("tool", [1, 2])
def test_every_preset_of_both_tabs(tool):
    from components import settings
    at = open_page("test_a_firm", tool_tab=TABS[tool])
    names = settings.preset_names(tool)
    assert len(names) == 12 and sum("profile" in n for n in names) == 8
    for n in names:
        at.selectbox(key=f"tool{tool}_preset").select(n).run()
        assert not at.exception, n
        assert at.slider(key=f"tool{tool}_k").value == settings.preset(tool, n)["k"]
        text = words(at)
        assert "In this setting the simulation favors" in text
        assert ("Free choices" in text) == ("profile" in n)
        assert not at.warning, n                                    # every preset is in range
        assert "You have changed" not in text


@pytest.mark.parametrize("tool", [1, 2])
@pytest.mark.parametrize("end", ["min", "max"])
def test_slider_extremes_and_the_range_warning(tool, end):
    from components.settings import SLIDERS
    from src.models.train_predictor import FINAL, TOOLS
    at = open_page("test_a_firm", tool_tab=TABS[tool])
    ranges = TOOLS[FINAL[tool]]["ranges"]
    outside = False
    for s in SLIDERS[tool]:
        value = getattr(at.slider(key=f"tool{tool}_{s.key}"), end)
        at.slider(key=f"tool{tool}_{s.key}").set_value(value).run()
        assert not at.exception, s.key
        outside |= not ranges[s.key][0] <= value <= ranges[s.key][1]
        assert bool(at.warning) == outside
    if end == "max":
        assert outside and "Outside the range this tool was trained on" in at.warning[0].value
    if tool == 1:
        at.radio(key="tool1_structure").set_value("block").run()
        assert not at.exception


@pytest.mark.parametrize("tool", [1, 2])
def test_fresh_simulation_button(tool):
    at = open_page("test_a_firm", tool_tab=TABS[tool])
    charts = len(at.get("vega_lite_chart"))
    at.button(key=f"check_{tool}").click().run()
    assert not at.exception
    assert len(at.get("vega_lite_chart")) == charts + 2             # prediction beside simulation
    text = words(at)
    assert "This is a small sample" in text and "on 6 random problems" in text
    assert sum(w in text for w in ("They agree.", "Too close to call.**", "They disagree.")) >= 1
    at.slider(key=f"tool{tool}_k").set_value(6).run()               # a new setting clears it
    assert "This is a small sample" not in words(at)


def test_disagreement_is_shown_plainly(monkeypatch):
    from src.dashboard import fresh_check as fc
    real = fc.fresh_check

    def other(tool, setting, pick, **kw):
        out = real(tool, setting, pick, **kw)
        first = next(d for d in out["table"]["design"] if d != pick)
        return out | {"verdict": "disagree", "first": first, "loss": 0.021, "lo": 0.01, "hi": 0.03}
    monkeypatch.setattr(fc, "fresh_check", other)
    at = open_page("test_a_firm")
    at.button(key="check_1").click().run()
    assert "They disagree." in at.error[0].value and "2.1 points behind" in at.error[0].value


def test_second_check_selectors():
    at = open_page("second_check")
    for key in ("sc_structure", "sc_k", "sc_attention", "sc_sigma", "sc_r_bar", "sc_r"):
        for option in range(len(at.radio(key=key).options)):
            radio = at.radio(key=key)
            radio.set_value({"sc_structure": ["random", "block"], "sc_k": [2, 4, 6],
                             "sc_attention": [4, 12], "sc_sigma": [0.05, 0.10],
                             "sc_r_bar": [0.0, 0.5, 0.8], "sc_r": [0.0, 0.8]}[key][option]).run()
            assert not at.exception, (key, option)
    assert "too close to call" in words(at)


def test_who_decides_filters_and_ai_sentence():
    at = open_page("who_decides")
    assert "AI alone was best in 0 of 800 settings" in words(at)
    for group, n in (("r < 0.5", 421), ("r >= 0.5", 379)):
        at.radio(key="wd_group").set_value(group).run()
        assert not at.exception and f"best in 0 of {n} settings" in words(at)
    at.slider(key="wd_noise").set_range(0.10, 0.15).run()
    assert not at.exception
    at.slider(key="wd_noise").set_range(0.10, 0.10).run()
    assert "widen" in at.info[0].value
    at.radio(key="wd_k").set_value(6).run()
    assert not at.exception
    for k in (2, 6):
        at.radio(key="wd_k_ai").set_value(k).run()
        assert not at.exception
    assert "Letting it decide came out best only when its error was" in words(at)


def test_country_profiles_give_counts_and_name_no_best_design():
    from components import data
    at = open_page("country_profiles")
    changes = data.table("country_changes").set_index(["r", "version"])["changed"]
    assert "no best design is named for any country" in at.warning[0].value
    assert f"{changes[0.0, 'tuned']} of the 24 country results change" in at.warning[0].value
    for code in data.countries():
        at.selectbox(key="cp_country").set_value(code).run()
        assert not at.exception and "comes first. " not in words(at)
    for key, values in (("cp_version", ("simple", "tuned", "none")), ("cp_r", (0.8,)),
                        ("cp_attention", ("full",)), ("cp_level", ("design", "family"))):
        for v in values:
            at.radio(key=key).set_value(v).run()
            assert not at.exception, (key, v)
            if v in ("simple", "tuned"):
                assert f"{changes[0.0, v]} of 24 results change" in words(at)


def test_one_count_for_one_thing():
    """The joint decision with a second check is best in 320 settings, on every page and on the website."""
    from components import data
    t = data.table("bar_who_decides")
    t = t[(t["seed"] == 12110) & (t["version"] == "none") & (t["group"] == "all")].set_index("design")["wins"]
    assert t["voting_recheck"] == 320 and "320" in (ROOT / "site" / "data.js").read_text(encoding="utf-8")
    for name in ("overview", "who_decides"):
        assert "307" not in words(open_page(name))
    assert "tool_wins" not in "".join(p.read_text(encoding="utf-8") for p in (ROOT / "app").rglob("*.py"))


def test_links_follow_the_one_list_of_addresses(monkeypatch):
    from components import page
    website = page.ADDRESSES["website"]
    text = words(open_page("overview"))
    assert f"[Start with the website.]({website['address'] if website['online'] else website['local']})" in text
    monkeypatch.setitem(page.ADDRESSES, "website", website | {"online": False})
    assert page.address("website") == website["local"] and page.paper("paper").endswith("/blob/main/reports/paper.pdf")
    monkeypatch.setitem(page.ADDRESSES, "website", website | {"online": True})
    assert page.address("website") == website["address"] and page.paper("summary") == website["address"] + "summary.pdf"
    addresses = {a for a in re.findall(r"https?://[^\s\"')]+", "".join(
        p.read_text(encoding="utf-8") for p in (ROOT / "app").rglob("*.py")))}
    assert not addresses                                      # all of them come from assets/addresses.json


def test_american_spelling():
    for path in [*(ROOT / "app").rglob("*.py"), ROOT / ".streamlit" / "config.toml"]:
        found = re.findall(r"(?i)\b\w*(?:colour|favour|behaviour|centre|judgement|organis|grey)\w*", path.read_text(encoding="utf-8"))
        assert not found, (path, found)


def test_method_lists_every_proposition():
    at = open_page("method")
    verdicts = at.table[0].value
    assert list(verdicts.index) == [f"P{i}" for i in range(1, 8)]
    assert (verdicts["Verdict"] == "Not supported").sum() == 4
    assert "Corrections made along the way" in words(at)


def test_pages_hold_no_symbols_without_plain_words_and_no_emojis():
    for path in (ROOT / "app").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert text.isascii(), path
        assert "bar_chart" not in text and "mark_bar" not in text, path


def test_app_requirements_are_pinned_and_enough():
    lines = [v for v in (ROOT / "app" / "requirements.txt").read_text().splitlines()
             if v and not v.startswith("#")]
    assert lines and all(re.fullmatch(r"[a-z\-]+==[\d.]+", v) for v in lines)
    assert (ROOT / "packages.txt").read_text().split() == ["libgomp1"]
