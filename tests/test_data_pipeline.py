"""Offline tests for the indicator pipeline (no network calls)."""

import pandas as pd

from src.data.build_dataset import apply_substitutions, build_wide
from src.data.indicators import COUNTRIES, ES_INDICATORS, processed_columns
from src.data.load_data360 import all_firms_rows, newest_round_only
from src.data.load_worldbank import latest_values
from src.data.validation import missing_cells, stale_values, undated_values


def _long(rows):
    return pd.DataFrame(rows, columns=["country_iso3", "column", "year", "value"])


def test_latest_values_takes_most_recent_non_missing_year():
    long = _long([
        ("NGA", "infra_electricity_access_pct", 2020, 55.0),
        ("NGA", "infra_electricity_access_pct", 2024, 62.5),
        ("NGA", "infra_electricity_access_pct", 2025, None),
        ("KEN", "infra_electricity_access_pct", 2019, 70.0),
    ])
    latest = latest_values(long).set_index("country_iso3")
    assert latest.loc["NGA", "year"] == 2024
    assert latest.loc["NGA", "value"] == 62.5
    assert latest.loc["KEN", "year"] == 2019


def test_wide_table_has_fixed_schema_and_leaves_gaps_blank():
    latest = _long([
        ("NGA", "infra_electricity_access_pct", 2024, 62.5),
        ("ETH", "fin_private_credit_gdp_pct", 2008, 17.7),
    ])
    wide = build_wide(latest)
    assert list(wide.columns) == processed_columns()
    assert list(wide["country_iso3"]) == list(COUNTRIES)
    assert pd.isna(wide.set_index("country_iso3").loc["KEN", "infra_electricity_access_pct"])
    assert undated_values(wide).empty
    assert len(missing_cells(wide)) == len(COUNTRIES) * (len(processed_columns()) - 2) // 2 - 2


def test_stale_values_flags_lagging_years():
    latest = _long([
        ("ETH", "fin_private_credit_gdp_pct", 2008, 17.7),
        ("KEN", "fin_private_credit_gdp_pct", 2025, 29.4),
        ("NGA", "fin_private_credit_gdp_pct", 2023, 13.2),
    ])
    stale = stale_values(build_wide(latest))
    assert list(stale["country_iso3"]) == ["ETH"]


def test_substitutions_replace_and_withhold_keep_originals_visible():
    latest = _long([
        ("ETH", "fin_private_credit_gdp_pct", 2008, 17.7),
        ("ZAF", "infra_es_outage_losses_sales_pct", 2007, 1.6),
    ]).assign(flag="")
    subs = pd.DataFrame([
        {"country_iso3": "ETH", "column": "fin_private_credit_gdp_pct",
         "action": "replace", "value": 11.1, "year": 2024, "source": "IMF", "note": "n"},
        {"country_iso3": "ZAF", "column": "infra_es_outage_losses_sales_pct",
         "action": "withhold", "value": None, "year": None, "source": None, "note": "n"},
    ])
    out = apply_substitutions(latest, subs)
    assert len(out) == 3 and (~out["used"]).sum() == 2
    wide = build_wide(out[out["used"]]).set_index("country_iso3")
    assert wide.loc["ETH", "fin_private_credit_gdp_pct"] == 11.1
    assert wide.loc["ETH", "fin_private_credit_gdp_pct_year"] == 2024
    assert pd.isna(wide.loc["ZAF", "infra_es_outage_losses_sales_pct"])


def _d360(rows):
    return {"retrieved_utc": "t", "response": {"value": [
        {"REF_AREA": iso3, "TIME_PERIOD": year, "OBS_VALUE": value, "OBS_STATUS": "A",
         "COMP_BREAKDOWN_1": b1, "COMP_BREAKDOWN_2": "_T", "COMP_BREAKDOWN_3": "_T"}
        for iso3, year, value, b1 in rows]}}


def test_data360_keeps_all_firms_rows_and_newest_round_only():
    ind = ES_INDICATORS[0]
    raw = _d360([("NGA", "2014", "32.8", "_T"), ("NGA", "2025", "10.9", "_T"),
                 ("NGA", "2025", "7.1", "WB_ES_SIZE_1"), ("ZAF", "2020", "7.7", "_T")])
    long = pd.DataFrame(all_firms_rows(raw, ind))
    assert len(long) == 3
    newest = newest_round_only(long).set_index("country_iso3")
    assert newest.loc["NGA", "year"] == 2025 and newest.loc["NGA", "value"] == 10.9
    assert newest.loc["ZAF", "year"] == 2020


def test_newest_round_does_not_backfill_from_older_rounds():
    long = _long([
        ("NGA", "dig_es_website_pct", 2025, 35.7),
        ("NGA", "dig_es_email_pct", 2014, 23.5),  # not asked in the 2025 round
    ])
    assert list(newest_round_only(long)["column"]) == ["dig_es_website_pct"]
