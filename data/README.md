# Data

Sources and processing for the institutional indicators used in the project.

## Countries

Nigeria (NGA), Kenya (KEN), Ghana (GHA), South Africa (ZAF), Rwanda (RWA),
Ethiopia (ETH), Senegal (SEN), Tanzania (TZA).

## Layout

- `raw/`: source files exactly as downloaded. Never edit by hand.
  - `raw/worldbank/<code>.json`: one file per API indicator: the full
    2000 to present series for the eight countries, stored verbatim with the
    request URL and retrieval time (UTC). Committed to git so the processed
    table can be rebuilt even if the World Bank later revises values.
  - `raw/data360/<code>_<iso3>.json`: Enterprise Surveys indicators from
    the World Bank Data360 API (database `WB_ES`), one file per indicator
    and country, stored verbatim with request URL and retrieval time.
- `manual/substitutions.csv`: the only hand-entered data: a targeted
  replacement of a stale value, with source, reference, and note.
  Applied by `build_dataset.py`; see "Substitution" below.
- `processed/`: derived tables, rebuilt by code only.
  - `country_institutional_indicators.csv`: **the main table.** One row
    per country; every indicator has a value column and a `<column>_year`
    column. Raw values, no normalization (the index is built from them, see below).
  - `country_institutional_indicators_long.csv`: the same latest values
    in long form, with source, API code, year, observation status,
    retrieval time, a `flag` column for known issues, and a `used` column
    (False for values superseded or withheld by a substitution).
  - `institutional_index.csv`: the index: four constraint
    sub-indexes, turbulence, composite, dispersion, and indicator counts.
  - `index_method.csv`: direction and transform of every indicator.
  - `calibrated_parameters.csv`: default simulation parameters per country.
  - **First prediction tools** (kept as a record; they reproduce the results of
    `src/models/prediction_tools_first.py`): `ml_architectures.csv` (1,200
    simulated settings, who searches), `ml_human_ai.csv` (600 settings, who
    decides) and `ml_hyperparameters.json`.
  - **Final prediction tools** (used by the dashboard and by
    `src/models/prediction_tools.py`): `ml_architectures_v2.csv` (1,200
    settings), `ml_human_ai_v2.csv` (800 settings) and
    `ml_hyperparameters_v2.json`. The first of the two tables also varies the
    cost per change and the units' attention, the second how fresh a second
    look is.

## Rebuilding

```bash
make data                                  # uses the raw cache
python -m src.data.build_dataset --refresh # re-downloads from the API
make index                                 # index + calibrated parameters
```

The schema (column names and order) is fixed in `src/data/indicators.py`.
The index depends on it: add indicators there, do not rename existing ones.

## Sources and licenses

| Files | Source | License |
|---|---|---|
| `raw/worldbank/` | World Development Indicators, Global Findex and Worldwide Governance Indicators, World Bank API | CC BY 4.0 |
| `raw/data360/` | World Bank Enterprise Surveys, all-firms indicators, Data360 API | CC BY 4.0, with the World Bank's added rule on disputes |
| `manual/substitutions.csv` | one figure from IMF Country Report No. 26/20, cited with its table | a single cited fact |
| `processed/ml_*` | made by the simulations of this project | MIT, as the code |

The licenses were read in the metadata of the World Bank's interfaces on 26
December 2026. The other tables in `processed/` are computed from these sources
and changed as described here; the World Bank does not endorse them.

## Selection rule, missing data, and flags

- **World Bank API indicators (WDI, Findex, WGI):** for each country, the
  **most recent non-missing year** in 2000 to present.
- **Enterprise Surveys indicators (Data360):** each country's **newest
  survey round**, all-firms values only. All ES values for a country come
  from that one round; an indicator the round did not publish stays blank
  and is never taken from an older round.

The year is stored alongside every value, so years can differ across
countries. Gaps are left blank and never filled or imputed.
`src/data/validation.py` reports missing cells, undated values, and values
more than 3 years older than the newest year for the same indicator.
Known issues with specific values are listed in `FLAGS` in
`src/data/validation.py` and written to the long table's `flag` column.
Currently 136 of 152 cells (19 indicators × 8 countries) have a value; the
16 blanks are the two ES indicators not published for the newest rounds.

## Data dictionary

Retrieved from the World Bank API (`api.worldbank.org/v2`) on 2026-10-23.
"Years" is the range of data years used across the eight countries.

### World Bank API indicators

| Column | Indicator | Sub-index | Units | Source | API code | Years |
|---|---|---|---|---|---|---|
| `infra_electricity_access_pct` | Access to electricity | Infrastructure | % of population | WDI | `EG.ELC.ACCS.ZS` | 2024 |
| `fin_private_credit_gdp_pct` | Domestic credit to private sector | Finance | % of GDP | WDI | `FS.AST.PRVT.GD.ZS` | 2008–2025 ⚠ |
| `fin_account_ownership_pct` | Account ownership at a financial institution or with a mobile-money provider | Finance | % of population 15+ | Global Findex via WDI | `FX.OWN.TOTL.ZS` | 2017–2024 ⚠ |
| `dig_internet_users_pct` | Individuals using the internet | Digital | % of population | WDI | `IT.NET.USER.ZS` | 2024 |
| `dig_mobile_subs_per100` | Mobile cellular subscriptions | Digital | per 100 people | WDI | `IT.CEL.SETS.P2` | 2024 |
| `fric_control_of_corruption_est` | Control of Corruption | Friction | estimate, approx. −2.5 to +2.5 (higher = less corruption) | WGI | `GOV_WGI_CC.EST` | 2025 |
| `fric_regulatory_quality_est` | Regulatory Quality | Friction | estimate, approx. −2.5 to +2.5 (higher = better) | WGI | `GOV_WGI_RQ.EST` | 2025 |
| `turb_political_stability_est` | Political Stability and Absence of Violence/Terrorism | Turbulence | estimate, approx. −2.5 to +2.5 (higher = more stable) | WGI | `GOV_WGI_PV.EST` | 2025 |
| `turb_government_effectiveness_est` | Government Effectiveness | Turbulence | estimate, approx. −2.5 to +2.5 (higher = better) | WGI | `GOV_WGI_GE.EST` | 2025 |

WDI and Findex are API source 2; WGI is API source 3. The WGI codes were
renamed in the API (the older `CC.EST`, `RQ.EST`, `PV.EST`, `GE.EST` now
return "indicator not found").

Note the direction: WGI estimates are *higher = better institutions*, so
they run opposite to "friction" and "turbulence". They are inverted when
building the sub-indexes.

**Data-quality flags (⚠):**

- **Ethiopia, private credit: WDI's latest year is 2008.** Replaced
  by the IMF figure for FY2023/24 (see Substitution).
- **Rwanda, account ownership: latest year is 2017.** Rwanda is not in the
  2021 or 2024 Findex rounds. All other countries are 2024.
- Mobile subscriptions can exceed 100 per 100 people (multiple SIMs), so
  this is a penetration measure, not a share of people.

### Enterprise Surveys indicators

Firm-level indicators from the World Bank Enterprise Surveys, pulled from the
World Bank Data360 API (database `WB_ES`, all-firms rows). The `_year` column
holds the year of the country's survey round.

| Column | Indicator | Sub-index | Units | Data360 code |
|---|---|---|---|---|
| `infra_es_outages_per_month` | Number of electrical outages in a typical month | Infrastructure | count | `WB_ES_T_BREADY_IN2` |
| `infra_es_outage_losses_sales_pct` | Losses due to electrical outages, among firms with outages | Infrastructure | % of annual sales | **not published** (blank) |
| `infra_es_electricity_constraint_pct` | Firms identifying electricity as a major or very severe constraint | Infrastructure | % of firms | `WB_ES_T_IN12` |
| `infra_es_generator_pct` | Firms owning or sharing a generator | Infrastructure (not used in index) | % of firms | `WB_ES_T_BREADY_IN9` |
| `fin_es_bank_loan_pct` | Firms with a bank loan or line of credit | Finance | % of firms | `WB_ES_T_FIN14` |
| `fin_es_finance_constraint_pct` | Firms identifying access to finance as a major or very severe constraint | Finance | % of firms | `WB_ES_T_FIN16` |
| `dig_es_website_pct` | Firms having their own website | Digital | % of firms | `WB_ES_T_T5` |
| `dig_es_email_pct` | Firms using e-mail to interact with clients/suppliers | Digital | % of firms | **not published** (blank) |
| `fric_es_bribery_incidence_pct` | Bribery incidence: firms experiencing at least one bribe payment request | Friction | % of firms | `WB_ES_T_GRAFT3` |
| `fric_es_corruption_constraint_pct` | Firms identifying corruption as a major or very severe constraint | Friction | % of firms | `WB_ES_T_CORR11` |

**Survey rounds used** (newest available per country):

| Country | Round | Country | Round |
|---|---|---|---|
| Nigeria | 2025 | Rwanda | 2023 |
| Kenya | 2025 | Ethiopia | 2025 |
| Ghana | 2023 | Senegal | 2024 |
| South Africa | 2020 | Tanzania | 2023 |

**ES caveats:**

- **South Africa's newest round is 2020**, three to five years behind the
  others. It postdates the start of load-shedding (7.7 outages a month,
  against 0.9 in 2007).
- **Two indicators are blank for every country.** Mean outage losses are
  not published for these rounds: Data360 and WDI carry only the median,
  which is 0 for all eight countries. E-mail use is no longer reported. The
  infrastructure and digital sub-indexes average their other three
  indicators.
- Bribery incidence is the share of *firms* with at least one bribe request
  (`GRAFT3`), not bribery depth, which is the share of *transactions*.
- History: the first version of the data used the World Bank API's older ES
  source (source 13, rounds 2007–2019). It was replaced by Data360 to get the
  newest rounds.

### Substitution

Applied from `manual/substitutions.csv`. The original value remains in the
long table with `used = False`.

| Country | Column | Original | Replacement | Source |
|---|---|---|---|---|
| ETH | `fin_private_credit_gdp_pct` | 17.71 (2008, WDI) | 11.12 (2024 = FY2023/24) | IMF Country Report No. 26/20, Tables 3a/3b (NBE data); claims on the private sector excluding public enterprises |

### Not downloaded

- **Local knowledge value** is a simulation parameter assigned during
  calibration, informed by cross-country differences. It is
  derived, not fetched.
- Optional stretch sources: GDELT (news-shock intensity), nighttime lights
  (infrastructure proxy).
