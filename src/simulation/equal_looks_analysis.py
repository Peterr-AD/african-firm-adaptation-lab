"""Tables for equal looks at smaller limits (plan Amendment 13, section 22).
Writes `reports/tables/equal_looks.csv`.

The choice and the counts are those of the objection runs (`objections_analysis.b2`). Bars and
versions are chosen on SEED_CHOOSE over periods 21 to 60 and scored on the other
two seeds. The rows for 12 looks are read from `objections.csv`; they come
from other landscapes.

    python -m src.simulation.equal_looks_analysis
"""

from __future__ import annotations

import pandas as pd

from src.simulation import objections_analysis as wa
from src.simulation import equal_looks_experiments as w
from src.simulation.validation_analysis import TABLES

TABLE_PATH = TABLES / "equal_looks.csv"
LABELS = {"head": "Head office alone", "units": "Units alone", "propose": "Units propose"}
# prediction -> (limit, links, the author's answer). E4 has no prediction.
ANSWERS = {"E1": (9, "all", "Head office alone"), "E2": (6, "all", "Units propose"),
           "E3": (6, "many", "Units propose")}


def most(first: pd.Series) -> str:
    """first: first places by arrangement -> the one with the most, or a tie."""
    top = first[first == first.max()].index
    return LABELS[top[0]] if len(top) == 1 else "Tie"


def verdicts(counts: pd.DataFrame) -> pd.DataFrame:
    """One row per prediction and scoring seed. A prediction is supported if the
    outcome equals the author's answer on both seeds."""
    late = counts.query("window == 'late' and bars == 'tuned'")
    rows = []
    for name, (limit, links, answer) in ANSWERS.items():
        for seed in w.SCORE_SEEDS:
            first = (late[(late["limit"] == limit) & (late["links"] == links) & (late["seed"] == seed)]
                     .set_index("arrangement")["first"])
            rows.append({"prediction": name, "limit": limit, "links": links, "seed": seed,
                         "answer": answer, "outcome": most(first),
                         **{f"first_{a}": int(first[a]) for a in LABELS}})
    out = pd.DataFrame(rows)
    out["supported"] = (out["answer"] == out["outcome"]).groupby(out["prediction"]).transform("all")
    return out


def by_limit(counts: pd.DataFrame, twelve: pd.DataFrame) -> pd.DataFrame:
    """The order at 6, 9 and 12 looks. `run` is "main" or "replication", because
    12 looks were scored on other seeds. twelve: `b2_counts` of the objection runs."""
    x = pd.concat([counts, twelve.assign(limit=12)], ignore_index=True)
    x["run"] = x["seed"].map(dict(zip((*w.SCORE_SEEDS, *wa.w.SCORE_SEEDS), ("main", "replication") * 2)))
    return x.sort_values(["bars", "window", "links", "limit", "run"], kind="stable", ignore_index=True)


def tables() -> dict[str, pd.DataFrame]:
    parts = {limit: wa.b2(part, limit, w) for part, limit in w.LIMITS.items()}
    out = {name: pd.concat([t[f"b2_{name}"].assign(limit=n) for n, t in parts.items()], ignore_index=True)
           for name in ("counts", "cells", "edge")}
    return {"verdicts": verdicts(out["counts"]), **out}


def twelve_looks() -> pd.DataFrame:
    old = pd.read_csv(wa.TABLE_PATH, low_memory=False).query("table == 'b2_counts'").dropna(axis=1, how="all")
    return old.drop(columns="table").astype({"seed": int, "conditions": int, "first": int, "first_by_0.005": int})


def main() -> None:
    out = tables()
    out["by_limit"] = by_limit(out.pop("counts"), twelve_looks())
    frames = [t.assign(table=name)[["table", *t.columns]] for name, t in out.items()]
    pd.concat(frames, ignore_index=True).to_csv(TABLE_PATH, index=False, float_format="%.6f")
    with pd.option_context("display.width", 230, "display.max_columns", 40, "display.max_rows", 400):
        for name in ("verdicts", "by_limit", "edge"):
            print(f"\n{name}\n{out[name].round(4).to_string(index=False)}")


if __name__ == "__main__":
    main()
