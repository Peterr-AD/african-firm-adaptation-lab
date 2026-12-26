"""Assemble data/processed/country_institutional_indicators.csv.

One row per country. Every indicator has a value column and a matching
_year column. Missing values are left blank, never filled. World Bank API
indicators use each country's most recent year; Enterprise Surveys
indicators come from each country's newest survey round via Data360.

Targeted manual substitutions in data/manual/substitutions.csv are applied
last: "replace" swaps in a documented value from another source, "withhold"
blanks a value judged unusable. The original rows stay in the long table,
marked used=False with a SUPERSEDED or WITHHELD flag.

Also writes country_institutional_indicators_long.csv: the same latest
values in long form with source, code, year, retrieval time, and any
known-issue flag per value, plus a "used" column marking the rows behind
the wide table.

Run: python -m src.data.build_dataset [--refresh]
"""

import argparse
from pathlib import Path

import pandas as pd

from src.data.indicators import COUNTRIES, processed_columns
from src.data import load_data360, load_worldbank
from src.data.load_worldbank import latest_values
from src.data.validation import flag_values

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
WIDE_PATH = PROCESSED_DIR / "country_institutional_indicators.csv"
LONG_PATH = PROCESSED_DIR / "country_institutional_indicators_long.csv"
SUBSTITUTIONS_PATH = PROCESSED_DIR.parent / "manual" / "substitutions.csv"


def build_wide(latest: pd.DataFrame) -> pd.DataFrame:
    wide = pd.DataFrame({"country_iso3": list(COUNTRIES),
                         "country_name": list(COUNTRIES.values())})
    for col, grp in latest.groupby("column"):
        by_country = grp.set_index("country_iso3")
        wide[col] = wide["country_iso3"].map(by_country["value"])
        wide[f"{col}_year"] = wide["country_iso3"].map(by_country["year"])
    wide = wide.reindex(columns=processed_columns())
    year_cols = [c for c in wide.columns if c.endswith("_year")]
    wide[year_cols] = wide[year_cols].astype("Int64")
    return wide


def apply_substitutions(latest: pd.DataFrame, subs: pd.DataFrame) -> pd.DataFrame:
    """Apply manual substitutions to the long table of latest values."""
    latest = latest.assign(used=True)
    added = []
    for s in subs.itertuples():
        hit = (latest["country_iso3"] == s.country_iso3) & (latest["column"] == s.column)
        if not hit.any():
            raise ValueError(f"substitution has no target: {s.country_iso3} {s.column}")
        latest.loc[hit, "used"] = False
        if s.action == "replace":
            latest.loc[hit, "flag"] = f"SUPERSEDED by {s.source} ({int(s.year)})"
            added.append({
                "country_iso3": s.country_iso3,
                "country_name": COUNTRIES[s.country_iso3],
                "column": s.column, "code": "", "source": s.source,
                "year": int(s.year), "value": s.value, "obs_status": "",
                "retrieved_utc": "", "flag": f"SUBSTITUTE: {s.note}", "used": True,
            })
        elif s.action == "withhold":
            latest.loc[hit, "flag"] = f"WITHHELD: {s.note}"
        else:
            raise ValueError(f"unknown substitution action: {s.action}")
    return pd.concat([latest, pd.DataFrame(added)], ignore_index=True)


def main(refresh: bool = False) -> pd.DataFrame:
    long = pd.concat([load_worldbank.fetch_all(refresh=refresh),
                      load_data360.fetch_all(refresh=refresh)], ignore_index=True)
    latest = latest_values(long)
    latest["flag"] = flag_values(latest)
    latest = apply_substitutions(latest, pd.read_csv(SUBSTITUTIONS_PATH))
    wide = build_wide(latest[latest["used"]])
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    wide.to_csv(WIDE_PATH, index=False)
    latest.to_csv(LONG_PATH, index=False)
    return wide


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--refresh", action="store_true",
                        help="re-download from the API instead of using the raw cache")
    main(refresh=parser.parse_args().refresh)
