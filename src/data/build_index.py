"""Build the Institutional Unevenness Index from the processed indicator table.

Method (see reports/calibration_protocol.md and the technical report, section 3):

1. Orientation: every indicator is oriented so that higher = more
   institutionally constrained. Indicators where a high raw value is good
   are inverted after normalization (1 - x).
2. Normalization: min-max to [0, 1] across the eight countries. Skewed count
   indicators get log1p first, so one extreme country (Nigeria's outage
   frequency) does not squeeze every other country towards zero.
3. Sub-indexes: equal-weight mean of the oriented indicators in each group.
   If a country lacks an indicator, the mean is over the available ones and
   the count is reported.
4. Composite: equal-weight mean of the four constraint sub-indexes.
   Dispersion: standard deviation (population, ddof=0) across the same four.

The simulation consumes the sub-indexes SEPARATELY, each mapped to its own
parameter by src/data/calibration.py. The composite and dispersion are
summaries for reporting and ML features only. Collapsing the sub-indexes into
one number to drive the simulation would contradict the project's argument
that institutional conditions are not a single dial.

Turbulence (political stability and government effectiveness) is built by
the same method but kept outside the composite and dispersion: it is a
calibration input for the landscape re-shuffling rate, not one of the four
constraint sub-indexes.

Run: python -m src.data.build_index
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
INDICATORS_PATH = PROCESSED_DIR / "country_institutional_indicators.csv"
INDEX_PATH = PROCESSED_DIR / "institutional_index.csv"
METHOD_PATH = PROCESSED_DIR / "index_method.csv"


NOT_PUBLISHED = ("Not published for the newest ES rounds; blank for every country, "
                 "so the sub-index averages its other three indicators.")


@dataclass(frozen=True)
class Component:
    column: str
    sub_index: str
    invert: bool  # True when a high raw value means LESS constrained
    log: bool = False
    note: str = ""


COMPONENTS = [
    # Infrastructure constraint
    Component("infra_electricity_access_pct", "infrastructure", invert=True),
    Component("infra_es_outages_per_month", "infrastructure", invert=False, log=True,
              note="Right-skewed count (newest rounds: 0.75 to 10.9 a month, three "
                   "countries far above the rest); log1p keeps the ordering but "
                   "stops the top values setting the scale."),
    Component("infra_es_outage_losses_sales_pct", "infrastructure", invert=False,
              note=NOT_PUBLISHED),
    Component("infra_es_electricity_constraint_pct", "infrastructure", invert=False),
    # Finance constraint
    Component("fin_private_credit_gdp_pct", "finance", invert=True),
    Component("fin_account_ownership_pct", "finance", invert=True),
    Component("fin_es_bank_loan_pct", "finance", invert=True),
    Component("fin_es_finance_constraint_pct", "finance", invert=False),
    # Digital constraint
    Component("dig_internet_users_pct", "digital", invert=True),
    Component("dig_mobile_subs_per100", "digital", invert=True),
    Component("dig_es_website_pct", "digital", invert=True),
    Component("dig_es_email_pct", "digital", invert=True, note=NOT_PUBLISHED),
    # Institutional friction
    Component("fric_control_of_corruption_est", "friction", invert=True),
    Component("fric_regulatory_quality_est", "friction", invert=True),
    Component("fric_es_bribery_incidence_pct", "friction", invert=False),
    Component("fric_es_corruption_constraint_pct", "friction", invert=False),
    # Turbulence: calibration input only, outside composite and dispersion
    Component("turb_political_stability_est", "turbulence", invert=True),
    Component("turb_government_effectiveness_est", "turbulence", invert=True),
]

CONSTRAINT_SUB_INDEXES = ["infrastructure", "finance", "digital", "friction"]
SUB_INDEXES = CONSTRAINT_SUB_INDEXES + ["turbulence"]
# Collected but not part of any sub-index.
UNUSED_COLUMNS = ["infra_es_generator_pct"]
# Sensitivity (plan 12.5): the generator indicator added to infrastructure.
GENERATOR = Component("infra_es_generator_pct", "infrastructure", invert=False,
                      note="Sensitivity variant only: partly a response to "
                           "unreliable power, so not in the default index.")
INDEX_VARIANTS = ("default", "no_log", "zscore", "generator")


def normalize(values: pd.Series, log: bool = False) -> pd.Series:
    """Min-max scale to [0, 1] across countries, after log1p if requested.
    Missing values stay missing; an indicator with no data at all returns
    all-missing and drops out of its sub-index."""
    if values.isna().all():
        return values.astype(float)
    x = np.log1p(values) if log else values
    lo, hi = x.min(), x.max()
    if not hi > lo:
        raise ValueError(f"{values.name}: no variation across countries")
    return (x - lo) / (hi - lo)


def zscore(values: pd.Series, log: bool = False) -> pd.Series:
    """Standardize across countries (mean 0, sd with ddof 0), after log1p
    if requested. Sensitivity only."""
    if values.isna().all():
        return values.astype(float)
    x = np.log1p(values) if log else values
    sd = x.std(ddof=0)
    if not sd > 0:
        raise ValueError(f"{values.name}: no variation across countries")
    return (x - x.mean()) / sd


def oriented_scores(wide: pd.DataFrame, components=None, log_step: bool = True,
                    scaling: str = "minmax") -> pd.DataFrame:
    """Country x indicator frame of normalized scores, higher = more
    constrained. Defaults are the method of the protocol; `log_step=False` and
    `scaling="zscore"` are sensitivity variants."""
    data = wide.set_index("country_iso3")
    scores = {}
    for c in components or COMPONENTS:
        log = c.log and log_step
        if scaling == "minmax":
            s = normalize(data[c.column], log=log)
            scores[c.column] = 1 - s if c.invert else s
        elif scaling == "zscore":
            s = zscore(data[c.column], log=log)
            scores[c.column] = -s if c.invert else s
        else:
            raise ValueError(f"unknown scaling {scaling!r}")
    return pd.DataFrame(scores)


def build_index(wide: pd.DataFrame, variant: str = "default") -> pd.DataFrame:
    """One row per country: the five sub-index scores, the number of
    indicators behind each, the composite, and the dispersion.

    `variant` (sensitivity, plan 12.5): "no_log" drops the log step;
    "zscore" standardizes each indicator, averages, and rescales each
    sub-index to [0, 1] by min-max across countries; "generator" adds
    generator ownership to infrastructure."""
    if variant not in INDEX_VARIANTS:
        raise ValueError(f"variant must be one of {INDEX_VARIANTS}")
    components = COMPONENTS + [GENERATOR] if variant == "generator" else COMPONENTS
    scaling = "zscore" if variant == "zscore" else "minmax"
    scores = oriented_scores(wide, components, log_step=variant != "no_log", scaling=scaling)
    index = wide.set_index("country_iso3")[["country_name"]].copy()
    for sub in SUB_INDEXES:
        cols = [c.column for c in components if c.sub_index == sub]
        index[sub] = scores[cols].mean(axis=1, skipna=True)
        if scaling == "zscore":
            lo, hi = index[sub].min(), index[sub].max()
            index[sub] = (index[sub] - lo) / (hi - lo)
        index[f"{sub}_n"] = scores[cols].notna().sum(axis=1)
    index["composite"] = index[CONSTRAINT_SUB_INDEXES].mean(axis=1)
    index["dispersion"] = index[CONSTRAINT_SUB_INDEXES].std(axis=1, ddof=0)
    return index.reset_index()


def method_table() -> pd.DataFrame:
    """Direction and transform of every indicator, for reference."""
    rows = [{"column": c.column, "sub_index": c.sub_index,
             "high_raw_value_means": "less constrained" if c.invert else "more constrained",
             "invert": c.invert, "log1p": c.log,
             "in_composite": c.sub_index in CONSTRAINT_SUB_INDEXES,
             "note": c.note} for c in COMPONENTS]
    rows += [{"column": col, "sub_index": "", "high_raw_value_means": "",
              "invert": False, "log1p": False, "in_composite": False,
              "note": "Not used in the index."} for col in UNUSED_COLUMNS]
    return pd.DataFrame(rows)


def main() -> pd.DataFrame:
    index = build_index(pd.read_csv(INDICATORS_PATH))
    index.to_csv(INDEX_PATH, index=False, float_format="%.4f")
    method_table().to_csv(METHOD_PATH, index=False)
    return index


if __name__ == "__main__":
    main()
