"""Registry of countries and institutional indicators.

This is the single source of truth for the processed table's schema
(data/processed/country_institutional_indicators.csv). build_index.py builds the
index from these column names, so add new indicators here rather than
renaming existing ones.

Column prefixes follow the calibration-protocol sub-indexes:
infra_ (infrastructure reliability), fin_ (finance access),
dig_ (digital access), fric_ (institutional friction / corruption),
turb_ (policy / regulatory turbulence). Local knowledge value is a
simulation parameter assigned in calibration, not a downloaded indicator,
so it has no column here.
"""

from dataclasses import dataclass

COUNTRIES = {
    "NGA": "Nigeria",
    "KEN": "Kenya",
    "GHA": "Ghana",
    "ZAF": "South Africa",
    "RWA": "Rwanda",
    "ETH": "Ethiopia",
    "SEN": "Senegal",
    "TZA": "Tanzania",
}

# World Bank API source ids.
WDI = 2
WGI = 3


@dataclass(frozen=True)
class Indicator:
    column: str
    label: str
    sub_index: str
    units: str
    source: str
    code: str | None  # World Bank API or Data360 code; None if not published
    api_source_id: int | None = None  # World Bank API source; None for Data360


API_INDICATORS = [
    Indicator("infra_electricity_access_pct", "Access to electricity",
              "infrastructure", "% of population",
              "World Bank WDI", "EG.ELC.ACCS.ZS", WDI),
    Indicator("fin_private_credit_gdp_pct", "Domestic credit to private sector",
              "finance", "% of GDP",
              "World Bank WDI", "FS.AST.PRVT.GD.ZS", WDI),
    Indicator("fin_account_ownership_pct",
              "Account ownership (financial institution or mobile money)",
              "finance", "% of population age 15+",
              "Global Findex (via WDI)", "FX.OWN.TOTL.ZS", WDI),
    Indicator("dig_internet_users_pct", "Individuals using the internet",
              "digital", "% of population",
              "World Bank WDI", "IT.NET.USER.ZS", WDI),
    Indicator("dig_mobile_subs_per100", "Mobile cellular subscriptions",
              "digital", "per 100 people",
              "World Bank WDI", "IT.CEL.SETS.P2", WDI),
    # WGI codes were renamed in the API (formerly CC.EST, RQ.EST, ...).
    Indicator("fric_control_of_corruption_est", "Control of Corruption",
              "friction", "estimate, approx. -2.5 to +2.5",
              "Worldwide Governance Indicators", "GOV_WGI_CC.EST", WGI),
    Indicator("fric_regulatory_quality_est", "Regulatory Quality",
              "friction", "estimate, approx. -2.5 to +2.5",
              "Worldwide Governance Indicators", "GOV_WGI_RQ.EST", WGI),
    Indicator("turb_political_stability_est",
              "Political Stability and Absence of Violence",
              "turbulence", "estimate, approx. -2.5 to +2.5",
              "Worldwide Governance Indicators", "GOV_WGI_PV.EST", WGI),
    Indicator("turb_government_effectiveness_est", "Government Effectiveness",
              "turbulence", "estimate, approx. -2.5 to +2.5",
              "Worldwide Governance Indicators", "GOV_WGI_GE.EST", WGI),
]

# Enterprise Surveys indicators, from the World Bank Data360 API (database
# WB_ES), newest survey round per country (see src/data/load_data360.py).
# Two indicators are not published for the newest rounds: mean outage losses
# (Data360 carries only the median, 0 for every country) and e-mail use (no
# longer reported). They keep their columns, with code None, and stay blank.
ES = "World Bank Enterprise Surveys (Data360)"
ES_INDICATORS = [
    Indicator("infra_es_outages_per_month",
              "Number of electrical outages in a typical month",
              "infrastructure", "count", ES, "WB_ES_T_BREADY_IN2"),
    Indicator("infra_es_outage_losses_sales_pct",
              "Losses due to electrical outages (firms with outages)",
              "infrastructure", "% of annual sales, among firms with outages",
              ES, None),
    Indicator("infra_es_electricity_constraint_pct",
              "Firms identifying electricity as a major or very severe constraint",
              "infrastructure", "% of firms", ES, "WB_ES_T_IN12"),
    Indicator("infra_es_generator_pct", "Firms owning or sharing a generator",
              "infrastructure", "% of firms", ES, "WB_ES_T_BREADY_IN9"),
    Indicator("fin_es_bank_loan_pct", "Firms with a bank loan or line of credit",
              "finance", "% of firms", ES, "WB_ES_T_FIN14"),
    Indicator("fin_es_finance_constraint_pct",
              "Firms identifying access to finance as a major or very severe constraint",
              "finance", "% of firms", ES, "WB_ES_T_FIN16"),
    Indicator("dig_es_website_pct", "Firms having their own website",
              "digital", "% of firms", ES, "WB_ES_T_T5"),
    Indicator("dig_es_email_pct",
              "Firms using e-mail to interact with clients/suppliers",
              "digital", "% of firms", ES, None),
    Indicator("fric_es_bribery_incidence_pct",
              "Bribery incidence (firms experiencing at least one bribe request)",
              "friction", "% of firms", ES, "WB_ES_T_GRAFT3"),
    Indicator("fric_es_corruption_constraint_pct",
              "Firms identifying corruption as a major or very severe constraint",
              "friction", "% of firms", ES, "WB_ES_T_CORR11"),
]

ALL_INDICATORS = API_INDICATORS + ES_INDICATORS


def processed_columns() -> list[str]:
    """Column order of the processed table: id columns, then a value and a
    _year column for every indicator."""
    cols = ["country_iso3", "country_name"]
    for ind in ALL_INDICATORS:
        cols += [ind.column, f"{ind.column}_year"]
    return cols
