"""Data-quality checks for the institutional indicator dataset."""

import pandas as pd

from src.data.indicators import ALL_INDICATORS

# Known issues with specific values, carried into the long processed table's
# "flag" column so later steps act on them. Keyed by (country_iso3, column).
# Values that were replaced or withheld are documented in
# data/manual/substitutions.csv instead.
FLAGS = {
    ("RWA", "fin_account_ownership_pct"):
        "Rwanda not in the 2021 or 2024 Findex rounds; value is from 2017.",
}


def missing_cells(wide: pd.DataFrame) -> pd.DataFrame:
    """Every (country, indicator) pair with no value."""
    rows = [
        {"country_iso3": r.country_iso3, "column": ind.column, "source": ind.source}
        for ind in ALL_INDICATORS
        for r in wide.itertuples()
        if pd.isna(getattr(r, ind.column))
    ]
    return pd.DataFrame(rows, columns=["country_iso3", "column", "source"])


def undated_values(wide: pd.DataFrame) -> pd.DataFrame:
    """Rows where a value is present without a year. Should always be empty."""
    bad = [ind.column for ind in ALL_INDICATORS
           if (wide[ind.column].notna() & wide[f"{ind.column}_year"].isna()).any()]
    return wide.loc[:, ["country_iso3"] + bad] if bad else wide.iloc[0:0, :1]


def stale_values(wide: pd.DataFrame, max_lag: int = 3) -> pd.DataFrame:
    """Values whose year trails the newest year for the same indicator by
    more than max_lag years, i.e. where cross-country comparison mixes eras."""
    rows = []
    for ind in ALL_INDICATORS:
        years = wide[f"{ind.column}_year"]
        newest = years.max()
        for iso3, year in zip(wide["country_iso3"], years):
            if pd.notna(year) and newest - year > max_lag:
                rows.append({"country_iso3": iso3, "column": ind.column,
                             "year": int(year), "newest_year": int(newest)})
    return pd.DataFrame(rows, columns=["country_iso3", "column", "year", "newest_year"])


def flag_values(long: pd.DataFrame) -> pd.Series:
    """Known-issue note for each row of a long frame ('' when none)."""
    return pd.Series([FLAGS.get((iso3, col), "")
                      for iso3, col in zip(long["country_iso3"], long["column"])],
                     index=long.index, dtype=str)
