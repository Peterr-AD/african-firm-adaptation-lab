"""Offline tests for the institutional index and the calibration protocol."""

import numpy as np
import pandas as pd
import pytest

from src.data.build_index import (COMPONENTS, CONSTRAINT_SUB_INDEXES, build_index,
                                  normalize)
from src.data.calibration import Magnitudes, calibrate, calibrate_all
from src.data.indicators import COUNTRIES


def _wide(seed=0):
    rng = np.random.default_rng(seed)
    wide = pd.DataFrame({"country_iso3": list(COUNTRIES),
                         "country_name": list(COUNTRIES.values())})
    for c in COMPONENTS:
        wide[c.column] = rng.uniform(1, 100, len(wide))
    return wide


def test_normalize_spans_unit_interval_and_log_spreads_low_values():
    s = pd.Series([1.0, 2.0, 3.0, 33.0], name="x")
    raw, logged = normalize(s), normalize(s, log=True)
    assert raw.min() == 0 and raw.max() == 1
    assert logged.iloc[2] > raw.iloc[2]


def test_indicator_with_no_data_drops_out_of_its_sub_index():
    wide = _wide()
    wide["dig_es_email_pct"] = np.nan
    index = build_index(wide)
    assert (index["digital_n"] == 3).all() and index["digital"].notna().all()


def test_inverted_indicator_raises_constraint_when_raw_value_falls():
    wide = _wide()
    before = build_index(wide).set_index("country_iso3").loc["NGA", "infrastructure"]
    wide.loc[wide["country_iso3"] == "NGA", "infra_electricity_access_pct"] = 0.0
    after = build_index(wide).set_index("country_iso3").loc["NGA", "infrastructure"]
    assert after > before


def test_index_ranges_and_missing_indicator_averages_available():
    wide = _wide()
    wide.loc[wide["country_iso3"] == "ZAF", "infra_es_outage_losses_sales_pct"] = np.nan
    index = build_index(wide).set_index("country_iso3")
    assert index[CONSTRAINT_SUB_INDEXES + ["composite"]].stack().between(0, 1).all()
    assert index.loc["ZAF", "infrastructure_n"] == 3
    assert not np.isnan(index.loc["ZAF", "infrastructure"])


def test_calibration_is_monotonic_in_each_sub_index():
    lo = calibrate({"country_iso3": "X", "infrastructure": 0, "finance": 0, "digital": 0,
                    "friction": 0, "turbulence": 0})
    hi = calibrate({"country_iso3": "X", "infrastructure": 1, "finance": 1, "digital": 1,
                    "friction": 1, "turbulence": 1})
    assert hi.sigma_h > lo.sigma_h and hi.train_noise > lo.train_noise
    assert hi.budget < lo.budget and hi.n_train < lo.n_train
    assert hi.move_cost > lo.move_cost and hi.turb > lo.turb
    assert (lo.sigma_h, lo.budget, lo.n_train, lo.move_cost, lo.turb) == pytest.approx((0.01, 6, 800, 0.002, 0.005))
    assert (hi.sigma_h, hi.budget, hi.n_train, hi.move_cost, hi.turb) == pytest.approx((0.10, 2, 100, 0.02, 0.05))


def test_calibration_rejects_out_of_range_and_accepts_overrides():
    row = {"country_iso3": "X", "infrastructure": 1.2, "finance": 0, "digital": 0,
           "friction": 0, "turbulence": 0}
    with pytest.raises(ValueError):
        calibrate(row)
    index = pd.DataFrame([{**row, "infrastructure": 1.0}])
    assert calibrate_all(index, noise_sd_high=0.3)["sigma_h"].iloc[0] == 0.3
    assert Magnitudes().noise_sd_high != 0.3
