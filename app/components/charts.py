"""Charts. All are dot plots or lines, never bars, and every scale of
performance lost starts at 0. Colors come from the theme that the visitor sees."""

from __future__ import annotations

import altair as alt
import pandas as pd

from components import theme
from components.designs import DESIGNS, wrap

LOST = "Performance lost, points (0 = best)"
WRAPPED = "split(datum.label, '\\n')"
LINE = 13


def _rows(labels: list, limit: int = 230, field: str = "label:N"):
    """The y axis of row names. Vega puts the first line of a label next to
    the mark, so longer labels are moved up to center them."""
    lines = f"length({WRAPPED})"
    offset = {"condition": [{"test": f"{lines} == {n}", "value": -(n - 1) * LINE / 2}
                            for n in (2, 3, 4)], "value": 0}
    return alt.Y(field, sort=labels, title=None,
                 axis=alt.Axis(labelExpr=WRAPPED, labelLimit=limit, labelColor=theme.now().ink, grid=True,
                               labelLineHeight=LINE, labelOffset=offset, labelOverlap=False,
                               labelPadding=12))


def _lines(title: str) -> list[str]:
    """An axis title in lines short enough for a phone."""
    return wrap(title, 36).split("\n")


def _shades(codes) -> list[str]:
    return [DESIGNS[c].shade(theme.now().dark) for c in codes]


def _outlined(field: str, names, colors):
    """The channels for the color of each name and for the edge of its marks."""
    names, edges = list(names), [theme.now().around(c) for c in colors]
    return (alt.Color(field, title=None, scale=alt.Scale(domain=names, range=list(colors)),
                      legend=alt.Legend(symbolSize=120, symbolStrokeWidth=1.5)),
            alt.Stroke(field, title=None, scale=alt.Scale(domain=names, range=edges)))


def _finish(figure, height: int):
    c = theme.now()
    return (figure.properties(height=height, background="transparent", padding={"left": 6, "top": 6, "right": 6, "bottom": 6})
            .configure_view(stroke=None)
            .configure_axis(labelColor=c.muted, titleColor=c.muted, titleFontWeight="normal",
                            labelFontSize=12, titleFontSize=12, gridColor=c.grid, domain=False,
                            ticks=False, labelPadding=6)
            .configure_legend(labelColor=c.ink, titleColor=c.muted, labelFontSize=12, orient="top",
                              labelLimit=320, title=None, columns=1, rowPadding=2,
                              symbolDash=[1, 0], symbolStrokeWidth=0)
            .configure_title(color=c.ink, fontSize=13, anchor="start", fontWeight="normal"))


def loss_dots(frame: pd.DataFrame, top: float | None = None, order: list | None = None,
              title: str | None = None):
    """Performance lost per design: a dot, with a 95% interval where the
    table has one. `frame`: design, loss, and optionally loss_lo, loss_hi."""
    t = frame.copy()
    t["label"] = [wrap(DESIGNS[c].name) for c in t["design"]]
    t["full"] = [DESIGNS[c].name for c in t["design"]]
    t["lost"] = 100 * t["loss"]
    order = order or t.sort_values("lost")["design"].tolist()
    labels = [wrap(DESIGNS[c].name) for c in order]
    intervals = "loss_lo" in t
    t["shown"] = [f"{v:.1f}" for v in t["lost"]]
    tips = [alt.Tooltip("full:N", title="Design"),
            alt.Tooltip("lost:Q", title="Points lost", format=".2f")]
    if intervals:
        t["low"], t["high"] = (100 * t["loss_lo"]).clip(lower=0), 100 * t["loss_hi"]
        t["interval"] = [f"{100 * a:.2f} to {100 * b:.2f}"
                         for a, b in zip(t["loss_lo"], t["loss_hi"])]
        tips.append(alt.Tooltip("interval:N", title="95% interval"))
    else:
        t["high"] = t["lost"]
    top = top or axis_top(t["high"].max())
    y = _rows(labels)
    x_scale = alt.Scale(domain=[0, top], nice=False)
    x_axis = alt.Axis(title=_lines(LOST), tickCount=5)
    colors = alt.Scale(domain=order, range=_shades(order))
    base = alt.Chart(t)
    layers = [alt.Chart(pd.DataFrame({"a": [0], "b": [min(0.5, top)]}))
              .mark_rect(color=theme.now().band).encode(x=alt.X("a:Q", scale=x_scale, axis=x_axis), x2="b:Q")]
    if intervals:
        layers.append(base.mark_rule(strokeWidth=2, clip=True).encode(
            y=y, x=alt.X("low:Q", scale=x_scale, axis=x_axis), x2="high:Q",
            color=alt.Color("design:N", scale=colors, legend=None), tooltip=tips))
    for shape in ("circle", "diamond"):
        part = t[[DESIGNS[c].shape == shape for c in t["design"]]]
        if len(part):
            layers.append(alt.Chart(part).mark_point(
                shape=shape, filled=True, opacity=1, size=130 if shape == "circle" else 160,
                stroke=theme.now().page, strokeWidth=1.5).encode(
                y=y, x=alt.X("lost:Q", scale=x_scale, axis=x_axis),
                color=alt.Color("design:N", scale=colors, legend=None), tooltip=tips))
    layers.append(base.mark_text(align="left", dx=10, color=theme.now().ink, fontSize=12).encode(
        y=y, x=alt.X("high:Q", scale=x_scale, axis=x_axis), text="shown:N"))
    figure = alt.layer(*layers)
    if title:
        figure = figure.properties(title=title)
    lines = sum(label.count("\n") + 1 for label in labels)
    return _finish(figure, max(120, 17 * lines + 16 * len(labels)) + 45)


def axis_top(highest: float) -> float:
    """Room for the number to the right of the last dot; at least 1 point."""
    return max(1.0, 1.18 * highest)


def interval_dots(frame: pd.DataFrame, x_title: str, sort: list | None = None,
                  color: str = "", low_text: str = "", high_text: str = "", digits: int = 1):
    """Differences with 95% intervals around a zero line, one row per label.
    `frame`: label, diff, lo, hi in performance units."""
    color = color or theme.now().link
    t = frame.copy()
    for c in ("diff", "lo", "hi"):
        t[c] = 100 * t[c]
    t["label"] = [wrap(v, 24) for v in t["label"]]
    order = [wrap(v, 24) for v in sort] if sort else t["label"].tolist()
    t["interval"] = [f"{a:.2f} to {b:.2f}" for a, b in zip(t["lo"], t["hi"])]
    t["shown"] = [f"{v:+.{digits}f}" for v in t["diff"]]
    reach = 1.35 * max(t["hi"].max(), -t["lo"].min(), 0.6)
    low = -reach if t["lo"].min() < -0.05 else 0.0
    high = reach if t["hi"].max() > 0.05 else 0.0
    scale = alt.Scale(domain=[low, high], nice=False)
    axis = alt.Axis(title=_lines(x_title), tickCount=5)
    y = _rows(order, 210)
    tips = [alt.Tooltip("label:N", title="Case"),
            alt.Tooltip("diff:Q", title="Difference, points", format="+.2f"),
            alt.Tooltip("interval:N", title="95% interval")]
    base = alt.Chart(t)
    layers = [
        alt.Chart(pd.DataFrame({"a": [max(-0.5, low)], "b": [min(0.5, high)]})).mark_rect(color=theme.now().band)
        .encode(x=alt.X("a:Q", scale=scale, axis=axis), x2="b:Q"),
        alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color=theme.now().zero).encode(
            x=alt.X("z:Q", scale=scale, axis=axis)),
        base.mark_rule(strokeWidth=2, color=color).encode(
            y=y, x=alt.X("lo:Q", scale=scale, axis=axis), x2="hi:Q", tooltip=tips),
        base.mark_point(filled=True, size=130, opacity=1, color=color, stroke=theme.now().page,
                        strokeWidth=1.5).encode(
            y=y, x=alt.X("diff:Q", scale=scale, axis=axis), tooltip=tips),
        base.mark_text(dy=-13, color=theme.now().ink, fontSize=12).encode(
            y=y, x=alt.X("diff:Q", scale=scale, axis=axis), text="shown:N")]
    sides = [(low, "left", low_text), (high, "right", high_text)]
    for x, align, text in sides:
        if text and abs(x) > 0:
            layers.append(alt.Chart(pd.DataFrame({"x": [x], "text": [text]})).mark_text(
                align=align, baseline="bottom", color=theme.now().muted, fontSize=12).encode(
                x=alt.X("x:Q", scale=scale, axis=axis), y=alt.value(-6), text="text:N"))
    lines = sum(max(2.4, label.count("\n") + 1.6) for label in order)
    return _finish(alt.layer(*layers), int(17 * lines) + 45)


def share_dots(frame: pd.DataFrame, x_title: str, total: float, order: list | None = None):
    """Counts per design on a scale from 0 to the total."""
    t = frame.copy()
    t["label"] = [wrap(DESIGNS[c].name) for c in t["design"]]
    t["full"] = [DESIGNS[c].name for c in t["design"]]
    order = order or t.sort_values("wins", ascending=False)["design"].tolist()
    labels = [wrap(DESIGNS[c].name) for c in order]
    colors = alt.Scale(domain=order, range=_shades(order))
    y = _rows(labels)
    x = alt.X("wins:Q", scale=alt.Scale(domain=[0, total], nice=False),
              axis=alt.Axis(title=_lines(x_title), tickCount=5))
    layers = []
    for shape in ("circle", "diamond"):
        part = t[[DESIGNS[c].shape == shape for c in t["design"]]]
        if len(part):
            layers.append(alt.Chart(part).mark_point(
                shape=shape, filled=True, opacity=1, size=130 if shape == "circle" else 160,
                stroke=theme.now().page, strokeWidth=1.5).encode(
                x=x, y=y, color=alt.Color("design:N", scale=colors, legend=None),
                tooltip=[alt.Tooltip("full:N", title="Design"),
                         alt.Tooltip("wins:Q", title="Settings won")]))
    layers.append(alt.Chart(t).mark_text(align="left", dx=10, color=theme.now().ink, fontSize=12)
                  .encode(x=x, y=y, text="wins:Q"))
    lines = sum(label.count("\n") + 1 for label in labels)
    return _finish(alt.layer(*layers), 17 * lines + 16 * len(labels) + 45)


def gain_lines(frame: pd.DataFrame, x: str, x_title: str, height: int = 300):
    """Gain from a second look (points) with 95% bands, one line per design.
    `frame`: design, diff, lo, hi and the column named `x`."""
    t = frame.copy()
    for c in ("diff", "lo", "hi"):
        t[c] = 100 * t[c]
    who = {"CR": "Head office checks twice", "DR": "Units check twice"}
    t["who"] = t["design"].map(who)
    t["interval"] = [f"{a:.2f} to {b:.2f}" for a, b in zip(t["lo"], t["hi"])]
    codes = [c for c in who if c in set(t["design"])]
    domain = [who[c] for c in codes]
    color = alt.Color("who:N", legend=alt.Legend(symbolType="diamond", symbolSize=120) if len(codes) > 1 else None,
                       scale=alt.Scale(domain=domain, range=_shades(codes)))
    dash = alt.StrokeDash("who:N", legend=None,
                          scale=alt.Scale(domain=domain, range=[[1, 0], [6, 4]][:len(codes)]))
    px = alt.X(f"{x}:Q", title=_lines(x_title), axis=alt.Axis(values=sorted(t[x].unique()), grid=False,
                                                      format=".2~f"),
               scale=alt.Scale(nice=False, padding=12))
    py = alt.Y("diff:Q", title="Gain, points", axis=alt.Axis(tickCount=5))
    tips = [alt.Tooltip("who:N", title="Who"), alt.Tooltip(f"{x}:Q", title=x_title),
            alt.Tooltip("diff:Q", title="Gain, points", format="+.2f"),
            alt.Tooltip("interval:N", title="95% interval")]
    base = alt.Chart(t)
    return _finish(alt.layer(
        alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color=theme.now().zero).encode(y="z:Q"),
        base.mark_line(strokeWidth=2).encode(x=px, y=py, color=color, strokeDash=dash),
        base.mark_rule(strokeWidth=2).encode(x=px, y="lo:Q", y2="hi:Q",
                                             color=color),
        base.mark_point(filled=True, shape="diamond", size=120, opacity=1, stroke=theme.now().page,
                        strokeWidth=1.5).encode(x=px, y=py, color=color, tooltip=tips)), height)


# Name, color in theme.Colors, marker, dashes
WAYS = {"second look": ("Checks twice", "twice", "diamond", [1, 0]),
        "tuned bar": ("Asks for a clear gain", "clear", "circle", [6, 4]),
        "second look, tuned bar": ("Does both", "both", "square", [2, 3]),
        "tests its own data": ("Measures its noise first", "measures", "triangle-up", [4, 2]),
        "learns from disappointment": ("Learns from disappointment", "learns", "cross", [2, 2])}
CAREFUL = ("second look", "tuned bar", "second look, tuned bar")


def ways_lines(frame: pd.DataFrame, x: str, x_title: str, height: int = 300,
               ways: tuple = CAREFUL):
    """Gain of head office over acting on any gain it sees once, for each way
    of being more careful. `frame`: firm, diff, lo, hi and the column `x`."""
    t = frame[frame["firm"].isin(ways)].copy()
    for c in ("diff", "lo", "hi"):
        t[c] = 100 * t[c]
    t["who"] = [WAYS[f][0] for f in t["firm"]]
    t["interval"] = [f"{a:z.2f} to {b:z.2f}" for a, b in zip(t["lo"], t["hi"])]
    domain, colors, shapes, dashes = zip(*(WAYS[w] for w in ways))
    colors = [getattr(theme.now(), c) for c in colors]
    color, edge = _outlined("who:N", domain, colors)
    shape = alt.Shape("who:N", scale=alt.Scale(domain=domain, range=shapes))
    px = alt.X(f"{x}:Q", title=_lines(x_title), axis=alt.Axis(values=sorted(t[x].unique()), grid=False,
                                                      format=".2~f"),
               scale=alt.Scale(nice=False, padding=12))
    py = alt.Y("diff:Q", title="Gain, points", axis=alt.Axis(tickCount=5))
    tips = [alt.Tooltip("who:N", title="Head office"), alt.Tooltip(f"{x}:Q", title=x_title),
            alt.Tooltip("diff:Q", title="Gain, points", format="+.2f"),
            alt.Tooltip("interval:N", title="95% interval")]
    base = alt.Chart(t)
    layers = [alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color=theme.now().zero).encode(y="z:Q")]
    for who, c, dash in zip(domain, colors, dashes):
        line = alt.Chart(t[t["who"] == who]).encode(x=px, y=py)
        if theme.now().around(c) != theme.now().page:       # a dark edge under a yellow line on white
            layers.append(line.mark_line(strokeWidth=4, color=theme.now().edge, strokeDash=dash))
        layers.append(line.mark_line(strokeWidth=2, color=c, strokeDash=dash))
    layers += [base.mark_rule(strokeWidth=2).encode(x=px, y="lo:Q", y2="hi:Q", color=color),
               base.mark_point(filled=True, size=120, opacity=1, strokeWidth=1.5)
               .encode(x=px, y=py, color=color, stroke=edge, shape=shape, tooltip=tips)]
    return _finish(alt.layer(*layers), height)


RULES = {"none": ("Any gain is enough", "any"), "tuned": ("A clear gain, suited to the noise", "clear")}


def two_rules(frame: pd.DataFrame, x_title: str, height: int, low_text: str = "",
              high_text: str = "", band: bool = True):
    """Two marks per row: any gain is enough, or it must suit the noise.
    `frame`: label, version, value and, if there are intervals, lo and hi."""
    t = frame[frame["version"].isin(RULES)].copy()
    order = [wrap(v, 24) for v in dict.fromkeys(t["label"])]
    t["label"] = [wrap(v, 24) for v in t["label"]]
    t["rule"] = t["version"].map({k: v[0] for k, v in RULES.items()})
    names = [v[0] for v in RULES.values()]
    color, edge = _outlined("rule:N", names, [getattr(theme.now(), v[1]) for v in RULES.values()])
    shape = alt.Shape("rule:N", title=None,
                      scale=alt.Scale(domain=names, range=["circle", "diamond"]))
    offset = alt.YOffset("rule:N", sort=names, scale=alt.Scale(paddingOuter=0.6))
    x = alt.X("value:Q", axis=alt.Axis(title=_lines(x_title), tickCount=5))
    tips = [alt.Tooltip("label:N", title="Case"), alt.Tooltip("rule:N", title="Rule"),
            alt.Tooltip("value:Q", title=x_title, format="+.2f" if band else "d")]
    base, layers = alt.Chart(t).encode(y=_rows(order, 210), yOffset=offset), []
    if band:
        layers += [alt.Chart(pd.DataFrame({"a": [-0.5], "b": [0.5]})).mark_rect(color=theme.now().band).encode(
                       x=alt.X("a:Q", axis=alt.Axis(title=_lines(x_title), tickCount=5)), x2="b:Q"),
                   alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color=theme.now().zero).encode(x="z:Q")]
    if "lo" in t:
        layers.append(base.mark_rule(strokeWidth=2).encode(x=alt.X("lo:Q", title=_lines(x_title)), x2="hi:Q", color=color))
    layers.append(base.mark_point(filled=True, size=110, opacity=1, strokeWidth=1.5)
                  .encode(x=x, color=color, stroke=edge, shape=shape, tooltip=tips))
    figure = alt.layer(*layers)
    if low_text or high_text:
        figure = figure.properties(title=alt.TitleParams(
            f"\u2190 {low_text}   |   {high_text} \u2192", anchor="middle"))
    return _finish(figure, height)


def link_dots(frame: pd.DataFrame):
    """Share of conditions won by the units alone and by head office."""
    labels = {"none": "No links between units", "few": "One link per decision",
              "many": "More than one link per decision"}
    rows = []
    for _, r in frame.iterrows():
        for side, title in (("head", "Head office searches"), ("units", "Units search alone")):
            rows.append({"label": wrap(labels[r["links"]], 20), "who": title,
                         "share": 100 * r[f"{side}_share"], "wins": r[side],
                         "of": r["conditions"]})
    t = pd.DataFrame(rows)
    order = [wrap(v, 20) for v in labels.values()]
    domain = ["Head office searches", "Units search alone"]
    return _finish(alt.Chart(t).mark_point(filled=True, size=150, opacity=1, stroke=theme.now().page,
                                           strokeWidth=1.5).encode(
        x=alt.X("share:Q", title="Share of simulated conditions won, %",
                scale=alt.Scale(domain=[0, 100])),
        y=_rows(order, 200),
        color=alt.Color("who:N", scale=alt.Scale(domain=domain, range=_shades(("CR", "DR")))),
        shape=alt.Shape("who:N", scale=alt.Scale(domain=domain, range=["circle", "square"])),
        tooltip=[alt.Tooltip("who:N", title="Who"), alt.Tooltip("wins:Q", title="Conditions won"),
                 alt.Tooltip("of:Q", title="Out of")]), 260)


def break_even_lines(frame: pd.DataFrame, own: tuple[float, float]):
    """Lead of letting the AI decide over the best other design, against the
    size of the AI's error: one line per level of the manager's noise. `own`:
    the range of the learning AI's error, shown as a shaded band. `frame`: s,
    manager_noise, ai_minus_rest, lo, hi."""
    t = frame.copy()
    t["lead"], t["low"], t["high"] = (100 * t[c] for c in ("ai_minus_rest", "lo", "hi"))
    t["who"] = [f"Manager's noise {v:.2f}" for v in t["manager_noise"]]
    t["interval"] = [f"{a:.2f} to {b:.2f}" for a, b in zip(t["low"], t["high"])]
    domain = sorted(t["who"].unique())
    color = alt.Color("who:N", scale=alt.Scale(domain=domain, range=list(theme.now().noise)),
                       legend=alt.Legend(symbolType="circle", symbolSize=110))
    shape = alt.Shape("who:N", legend=None,
                      scale=alt.Scale(domain=domain, range=["circle", "square", "triangle-up"]))
    across = alt.Scale(domain=[0, 0.085], nice=False)
    px = alt.X("s:Q", title=_lines("Size of the AI's error (0 = the AI sees true performance)"),
               scale=across,
               axis=alt.Axis(values=[0, 0.02, 0.04, 0.06, 0.08], format=".2f", grid=False))
    bottom = min(-1.0, 1.08 * t["low"].min())
    scale = alt.Scale(domain=[bottom, 1.0], nice=False)
    py = alt.Y("lead:Q", title="Lead of letting the AI decide, points", scale=scale,
               axis=alt.Axis(tickCount=6))
    tips = [alt.Tooltip("who:N", title="Case"), alt.Tooltip("s:Q", title="AI's error", format=".3f"),
            alt.Tooltip("lead:Q", title="Lead, points", format="+.2f"),
            alt.Tooltip("interval:N", title="95% interval")]
    base = alt.Chart(t)
    band = pd.DataFrame({"a": [own[0]], "b": [own[1]], "low": [bottom], "high": [1.0],
                         "text": ["Error of this project's AI"], "mid": [(own[0] + own[1]) / 2]})
    return _finish(alt.layer(
        alt.Chart(band).mark_rect(color=theme.now().ai_error).encode(x=alt.X("a:Q", scale=across), x2="b:Q",
                                                          y=alt.Y("low:Q", scale=scale), y2="high:Q"),
        alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color=theme.now().zero).encode(
            y=alt.Y("z:Q", scale=scale)),
        base.mark_line(strokeWidth=2).encode(x=px, y=py, color=color),
        base.mark_rule(strokeWidth=2).encode(x=px, y=alt.Y("low:Q", scale=scale), y2="high:Q",
                                             color=color),
        base.mark_point(filled=True, size=90, opacity=1, stroke=theme.now().page, strokeWidth=1.5).encode(
            x=px, y=py, color=color, shape=shape, tooltip=tips),
        alt.Chart(band).mark_text(baseline="top", dy=6, color=theme.now().ink, fontSize=12).encode(
            x=alt.X("mid:Q", scale=across), y=alt.Y("high:Q", scale=scale), text="text:N")), 330)
