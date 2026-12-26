"""Fetch and cache World Bank API indicators (WDI, Global Findex, WGI)
for the project countries. Enterprise Surveys come from Data360; see
src/data/load_data360.py.

Each indicator's full series is pulled once and cached verbatim (with the
request URL and retrieval time) in data/raw/worldbank/<code>.json. Later
calls read the cache unless refresh=True, so the processed table is
reproducible from the committed raw files even if the API revises values.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from src.data.indicators import API_INDICATORS, COUNTRIES, Indicator

API_BASE = "https://api.worldbank.org/v2"
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "worldbank"
START_YEAR = 2000

LONG_COLUMNS = ["country_iso3", "country_name", "column", "code", "source",
                "year", "value", "obs_status", "retrieved_utc"]


def _request_url(ind: Indicator, countries: list[str]) -> str:
    end_year = datetime.now(timezone.utc).year
    return (f"{API_BASE}/country/{';'.join(countries)}/indicator/{ind.code}"
            f"?source={ind.api_source_id}&date={START_YEAR}:{end_year}"
            f"&format=json&per_page=1000")


def _get_json(url: str, retries: int = 3) -> list:
    for attempt in range(retries):
        try:
            resp = requests.get(url, timeout=60)
            resp.raise_for_status()
            payload = resp.json()
            break
        except (requests.RequestException, ValueError):
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)
    # The API reports bad codes as a 200 with a single "message" element.
    if len(payload) < 2 or "message" in payload[0]:
        raise RuntimeError(f"World Bank API error for {url}: {payload}")
    return payload


def _download(ind: Indicator, countries: list[str]) -> dict:
    url = _request_url(ind, countries)
    pages = [_get_json(url)]
    for page in range(2, pages[0][0]["pages"] + 1):
        pages.append(_get_json(f"{url}&page={page}"))
    return {
        "code": ind.code,
        "api_source_id": ind.api_source_id,
        "url": url,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pages": pages,
    }


def fetch_indicator(ind: Indicator, countries: list[str] | None = None,
                    refresh: bool = False) -> pd.DataFrame:
    """Return one indicator's series as a tidy long frame, using the raw
    cache unless refresh=True. Rows with no value are dropped, so a country
    absent from the result has no data for this indicator."""
    countries = countries or list(COUNTRIES)
    cache = RAW_DIR / f"{ind.code}.json"
    if refresh or not cache.exists():
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(_download(ind, countries), indent=1),
                         encoding="utf-8")
    raw = json.loads(cache.read_text(encoding="utf-8"))

    rows = [
        {
            "country_iso3": rec["countryiso3code"],
            "country_name": COUNTRIES.get(rec["countryiso3code"],
                                          rec["country"]["value"]),
            "column": ind.column,
            "code": ind.code,
            "source": ind.source,
            "year": int(rec["date"]),
            "value": rec["value"],
            "obs_status": rec.get("obs_status") or "",
            "retrieved_utc": raw["retrieved_utc"],
        }
        for page in raw["pages"]
        for rec in (page[1] or [])
        if rec["value"] is not None and rec["countryiso3code"] in countries
    ]
    return pd.DataFrame(rows, columns=LONG_COLUMNS)


def fetch_all(countries: list[str] | None = None,
              refresh: bool = False) -> pd.DataFrame:
    """Long frame of every API indicator, all available years."""
    frames = [fetch_indicator(ind, countries, refresh) for ind in API_INDICATORS]
    return (pd.concat(frames, ignore_index=True)
            .sort_values(["column", "country_iso3", "year"], ignore_index=True))


def latest_values(long: pd.DataFrame) -> pd.DataFrame:
    """Most recent non-missing observation per country and indicator,
    keeping the year it came from."""
    long = long.dropna(subset=["value"])
    idx = long.groupby(["country_iso3", "column"])["year"].idxmax()
    return long.loc[idx].reset_index(drop=True)
