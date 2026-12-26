"""Fetch and cache Enterprise Surveys indicators from the World Bank Data360
API (database WB_ES) for the project countries.

Data360 holds the full Enterprise Surveys database, including the 2023-2025
rounds missing from the World Bank API's older ES source. Each
indicator-country series is cached verbatim, with the request URL and
retrieval time, in data/raw/data360/<code>_<iso3>.json.

Only the all-firms value is kept (no size, sector, or other breakdown).
All ES values for a country come from ONE survey round, its newest: an
indicator that round did not publish stays missing rather than being taken
from an older round, so ES values are never mixed across eras.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from src.data.indicators import COUNTRIES, ES_INDICATORS, Indicator
from src.data.load_worldbank import LONG_COLUMNS

API_URL = "https://data360api.worldbank.org/data360/data"
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "data360"
# Data360 rejects some default client user agents.
HEADERS = {"User-Agent": "Mozilla/5.0 (african-firm-adaptation-lab)"}
BREAKDOWNS = ["COMP_BREAKDOWN_1", "COMP_BREAKDOWN_2", "COMP_BREAKDOWN_3"]


def _download(code: str, iso3: str) -> dict:
    params = {"DATABASE_ID": "WB_ES", "INDICATOR": code, "REF_AREA": iso3, "top": 1000}
    resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    if "value" not in payload:
        raise RuntimeError(f"Data360 error for {code} {iso3}: {payload}")
    if payload["count"] > len(payload["value"]):
        raise RuntimeError(f"Data360 response for {code} {iso3} is paginated; raise top")
    return {"code": code, "iso3": iso3, "url": resp.url,
            "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "response": payload}


def all_firms_rows(raw: dict, ind: Indicator) -> list[dict]:
    """Tidy rows for the all-firms observations in one cached response."""
    return [
        {
            "country_iso3": rec["REF_AREA"],
            "country_name": COUNTRIES[rec["REF_AREA"]],
            "column": ind.column,
            "code": ind.code,
            "source": ind.source,
            "year": int(rec["TIME_PERIOD"]),
            "value": float(rec["OBS_VALUE"]),
            "obs_status": rec.get("OBS_STATUS") or "",
            "retrieved_utc": raw["retrieved_utc"],
        }
        for rec in raw["response"]["value"]
        if all(rec[b] == "_T" for b in BREAKDOWNS) and rec["OBS_VALUE"] not in (None, "")
    ]


def fetch_indicator(ind: Indicator, countries: list[str] | None = None,
                    refresh: bool = False) -> pd.DataFrame:
    """All rounds of one ES indicator as a tidy long frame, using the raw
    cache unless refresh=True."""
    rows = []
    for iso3 in countries or list(COUNTRIES):
        cache = RAW_DIR / f"{ind.code}_{iso3}.json"
        if refresh or not cache.exists():
            RAW_DIR.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(_download(ind.code, iso3), indent=1),
                             encoding="utf-8")
        rows += all_firms_rows(json.loads(cache.read_text(encoding="utf-8")), ind)
    return pd.DataFrame(rows, columns=LONG_COLUMNS)


def newest_round_only(long: pd.DataFrame) -> pd.DataFrame:
    """Keep each country's newest ES round (the latest year across all its
    ES indicators) and drop every older observation."""
    newest = long.groupby("country_iso3")["year"].transform("max")
    return long[long["year"] == newest].reset_index(drop=True)


def fetch_all(countries: list[str] | None = None, refresh: bool = False) -> pd.DataFrame:
    """Long frame of every ES indicator published in Data360, newest round only.
    ES indicators without a Data360 code are not fetched and stay missing."""
    frames = [fetch_indicator(ind, countries, refresh)
              for ind in ES_INDICATORS if ind.code is not None]
    return (newest_round_only(pd.concat(frames, ignore_index=True))
            .sort_values(["column", "country_iso3", "year"], ignore_index=True))
