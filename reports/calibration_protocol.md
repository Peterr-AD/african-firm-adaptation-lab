# Calibration Protocol (CARE 1)

How institutional-index values become simulation parameters.

> **This is illustrative calibration, not estimation.** Each sub-index maps
> to simulation parameters through a stated, monotonic transform. The
> *direction* of every mapping is justified by theory. The *magnitudes* are
> modeling choices, exposed as named parameters in `src/data/calibration.py`
> (`Magnitudes`), and the sensitivity analysis varies them to show
> which conclusions survive (section 5). Nothing here claims to measure how a real firm
> in any of these countries searches.

The mapping was revised for the country runs (section 3). Code:
`src/data/build_index.py` (index),
`src/data/calibration.py` (mapping). Outputs:
`data/processed/institutional_index.csv`,
`data/processed/calibrated_parameters.csv`.

## 1. From indicators to sub-indexes

**Orientation.** Every indicator is oriented so that *higher = more
institutionally constrained*. Indicators where a high raw value is good
(access, usage, credit, governance estimates) are inverted after
normalization, as `1 - x`.

**Normalization.** Min-max to [0, 1] across the eight countries. Outage
frequency is a right-skewed count. In the newest survey rounds three
countries report 6.6–10.9 outages a month (Ethiopia, South Africa,
Nigeria), while the other five sit between 0.75 and 2.9. It is transformed
with `log1p` before scaling. This keeps the ordering and real magnitude
differences but stops the top values from flattening the cluster below
them: Kenya and Ghana move from about 0.20 to about 0.40 on the scaled
range. (In the older 2007–2019 rounds the skew was sharper, with Nigeria
alone at 33 a month; the log step is kept as a standing rule rather than
tuned to one dataset.)

**Aggregation.** Each sub-index is the equal-weight mean of its oriented
indicators. Where a country lacks an indicator, the mean is taken over the
available ones, and the count is stored (`<sub_index>_n`).

| Sub-index | Indicators (↑ = raw value inverted) | Log |
|---|---|---|
| Infrastructure constraint | electricity access ↑, outages per month, % firms citing electricity (outage losses: not published, see below) | outages |
| Finance constraint | private credit (% GDP) ↑, account ownership ↑, % firms with a bank loan ↑, % firms citing finance | — |
| Digital constraint | internet users ↑, mobile subscriptions ↑, % firms with website ↑ (e-mail use: not published, see below) | — |
| Institutional friction | control of corruption ↑, regulatory quality ↑, bribery incidence, % firms citing corruption | — |
| Turbulence (calibration input) | political stability ↑, government effectiveness ↑ | — |

The full per-indicator table is `data/processed/index_method.csv`.

**Firm-level data.** All Enterprise Surveys values come from each country's
newest survey round, pulled automatically from the World Bank Data360 API:
Nigeria, Kenya and Ethiopia 2025; Senegal 2024; Ghana, Rwanda and Tanzania
2023; South Africa 2020 (its latest round). One round per country is used,
and an indicator that round did not publish stays missing rather than being
taken from an older round. Two of the design's indicators are not published
for these rounds: mean outage losses (Data360 carries only the median,
which is 0 for every country and so carries no information) and e-mail use.
Infrastructure and digital therefore average three indicators each, for
every country alike.
Generator ownership was collected but is not used: it is partly a
*response* to unreliable power rather than a measure of it. It enters only one sensitivity variant (section 5).

**What a score means.** Scores are relative to the eight countries. A
sub-index of 0 means the least constrained of the eight, not a frictionless
environment. The transforms below therefore give every parameter a non-zero
floor.

## 2. Composite and dispersion: for reporting only

- **Composite constraint** is the equal-weight mean of the four constraint
  sub-indexes (turbulence excluded).
- **Dispersion** is the standard deviation (ddof = 0) across the same four.
  It puts a number on the claim that institutional conditions are "not a
  single dial".

Both are summaries for the technical report and features for the prediction tools.
**Neither drives the simulation.** The simulation receives the sub-indexes
separately, because each acts through a different mechanism. Feeding a
single composite would contradict the argument the project makes.

## 3. The mapping (plan Amendment 3)

*Revised on 23 December 2026. The first mapping is kept in
section 6, marked superseded.*

**Principle: one institutional channel, one mechanism in the model.** Each
sub-index drives exactly one parameter of the human-AI model
(`src/simulation/hybrid_coupling.py`). Fewer parameters, each with a clear
job. Every transform is monotonic between two endpoints:

```
parameter = low + (high - low) * g(sub_index)        sub_index in [0, 1]
```

with `g(x) = x` by default (`x²` and `√x` in the sensitivity analysis).
`low` is the value for the least constrained country and `high` the value
for the most constrained; where a parameter falls as constraint rises,
`high < low`. Integer parameters are rounded after the map, so they are
monotonic step functions.

| Sub-index | Mechanism in the model | Parameter | low → high | Rationale |
|---|---|---|---|---|
| Infrastructure | Noise in performance data, for the manager **and** the AI | `sigma_h` (sd of the manager's evaluation noise) and `train_noise` (sd of the AI's label noise), set equal | 0.01 → 0.10 | Unstable operations distort every reading of performance, whoever takes it. The firm still knows its current performance from operating |
| Finance | Options the manager can evaluate per period | `budget` B | 6 → 2 | Slack pays for the attention and experiments that evaluating options takes. No country falls to B = 1, where advisory and voting lose their meaning |
| Digital | AI training data | `n_train` | 800 → 100 | A weak digital base limits the data an AI system can learn from |
| Institutional friction | Cost per changed decision | `move_cost` c | 0.002 → 0.02 | Navigating informal institutions taxes each change. Paid once, in the period of the change; whoever decides weighs it |
| Turbulence | Chance per period that one decision's contribution table is redrawn | `turb` | 0.005 → 0.05 | A changing policy environment moves the peaks. Same expected change as the rate of the first mapping (2.4 × rate), stated in the model's own event |

**On the magnitudes.** NK fitness lies in [0, 1]. Single-flip moves
typically change fitness by a few hundredths, so noise with sd up to 0.10
flips many accept/reject decisions at the constrained end without making
search random. A move cost of 0.02 per changed decision is the order of a
small improving move, so friction deters marginal changes without freezing
search. Over T = 60 periods the turbulence endpoints imply 0.3 to 3 table
redraws per firm. These are illustrative choices; Part D of the country runs varies
every endpoint (section 5).

**K has no data source.** Interdependence among a firm's decisions is not
measured by any indicator in the index. No country is assigned a K; every
country is reported at K = 2, 4 and 6.

**Retired outputs** (first mapping):

| Output | Reason |
|---|---|
| `feedback_delay` | Delays need a model of planning over time, which these firms, searching one period ahead, do not have. Infrastructure acts through noise |
| `payoff_delay` | Same reason. Friction acts through the move cost |
| `power_shock_rate` | A second infrastructure mechanism. One channel, one mechanism: infrastructure acts through noise |
| `ai_info_quality` | "Share of the landscape signal the AI sees" had no meaning in the model. Replaced by `n_train` |
| `human_local_weight` | Local knowledge is already in the model: the manager sees today's landscape, the AI relies on past data |
| `reshuffle_rate`, `reshuffle_share` | Replaced by `turb`, in the model's own event |

Structural settings (retraining every 20 periods, AI radius 3, authority's
flag 0.10, voting weight 0.5, the AI's tuned ridge penalty) are not
calibrated. Digital capacity already acts through `n_train`; linking
retraining to it too would give one channel two mechanisms.

**Resulting profiles** (`data/processed/calibrated_parameters.csv`):

| Country | sigma (manager and AI) | B | n_train | cost | turb |
|---|---|---|---|---|---|
| Nigeria | 0.092 | 3 | 242 | 0.0156 | 0.049 |
| Kenya | 0.034 | 5 | 489 | 0.0178 | 0.027 |
| Ghana | 0.029 | 4 | 575 | 0.0088 | 0.009 |
| South Africa | 0.039 | 5 | 800 | 0.0056 | 0.018 |
| Rwanda | 0.033 | 4 | 277 | 0.0036 | 0.005 |
| Ethiopia | 0.069 | 2 | 100 | 0.0121 | 0.045 |
| Senegal | 0.048 | 3 | 456 | 0.0084 | 0.010 |
| Tanzania | 0.062 | 3 | 308 | 0.0108 | 0.023 |

These are simulated firms with parameters inspired by each country's
indicators: illustration, not estimation, and no advice to real firms or
governments.

## 4. Data substitution

One stale value was replaced by hand before the index was built. It is
recorded in `data/manual/substitutions.csv`, and the original row remains in
the long processed table with `used = False` and a `SUPERSEDED` flag.

| Country | Indicator | Was | Now | Source |
|---|---|---|---|---|
| Ethiopia | Private credit, % GDP | 17.7 (2008, WDI) | 11.1 (FY2023/24) | IMF Country Report 26/20, Tables 3a/3b (NBE data); excludes public enterprises |

South Africa's pre-load-shedding 2007 survey values, which an earlier draft
replaced by hand, are now superseded automatically by its 2020 round
through the newest-round rule above.

## 5. Sensitivity (plan Amendment 3, section 12.5)

Run on seed 9009 with 100 landscapes × 20 starts per draw, every country at
K = 2, 4 and 6, nine designs:

1. **Magnitudes.** 100 Latin-hypercube draws of the ten endpoints: noise
   low 0.005-0.03, high 0.05-0.15; B least constrained 4-8, most
   constrained 2-3; `n_train` 400-1600 and 60-200; cost 0-0.005 and
   0.005-0.04; turbulence 0-0.01 and 0.02-0.30.
2. **Shape.** Convex (`x²`) and concave (`√x`) maps with the default
   endpoints, against linear.
3. **Index.** No log step; z-scores (each indicator standardized, averaged,
   and the sub-index rescaled to [0, 1]); the generator indicator added to
   infrastructure.

For each country and K the share of draws each design wins is reported.
Verdict rule, fixed before the run: **stable** if one design wins at least
80% of the draws, **leaning** 60-80%, **open** below 60%. Results: technical report
section 6 and `reports/tables/country_sensitivity.csv`.

## 6. The first mapping (replaced)

*Kept as first written. Replaced by section 3; the reasons for each
retired output are given there.*

### Table of the first mapping (replaced)

Every transform is linear between two endpoints:

```
parameter = low + (high - low) * sub_index        sub_index in [0, 1]
```

`low` is the value for the least constrained country and `high` the value
for the most constrained. Where a parameter should *fall* as constraint
rises, `high < low`. Integer parameters are rounded, so they are
monotonic step functions.

| Sub-index | Parameter | Direction | low → high (defaults) | Rationale |
|---|---|---|---|---|
| Infrastructure | evaluation noise (sd on observed fitness) | ↑ | 0.01 → 0.10 | Unstable operations distort performance feedback, so agents adopt bad moves and reject good ones |
| Infrastructure | feedback delay (periods) | ↑ | 0 → 2 | Disrupted operations slow the arrival of performance information (model design, §5) |
| Infrastructure | power-shock rate (per period) | ↑ | 0.002 → 0.02 | Outages interrupt search and knock performance down |
| Finance | search budget (moves evaluated per period) | ↓ | 4 → 1 | Less funding limits costly reconfiguration and experimentation |
| Digital | AI information quality (share of the landscape signal the AI sees) | ↓ | 0.9 → 0.4 | A weak digital base caps what the algorithmic agent can learn and exploit |
| Institutional friction | move cost (fitness per adopted move) | ↑ | 0.002 → 0.02 | Navigating informal institutions taxes each change |
| Institutional friction | payoff delay (periods) | ↑ | 0 → 3 | Approvals and informal negotiation slow when a change pays off |
| Turbulence | landscape re-shuffle rate (per period) | ↑ | 0.002 → 0.02 | A changing policy environment moves the peaks agents search toward |
| — | re-shuffle share | fixed | 0.2 | Share of fitness contributions redrawn per re-shuffle; a structural choice, not calibrated |
| Local knowledge value | weight on the human agent's local-search advantage | derived | 1.0 (neutral) | Set in the country runs; not a downloaded indicator, identical across countries until then |

**On the magnitudes.** NK fitness lies in [0, 1]. Single-bit moves typically
change fitness by a few hundredths, so noise with sd up to 0.10 is large
enough to flip many accept/reject decisions at the constrained end, but not so
large that search becomes random. Move cost tops out at 0.02, the order of a
small improving move, so friction deters marginal changes without freezing
search. The rate endpoints imply roughly 0.4–4 events over a 200-period run.
All of these are starting values for the country runs, not findings.

### First sensitivity plan (replaced by section 5)

1. Vary each `low`/`high` pair across a plausible range (one at a time,
   then jointly by Latin hypercube) and record whether the architecture
   rankings for P2–P7 hold.
2. Swap linear transforms for convex and concave ones with the same
   endpoints, to test whether results depend on linearity.
3. Rebuild the index with alternative choices: no log step, z-scores instead
   of min-max, and the generator indicator included. Report rank changes.
4. Report which conclusions are robust and which are sensitive. A sensitive
   result is reported as such, not dropped.
