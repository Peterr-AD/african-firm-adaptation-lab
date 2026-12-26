# Human-AI Decision Rights: Experiment Plan

*In this public version two things were changed. Names: numbers that counted the
parts of the work became the names of the experiments, and files carry the names
they have here. Notes: this note, the next one and the words "in the private
history" in section 1 were added. Nothing else was changed.*

*Commit identifiers in this text point to the private history of the project.
The notebooks 03 and 05 to 07 named here are kept there too. The README names
the last version of that history.*

*Written 21 December 2026, before any decision-rights run and before the
verification run of the first human-AI check on the new seed. It fixes the comparisons, conditions
and criteria for P4-P7. Changes made after decision-rights results are seen are listed
as deviations in section 8 with the date and reason. The tests are not
rewritten.*

Model: `src/simulation/hybrid_coupling.py`. Design rationale: section 6 of
`reports/model_design_and_propositions.md`. Runner and summaries:
`run_hybrid_comparison` and `summarize_hybrid` in
`src/simulation/run_experiments.py`.

## 1. Disclosure: a prototype was already seen

The propositions were written when the model was designed, before any human-AI code. Before this
plan was written, a separate prototype of the same six designs had been run on
random-structure landscapes (100 landscapes, 20 starts, seven K × unevenness
cells). Its results are in the working plan of the first human-AI check and are
reproduced in its verification (`notebooks/03_simulation_experiments.ipynb`,
section 7, in the private history). It
suggested:

- **P6** looks supported: advisory is best in most cells with K = 4 or 6.
- **P7** shows a rise then fall at K = 4. The synergy gap goes +0.019, +0.021,
  +0.032, +0.038, +0.016 as unevenness rises from 0 to 1. At K = 6 with
  maximum unevenness, no hybrid beats the human alone.
- **P4** is not supported: authority performs almost the same as AI only.
- **P5** is not supported in general. AI-led designs win when the manager's
  evaluation is very noisy, or when K is low enough for the AI to represent
  the problem.

Several choices below were made after seeing those results: the K range, the
unevenness dial's endpoints (inherited from the prototype), the choice of the
synergy gap as the measure of "value of coupling", and the flag threshold. The
plan limits the risk in four ways:

1. The decision-rights runs use new master seeds (8008 main, 8009 replication). Neither the
   prototype nor the first human-AI check (seed 7007) used them.
2. Every criterion below is fixed now, including what counts against each
   proposition.
3. Every cell is reported, including those that go against a proposition.
4. No model parameter is retuned after decision-rights results are seen. If a change
   turns out to be needed, it is logged in section 8 and the original
   specification is also reported.

Readers should still discount P6 and P7 somewhat. Their tests were designed by
someone who expected them to pass.

## 2. Common setup

| Item | Value |
|---|---|
| Landscape | N = 12, random interdependence (block in robustness) |
| K | {2, 4, 6} main. {0, 8} also run on the unevenness diagonal |
| Horizon | T = 60 periods, one decision per period |
| Outcome | Mean normalized performance over periods 21-60, per firm (`level`) |
| Sample | 200 landscapes × 20 starts per condition |
| Unit of analysis for CIs | The landscape. Firm results are averaged over its 20 starts |
| Mean differences | Paired across landscapes, 95% t interval |
| 10th percentile | Across all 4,000 firms. 95% CI from a bootstrap that resamples landscapes (2,000 draws). Differences use the same resamples |
| Pairing across conditions | Landscapes, starts and random streams depend on (seed, structure, K) only, so conditions with the same K share them |
| Master seeds | 8008 main. 8009 replicates every test in sections 3-6 |
| Fixed AI and design settings | ridge penalty 1, label noise 0.02, radius 3, retrain every 20, flag 0.10, voting weight 0.5 |

**Gaps** (`summarize_hybrid`):

- *Augmentation* = hybrid − human only.
- *Synergy* = hybrid − the better of human only and AI only. "Better" is chosen
  by the cell mean.
- *Best hybrid*: the hybrid design with the highest cell mean. Its gaps use a
  bootstrap CI that redoes the choice in every resample, so the CI includes the
  selection.

### Condition sets

- **D (diagonal):** the prototype's single unevenness dial u ∈ {0, 0.125, …, 1}
  (9 points), at K ∈ {0, 2, 4, 6, 8}. The dial moves four things linearly:
  `sigma_h` 0.02 → 0.12, `n_train` 800 → 100, `turb` 0 → 0.3, and B 6 → 2
  (B and `n_train` rounded).
- **O (one-factor sweeps):** from the dial midpoint (`sigma_h` 0.07, B 4,
  `n_train` 450, `turb` 0.15), each parameter is moved alone over five evenly
  spaced points of its dial range: `sigma_h` {0.02, 0.045, 0.07, 0.095, 0.12},
  `n_train` {800, 625, 450, 275, 100}, `turb` {0, 0.075, 0.15, 0.225, 0.3},
  B {6, 5, 4, 3, 2}. K ∈ {2, 4, 6}.
- **MA (interaction map, the two signals):** `sigma_h` × `n_train`, 5 × 5 on the
  O levels, with `turb` and B at the midpoint. K ∈ {2, 4, 6}.
- **MB (interaction map, stability and digital quality):** `turb` × `n_train`,
  5 × 5, with `sigma_h` and B at the midpoint. K ∈ {2, 4, 6}.
- **L (mixed conditions):** 40 settings from a Latin hypercube over the four
  dial ranges, drawn independently of the dial with
  `scipy.stats.qmc.LatinHypercube(d=4, seed=8008)`, with B and `n_train`
  rounded. K ∈ {2, 4, 6}.

## 3. P4

> **P4 (H1).** AI-authority coupling maximizes peak performance in stable,
> high-digital, low-turbulence environments, and degrades fastest under shocks.

**P4a, peak performance.**

- *Conditions:* stable and high-digital means `turb` = 0 and `n_train` = 800.
  Two settings are used: MB cell (`turb` 0, `n_train` 800) with `sigma_h` 0.07
  and B 4, and D at u = 0 (`sigma_h` 0.02, B 6). K ∈ {2, 4, 6}, six cells in
  all.
- *Comparison:* authority minus each of the other five designs, on `level`. A
  final-period reading (period 60) is reported as a secondary measure, because
  "peak" was defined as final performance when the model was designed.
- *Supported* if, in at least four of the six cells, authority has the highest
  mean and all five paired differences have CIs above zero.
- *Counts against* if, in at least four of the six cells, some design beats
  authority with a CI above zero.
- *Neither* (authority best or near-best, but not significantly) is reported as
  "not distinguished", which is not support.

**P4b, degrades fastest.**

- *Conditions:* the `turb` row of MB at `n_train` = 800, comparing `turb` 0
  with 0.3. The same landscapes and starts are used, so the comparison is
  paired. K ∈ {2, 4, 6}.
- *Comparison:* degradation = `level`(turb 0) − `level`(turb 0.3) for each
  design. Authority's degradation minus each other design's, paired
  difference-in-differences with 95% CI.
- *Supported* if, at two or more of the three K values, authority's degradation
  is the largest and the CI against every other design is above zero.
- *Counts against* if, at two or more K values, another design degrades more
  with a CI above zero.
- Authority and AI only differ only through the human flag. If their
  degradations cannot be told apart, the result is reported as "the AI
  degrades fastest", not as support for authority specifically.

**Robustness:** P4a and P4b are repeated with flag ∈ {0.02, 0.05, 0.10, 0.20}
(section 7). If P4 holds only at some flag values, it is reported with that
condition.

## 4. P5

> **P5 (H2).** Human-contestation gives the best downside protection under
> high turbulence, at some cost to peak performance.

- *Conditions:* high turbulence means `turb` = 0.3, the top of the range.
  Primary: the O sweep at `turb` = 0.3 (other parameters at the midpoint),
  K ∈ {2, 4, 6}. Secondary: the MB row `turb` = 0.3 across all five `n_train`
  levels, and D at u ∈ {0.75, 0.875, 1}.
- *Downside protection:* the 10th percentile of firm `level` across firms
  (primary). The standard deviation across firms is secondary.
- *Comparison:* contestation's P10 minus each other design's P10, with the
  paired landscape-bootstrap CI.
- *Supported* if, at two or more of the three K values in the primary
  condition, contestation has the highest P10 and every difference has a CI
  above zero. The "cost to peak performance" clause is then checked: at
  `turb` = 0 (O sweep), contestation's mean `level` is below the best design's
  with a CI excluding zero. If there is no such cost, P5 is reported as
  "supported without the stated cost".
- *Counts against* if, at two or more K values, another design's P10 exceeds
  contestation's with a CI above zero.
- *Neither* is reported as "not distinguished".
- The secondary conditions are reported cell by cell. They show where along the
  noise and AI-data axes any downside advantage appears or disappears. They do
  not change the verdict.

## 5. P6

> **P6 (H3).** AI-advisory coupling yields the best average adaptation across
> mixed conditions.

- *Conditions:* set L, 40 mixed settings at each K ∈ {2, 4, 6}. L is used rather
  than the dial because "mixed conditions" should not mean a single
  diagonal.
- *Measure:* for each landscape, the mean `level` across the 40 settings.
  Settings share landscapes, so this is well defined. CIs are across
  landscapes.
- *Comparison:* advisory minus each other design on that average.
- *Supported* if, at two or more of the three K values, advisory has the
  highest average and all five differences have CIs above zero.
- *Counts against* if, at two or more K values, another design's average
  exceeds advisory's with a CI above zero.
- *Neither* is reported as "not distinguished".
- Also reported: the share of the 40 settings in which advisory is best, and
  the share in which it is significantly worse than the best design. The
  settings where it loses are listed with their parameters. P6 claims
  robustness, so where advisory loses matters as much as its average.
- The same average over the D and O sets is reported as a check that the
  conclusion does not depend on how conditions are sampled.

## 6. P7

> **P7 (H4).** The value of coupling is non-monotonic in institutional
> unevenness: it rises with unevenness, then falls once unevenness makes both
> the human and the AI signals unreliable.

- *Value of coupling:* the synergy gap of the best hybrid (primary). The
  augmentation gap of the best hybrid, and both gaps for each hybrid design,
  are secondary.
- *Institutional unevenness:* the dial u (set D), K ∈ {2, 4, 6}. K = 0 and 8 are
  reported, not tested.
- *Shape test (split sample):* landscapes are split by index parity. On the
  even half, u\* is the interior point, u ∈ {0.125, …, 0.875}, with the
  largest mean synergy gap. On the odd half, two paired differences are
  computed with CIs: gap(u\*) − gap(0) and gap(u\*) − gap(1).
- *Supported* at a K if both CIs are above zero. P7 is supported overall if
  this holds at two or more of the three K values.
- *Counts against* if, at two or more K values, the odd-half gap is
  monotonic, meaning its largest value is at u = 0 or u = 1, or if neither
  difference has a CI above zero.
- A quadratic fit of the gap on u is secondary. The fit uses landscape
  means; the CI of the quadratic coefficient comes from a landscape
  bootstrap, along with the share of resamples whose vertex lies inside
  (0, 1).
- *Mechanism check (the "both signals unreliable" clause):*
  - On map MA (`sigma_h` × `n_train`), the clause predicts that the synergy gap
    is smallest in the corner with high `sigma_h` and low `n_train`. It also
    predicts the gap is larger where one signal is good than where both are
    bad.
  - Reported: the gap in that corner minus the mean gap of the two adjacent
    "one signal bad" corners, with a CI.
  - If the fall along the dial is driven by a single channel in the O sweeps
    (for example B alone), the mechanism is reported as not the stated one,
    even if the shape appears.
- **Caveat stated in advance.** The dial moves four parameters together. The
  project argues that institutional conditions are a profile, not a single
  dial (memo section 3, calibration protocol section 2). A rise-then-fall
  along the dial is therefore a statement about one diagonal, and the O and
  MA sets show which channels produce it. The calibrated countries do not lie
  on this diagonal (section 9).

## 7. Robustness (decision-rights runs, after the main tests)

Each robustness run repeats sets D and O at K ∈ {2, 4, 6} with one change.
Each proposition's verdict is recomputed with the same criteria and reported
next to the main verdict.

| Change | Values | Main value |
|---|---|---|
| Interdependence structure | block (3 blocks) | random |
| Retraining interval | 10, 40, never (60) | 20 |
| Flag threshold | 0.02, 0.05, 0.20 | 0.10 |
| AI radius | 1, 2 | 3 |
| Training data | the firm's own history instead of random draws: the configurations it has occupied and their realized F, plus label noise 0.02. The window and how the first training is seeded are fixed before this run and logged in section 8 | random draws |

A verdict is called robust if it is unchanged in direction under every
change. Otherwise the conditions under which it changes are reported.

## 8. Deviations log

*Empty at the time of writing. Every later change to sections 2-7 is entered
here with date, change and reason.*

- **22 December 2026, before any decision-rights run.** Amendment 1 (section 10) adds
  two control designs, a country-range check and an extra one-factor sweep.
  It widens section 7 (more values, the cells P4 and P6 need, three new
  changes), fixes the own-history training rule that section 7 left open,
  and states how the replication seed is reported. Sections 3-6 are not
  changed.
- **22 December 2026, before any decision-rights run.** Details that sections 2-6 and
  Amendment 1 left open, fixed while writing the analysis code:
  - *Set L.* The Latin-hypercube columns are, in order, `sigma_h`,
    `n_train`, `turb` and B, as the dial lists them. Each is mapped linearly
    from the low to the high end of its range: `sigma_h` = 0.02 + 0.10x,
    `n_train` = round(100 + 700x), `turb` = 0.3x, B = round(2 + 4x).
  - *P7 split sample.* In each half, the best hybrid and the better single
    agent are chosen by that half's cell means. The per-landscape gap is the
    chosen hybrid minus the chosen single agent. The odd-half differences use
    paired t intervals across its 100 landscapes, with the choices held
    fixed.
  - *"Best design" (P4a, P5's cost clause, P6's per-setting losses, the
    map).* This is always the highest cell mean among the six registered
    designs. "Significantly worse than the best" means the paired t interval
    of the difference lies below zero.
  - *Bootstraps* (the P10 CIs, the quadratic fit) use 2,000 landscape
    resamples, drawn from a generator seeded with the run's master seed.
- **22 December 2026, after the first decision-rights runs (commit `2c9beff`),
  before any run on seeds 8010 or 8011.** Amendment 2 (section 11). Section 2 fixed the
  AI's ridge penalty at 1. That setting made the AI nearly interpolate its
  training data at the poor end of the `n_train` range, so it is replaced:
  the penalty is now chosen by leave-one-out cross-validation at every
  training. New master seeds 8010 (main) and 8011 (replication). The
  registered tests (sections 3-6), the controls and checks C1-C3 are not
  changed. The first decision-rights runs are kept as the robustness variant "untuned AI".
- **23 December 2026, after the corrected decision-rights runs (commit
  `4e1ae39`), before any option-supply or country run.** Amendment 3 (section 12). It adds three option-supply
  designs and predictions S1-S3 (Part A), settles the calibration
  mismatches of section 9 and adds a cost per changed decision (Part B),
  fixes how the eight country profiles are run (Part C) and fixes the
  sensitivity analysis and its verdict rule (Part D). New master seeds 9009
  (main) and 9010 (replication). Sections 3-6, 10 and 11 are not changed.
- **23 December 2026, option supply and countries, a clarification of 12.2 (no effect on any
  result).** Among moves with the same number of flips, ties in the AI's
  rating go to the move that comes first in the enumeration order of
  `flip_masks` (lexicographic order of the flipped decisions), not to the
  lower bit mask. This is the existing proposal rule, which 12.2 meant to
  follow. Ratings are continuous, so exact ties do not arise in practice.
- **24 December 2026, after the option-supply and country runs (commit
  `236ee2a`), before any code change or run for who searches.** Amendment 4 (section 13). It answers P2 and
  P3 (organization design, not the human-AI layer): noisy head-office and
  unit evaluation, limited head-office attention, delay, a turn-taking
  control, predictions U1-U6 and D1, and the P3 rule. New master seeds 9109
  (main) and 9110 (replication). Sections 3-6 and 10-12 are not changed.
  Points where the working plan for who searches was incomplete are settled in section 13
  and listed there: the structures for Parts B-D (both), the delay rule in
  the modular firm, and that the second step of the three-step split also
  changes which four options are studied.
- **24 December 2026, who searches, after the runs.** None of these changes a
  prediction, a rule of section 13 or a verdict.
  - *Runner.* The first launch with 14 worker processes ran out of memory
    while starting (Windows paging file); nothing was saved. The runs were
    restarted unchanged with 8 workers. Results do not depend on the number
    of workers.
  - *Post hoc, exploratory: modular tau 1 capped at A looks.* Section 13
    capped only the tau-4 head office. Part A showed modular tau 1 as the
    most frequent best design (495 of 800 map cells), and its head office
    also looks at up to 7 combinations whatever A is. So it was rerun with
    its head office capped at A (parts `A_M1cap` and `E_M1cap`), on the same
    landscapes and draws. It is reported only in the "fair" map and country
    winners (`winner_fair`) and changes the best design in 12 [12] of 800
    map cells and 2 of 384 country cells. Even capped, its units still make
    12 evaluations of their own, so it is not on equal total attention with
    the centralized firm; this is stated where it is reported.
  - *P3 ties.* At block K = 2, sigma = 0 (8 cells over the two seeds)
    decentralized and modular tau 4 follow identical paths. "Highest" is
    read strictly, so these cells count as not dominating; counting them
    gives 12 [9] of 96, which does not change the verdict.
  - *P3 recovery measure.* Under noise modular tau 4 follows a strong
    sawtooth, so its recovery time (to 95% of its own mean over periods
    41-50) is short partly because that mean averages peaks and troughs.
    The rule is applied as fixed; the memo reports this beside the result.
  - *U5 and Knudsen and Levinthal (2007).* The full text could not be
    obtained (the repository copy returned 403). The link is left "to check"
    for the literature check, as section 13.10 requires.
  - *Working plan versus code.* The working plan's claim that centralized with `A` = B is
    the `human_only` rule is correct: the paths are identical draw for draw
    (test 8), including with a move cost. The working plan left the attention of
    modular tau 1's head office unstated; see the post hoc run above.
- **24 December 2026, after the who-searches runs (commit `337ca49`), before any
  code change or run for the second look.** Amendment 5 (section 14). Part A adds a
  centralized firm and decentralized units that look twice at their own
  choice (`CR`, `DR`), the error correlation `r`, two human-AI recheck
  designs and predictions V1-V6; Part B fixes the machine-learning module
  and predictions L1-L4. New seeds 10109/10110 (Part A) and 10010/10011
  (Part B). Sections 3-6 and 10-13 are not changed. Points the working plan for the second look
  left open are settled in section 14: which draws the second look uses,
  how looks are counted, the reading of V3, V4 and V6, `DR`'s attention and
  `M1cap` in the country runs, the set of single-person designs in A2, the
  Latin-hypercube mappings and helper seeds, the hyperparameter grids, the
  scoring sets of the range tests, and exact Shapley values computed in the
  project's own code because `shap` is not installed.
- **24 December 2026, during and after the second-look runs.**
  - *Order of work.* The working plan asked for Part A to be finished before
    Part B was started. The Part B code and its tests
    (`src/models/train_predictor.py`, `explainability.py`, `recommend.py`,
    `prediction_tools_first.py`, `tests/test_prediction_tools_first.py`) were written while the
    Part A2 simulations were running, and checked once on synthetic tables.
    No Part B setting was simulated and no model was trained on real data
    until the Part A analysis was finished. Part B's designs, features,
    grids, rules and predictions were all fixed in section 14 before any
    of this.
  - *File name.* The `r` = 0.8 run of A2 is saved as `H_r80`; the analysis
    first looked for `H_r08`, and was corrected before it was run.
  - *Second-look draws.* Fixed in 14.3 and implemented as written: `CR`
    takes its second draw from the period's spare head-office normal
    (`z[:, A − 1]`, unused because `CR` studies `A − 1` options), `DR` from
    a sixth child stream per firm, and the human designs from the period's
    `B`-th normal. Existing designs give exactly the paths they gave before
    (fingerprint tests).
  - *LightGBM warnings.* scikit-learn warns that the boosting models were
    fitted with feature names and asked to predict without them, in the
    exact Shapley code, which passes arrays. The columns are in the same
    order, so the warning is harmless.
  - *Run times.* Timed in one process, Part B was estimated at 21 minutes
    (Tool 1) and 63 minutes (Tool 2) on 8 workers. It took 44 and 72
    minutes, because 8 parallel processes run slower each than one alone.
    Part A2 was estimated at about 57 minutes and took 47. At most 8
    workers were used throughout.
  - *Final test set.* Scored once, in the single run of
    `python -m src.models.prediction_tools_first`, after cross-validation had fixed every
    hyperparameter. Nothing was refitted or re-chosen after it was scored.
    The range tests, learning curve and country check ran afterwards in the
    same run, as 14.8 requires.
  - *`recommend` range flag (fixed after the run).* The out-of-range flag
    first compared a setting with the sampled minimum and maximum of each
    feature. Because the Latin hypercube never samples its exact endpoints,
    `rho` = 1 and `r` = 0, the most common values, were flagged as out of
    range. The flag now uses the closed ranges of 14.8 (widened to the data
    if a table goes beyond them), and a test checks the endpoints. This
    changes no model, pick, score or prediction.
  - *Hyperparameters at the edge of the grid.* Cross-validation chose the
    largest logistic `C` for Tool 1 (100) and the most boosting rounds
    (1,000) for both tools. The grids of 14.8 were not widened. The memo
    states this as a limit.
  - *Hand rules.* Both rules were applied exactly as fixed. Tool 2's rule
    picks only voting or advisory, the choice the option-supply and country runs pointed to. It never
    picks `advisory_recheck`, which wins 60% of the Tool 2 settings, so it
    loses more than always choosing that design. This is reported as it
    is, not repaired.
  - *Working plan versus code.* No statement in the working plan for the second look was found wrong
    or in conflict with the code. Points the working plan left open were settled
    in section 14 before any run: which draws the second look uses, how
    looks are counted, the readings of V3, V4 and V6, `DR`'s attention and
    capped modular tau 1 in the country runs, and `advisory_recheck` with
    `B` = 2. The crossing-links formula was checked against the block and
    random structures.
- **24 December 2026, after the second-look runs (commit `e1c4a6b`), before any
  code change or run for the joint second look.** Amendment 6 (section 15). It adds one last
  design, voting with a second look (`voting_recheck`), a final version of the
  two prediction tools with move cost, units' attention and `r` as features,
  and one prediction (W1). New seeds 11109/11110 (A1) and 11010/11011 (A2).
  Sections 3-6 and 10-14 are not changed. Points the working plan for the joint second look left open
  are settled in section 15: the second evaluation replaces the first in the
  recomputed score, which draw it uses, the win, loss and small-lead rules,
  the order of the new Latin-hypercube columns, the W1 rule, and that Tool 2's
  country check is scored on the A1 runs, because the second-look runs do not
  contain the new design.
- **24 December 2026, joint second look, Part A, during and after the runs.** No rule,
  prediction or grid of section 15 was changed. Recorded here:
  - *Faster code, identical results.* The firms' contribution tables are now
    cached, a redraw updates only the changed unit, and an AI trained for one
    `r` is reused for the other, since training does not depend on `r`. All
    fingerprints of 15.7 test 4 match bit for bit. A first attempt at the
    cache changed the last digit of some results, because the array's memory
    layout differed. The fingerprint check caught it before any run.
  - *Time.* Estimated on 8 workers: 90 min for A1, 49 min for Tool 1, 153 min
    for Tool 2. Actual: 39, 40 and 92 min. The estimates were made while the
    laptop ran on battery. The runs save checkpoints and none had to be
    resumed.
  - *Model code written during the runs.* The code of A2's analysis
    (`prediction_tools.py`, the changes in `src/models/`) was finished while the
    simulations ran, and tested on made-up tables. No A2 result had been seen.
  - *Two extra tables, not listed in 15.4.* `second_look_by_r` was written
    before the A2 results and `second_look_by_noise` after them. They compare
    advisory and voting, both with a recheck, across the Tool 2 sample. The
    second explains why voting with a recheck wins most settings there but
    few profile cells. Both are exploratory and labelled so.
  - *Notebook 05* describes the first version. Its two `recommend` calls are
    pinned to `version=1`, and a note says so.
  - *Second-look scoring in section 5 of the memo.* The one-sentence answer to
    A1 was limited to the profiles and set L after A2 showed that it reverses
    for noisier managers. A1's numbers and counts are unchanged.
  - *Working plan versus code, Part A.* No statement in the working plan was found wrong.
    The figures it quotes (0.0021; AI only and AI authority 0 of 600; 60%)
    were checked against the second-look tables.
- **24 December 2026, joint second look, Part B, the dashboard.** No new experiment, and
  no rule, prediction or verdict was changed. Recorded here:
  - *Two plain names corrected.* The working plan's "Manager and AI vote" is shown as
    "Manager and AI decide jointly": the rule averages two estimated gains
    with equal weight and no vote is counted. "Units propose, head office
    approves" is shown as "Units propose, head office picks among proposals":
    head office adopts the best-rated combination of proposals, or none. The
    other names match their rules.
  - *Units of display.* The dashboard shows performance times 100, in points.
    The cutoff of 0.005 is therefore shown as half a point.
  - *Folder name.* The pages are in `app/views/`. With a folder called
    `pages`, Streamlit adds a second menu with raw file names.
  - *Small fresh simulations.* They stop after a fixed time or at 60
    landscapes: 1,200 firms per design for Tool 1 and roughly 400 for the
    slower Tool 2, against 2,000 per setting in training. The page
    gives the number of firms and the seed. They use random six-digit seeds,
    as section 15.8 requires, and are not evidence.
  - *First finding on the Overview page.* A first wording said that the gain
    from a second look "almost disappears" when errors repeat. A test found
    0.55 points in one case, so the sentence now gives a limit, rounded up
    (0.6).
  - *Tests.* The page tests need Streamlit and are skipped where it is not
    installed. They pass in a separate environment.
  - *Not tested.* The dashboard was not run on Linux, which the free host
    uses, and was not deployed.
  - *Working plan versus code, Part B.* Apart from the two names, no statement in the
    working plan was found wrong.

- **24 December 2026, after the work on the joint second look (commit `f9f390e`),
  before any code change or run for the validation.** Amendment 7 (section 16). It repeats the
  country stability check with all ten designs (Part A), adds a test mode in
  which the AI's accuracy is set directly and a stronger learning AI (Part B),
  and repeats the two head-office findings under changed settings (Part C).
  New seeds 12009 and 12010. No design is added. Sections 3-6 and 10-15 are
  not changed. Points the working plan for the validation left open are settled in section 16:
  how a family wins a draw, how the break-even point is read, on which options
  the learning AI's error is measured, what counts as the direction of a
  finding, how the t errors are drawn, and what a larger firm does to the
  number of links between units.
- **24-25 December 2026, validation, during and after the runs.** No rule of
  section 16 was changed. Recorded here:
  - *Order of work.* The working plan asks for Parts A to F in order. The short runs
    (B1, the AI's error, C) were computed before the long ones (A, B2), and the
    independent version, the audit scripts and the files of Part F were
    written while the simulations ran. The results are committed in the order
    A to F.
  - *Time.* Estimated on 8 workers: A 180 min, B1 10, the AI's error 4, B2 68,
    C 24. They took 180, 10, 8, 52 and 19 minutes. Nothing was cut:
    `r` = 0.8 uses all 100 draws in Part A, and B2 uses 200 landscapes.
  - *The independent version is not blind.* The working plan asks for the main code
    to be read first and for the second version to be written from the memo
    only. Its author had therefore seen the main code. Nothing was imported or
    copied, and a test checks the imports.
  - *Three readings compared.* Where the memo's text allowed more than one
    reading, the independent version was also run with the other reading (0/1
    coding of the AI's inputs; no extra option for the manager when the AI
    proposes nothing). These rows are in the table, marked by `reading`, and do
    not count as cells of the check. The text now states what the code does.
  - *One table added.* The results of the baseline and architecture runs quoted in memo section 4
    existed only as local files. They are now in
    `reports/tables/architectures.csv`. A full rerun in a clean
    copy gave exactly the same numbers.
  - *Packages removed.* `requirements.txt` listed mesa, xgboost, shap, seaborn
    and plotly, which no code imports. They were dropped.
  - *The test suite did not start with plain `pytest`.* It collected the
    dashboard page `app/views/test_a_firm.py` as a test. `pytest.ini` now
    limits it to `tests/`.
  - *Points in the working plan that needed a reading.* The working plan says 341 tests
    pass. That count needs Streamlit installed: without it 318 passed and two
    test files were skipped at the start of this work. The working plan says to
    delete the placeholder test, which was one of these tests. The accuracy
    dial's question ("the largest `s` at which AI alone or AI authority is
    best") has no answer in many cells, because even a perfect AI is not
    best there. They are reported as "never".
  - *What B2 changed.* A design in which the AI decides does come first with
    the better learning AI, in 5 of 18 settings (all K = 2) on both seeds, by
    at most 0.0005. As the working plan asks, the Overview page says so.
  - *Dashboard.* Two axis titles were cut off in narrow windows and intervals
    could show "-0.0". Both were found when the pages were opened in a browser,
    and are fixed.
  - *What failed in the fresh copy.* A new clone on Windows with the newest
    versions that `requirements.txt` allows (numpy 2.5) failed the same six
    tests as Linux, described next. With `requirements-lock.txt` they are
    exact. The rebuilt dashboard tables were equal to the committed ones.
  - *What failed on Linux.* The suite and the quick check were run in a Linux
    container before the workflow was pushed. Six tests failed. They compare
    runs with fingerprints recorded on Windows, for an AI that learns from
    the firm's own history. Such an AI often rates options almost equally,
    and the last digit then decides. The other fingerprints were identical on
    Linux and with four kinds of processor. The runs with own history differed
    by at most 0.16% in summed performance. These cases must now be exact with
    the recorded versions on Windows and within 0.5% elsewhere. In the results, own-history training is
    used only in robustness runs of the decision-rights experiment.
  - *Slow parallel runs on Linux.* The quick check took 51 minutes there
    instead of 1, because the limit of one thread per worker had no effect.
    Workers now start as new processes on every system
    (`src/simulation/workers.py`). On Windows this changes nothing.

- **25 December 2026, after the validation (commit `3bf6a9a`), before any
  code change or run for the thresholds.** Amendment 8 (section 17). It adds a setting to
  the existing designs, the bar `m`: how large a seen gain must be before
  anyone changes anything. It tests whether finding 1 is about a second look or
  about being harder to convince, and repeats findings 2, 3 and 4 with a bar.
  New seeds 12109 (choosing the bar), 12110 and 12111 (scoring). No design is
  added. Sections 3-6 and 10-16 are not changed. Points the working plan for the thresholds left
  open are settled in section 17: what the bar of the AI alone is measured
  against, that a proposal is not a change and so has no bar when an AI makes
  it, how X2's share is computed, what counts as "holds" for findings 2 to 4,
  and when all 800 settings are run.

- **25 December 2026, during the threshold work: a test that failed on GitHub Actions.**
  The run for commit `e45fb5b` failed in "simulation and models". That commit
  changed only text. The test was `test_penalty_fixed_at_one_reproduces_the_untuned_ai_exactly`
  in `tests/test_tuned_ai.py`, case `own_history`. Its AI learns from
  the firm's own history, the case described under "What failed on Linux"
  above, but it still demanded an exact match. It was missed in the validation
  because the result depends on the processor type: it is exact with
  OpenBLAS's SkylakeX code, as on the machine that made the records and in the
  container used then, and differs by 0.09% in summed level with its Haswell
  and Zen code. The own-history case now uses the same rule as the others
  (`tests/fingerprint.py`). That rule asked for an exact match on every Windows
  machine with the recorded numpy version, so it also failed on Windows with
  another processor type. It now checks the type too: exact on Windows with
  numpy 2.3 and SkylakeX code, within 0.5% elsewhere. The other three cases stay exact. No other test
  compares an own-history run with a record without this rule. No result
  changes.

- **25 December 2026, after the threshold runs.** Nothing in section 17 was
  changed after a run started. Run times on 8 workers: part 1 4 minutes, part 2
  19 minutes, part 3 135 minutes.
  - *Part 3 covers the first 200 of the 800 settings.* The timing before the
    run gave about 3 hours for 200 and 12.5 for all 800, over the limit of 6
    hours in 17.4. The run was faster than that, but all 800 would still have
    taken 9 hours.
  - *Outcome of the rules in 17.5 and 17.6.* X1 to X4 are supported in 12 of 12
    cells on both seeds. Finding 2 fails its rule with the simple rule and with
    the tuned bar (head office wins 88% and 92% of the conditions with several
    links, the limit is 95%). Finding 3 holds in every version. Finding 4 holds
    with the tuned bar and fails with the simple rule. With the tuned bar the
    lead of the joint decision above 0.10 is 0.4 points, so by the project's
    own limit of half a point it is too close to call, and the text says so.
  - *A faster human-AI run.* Before part 3 the code was changed so that runs
    that differ only in the bar share work (commit `d99eb38`). Eight stored
    tasks were repeated bit for bit.
  - *Files edited while part 3 ran.* The analysis script, the claims checks and
    the dashboard's code were edited during the run. None of them is used by
    the simulation, and every run finished with the code it started with.
  - *The edge of the grid.* The largest bar tried (2.5) was the best one in 34
    of the 160 choices for units searching alone in part 2 and in 4 for units
    that check twice. The units' tuned results could be slightly better with a
    wider grid, which would weaken finding 2 a little more. The grid was fixed
    in advance and not widened.
  - *Where the working plan did not fit.* (1) The prototype's column "Second look and
    tuned bar" does not come from the rule in the working plan, that each look must
    pass the bar. It fits a rule in which the average of the two looks must
    pass. The working plan's rule was run, and its gains are up to a point smaller
    than the prototype's. (2) The working plan says that the bar has no effect with
    noise 0. That is not true for the AI alone, whose bar is a multiple of its
    own error. (3) The 371 tests it names need Streamlit; without it two test
    files are skipped and 348 pass. (4) Its second prototype used other periods
    and other `rho` than part 2, so its counts cannot be compared one to one.
    (5) The same `m` is not equally strict in every design: the bar of a joint
    decision leaves out the AI's error, and that of the AI alone uses the error
    of one rating. (6) What the working plan says about the literature was not checked
    in this work.

- **25 December 2026, after the threshold work (commit `3d45ca8`), before any
  code change or run for the threshold checks.** Amendment 9 (section 18). Two exploratory
  checks left open by the threshold runs: a wider grid of bars for the units, and the
  eight country profiles with a bar. New seeds 13109 (choosing the bar), 13110
  and 13111 (scoring). No design is added. Sections 3-6 and 10-17 are not
  changed. Points left open by the working plan are settled in section 18: when
  a country result counts as changed, what "most of them" means, and that the
  stability check uses one multiple `m` per profile, K, design and `r`.
- **25 December 2026, a correction to Amendment 9, before any run of the threshold checks.** The
  first version (commit `2223a1d`) used only the first 50 of the 100
  calibration draws in the stability check, to stay within 3 hours. It now uses
  all 100, the sample of the validation, and the time limit is lifted for this part.
  Until then only timings on seed 77 and unit tests had been run.
- **25 December 2026, literature: what was read before the results were written.** Fifteen
  supplied papers were read in full, five of them after the runs of Amendment 9
  had started, and others in full, in part or as abstracts
  (`reports/literature_check.md`). Where the working plan's notes on them did
  not fit or left something out:
  - The papers were not in a folder of their own. No January 2005 draft was
    found.
  - The working plan expected no published work on thresholds yet. The core of
    finding 1 turned out to be known: Rasmusen (1992) for a single choice, and
    Baumann and Martignoni (2011) on an NK landscape.
  - Csaszar (2012) also found about the same total error in all structures.
    That is a limit of it as support for finding 1.
  - Knudsen and Levinthal (2007) also ran judges with a bias toward the status
    quo and call the results similar, without details.
  - In Siggelkow and Rivkin (2005), units that propose while head office picks
    do poorly in changing, complex conditions. Here that design wins most
    often. The report discusses both.
  - Albert (2025): the notes fit. Added: his firms also see their own current
    performance with noise, which matters for how large a bar should be.
  - Levinthal and Schliesmann (2025): the notes fit. Added: they warn that a
    firm which averages all its experience stops reacting. The memory of
    Amendment 10 is of that kind.
  - Siggelkow and Levinthal (2003): the notes fit for some links between units.
    Added: when every decision is linked to all others, permanent central and
    permanent separate forms end about level, and after a small shock dividing
    and joining hurts.
  - Siggelkow and Rivkin (2006): the notes fit. Added: when links stay inside
    units, more search by the units helps.
  - Csaszar and Eggers (2013): the notes fit. Added: a plain average can do
    worse than asking the better judge.
- **25 December 2026, threshold checks: a benchmark added after a prototype.**
  `src/checks/published_model.py` rebuilds the setting of Knudsen and Levinthal
  (2007) from the text of the paper. It is not a registered test: a prototype
  with the same settings had been seen, and only the seed (13009) is new. The
  pattern of their Figure 8 is repeated. The levels differ by 0.04 on average
  and by up to 0.07, and are mostly higher here. The reason is not known. No
  setting was changed to make them fit.
- **25 December 2026, threshold checks, check 1 (18.2).** Run time 4 minutes. No count of
  finding 2 changed with the wider grid, on either seed, so by the rule of 18.2
  the README and the dashboard keep the grid of 17.2. The largest bar (4) is
  chosen in 1 of 160 choices for units that look once and in none for units
  that check twice.
- **25 December 2026, threshold checks, check 2 (18.3).** Part a took 19 minutes.
  With the tuned bar 13 of the 24 country results change at `r` = 0 and 16 at
  `r` = 0.8 (simple rule: 21 and 20). Both are above 12, so the rule fixed in
  18.3 applies: the country section says that the results depend on how firms
  decide and names no best design for any country. The tables and sentences
  that named one were taken out of section 6 of the memo, the README and the
  dashboard, and the dashboard's tables no longer hold results per country.
  Section 5 of the memo and notebooks 06 and 07 keep them as the record
  of earlier tests, with a note. The figures `country_results.png` and
  `sensitivity.png` are no longer shown in the memo. Part b
  took 5 hours 34 minutes for all 100 draws. Stable / leaning / open, for the
  ten designs: simple rule 15 / 5 / 4 at both `r`; tuned bar 7 / 6 / 11 at `r` = 0
  and 11 / 6 / 7 at `r` = 0.8 (without a bar: 6 / 11 / 7 and 1 / 9 / 14). A design
  in which the AI decides won no draw.
- **25 December 2026, after the runs of Amendment 9, before any run with memory.**
  Amendment 10 (section 19): finding 1 for a head office that remembers its
  looks. New seeds 13209 (choosing the bar), 13210 and 13211 (scoring). No
  design is added. Settled there because the working plan left it open: `CR`
  can also be a learner; the bar is applied to the option with the best rating;
  the exact performance of a position is not kept after leaving it; the bar
  tuned on periods 21 to 60 is also used for periods 1 to 20.
- **25 December 2026, memory, results of Amendment 10.** Run time 14 minutes,
  nothing made smaller. Y1 supported in 12 of 12 cells on both seeds, Y2 on
  both seeds. By the rules of 19.5: (1) finding 1 holds for both kinds of firm
  and gives both sizes; (2) sentences that compare the bar with a second look
  now name the kind of firm; (3) on average the tuned bar costs nothing in
  periods 1 to 20, at either noise level and for either kind of firm, but it
  does in one cell without turbulence, which the memo names; (4) a learner that
  underestimates the noise is often best at `sigma` 0.05 and 0.10 and in 5 of 12
  cells at 0.15. Added to finding 1 although no rule asked for it: how little
  the bar gives when head office remembers and studies all 12 options.
- **25 December 2026, wording.** The project's texts now speak to any
  reader. Private planning files are no longer tracked. In this plan and log
  they are called the working plan. No decision, date or result was changed.
- **25 December 2026, literature: two more papers read in full,** after all runs.
  No result or rule was changed. Notes in `reports/literature_check.md`.
  - Athey, Bryan and Gans (2020), in the working paper version of 10 January
    2020, not the published one. Decision rights can keep a person's effort up.
    Effort is fixed in this model, which is now named as a limit. Added: a
    better AI lowers the person's effort whoever decides, and a person whose
    goals differ enough from the firm's should not decide.
  - Carson and colleagues (2022). An earlier note, made from the abstract, listed
    it among the results that ask for a looser bar. That was wrong. The study is
    about avoiding risky projects, not about noisy evidence. It is now set aside
    and not used in the paper.
- **25 December 2026, the paper and its summary,** written after all
  runs. No simulation was run and no verdict was changed. `research_memo.md` is
  now `technical_report.md`. Entries above keep the old name.
  - One new calculation, exploratory and without intervals, from the saved
    averages of `thresholds.csv`: how much of the benefit of screening a bar
    alone gives. At noise 0.10 with several links to other units, "units
    propose, head office picks" adds 13.5 points to units alone, a suitable bar
    for the units adds 9.9, and both together 16.4 [16.3 on the second seed].
    The working plan named this question, but no test of it had been planned.
  - The order of bar and second look turns around with memory. At noise 0.10
    the lead of the bar is 0.4 [0.3] points, below the cutoff of half a point.
    It is clear only at noise 0.15 (2.5 points). The paper says so. With memory
    the two looks are averaged, without memory each must pass, so the
    comparison differs in two ways.
  - Two draft sentences for the short findings were corrected. "Units
    propose, head office picks" and head office lead units alone with
    *several* links to other units, not with one (units 37 of 64). A bar does
    not work "without the extra look": both use the same attention. And the
    bar helps less with memory at noise 0.05 and 0.10, but not at 0.15.
  - The paper uses the word "threshold" for what the plan, the technical
    report and the dashboard call the bar.
  - The original papers on NK landscapes were not read for this project, so
    the paper cites later work that uses them.
- **25 December 2026, README and dashboard shortened.** No simulation
  was run and no result was changed.
  - The README, the summary and the first page of the dashboard give each
    finding in at most 45 words. The full wording is in section 8 of the
    technical report and behind a fold on the first page. The README's
    longer text moved to that section, its list of folders to `REPRODUCE.md`.
  - In the full wording of finding 1, "without the extra look" became "with the
    same attention". A second look is paid from the same number of looks, so
    the bar saves none.
  - All pictures of the dashboard pages were taken again, except
    `readme_fresh_check.png`, which the README no longer uses. The older ones
    showed texts from before the last checks.

## 9. Link to the calibration (`src/data/calibration.py`)

The four varied hybrid parameters are meant to come from four calibration
outputs, one per institutional channel. This was checked against the current
`Magnitudes` and `data/processed/calibrated_parameters.csv`. `calibration.py`
is not changed here. The mismatches are listed for the country runs.

| Hybrid parameter (unit) | Dial range u = 0 → 1 | Calibration output (sub-index) | Calibration unit | Calibration range low → high | Eight countries | Match? |
|---|---|---|---|---|---|---|
| `sigma_h`: sd of the human's evaluation noise (raw F) | 0.02 → 0.12 | `noise_sd` (infrastructure) | sd of evaluation noise on observed fitness (raw F) | 0.01 → 0.10 | 0.029 (GHA) – 0.092 (NGA) | Unit matches. Range differs. Scope differs (M1) |
| B, `budget`: human evaluations per period (count) | 6 → 2 | `search_budget` (finance) | candidate moves evaluated per period (count) | 4 → 1 | 1 (ETH) – 3 (KEN, ZAF) | Unit matches. Range differs. Breaks at B = 1 (M2) |
| `n_train`: AI training configurations per training (count) | 800 → 100 | `ai_info_quality` (digital) | share of the landscape signal the AI sees, in [0, 1] | 0.9 → 0.4 | 0.40 (ETH) – 0.90 (ZAF) | No. Different unit and meaning, no transform defined (M3) |
| `turb`: per-period probability that one decision's table (1/12 of the landscape) is redrawn | 0 → 0.3 | `reshuffle_rate` × `reshuffle_share` (turbulence) | per-period probability of a re-shuffle that redraws 20% of contributions | 0.002 → 0.02, share 0.2 | 0.002 (RWA) – 0.0195 (NGA) | No. Different event definition and a much lower rate (M4) |
| `train_noise` 0.02, `ridge_penalty` 1, `ai_radius` 3, `retrain_every` 20, `flag` 0.10, `ai_vote_weight` 0.5 | fixed | none | — | — | — | Structural choices, not calibrated (M5) |
| none | — | `feedback_delay`, `power_shock_rate`, `move_cost`, `payoff_delay`, `human_local_weight` | — | — | — | Not used by the hybrid layer (M6) |

**Mismatches**

- **M1, noise.** The units agree: both are sd on raw F. The ranges do not. The
  dial runs 0.02-0.12 and the calibration 0.01-0.10. Every country lies inside
  the dial's range, at dial positions 0.09 (GHA) to 0.72 (NGA).

  The scope also differs:

  - In the calibration, noise distorts all performance feedback. In the hybrid
    model the firm knows its current F exactly, and only the human's
    evaluation of alternatives is noisy.
  - The AI's label noise is fixed at 0.02. It does not rise with the
    infrastructure constraint, although poor infrastructure would plausibly
    degrade the AI's data too.

- **M2, search budget.** Both measure options evaluated per period, so the
  units agree. Ranges differ: the dial runs 6 → 2, the calibration 4 → 1. On
  the dial's scale, every calibrated country sits at or beyond its most
  constrained end: KEN and ZAF at B = 3 (u = 0.75), five countries at B = 2
  (u = 1), and ETH at B = 1, below the dial's range.

  B = 1 is a breaking case for the design table:

  - Advisory leaves the human no own option when the AI proposes (B − 1 = 0),
    so it becomes contestation with a single look.
  - Voting becomes an average of the two agents' views of the AI's proposal.

  The code allows B = 1 and the budget test covers it, but results at B = 1 do
  not test the designs as described. There is also a conceptual gap. The
  calibration ties the budget to finance (money for experiments), while the
  hybrid model reads B as the manager's attention.

- **M3, AI information quality.** `ai_info_quality` is a share in [0, 1] of
  "the landscape signal the AI sees". `n_train` is a count of training
  configurations. Nothing in `calibration.py` connects them.

  For reference, the linear map that sends the calibration's endpoints to the
  dial's (0.9 → 800, 0.4 → 100) would give ETH 100, NGA 242, RWA 277,
  TZA 308, SEN 456, KEN 489, GHA 575 and ZAF 800. That map is one option among
  several, not a decision. Others are `n_train` proportional to quality, or
  quality as label noise. The country runs have to choose one and state it.

- **M4, turbulence.**
  - *Event definitions differ.* Here a turbulence event redraws one decision's
    whole contribution table, 1/12 of the landscape. The calibration's
    re-shuffle redraws a share of 0.2 of "fitness contributions", and it does
    not say whether that means decisions or table entries.
  - *Expected change per period.* In decision-table equivalents, the
    calibration implies 12 × rate × 0.2 = 2.4 × rate. That is 0.005 (RWA) to
    0.047 (NGA) tables per period, against the dial's 0 to 0.3. Every country
    therefore sits at dial positions 0.02 to 0.16, at the stable end. The
    dial's upper half is far harsher than anything the calibration produces.
  - *Horizon.* The calibration's comment assumes a 200-period run; this model
    uses T = 60.

- **M5.** The fixed settings have no counterpart in the calibration. These are
  retraining frequency, AI search radius, flag threshold and label noise.
  Retraining frequency is plausibly linked to digital capacity. The country runs should
  decide whether to link it or keep it structural.

- **M6.** Five calibration outputs have no role in the hybrid layer:
  `feedback_delay`, `power_shock_rate`, `move_cost`, `payoff_delay` and
  `human_local_weight`. This is acceptable for the decision-rights runs, which are about the
  mechanism. A calibrated country run, however, would silently drop them.

- **M7, the dial itself.** The calibration protocol says no single composite
  drives the simulation. The dial is such a composite. The countries also show
  that real profiles do not lie on it: they combine low turbulence (dial
  positions 0.02-0.16) with tight budgets (0.75 to beyond 1) and middling
  noise. This is why P6 uses set L, P7's mechanism check uses map MA, and the
  dial results are framed as one diagonal in section 6.

## 10. Amendment 1 (22 December 2026)

*Written and committed before any decision-rights run on seed 8008 or 8009. The
registered tests for P4-P7 (sections 3-6) are unchanged. Code for everything
below is in `src/simulation/hybrid_coupling.py` and
`src/simulation/decision_rights_experiments.py`. Before this amendment, the code was
only timed on throwaway seeds, and the cells of the first human-AI check were re-run on seed 7007
to confirm they reproduce exactly.*

### 10.1 Two control designs

Both controls follow the advisory rule with the same attention budget B. The
manager evaluates B − 1 own single flips plus the adviser's proposal and
adopts the best noisy evaluation if it beats current F. Only the adviser
changes.

| Control | The adviser proposes | What it isolates |
|---|---|---|
| Random adviser (`random_advisory`) | A configuration drawn uniformly from the moves of 1 to 3 flips (the AI's radius, 298 options), every period | Breadth: the value of seeing any distant option |
| Short-range AI adviser (`short_ai_advisory`) | The same trained AI's best-rated single flip, if rated above the current configuration | Information without breadth |

- The random adviser never consults the learned model. Its draws come from
  a fourth random stream per firm. Adding that stream leaves the
  streams of the first human-AI check unchanged, so the six registered designs give exactly what they
  gave before.
- The random adviser's radius follows `ai_radius`, so in the radius
  robustness runs it keeps matching the AI's reach.
- The controls run in every condition but never enter the registered tests.
  "Best hybrid", the P4-P7 comparisons and the decision-rights map use the
  six registered designs only.

**The split.** In each cell, with paired 95% t intervals across landscapes:

- *Breadth effect* = random adviser − human only.
- *Information effect* = AI adviser − random adviser.
- Also reported: *reach effect* = AI adviser − short-range AI adviser.

**Conditions.** K ∈ {2, 4, 6, 8} × u ∈ {0, 0.25, 0.5, 0.75, 1} on the dial
(20 cells of set D). Seed 8008, replicated on 8009.

**What the prototype suggested, and how each claim is checked.** These are
checks of patterns already seen, not new hypotheses.

- *C1, information drives the gain at low to moderate K.* At K = 2 and 4, the
  information effect exceeds the breadth effect (the paired CI of
  information − breadth is above zero) in at least 8 of the 10 cells.
- *C2, breadth alone suffices at high K in good conditions.* At K = 8,
  u = 0, the breadth effect's CI is above zero and the information effect's
  CI includes zero or lies below it.
- *C3, AI advice is worse than a random suggestion at high K in poor
  conditions.* At K = 6 and at K = 8, u = 1, the information effect's CI is
  below zero.

Each check is called confirmed only if it holds on both seeds.

### 10.2 Country-range check (exploratory)

The calibrated countries sit mostly outside the dial: calm environments,
very small search budgets (section 9). Set **LC** is a second set of 40
mixed settings over that region.

- Drawn with `scipy.stats.qmc.LatinHypercube(d=4, seed=8108)`, in the column
  order (`sigma_h`, B, `turb`, `n_train`).
- `sigma_h` = 0.03 + 0.06x, `turb` = 0.05x and `n_train` = round(100 + 700x).
- B = 1 + floor(4x), so each of B = 1, 2, 3, 4 gets an equal share.
- K ∈ {2, 4, 6}.
- *Reported:*
  - the P6 measure (each landscape's mean level over the 40 settings);
  - the winning design and whether it can be told apart from the runner-up
    (the paired CI of winner − runner-up excludes zero);
  - the share of settings each design wins;
  - the same with B = 1 excluded, because B = 1 breaks the advisory design
    (M2).
- Both seeds.

### 10.3 Labels

- **Confirmatory:** the tests of P4-P7 in sections 3-6, as registered.
- **Specified after a prototype, tested on new seeds:** the two controls and
  checks C1-C3 (10.1). The prototype table is in the working plan for the decision-rights runs.
- **Exploratory:** everything else, including the decision-rights map,
  set LC, the extra one-factor sweep (10.4) and robustness (10.5).

### 10.4 Analyses fixed now that sections 2-7 did not spell out

- **Decision-rights map.** On map MA (`sigma_h` × `n_train`, K = 2, 4, 6),
  each cell records the winning design among the six by mean `level`. It
  also records whether the winner can be told apart from the runner-up: the
  paired 95% t interval of winner − runner-up excludes zero. The CI does not
  include the choice of winner, so "told apart" is slightly generous.
- **Extra one-factor sweep (set OB).** This is a second base case at K = 4,
  with `sigma_h` 0.05, `n_train` 400, `turb` 0.1 and B 4. Each parameter is
  moved alone over the O levels of section 2. Set O, from the dial midpoint,
  is run unchanged and is the one used for P5 and P7's mechanism check.
- **Replication.** Every verdict is computed on 8008 as registered. The 8009
  verdict is reported next to it. Where the two differ, the text says so and
  the proposition is described as "not replicated". The 8008 verdict is not
  overruled.
- **Storage.** Per-firm `level` for every set and seed is saved in
  `outputs/decision_rights/`, so figures and tables can be redrawn without rerunning.
  A summary table, `reports/tables/decision_rights.csv`, is committed.

### 10.5 Robustness, widened

Section 7 listed the changes and said each repeats sets D and O. D and O
alone cannot recompute P4, which uses two MB cells, or P6, which uses set L.
Each robustness run therefore repeats:

- D at K ∈ {2, 4, 6}, plus the five split cells at K = 8;
- O at K ∈ {2, 4, 6};
- the two P4 cells of MB (`turb` 0 and 0.3, at `n_train` 800, `sigma_h` 0.07,
  B 4) at K ∈ {2, 4, 6};
- L at K ∈ {2, 4, 6}.

Robustness uses seed 8008 only. Each change is made on its own, with
everything else at the main values.

| Change | Values run (registered values in bold) | Main value |
|---|---|---|
| Interdependence structure | **block (3 blocks)** | random |
| Retraining interval | 5, **10, 40, never (60)** | 20 |
| Flag threshold | **0.02, 0.05, 0.20** | 0.10 |
| AI radius | **1, 2**, 4 | 3 |
| AI features | main, pairwise and three-way interactions (78 + 220 = 298 terms) | main and pairwise (78) |
| Training data | **the firm's own history** (rule below) | random draws |
| Horizon | T = 120, measured over periods 21-120, retraining every 20 | T = 60 |

- **Flag runs.** The flag changes only the authority design. A design run
  alone gives exactly what it gives in a joint run, and a test checks this.
  So for the flag values only authority is re-run, and it is compared with
  the main run's other designs.
- **Own-history training, fixed now as section 7 required.**
  - The first training (t = 0) uses `n_train` random configurations, as in
    the main specification: the firm starts with a model built elsewhere.
  - Every retraining uses only the firm's own history. That history is the
    configuration occupied in each period 0..t, one observation per period
    with duplicates kept, labelled with the raw F realized in that period
    plus Normal(0, 0.02) noise. The window is cumulative.
  - Each design therefore has its own AI after the first retraining,
    trained on its own trajectory.
- The stronger AI and T = 120 answer two objections a reader may raise:
  that the result holds only because the AI is simple, or only because the
  horizon is short.
- The verdicts on P4-P7 and the C1-C3 checks are recomputed under each change
  and reported next to the main ones.

## 11. Amendment 2 (22 December 2026): the AI's ridge penalty

*Written and committed after the first decision-rights runs on seeds 8008 and 8009
(commit `2c9beff`), and before the code change and any run on seeds 8010
or 8011. Sections 3-6, the controls of 10.1 and checks C1-C3 are not
changed. Where this section and section 2 differ, this section applies.*

### 11.1 What was wrong

Section 2 fixed the AI's ridge penalty at 1. The error was in the
specification, not the code: the code did what section 2 said.

- The AI has 78 slopes (12 main effects and 66 pairwise products), or 298
  in the three-way robustness variant.
- With a penalty of 1 and a training set close to the number of slopes,
  the ridge fit nearly interpolates its noisy, misspecified labels. Its
  ratings of configurations it has not seen then become erratic. This is
  the known peak in out-of-sample error when the number of observations is
  close to the number of parameters ("double descent").
- The poor end of the `n_train` range (100) sits on that peak for the
  pairwise AI. For the three-way AI, 275 sits on it.
- The first decision-rights runs therefore attributed part of the AI's weakness under poor
  conditions to the conditions. Part of it came from an AI that no firm
  would run untuned.

### 11.2 How it was found

A learner that works should not get worse with more data. In the first
decision-rights results (seed 8008, robustness run `ai_order3`), the three-way AI at K = 6
does better with fewer training configurations:

| Cells (K = 6, AI only, mean `level`) | `n_train` 100 | `n_train` 275 |
|---|---|---|
| Set D: u = 1 against u = 0.75 | 0.753 | 0.676 |
| Set O: only `n_train` moves, the rest at the midpoint | 0.772 | 0.678 |

### 11.3 Evidence from prediction error

Out-of-sample error of a freshly trained AI on its own landscape, divided
by the standard deviation of F over the landscape. A value of 1.00 means no
better than predicting the average. 40 landscapes per cell, computed after
the first decision-rights runs with code outside the repo. "Tuned" uses the rule of 11.4.

| K, `n_train` | Pairwise, penalty 1 | Pairwise, tuned | Three-way, penalty 1 | Three-way, tuned |
|---|---|---|---|---|
| 4, 100 | 1.48 | 0.91 | 0.93 | 0.92 |
| 4, 275 | 0.87 | 0.81 | 1.31 | 0.76 |
| 4, 800 | 0.76 | 0.75 | 0.60 | 0.56 |
| 6, 100 | 1.81 | 0.99 | 1.07 | 0.98 |
| 6, 275 | 1.06 | 0.96 | 1.94 | 0.92 |
| 6, 800 | 0.93 | 0.92 | 0.93 | 0.83 |
| 8, 100 | 1.93 | 1.01 | 1.17 | 1.01 |

With penalty 1, the AI is worse than predicting the average in several
cells, and its error rises with more data in others (three-way, 100 → 275).
Tuned, neither happens. The redrawn `reports/figures/ai_prediction_error.png`
and the new tests (11.7) reproduce this check with the repo's code.

### 11.4 The fix

- At every training, the ridge penalty is chosen from
  {0.3, 1, 3, 10, 30, 100, 300, 1000, 3000} by leave-one-out
  cross-validation.
- Only that training's data are used: the configurations and noisy labels
  the AI is trained on. Nothing about the true landscape, the design or the
  outcome enters the choice.
- The leave-one-out residuals are computed in closed form: e_i / (1 − h_ii),
  where e_i is the in-sample residual and h_ii the leverage. The intercept
  is not penalized, and its share 1/n is included in the leverage:
  h_ii = 1/n + x̃_i′(X̃′X̃ + λI)⁻¹x̃_i, with X̃ the centred features.
- The penalty with the smallest mean squared leave-one-out residual is
  used. A tie goes to the smaller penalty.
- The rule is chosen separately for each firm and each training, and
  applies to every AI variant: pairwise, three-way and own-history. In the
  own-history variant it is applied to the firm's own history as section
  10.5 defines it, duplicates included. Duplicates make the leave-one-out
  error optimistic there, because a left-out configuration usually stays in
  the sample through its copies. The rule is applied as stated anyway, and
  this is noted with that variant's results.
- Everything else stays as it is: features, label noise 0.02, radius,
  retraining, flag, voting weight, the designs and the condition sets.

The rule was chosen on prediction error, the standard way to tune a ridge
model. It was not chosen on design outcomes.

### 11.5 Disclosure: a prototype of the outcomes was also seen

Before this amendment, a small prototype with the tuned AI was run
(80 landscapes, 20 starts, simpler code than the repo's). Its outcomes were
seen. Mean `level`:

| K, u | Human | AI | Advisory | Authority | Contestation | Voting | Random adviser |
|---|---|---|---|---|---|---|---|
| 2, 0.5 | 0.854 | 0.916 | 0.915 | 0.917 | 0.922 | 0.926 | 0.852 |
| 2, 1 | 0.773 | 0.851 | 0.853 | 0.852 | 0.856 | 0.859 | 0.775 |
| 4, 0 | 0.932 | 0.862 | 0.957 | 0.870 | 0.898 | 0.943 | 0.939 |
| 4, 0.5 | 0.840 | 0.822 | 0.871 | 0.827 | 0.850 | 0.871 | 0.839 |
| 4, 0.75 | 0.793 | 0.806 | 0.837 | 0.811 | 0.827 | 0.838 | 0.791 |
| 4, 1 | 0.754 | 0.767 | 0.800 | 0.774 | 0.791 | 0.798 | 0.755 |
| 6, 0 | 0.908 | 0.764 | 0.931 | 0.807 | 0.843 | 0.931 | 0.919 |
| 6, 0.5 | 0.832 | 0.731 | 0.850 | 0.758 | 0.793 | 0.845 | 0.830 |
| 6, 1 | 0.747 | 0.709 | 0.768 | 0.723 | 0.744 | 0.764 | 0.748 |
| 8, 0 | 0.883 | 0.715 | 0.900 | 0.781 | 0.805 | 0.902 | 0.899 |
| 8, 1 | 0.747 | 0.683 | 0.755 | 0.700 | 0.728 | 0.753 | 0.746 |

It suggests that C3 (AI advice worse than a random suggestion) and most of
P7's fall at K = 4 disappear, and that voting comes level with advisory in
many cells at K = 4 to 8, which may move P6. These are expectations only.
The prototype is a check on the new code, not a target. The rerun is
reported whatever it shows.

### 11.6 Seeds

- New master seeds: **8010** (main) and **8011** (replication). Neither was
  used by any earlier run or by the prototype.
- The Latin-hypercube seeds of sets L (8008) and LC (8108) are part of how
  those condition sets are defined, so they stay. The conditions are the
  same; the landscapes, starts and random streams are new.
- Bootstraps stay seeded with the run's master seed, now 8010 or 8011.
- Robustness runs use seed 8010.

### 11.7 What stays word for word, and what is added

- **Unchanged:** the registered tests for P4-P7 (sections 3-6, with the
  details in the deviations log), the two controls and the breadth and
  information split (10.1), checks C1-C3 and their two-seed rule, the
  country-range check (10.2), the labels (10.3), the analyses of 10.4 and
  the robustness list of 10.5.
- **Added robustness variant, "untuned AI":** the penalty fixed at 1 as in
  section 2, everything else at the new main values, seed 8010, the same
  conditions as the other robustness runs.
- **Tests written before the rerun:**
  1. The closed-form leave-one-out residuals match a brute-force refit on a
     small case.
  2. The penalty is chosen from the training data only: two landscapes
     that agree on the training configurations give the same penalty and
     the same AI.
  3. Average prediction error does not rise with `n_train`, for the
     pairwise and three-way AI at K = 2, 4, 6 and 8, within simulation
     error. This is the test that would have caught the problem.
  4. With the penalty fixed at 1, the code reproduces the earlier
     simulation paths exactly.
- **Order of work:** the main sets on both seeds are run and checked
  first, then the robustness runs.

### 11.8 Status of the first decision-rights results

- The corrected runs (seeds 8010 and 8011) replace the first verdicts.
- The first runs (seeds 8008 and 8009) stay in the repo as the robustness
  variant "untuned AI". Their summary table is kept as
  `reports/tables/decision_rights_untuned_ai.csv`. The earlier verdicts in the
  memo and the proposition document are kept and marked "superseded by
  Amendment 2", not deleted.

### 11.9 Reporting rules for the rerun

These were chosen after seeing the first decision-rights results, and are stated as such
where they are used.

- A lead of less than 0.005 in mean `level` is called small in the text and
  in the decision-rights map's caption, even when its CI excludes zero.
  Statistically clear and practically meaningful are reported separately.
- A finding is not called "not robust" without its size: the text says in
  how many robustness variants it holds, and by how much it fails in the
  others.

## 12. Amendment 3 (23 December 2026): option supply, the repaired calibration, the eight countries

*Written and committed after the corrected decision-rights runs (commit `4e1ae39`)
and before any code change or run for option supply and countries. Sections 3-6, 10 and 11 are not changed.
Where this section and section 9 differ, this section applies. The
reporting rules of 11.9 carry over: a lead below 0.005 in mean `level` is
called small even when its CI excludes zero, statistically clear and
practically meaningful are reported separately, and failed predictions are
reported as plainly as supported ones.*

### 12.1 Seeds, sample and pairing

- New master seeds: **9009** (main) and **9010** (replication). No earlier
  run and no prototype used them.
- Landscapes, starts and firm streams come from
  `_cell_seed(seed, 2, structure, K)` as in the first and corrected decision-rights runs, so every
  condition here with the same seed and K shares them, across Parts A, C and D.
- Parts A and C: 200 landscapes × 20 starts per condition. Part D: the first
  100 of the same 200 landscapes (the seed sequence numbers its children, so
  these are identical to the first 100 of Part C on seed 9009), 20 starts.
- Per-firm results are saved in `outputs/supply_and_countries/<seed>/` (not committed);
  the summary tables `reports/tables/country_profiles.csv` and
  `reports/tables/country_sensitivity.csv` are committed.

### 12.2 Part A: who supplies the options

**Question.** The corrected decision-rights runs found that when decisions interact, contestation (the
manager only approves or rejects the AI's single proposal) does much worse
than advisory. Two explanations are separated: (1) the manager must bring
their own options, or (2) the firm needs a steady supply of options to
judge, whoever supplies them; in contestation the supply stops whenever the
AI's model rates nothing above the current configuration.

**Three new designs.** The attention budget `B` is as before. The human
evaluates every option shown with one look (true F plus fresh noise
`sigma_h`, the same noise draws the other designs use) and adopts the best
noisy evaluation if it beats current F (with a move cost, 12.3: the best
noisy evaluation minus cost, if that exceeds current F). The human brings
no options of their own.

| Design (code name) | Options the human judges |
|---|---|
| Shortlist, stops (`shortlist_stops`) | The AI's `B` highest-rated configurations within `ai_radius` (3) flips, keeping only those it rates above the current configuration. If none, nothing is shown and the firm stays. Looks spent = options shown (0 to `B`) |
| Shortlist, always on (`shortlist_always`) | The AI's `B` highest-rated configurations within `ai_radius` flips, whatever their rating relative to the current one. Always `B` looks |
| Ranked single changes, always on (`ranked_single`) | The `B` single flips the AI rates highest. Always `B` looks |

- "Highest-rated" uses the AI's rating minus the move cost of reaching the
  option (12.3); with cost 0 it is the rating alone. Ties go to the move with
  fewer flips, then to the lower bit mask, as in the AI's existing proposal
  rule. The `B` options are distinct by construction.
- The new designs never enter the registered tests of sections 3-6 or the
  "best design" of the decision-rights map.

**New measure: the AI's silent share.** For every design that uses AI
proposals (AI only, advisory, authority, contestation, voting, the
short-range AI adviser, shortlist stops), the share of periods 21-60 in
which the AI offers nothing: its best-rated option is not rated above the
current configuration (net of cost). For the two always-on designs it is 0
by construction and is reported as such.

**Conditions.**
- The 20 split cells of set D: K ∈ {2, 4, 6, 8} × u ∈ {0, 0.25, 0.5, 0.75, 1}.
- Set L (40 mixed settings, section 2 and the deviations log) at K ∈ {2, 4, 6}.
- All 11 designs (the six registered, the two controls, the three new
  ones), move cost 0, label noise 0.02, every other setting as in the corrected decision-rights runs.
- Both seeds. Then two variants on seed 9009 only, with the same conditions
  and designs: the three-way AI (`ai_order` 3) and retraining every 5
  periods, the variant where the corrected decision-rights runs found contestation strongest.

**Predictions (specified after a prototype, 12.7; tested on new seeds).**
All differences are paired across the 200 landscapes with 95% t intervals.

- **S1. Always-on beats stops, for the shortlist, at K = 4 and 6.** At each
  K ∈ {4, 6}, count the dial cells (of five) in which
  `shortlist_always − shortlist_stops` has a CI above zero. S1 holds at a K
  if the count is at least 3. *Supported* if it holds at both K; *partly
  supported* if at one; *counts against* if at either K the reverse
  difference has a CI above zero in at least 3 cells; otherwise *not
  supported*.
- **S2. At K = 4, advisory and the better always-on design differ by less
  than 0.010 on average over the dial.** For each landscape, average each
  design's `level` over the five dial cells at K = 4. The better always-on
  design is the one with the higher mean of that average. *Supported* if the
  CI of advisory minus it lies entirely inside (−0.010, +0.010); *fails* if
  the CI lies entirely outside that band; otherwise *not distinguished*.
- **S3. At K = 6 with u = 0 or 0.25, advisory beats both always-on
  designs.** Four differences: advisory minus each always-on design in each
  of the two cells. *Supported* if all four CIs are above zero; *counts
  against* if an always-on design beats advisory with a CI above zero in
  either cell; otherwise *not supported*. Leads below 0.005 are reported as
  small.

**Descriptive measures, not tests.**
- *Supply share* per cell: (better always-on − contestation) ÷
  (advisory − contestation), the share of advisory's lead over
  contestation that a steady AI supply recovers without the manager's own
  options. Computed only where advisory − contestation ≥ 0.005.
- *Stops versus contestation*: `shortlist_stops − human_contestation`, the
  value of judging several AI options instead of one, while supply still
  stops.
- On set L: each design's average over the 40 settings at each K, with
  advisory minus each always-on design.

**How the result is worded (README and memo).** The text says "managers
must bring their own ideas" only if S3 is supported **and** on set L
advisory beats the better always-on design with a CI above zero and a lead
of at least 0.005, at K = 4 and at K = 6 (at K = 6 only, the claim is
restricted to K = 6). Otherwise the sign-off result is stated as what the
designs show about option supply.

### 12.3 Part B: the calibration repaired

**Principle: one institutional channel, one mechanism in the model.** Each
sub-index drives exactly one parameter of the human-AI model. Every map is
monotonic, `parameter = low + (high − low) · g(x)` with `x` the sub-index in
[0, 1] and `g(x) = x` (linear) unless stated (Part D). Integer parameters
are rounded with Python's `round` (non-decreasing in its argument, so the
maps stay monotonic).

| Sub-index | Parameter | Least → most constrained | Settles |
|---|---|---|---|
| Infrastructure | `sigma_h` **and** the AI's label noise `train_noise`, set equal | sd 0.01 → 0.10 | M1 |
| Finance | `budget` B | 6 → 2 (was 4 → 1) | M2 |
| Digital | `n_train` | 800 → 100 (replaces `ai_info_quality`) | M3 |
| Institutional friction | `move_cost` c, per changed decision | 0.002 → 0.02 | M6 |
| Turbulence | `turb`, per-period probability that one decision's table is redrawn | 0.005 → 0.05 | M4 |

- *M1, noise.* Poor infrastructure degrades performance data, whoever reads
  it: the manager's evaluation of alternatives and the AI's training labels
  get the same sd. The firm still knows the F of its current configuration
  from operating (unchanged).
- *M2, budget.* With 6 → 2 no country falls to B = 1, where advisory and
  voting lose their meaning (section 9), and the countries spread out more.
  B is read as the manager's attention, financed by the firm's slack; the
  finance sub-index is its proxy.
- *M3, AI data.* The digital sub-index sets the number of configurations the
  AI is trained on. `ai_info_quality` had no counterpart in the model.
- *M4, turbulence.* 0.005 → 0.05 table redraws per period is the old
  calibration's expected change (2.4 × rate, 0.0048 → 0.048) stated in the
  model's own event. The dial's 0 → 0.3 is not used for countries.
- *M5.* Retraining interval (20), radius (3), flag (0.10) and voting
  weight (0.5) stay structural and are not calibrated: digital capacity
  already acts through `n_train`, and a second digital mechanism would break
  the principle.
- *M7.* Countries are run on their own profiles, not placed on the dial. The
  dial is used only in Part A, as in the corrected decision-rights runs.

**Move cost (new in the human-AI model).** Changing one decision costs `c`,
paid once, in the period of the change; a move of `h` flips costs `h·c`.

- Whoever decides counts the cost. An option is adopted only if its
  estimated gain exceeds its cost:
  - human-decided designs (human only, advisory, the controls, contestation,
    the three new designs): adopt the option with the largest noisy
    evaluation minus cost, if that exceeds current F;
  - the AI (AI only, and the AI's proposal in every design): it ranks options
    by its rating minus cost and proposes the best only if that exceeds its
    rating of the current configuration;
  - authority: the AI proposes as above; the manager blocks if their noisy
    estimate of the loss including the cost (current F − evaluation + cost)
    exceeds `flag`;
  - voting: the weighted average of the two estimated gains minus the cost
    (the same cost enters both gains, so the weights do not change it); the
    best option is adopted if that is positive.
- Realized performance in the period of a change is (F − h·c) / max F. In
  later periods it is F / max F again.
- With `c = 0` every earlier result is reproduced exactly (a test checks
  the simulation paths of the corrected decision-rights runs, recorded with commit `4e1ae39` before the
  change).

**Retired outputs**, each with its reason:

| Output | Reason |
|---|---|
| `feedback_delay` | Delays need a model of planning over time; these firms search one period ahead. Infrastructure acts through noise |
| `payoff_delay` | Same reason; friction acts through the move cost |
| `power_shock_rate` | A second infrastructure mechanism; infrastructure acts through noise only |
| `ai_info_quality` | Had no meaning in the model; replaced by `n_train` |
| `human_local_weight` | Local knowledge is already in the model: the manager sees today's landscape, the AI relies on past data |
| `reshuffle_rate`, `reshuffle_share` | Replaced by `turb`, in the model's own event |

The first mapping is kept in the calibration protocol, marked superseded.

**K has no data source.** No country is assigned a K. Every country is
reported at K = 2, 4 and 6.

### 12.4 Part C: the eight country profiles

- Each of the eight profiles (12.3, default magnitudes, linear maps) at
  K ∈ {2, 4, 6}, both seeds, 200 landscapes × 20 starts.
- Nine designs: the six registered, the random adviser and the two
  always-on designs. Every other setting as in the corrected decision-rights runs.
- *Best design:* the highest mean `level` among the six registered designs,
  as in the first and corrected decision-rights runs. *Told apart*: the paired CI of winner − runner-up
  excludes zero. A lead below 0.005 is small. A design within 0.005 of the
  winner, or not told apart from it, is reported as tied with it. The two
  always-on designs and the random adviser are reported as gaps to the best;
  if one of them beats the best registered design, that is stated.
- *Which channel matters.* For each country, K and seed, five more runs,
  each replacing one channel's sub-index with the eight-country median
  (infrastructure 0.371, finance 0.609, digital 0.597, friction 0.432,
  turbulence 0.336), mapped through the same calibration (so B stays an
  integer and the noise channel moves both noise parameters). Recorded: the
  change in `voting − advisory`, and the change in the lead of the
  country's winner over advisory. For each country and K whose winner is
  not advisory, the *driving channel* is the one whose replacement reduces
  that lead the most (on seed 9009; seed 9010 next to it).
- Wording: "firms with Nigeria's profile", never "Nigerian firms should".
  This is illustration, not estimation, and gives no advice to real firms
  or governments.

### 12.5 Part D: sensitivity of the country results

Seed 9009, 100 landscapes × 20 starts per draw, the nine designs of 12.4,
every country at K ∈ {2, 4, 6}.

1. **Magnitudes.** 100 draws of the ten mapping endpoints from
   `scipy.stats.qmc.LatinHypercube(d=10, seed=9009)`. Columns in order,
   each mapped linearly onto its range (B and `n_train` endpoints are
   continuous and the parameter is rounded after the map):

   | Column | Range |
   |---|---|
   | noise, least constrained | 0.005-0.03 |
   | noise, most constrained | 0.05-0.15 |
   | B, least constrained | 4-8 |
   | B, most constrained | 2-3 |
   | `n_train`, least constrained | 400-1600 |
   | `n_train`, most constrained | 60-200 |
   | cost, least constrained | 0-0.005 |
   | cost, most constrained | 0.005-0.04 |
   | turbulence, least constrained | 0-0.01 |
   | turbulence, most constrained | 0.02-0.30 |

   Every draw keeps each map monotonic in the stated direction and B ≥ 2.
2. **Shape.** Default endpoints with `g(x) = x²` (convex) and
   `g(x) = √x` (concave) for all five channels at once, against linear.
3. **Index.** The index rebuilt three ways, default magnitudes, linear maps:
   - *no log step* for outage frequency;
   - *z-scores*: each indicator standardized across the eight countries
     (mean 0, sd with ddof 0), oriented, averaged into its sub-index, and
     the sub-index rescaled to [0, 1] by min-max across countries;
   - *generator indicator included*: the share of firms owning a generator
     added to infrastructure (higher = more constrained), with the other
     choices as in the default index.

**Reported** for each country and K: the share of the 100 magnitude draws
each registered design wins (highest mean `level` among the six), the
share in which the winner leads the runner-up by at least 0.005, and the
winner under each shape and index variant with whether it matches the
default. Also reported: the share of draws in which the best of all nine
designs is an always-on design.

**Verdict rule, fixed now.** A country's result at a K is **stable** if one
design wins at least 80% of the 100 magnitude draws, **leaning** if the top
design wins 60-80%, and **open** below 60%. The shape and index variants
are reported next to the verdict and do not change it.

Results are saved after every draw (`outputs/supply_and_countries/sensitivity/`), so an
interrupted run resumes without loss. One draw is timed before the 105 are
started.

### 12.6 Labels

- **Specified after a prototype, tested on new seeds:** S1-S3 (12.2), each
  judged on seed 9009 with seed 9010 reported next to it; "not replicated"
  where they differ.
- **Exploratory:** everything else in Part A, the country results and the
  channel decomposition (Part C), and the sensitivity analysis (Part D),
  whose verdict rule is fixed above.

### 12.7 Disclosure: prototypes were seen

Before this amendment, prototypes of Parts A and C were run outside the
repo (tuned AI, 80 landscapes, 20 starts, simpler code). Their results were
seen and shaped S1-S3. They are checks on the new code, not targets.

*Part A* (mean `level`; last column: share of periods 21-60 in which the AI
offers nothing in contestation):

| K, u | Human | Advisory | Contestation | Shortlist, stops | Shortlist, always on | Ranked single, always on | AI silent in contestation |
|---|---|---|---|---|---|---|---|
| 2, 0.5 | 0.856 | 0.917 | 0.925 | 0.923 | 0.931 | 0.917 | 82% |
| 4, 0 | 0.932 | 0.957 | 0.903 | 0.934 | 0.952 | 0.940 | 43% |
| 4, 0.5 | 0.840 | 0.871 | 0.848 | 0.841 | 0.870 | 0.881 | 57% |
| 4, 1 | 0.757 | 0.801 | 0.780 | 0.782 | 0.809 | 0.803 | 74% |
| 6, 0 | 0.906 | 0.928 | 0.837 | 0.894 | 0.908 | 0.908 | 25% |
| 6, 0.5 | 0.833 | 0.847 | 0.797 | 0.797 | 0.828 | 0.852 | 49% |
| 6, 1 | 0.750 | 0.769 | 0.743 | 0.734 | 0.766 | 0.764 | 61% |

It suggested that the steady supply of options (explanation 2) accounts for
most of contestation's shortfall, and that the manager's own options still
add something at K = 6 in good conditions.

*Part C* at K = 4 (profiles of 12.3):

| Profile | sigma | B | n_train | cost | turb | Human | AI | Advisory | Contestation | Voting | Best |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Nigeria | 0.092 | 3 | 242 | 0.016 | 0.049 | 0.805 | 0.785 | 0.835 | 0.809 | 0.848 | Voting, +0.013 |
| Kenya | 0.034 | 5 | 489 | 0.018 | 0.027 | 0.917 | 0.836 | 0.933 | 0.859 | 0.930 | Advisory, +0.003 |
| Ghana | 0.029 | 4 | 575 | 0.009 | 0.009 | 0.920 | 0.843 | 0.942 | 0.880 | 0.935 | Advisory, +0.007 |
| South Africa | 0.039 | 5 | 800 | 0.006 | 0.018 | 0.918 | 0.857 | 0.934 | 0.885 | 0.930 | Advisory, +0.004 |
| Rwanda | 0.033 | 4 | 277 | 0.004 | 0.005 | 0.922 | 0.842 | 0.941 | 0.885 | 0.931 | Advisory, +0.010 |
| Ethiopia | 0.069 | 2 | 100 | 0.012 | 0.045 | 0.837 | 0.769 | 0.858 | 0.799 | 0.858 | Tie |
| Senegal | 0.048 | 3 | 456 | 0.008 | 0.010 | 0.892 | 0.844 | 0.918 | 0.881 | 0.917 | Tie |
| Tanzania | 0.062 | 3 | 308 | 0.011 | 0.023 | 0.865 | 0.823 | 0.892 | 0.856 | 0.895 | Voting, +0.003 |

In that prototype, Nigeria's profile was the only one where voting led at
all three K values by at least 0.005.

### 12.8 Tests written before the runs

1. The three new designs respect the budget: always-on designs spend
   exactly `B` looks, shortlist-stops at most `B`, and show only options
   within the radius; their options are the AI's top-rated ones.
2. With `c = 0` the code reproduces the simulation paths of the corrected decision-rights runs exactly
   (fingerprints recorded with commit `4e1ae39` before the change, for the
   pairwise, three-way, own-history, retrain-5 and B = 2 cases).
3. The cost is charged once, in the period of the change, scaled by the
   flips; a prohibitive cost stops every design from moving.
4. The calibrated AI label noise equals `sigma_h` for every country.
5. Every map is monotonic in the stated direction, for the default, all
   100 magnitude draws and both shapes.
6. No country gets B below 2, under any draw, shape or index variant.

## 13. Amendment 4 (24 December 2026): who should search, head office or the units, when feedback is poor (P2 and P3)

*Written and committed after the option-supply and country runs (commit `236ee2a`)
and before any code change or run for who searches. Sections 3-6 and 10-12 are not changed.
The reporting rules of 11.9 carry over: a lead below 0.005 in mean `level`
is called small even when its CI excludes zero, statistically clear and
practically meaningful are reported separately, and failed predictions are
reported as plainly as supported ones.*

### 13.1 The question

P2 (open since the model was designed) asks whether institutional unevenness favours
centralized or localized search. P3 says modular firms dominate on
resilience. The architecture runs found centralized firms best once the units depend on
each other and P3 not supported, but there head office saw the true change
in F of all 12 single changes every period, for free. The runs planned here take that
away. A prototype (13.11) showed that the answer turns on three assumptions,
so all three are varied and reported side by side, never fixed quietly:

| Assumption | Symbol | Levels |
|---|---|---|
| How clear the units' own information is | `rho` = unit noise / head-office noise | 1, 0.8, 1/√3 (≈ 0.577), 0.4 |
| How many options head office can study per period | `A` | 12, 6, 4, 2 |
| Whether dependencies stay inside units | structure | `block`, `random` |

*Why 1/√3.* If each decision's contribution is measured with independent
error of the same size, a unit that measures 4 of the 12 contributions has
√4/√12 = 1/√3 of the noise in the whole firm's measure. `rho` = 1 means a
manager is equally unsure whatever they judge.

### 13.2 Seeds, sample and pairing

- New master seeds: **9109** (main) and **9110** (replication). No earlier
  run and no prototype used them.
- Landscapes, starts and firm random streams come from
  `SeedSequence([seed, 5, structure index, K])` (experiment number 5, new),
  so every condition here with the same seed, structure and K shares
  them, across Parts A-E. Each landscape's sequence is split into
  landscape, starts, firm streams and shock.
- 200 landscapes × 20 starts per cell. The unit of analysis is the
  landscape (firm results averaged over its 20 starts). Differences are
  paired across landscapes with 95% t intervals.
- Per-firm (Parts A-C, E) and per-landscape curves (Part D) are saved in
  `outputs/who_searches/<seed>/` (not committed). The summary table
  `reports/tables/who_searches.csv` is committed.

### 13.3 The model (`src/simulation/noisy_architectures.py`)

Units, landscapes and the four designs of the first architecture runs are as in
`organization_designs.py`. N = 12, three units (0-3), (4-7), (8-11).

**Scale.** `SearchTables.unit_payoff` is the *sum* of a unit's 4
contributions; F is the *mean* of all 12. A unit's payoff in this model is
its share of F: the sum divided by 12. The three shares add up to F (a
test). Without this, unit noise would be 12 times too small relative to the
unit's stakes, and the localized firms would win for a false reason.

**Noise.** Each period every option an actor studies is seen as its true
value plus fresh Normal noise; the actor adopts its best seen option if the
seen change is above 0 (strictly).
- Head office: option seen as F(option) + `sigma`·z, compared with the true
  current F.
- Unit: option seen as its share(option) + `rho`·`sigma`·z, compared with
  its true current share.
- The firm knows its current F and each unit its current share from
  operating (as in the human-AI model).
- *Draws.* Per firm and period: a random permutation of the 12 decisions and
  12 standard normals z (the shapes the human-AI model's human uses), plus 7
  standard normals and 7 uniforms for the modular head office. Head office's
  i-th option (in increasing decision order) gets the i-th normal, exactly
  as `human_only`; a unit studying decision j gets the j-th normal. With
  `A` = 12 head office and units use the same draw for the same decision.
  The same draws serve every design and every `rho`; only their scale
  changes.
- Recorded performance is always true performance, F / max F (with a move
  cost, (F − h·c) / max F in the period of an h-flip change, plan 12.3).

**Head-office attention (centralized).** Head office studies `A` distinct
single changes per period: the first `A` decisions of the period's
permutation. `A` = 12 is the firm of the first architecture runs. With the same noise, turbulence
and `A` = B this is the `human_only` rule of the human-AI model, draw for
draw; a test runs both on the same streams and requires identical paths.

**Decentralized.** Each unit studies its own 4 single changes on its share
and adopts its best seen improvement; all units move at once from last
period's configuration.

**Modular head office.** On coordination periods (t % tau = 0) units
propose (their best seen own change, if its seen change is above 0) and head
office compares the non-empty combinations of the proposals on whole-firm F
with noise `sigma` (one look each, its own normal per combination). "No
change" is known exactly and costs no look. Ties go to no change. Between
coordination periods units move as decentralized. Two versions:
- *All combinations* (`M4`): every distinct non-empty combination, up to 7
  looks whatever `A` is. The prototype version; the predictions use it.
- *Same attention as the centralized firm* (`M4cap`): at most `A` looks:
  the full set of proposals first, then other combinations in a random order
  (the period's 7 uniforms). For `A` ≥ 7 it equals `M4`. Not prototyped:
  **exploratory**.
- `M1`: tau = 1, all combinations.

**Turn-taking units (control).** Units as decentralized, but only one unit
may move per period, in rotation: unit (t − 1) mod 3 in period t. It splits
the centralized-minus-decentralized gap at `rho` = 1 into three steps:
1. C12 → C4, *fewer options*;
2. C4 → turn-taking, *units see only their own payoff*. Both study 4
   options a period; this step also changes *which* 4: one unit's own
   block in rotation instead of a random 4 of the 12;
3. turn-taking → decentralized, *units move at the same time*.

**Delay.** After an actor changes something, it cannot change anything for
the next `d` periods (it moves again at t + d + 1 at the earliest). This is
a simple form of slow feedback (the actor waits to see what its change
did), not a model of planning. `d` has no country value
(`calibration_protocol.md` retired the delays). Actors: head office in the
centralized firm; each unit in the decentralized and turn-taking firms. In
the modular firm, a unit's actor clock is set whenever its decisions change
(by its own move, or by head office adopting a combination that includes
its proposal); a blocked unit makes no proposal and no move; head office's
clock is set when it adopts a non-empty combination, and a blocked head
office makes no coordination decision (nobody moves in that coordination
period). In turn-taking, a blocked unit loses its turn.

**Turbulence.** As in the human-AI model: each period, with probability
`turb`, one random decision's table is redrawn, separately for each firm,
before the firm acts (the human-AI model's draw shapes).

**Shock (Part D).** The shock of the first architecture runs: after period 50 of 100, the tables of
4 random decisions are redrawn for all firms on the landscape (dependencies
kept); performance afterwards is normalized by the new optimum.

**Move cost (Part E only).** Plan 12.3: whoever decides counts h·c. A unit
adopts or proposes its best seen own change only if the seen change exceeds
c; head office (centralized or modular) adopts the option or combination
with the largest seen F minus h·c if that exceeds current F.

**Limited unit attention (Part E only).** Each unit studies at most
min(`A`, 4) of its own options: the first ones of its decisions in the
period's permutation.

### 13.4 Tests written before the runs

1. `sigma` = 0, `d` = 0, `A` = 12, no turbulence reproduces the
   `run_design` paths of the first architecture runs (configurations and performance, before and after the
   shock) exactly, for centralized, decentralized, modular tau 4 and tau 1.
2. The three rescaled unit payoffs add up to F.
3. The noise added has sd `sigma` for head office and `rho`·`sigma` for
   units.
4. The `A` options are distinct, and never more than `A`.
5. With `d` > 0 no actor moves twice within `d` periods.
6. At most one unit moves per period under turn-taking.
7. The capped modular head office never uses more than `A` looks, and
   looks at the full set of proposals first.
8. Centralized with `A` = B equals `human_only` path for path (same
   landscape, starts, turbulence, noise; also with a move cost).
9. Same seed, same results; a design run alone gives what it gives in a
   joint run.

### 13.5 Experiments

Designs: centralized `C12`, `C6`, `C4`, `C2`; and at each `rho`:
decentralized `D`, modular tau 4 all combinations `M4`, modular tau 4 capped
at `A` = 6, 4, 2 (`M4cap`), modular tau 1 `M1`, turn-taking `TT`.
Centralized does not depend on `rho`. At `sigma` = 0, `rho` has no effect.

| Part | What varies | Fixed |
|---|---|---|
| A. Noise (main) | `sigma` 0, 0.02, 0.05, 0.10, 0.15; K 0, 2, 4, 6, 8; both structures; all `rho`; all `A` | turbulence 0.05, `d` 0, 60 periods, level = mean of periods 21-60 |
| B. Delay | `d` 0, 1, 3; `sigma` 0, 0.05, 0.10; K 2, 4, 6; both structures; `rho` 1 and 1/√3; `A` 12 and 4 | as A |
| C. Turbulence | turbulence 0, 0.05, 0.15, 0.30; `sigma` 0.05, 0.10; K 2, 4, 6; both structures; `rho` 1 and 1/√3; `A` 12 and 4 | `d` 0, 60 periods, level 21-60 |
| D. Shock (P3) | `sigma` 0, 0.02, 0.05, 0.10; K 2, 4, 6; both structures; `rho` 1 and 1/√3; `A` 12 and 4 | shock after period 50 of 100, no turbulence, `d` 0 |
| E. Eight countries | each profile's `sigma_h`, `turb`, `move_cost`, `budget` (calibration of the country runs, default magnitudes, linear); K 2, 4, 6; both structures; `rho` 1 and 1/√3; two attention cases | `d` 0, 60 periods, level 21-60 |

- The working plan did not name the structures for B, C and D; both are run.
- Part B at `d` = 0 and Part C at turbulence 0.05 repeat Part A cells on the
  same landscapes and draws and must give identical numbers (a check).
- Part E attention cases: `A` = 12 with units studying all 4 own options;
  and `A` = the profile's `budget` for head office (and for `M4cap`) with
  each unit studying at most min(`budget`, 4) own options. `sigma` = the
  profile's `sigma_h`. Move cost as in 13.3.
- Both seeds for every part. One cell is timed before the full run.

### 13.6 Predictions (specified after a prototype, 13.11; tested on new seeds)

U1-U5 use Part A at `sigma` 0.05 and 0.10 unless stated. "Localized" means
`D` and `M4` (all combinations). A prediction is **supported** only if it
holds in every cell it names, on both seeds; otherwise **not supported**.
The count of cells where it holds is reported either way, with the closest
cell.

*"X beats / leads Y" in a cell* means the paired difference X − Y has a 95%
t interval above zero. A lead below 0.005 still counts, and is reported as
small.

| | Prediction | Cells × comparisons |
|---|---|---|
| **U1** | With `rho` = 1 and `A` = 12, `C12` beats `D` and `M4` at K 2, 4, 6 in both structures | 12 × 2 |
| **U2** | With `rho` = 1/√3 and `A` = 12, `D` and `M4` each beat `C12` by at least 0.005 at block K = 2. *By at least 0.005*: mean difference ≥ 0.005 and its CI above zero | 2 × 2 |
| **U3** | At block K = 4 with `rho` = 1/√3: `C12` beats `D` and `M4`, and `D` and `M4` both beat `C4` | 2 × 4 |
| **U4** | Random K 2, 4, 6 and block K = 6, `rho` = 1/√3: `C4` beats `D` and `M4` | 8 × 2 |
| **U5** | `C12` at `sigma` 0.02 beats `C12` at `sigma` 0 (paired, same landscapes and draws) at K 2, 4, 6 in both structures | 6 × 1 |
| **U6** | Part B, `sigma` 0.05 and 0.10, `A` = 12, `rho` 1 and 1/√3, K 2, 4, 6, both structures: in every cell where \|`C12` − `D`\| ≥ 0.01 at `d` = 0, the same design has the higher mean at `d` = 1 and at `d` = 3 (sign of the mean difference) | the qualifying cells of 24, × 2 delays |
| **D1** | Part D, random structure, K 4 and 6, every `sigma`, `rho` 1 and 1/√3: `M4` beats `D` in mean performance over periods 51-55 | 16 × 1 |

### 13.7 P2: answered, not given a verdict

P2 is a question. It is answered with three outputs, on Part A (and B for
delay), seed 9109 with 9110 alongside:

1. **Best-design map.** For each structure, K, `sigma`, `rho` and `A`: the
   design with the highest mean `level` among `C`(`A`), `D`, `M4` and `M1`.
   A design within 0.005 of the winner, or not told apart from it (paired CI
   of winner − it includes zero), is reported as tied. `M4cap` and `TT` are
   reported as gaps to the winner and do not enter the map.
2. **Crossover points.** For each structure, K, `sigma` > 0 and `A`: gap(`rho`)
   = max(mean `D`, mean `M4`) − mean `C`(`A`), at the four `rho` levels.
   Going down from `rho` = 1, the crossover is the `rho` at which the gap
   first turns from ≤ 0 to > 0, found by linear interpolation in `rho`
   between the two adjacent levels. "Localized at all `rho`" if the gap is
   already > 0 at `rho` = 1; "none in range" if it stays ≤ 0 down to
   `rho` = 0.4. Crossovers for `D` and `M4` separately are in the CSV.
3. **Three-step split** at `rho` = 1 (13.3): C12 − C4, C4 − TT, TT − D, each
   with its CI, summing to C12 − D.

The text says in one place, early, that the answer depends on how clear
local information is, how much head office can study, and whether
dependencies cross units.

### 13.8 P3: rule fixed now

In a Part D cell (structure, K, `sigma`, `rho`, `A`), `M4` **dominates on
resilience** if, among `C`(`A`), `D` and `M4`, it has both
- the highest mean performance over periods 51-55, and
- the shortest mean recovery time. Recovery time, per landscape, from the
  mean curve of its 20 firms: the first period after the shock (counted
  1, 2, ...) whose mean performance is at least 95% of that landscape's
  mean over periods 41-50 for the same design. A landscape that never gets
  back by period 100 counts as 51, and the share that never gets back is
  reported.

P3 is **supported** if `M4` dominates in more than half of the 96 Part D
cells (4 `sigma` × 3 K × 2 structures × 2 `rho` × 2 `A`) on both seeds.
Counts are reported separately for each `rho` and `A`. At `sigma` = 0 the
two `rho` cells are the same run and are counted twice; this is reported.

**The trap.** A design that performs badly has little to lose, so its drop
looks small. No design is called resilient because its drop is small. The
drop (mean of 41-50 minus mean of 51-55) is always shown beside the level
after the shock (51-55) and the level at the end (91-100).

### 13.9 Part E: the eight profiles (exploratory, no predictions)

Not prototyped, so no predictions. For each profile, K, structure, `rho`
and attention case: the best of `C`, `D`, `M4`, `M1` with the 13.7 tie
rule, the lead over the runner-up with its CI, and a lead below 0.005 marked
small. Wording: "firms with Nigeria's profile", never "Nigerian firms
should". Illustration, not estimation; no advice to real firms or
governments.

### 13.10 Labels

- **Specified after a prototype, tested on new seeds:** U1-U6, D1, the P3
  rule.
- **Exploratory:** the fair modular version (`M4cap`), turn-taking beyond
  the three-step split, Part C, Part E, the best-design map and the
  crossover table (descriptive answers to P2).
- U5 may be close to known results on imperfect evaluation (Knudsen and
  Levinthal 2007, *Organization Science* 18(1), 39-54). It is not called
  new, and it is linked to that paper only after reading the full text.

### 13.11 Disclosure: a prototype was seen

Before this amendment a prototype was run outside the repo (80 landscapes,
20 starts, other seeds, simpler code). Its results shaped U1-U6, D1 and the
P3 rule. They are checks on the new code, not targets.

Level, turbulence 0.05, `d` 0. C = centralized with 12 or 4 options; D, M =
decentralized and modular tau 4 (all combinations) at `rho` = 1; d, m = the
same at `rho` = 1/√3.

| Structure, K, `sigma` | C12 | C4 | D | d | M | m |
|---|---|---|---|---|---|---|
| block 2, 0.05 | 0.934 | 0.903 | 0.913 | 0.960 | 0.921 | 0.962 |
| block 2, 0.10 | 0.865 | 0.823 | 0.816 | 0.895 | 0.828 | 0.901 |
| block 4, 0.05 | 0.919 | 0.889 | 0.833 | 0.896 | 0.853 | 0.905 |
| block 4, 0.10 | 0.842 | 0.803 | 0.748 | 0.814 | 0.764 | 0.829 |
| block 6, 0.05 | 0.900 | 0.875 | 0.731 | 0.783 | 0.765 | 0.815 |
| block 6, 0.10 | 0.824 | 0.789 | 0.684 | 0.720 | 0.706 | 0.744 |
| random 2, 0.05 | 0.931 | 0.902 | 0.795 | 0.838 | 0.816 | 0.854 |
| random 2, 0.10 | 0.862 | 0.822 | 0.745 | 0.784 | 0.760 | 0.799 |
| random 4, 0.05 | 0.913 | 0.884 | 0.720 | 0.756 | 0.749 | 0.783 |
| random 4, 0.10 | 0.839 | 0.799 | 0.686 | 0.713 | 0.706 | 0.733 |
| random 6, 0.05 | 0.903 | 0.877 | 0.685 | 0.705 | 0.717 | 0.742 |
| random 6, 0.10 | 0.826 | 0.793 | 0.664 | 0.681 | 0.687 | 0.705 |

- The weakest case for U3 was decentralized against C4 at block 4,
  `sigma` 0.05: +0.007 ± 0.006.
- Noise 0.02 against 0 for centralized: 0.913 to 0.936 (block 4), 0.924 to
  0.940 (random 4).
- Delay 3 moved the gaps by up to about 0.05 but did not change who leads
  in cells with a clear lead.
- Turn-taking against decentralized at equal noise: +0.047 at random 6,
  `sigma` 0.05, and −0.007 at block 2.
- After a shock with full attention, modular beat centralized only at block
  K = 2 (with perfect feedback, or with `rho` = 1/√3). In all other cells
  centralized was ahead, by 0.006 to 0.164.
- The delay, turn-taking and shock numbers come from two earlier prototype
  runs on different seeds.

Readers should discount U1-U6 and D1 accordingly: they were written by
someone who had seen a prototype and expected them to pass.

## 14. Amendment 5 (24 December 2026): the second look, and predicting the best design

*Written and committed after the who-searches runs (commit `337ca49`) and before
any code change or run for the second look. Sections 3-6 and 10-13 are not changed;
the who-searches results stay as they are and are reported as "without a second
look". The reporting rules of 11.9 carry over: a lead below 0.005 is called
small even when its CI excludes zero, statistically clear and practically
meaningful are reported separately, failed predictions are reported as
plainly as supported ones, and 95% intervals are paired across landscapes
(Part A) or bootstrapped over test settings (Part B).*

### 14.1 Why

In the who-searches runs, modular τ1 (units propose, head office screens every period) was
the best design in 495 of 800 map cells. Every change it makes passes two
noisy checks, and it uses more evaluations in total than the centralized
firm. A centralized firm that simply looks at its own choice a second time
was never run. Part A tests that rival explanation. Part B trains models to
predict which design the simulation favours from a firm's setting. They
learn **what the simulation favours, not what real firms should do**.

### 14.2 Seeds, samples and pairing

| Use | Seed |
|---|---|
| Part A (A1 and A2), main | **10109** |
| Part A (A1 and A2), replication | **10110** |
| Part B, training labels | **10010** |
| Part B, scores | **10011** |
| Part B, Latin hypercube of settings | 10012 (Tool 1), 10013 (Tool 2) |
| Part B, split, CV folds, model random states | 10014 (split), 10010 (folds and models) |
| Part B, bootstrap, permutation importance, learning-curve subsamples, SHAP background | 10015 |

No earlier run and no prototype used any of them.

- **A1** (architectures) uses `landscape_streams(seed, structure, K)` of
  section 13.2 (experiment number 5) with the new seeds, so every A1
  condition with the same seed, structure and K shares landscapes, starts and
  firm streams. 200 landscapes × 20 starts per cell.
- **A2** (human-AI) uses `_cell_seed(seed, 2, "random", K)` as in the decision-rights, option-supply and country runs,
  random structure, 200 landscapes × 20 starts per cell.
- **Part B.** Setting `i` of tool `j` (1 or 2) gets its own landscapes from
  `SeedSequence([seed, 6, j, i])` (experiment number 6, new): 100 children,
  one per landscape, each split as in A1 (Tool 1) or A2 (Tool 2). So the
  two seeds give each setting independent landscapes, starts and draws, and
  no two settings share landscapes.

### 14.3 New designs and the second look

**Architectures** (`noisy_architectures.py`; notation of 13.3):

| Code name | Rule | Looks per period |
|---|---|---|
| `CR(A)`, centralized with a recheck | Head office studies the first `A` − 1 decisions of the period's permutation (as `C(A−1)`), takes the option with the largest seen F (minus cost) and, if that is above current F, looks at that option a second time. It adopts only if the second look (minus cost) is also above current F | `A` − 1, plus 1 if the first pick looked like a gain. Never more than `A`. Needs `A` ≥ 2 |
| `DR`, decentralized with a recheck | As decentralized; each unit whose best seen own change (minus cost) is above its current share looks at that change a second time, with its own noise `rho`·`sigma`, and moves only if the second look (minus cost) is also above its current share | 4 per unit (or `unit_attention`), plus 1 per unit whose pick looked like a gain. At most 5 per unit |

**How independent the second look is.** New parameter `r` (`recheck_r`):
second error = `r` × first error + √(1 − `r`²) × fresh error, both of the
same sd as the first. `r` = 0 is a truly fresh look; `r` = 1 repeats the first
look exactly. A check by someone else (head office checking a unit's
proposal in the modular firm) always has fresh error; `r` does not enter it.
Main runs use `r` = 0.

**Draws for the second look.** No existing stream changes, so every existing
design reproduces its who-searches results exactly.
- `CR`: the fresh error uses head office's `A`-th standard normal of the
  period, which its `A` − 1 options do not use (they use the first `A` − 1,
  as `C(A−1)` does).
- `DR`: a sixth child of each firm's sequence gives, per period, one
  standard normal per unit (fixed shape whatever the design).
- Consequences, each tested: `CR(A)` with `r` = 1 is `C(A−1)` path for path;
  `DR` with `r` = 1 or `sigma` = 0 is `D` path for path; `CR(A)` equals the
  human-AI `human_recheck` with `B` = `A` draw for draw (as `C(A)` equals
  `human_only`, 13.4 test 8).

**Human-AI designs** (`hybrid_coupling.py`; same budget `B`):

| Code name | Rule | Looks |
|---|---|---|
| `human_recheck` | `B` − 1 own single flips (the first `B` − 1 of the permutation, with the first `B` − 1 normals), then a second look at the pick if it looked like a gain; adopt only if both looks (minus cost) beat current F | ≤ `B` |
| `advisory_recheck` | The AI's proposal and `B` − 2 own options (the advisory rule with `B` − 1 options); if the AI proposes nothing, `B` − 1 own options; then a second look at the pick as above | ≤ `B` |

The fresh error of the second look uses the `B`-th standard normal of the
period, which the `B` − 1 options do not use. `r` enters as above. Both need
`B` ≥ 2. At `B` = 2 with an AI proposal, `advisory_recheck` has no own
option left (the AI's proposal and its recheck), so `B` = 2 is reported
separately.

**Looks reported.** For every design, the average looks per period over
periods 1-60 and all firms: head office's looks, the units' looks and the
total. Units study their own options every period they are free to (12 in
total with full unit attention; 4 under turn-taking, the active unit only);
the modular head office's looks are the combinations it evaluates.

### 14.4 Part A1: runs

| Part | What varies | Designs |
|---|---|---|
| `A` (main grid) | `sigma` 0, 0.02, 0.05, 0.10, 0.15; K 0, 2, 4, 6, 8; both structures; turbulence 0.05, `d` 0, `r` 0 | the 32 designs of who searches, Part A, plus `CR(A)` for `A` 12, 6, 4, 2, `DR` at each of the four `rho`, and `M1cap(A)` (modular τ1, head office capped at `A` looks) for `A` 6, 4, 2 at each `rho`: 52 designs |
| `R` (`r` variant) | `r` 0.5, 0.8, 0.95; K 2, 4, 6; `sigma` 0.05, 0.10; both structures | `CR(12)`, `CR(4)`, `DR` at `rho` 1 and 1/√3, and as references `C12`, `C4`, `D`, `M1`, `M1cap4` at both `rho` (unaffected by `r`, so they must equal Part `A` exactly: a check) |
| `E` (eight profiles) | as who searches, Part E (13.5): each profile's `sigma_h`, turbulence, move cost and budget; K 2, 4, 6; both structures; `rho` 1 and 1/√3; full and budget attention | the designs of who searches, Part E, plus `CR(A)`, `DR` at both `rho`, and `M1cap(A)` in the budget case |

- At `A` ≥ 7, `M1cap(A)` is `M1`, so "capped modular τ1" with `A` = 12 means `M1`.
- In the budget case of `E`, units study min(budget, 4) of their own options,
  as in the who-searches runs; `DR`'s recheck comes on top (the working plan defines `DR` as
  decentralized plus a second look; only `CR` is held to head office's
  attention). With a move cost, both looks count the cost.
- `M1cap` in `E` is not named in the working plan; it is added because the fair map
  and Part B's country check need it.
- Both seeds for every part. A few cells are timed before each full run.

### 14.5 Part A1: predictions (specified after a prototype, 14.12; tested on new seeds)

`r` = 0 and `A` = 12 unless stated. A prediction is **supported** only if it
holds in every cell it names, on both seeds; otherwise **not supported**. The
count of cells where it holds is reported either way, with the closest cell.

*X beats Y* in a cell: the paired difference X − Y has a 95% t interval above
zero (a lead below 0.005 still counts and is reported as small). *X beats Y
by at least x*: the mean difference is at least x and its CI is above zero.
*X does not lead Y*: the CI of X − Y does not lie entirely above zero.
*X − Y is below x*: the whole CI of X − Y lies below x.

| | Prediction | Cells × comparisons |
|---|---|---|
| **V1** | At `sigma` 0.10, `CR(12)` beats `C12` by at least 0.02 at K 2, 4, 6 in both structures | 6 × 1 |
| **V2** | At `sigma` 0.02, `C12` beats `CR(12)` at K 2, 4, 6 in both structures | 6 × 1 |
| **V3** | Random K 2, 4, 6 and block K 6, `sigma` 0.05 and 0.10, `rho` 1 and 1/√3: `M1` does not lead `CR(12)` | 16 × 1 |
| **V4** | `A` = 4, `sigma` 0.05, block K 2 and 4, `rho` 1 and 1/√3: `M1cap4` beats `CR(4)` by at least 0.01 | 4 × 1 |
| **V5** | `sigma` 0.05 and 0.10, K 2, 4, 6, both structures, `rho` 1 and 1/√3: `DR` beats `D` | 24 × 1 |
| **V6** | Part `R`, `r` = 0.8, `sigma` 0.10, `rho` 1, K 2, 4, 6, both structures: `CR(12)` − `C12` is below 0.02 | 6 × 1 |

### 14.6 P2 again, with a second look on both sides (exploratory)

On Part `A`, seed 10109 with 10110 beside it:

1. **Second-look map.** For each structure, K, `sigma`, `rho` and `A` (800
   cells): the design with the highest mean among `C(A)`, `CR(A)`, `D`,
   `DR`, `M4`, `M1`, with the 13.7 tie rule (within 0.005 of the winner, or
   not told apart, is tied). Counts of wins per design are reported beside
   the who-searches counts, and beside the who-searches map (`C(A)`, `D`, `M4`, `M1`)
   recomputed on the new seeds.
2. **Fair second-look map.** The same with every head office capped at `A`
   looks: `M4cap(A)` and `M1cap(A)` in place of `M4` and `M1` when `A` < 7.
3. **Head office against the units alone.** Per cell, the better of `C(A)`
   and `CR(A)` (the best head-office design) against the better of `D` and
   `DR` (the best units-only design): the difference with its paired CI, and
   the crossover in `rho` by the 13.7 interpolation rule.
4. **Every who-searches statement that changes** (memo section 4, part on who
   searches, and section 6, part on who searches) is listed, with the new number beside it.
   The who-searches text stays, labelled "without a second look".

### 14.7 Part A2: the second look in the human-AI designs (exploratory, no predictions)

Not prototyped, so no prediction is made.

- Conditions: set L (40 settings, section 2) at K 2, 4, 6 (label noise 0.02,
  move cost 0, as in the corrected decision-rights runs) and the eight profiles (12.3 calibration,
  default magnitudes, linear maps) at K 2, 4, 6.
- Designs: the six registered, `shortlist_always`, `human_recheck`,
  `advisory_recheck`.
- `r` = 0 on both seeds; `r` = 0.8 on seed 10109 (only the two recheck
  designs are rerun: every other design is unaffected by `r`, and a design
  run alone gives what it gives in a joint run).
- **The question.** For firms with Nigeria's profile at K 2, 4 and 6, does
  voting beat the best single-person design? *Single-person designs*: those
  in which one person's noisy evaluation decides: `human_only`,
  `human_recheck`, `ai_advisory`, `advisory_recheck`, `shortlist_always`,
  `human_contestation`. The best of them is the one with the highest mean.
  Voting *still wins* at a K if voting minus that design has a CI above zero
  (small if below 0.005); *is tied* if the CI includes zero; *loses* if the
  CI lies below zero. Reported at `r` 0 (both seeds) and 0.8.
- Also reported: every profile and K with the 12.4 best-design rule
  extended to the nine designs; set L averages per K; `B` = 2 settings and
  profiles (Ethiopia) separately.

### 14.8 Part B: predicting the best design

**Two tools.**

| | Tool 1: who searches | Tool 2: who decides, human or AI |
|---|---|---|
| Designs | `C(A)`, `CR(A)`, `D`, `DR`, `M4cap(A)`, `M1cap(A)` | `human_only`, `ai_only`, `ai_advisory`, `ai_authority`, `human_contestation`, `hybrid_voting`, `shortlist_always`, `advisory_recheck` |
| Settings | 1,200 | 600 |
| Latin hypercube columns, in order | structure (< 0.5 block, else random); K = min(⌊9u⌋, 8); `sigma` = 0.15u; `rho` = 0.4 + 0.6u; `A` = 2 + min(⌊11u⌋, 10); turbulence = 0.3u; `r` = 0.95u | K = 2 + min(⌊7u⌋, 6); `sigma_h` = 0.01 + 0.14u; AI label noise = 0.01 + 0.14u; `B` = 2 + min(⌊5u⌋, 4); `n_train` = round(60 + 740u); turbulence = 0.3u; move cost = 0.04u |
| Fixed | `d` 0, move cost 0, units study 4 options, 60 periods, level 21-60 | random structure, every other setting as in the corrected decision-rights runs, `r` = 0 |
| Extra feature | crossing links per decision: max(K − 3, 0) for block, 8K/11 for random | none |

- 100 landscapes × 20 starts per setting on **each** of seeds 10010 and
  10011. Each design's mean level per setting on each seed goes into
  `data/processed/ml_architectures.csv` and `ml_human_ai.csv` (committed).
- **Labels** come only from seed 10010; **scores** only from seed 10011. The
  training code is given only the 10010 columns (a test removes the 10011
  columns and requires identical models).
- **Split.** 20% of settings (240 and 120), drawn with seed 10014, are the
  final test set, scored once at the end. Hyperparameters are chosen by
  5-fold cross-validation inside the other 80% (the development set), on
  mean performance lost computed from seed 10010 values of the held-out fold.

**Score: performance lost.** For a test setting, the best design's mean
minus the picked design's mean, both on seed 10011. Never negative; zero for
a perfect picker. Also reported: the 95th percentile of the loss, the share
of picks within 0.005 of the best, plain accuracy (picked = seed-10011
winner), and a 95% bootstrap interval (2,000 resamples of test settings) for
the mean loss and for paired differences of mean loss between pickers.

**Pickers compared, in this order.**
1. *Best single design*: highest mean over the development settings on seed 10010.
2. *Hand rule*, fixed now:
   - Tool 1: if `sigma` < 0.035, `C(A)`; otherwise, if crossing links ≤ 1
     and (`rho` < 0.7 or `A` ≤ 6), `M1cap(A)`; otherwise `CR(A)`.
   - Tool 2: if K ≤ 2 or `sigma_h` ≥ 0.08, voting; otherwise advisory.
3. *Logistic regression* (multinomial, standardized features), `C` in
   {0.01, 0.1, 1, 10, 100}.
4. *Decision tree, depth 3*, `min_samples_leaf` in {1, 5, 20}.
5. *Random forest*, 500 trees, `max_features` in {sqrt, 0.5, 1.0} ×
   `min_samples_leaf` in {1, 3, 10}.
6. *Gradient boosting* (LightGBM only): one regressor per design for that
   design's level minus the setting's mean level over the designs, plus one
   for the setting's mean level, so it predicts each design's performance;
   it picks the highest. Learning rate 0.05; `n_estimators` in
   {200, 500, 1000} × `num_leaves` in {7, 15, 31} × `min_child_samples` in
   {10, 30}; deterministic, one thread.
7. *Best possible given sampling noise*: the design that won on seed 10010
   for the same setting.

Classifiers (3-5) learn the seed-10010 winner. Features: Tool 1 structure
(0 block, 1 random), K, `sigma`, `rho`, `A`, turbulence, `r`, crossing
links; Tool 2 K, `sigma_h`, label noise, `B`, `n_train`, turbulence, move
cost.

**Outside the training range.** Three retrainings, each on the development
settings inside the range, with the hyperparameters chosen on the full
development set (the best single design re-chosen on them): without
`sigma` > 0.10 (Tool 2: `sigma_h` > 0.10); without `A` ≤ 3 (Tool 2:
`B` = 2); without K ≥ 7. Each is scored on every setting outside the range,
development and test (none were trained on), on seed 10011. Run after the
test-set evaluation.

**Learning curve.** Each model retrained on 100, 200, 400 and all
development settings (nested random subsets, seed 10015), scored on the test
set.

**Country check.** Each tool picks a design for the eight profiles.
- Tool 1: 192 cells (8 profiles × K 2, 4, 6 × structure × `rho` 1, 1/√3 ×
  full and budget attention), features from the profile with `A` = 12 or
  the budget and `r` = 0. The profiles carry a move cost and, in the budget
  case, limited unit attention, which Tool 1 never saw; this is stated with
  the result. Scored against Part A1 `E` (seed 10109, 10110 beside it) among
  the six Tool 1 designs.
- Tool 2: 24 cells, features from the calibration; scored against Part A2
  among the eight Tool 2 designs.

**Explaining the models.**
- Permutation importance in performance lost: the rise in mean test-set loss
  when one feature's column is shuffled (20 shuffles, seed 10015), for the
  gradient boosting model and the depth-3 tree.
- SHAP values for the gradient boosting model on the predicted lead of the
  best head-office design over the best units-only design (Tool 1:
  max(`C`, `CR`) − max(`D`, `DR`)) and of voting over advisory (Tool 2).
  Computed exactly (interventional Shapley values over all feature
  coalitions, background 100 development settings drawn with seed 10015) by
  the project's own code: `shap` is listed in requirements.txt but not
  installed, and with seven or eight features the exact values are cheap.
  Tested on functions with known Shapley values.
- The depth-3 tree printed as a plain rule, with what it loses compared with
  the best model.
- Importance shows what the simulation responds to over these ranges. It is
  not a causal claim about firms.

### 14.9 Part B: predictions for Tool 1 (specified after a prototype, 14.12)

None for Tool 2, which was not prototyped. Judged on the final test set
(L1-L3) and the range test (L4), scores on seed 10011.

| | Prediction | Rule |
|---|---|---|
| **L1** | Gradient boosting loses at least 0.005 less than the best single design, and less than the hand rule | Best single − boosting: mean ≥ 0.005 and bootstrap CI above zero; **and** hand rule − boosting: CI above zero |
| **L2** | Logistic regression is within 0.002 of gradient boosting | CI of logistic − boosting inside (−0.002, +0.002): supported; entirely outside: fails; otherwise not distinguished |
| **L3** | Crossing links and noise (`sigma`) are the two most important features | The top two by permutation importance (boosting, test set) are exactly these two, in either order |
| **L4** | The random forest is unreliable outside its range: with `A` ≤ 3 left out, its loss there is at least three times its test-set loss | Point estimates: left-out loss ÷ test-set loss ≥ 3 |

### 14.10 Tests written before the runs

Part A:
1. `CR` never uses more than `A` looks; `DR` never more than 5 per unit.
2. With `sigma` = 0 a second look never rejects: `DR` equals `D` exactly.
3. With `r` = 1 the second look repeats the first: `CR(A)` equals `C(A−1)`
   and `DR` equals `D`, path for path.
4. The measured correlation between first and second errors matches `r`.
5. `human_recheck` and `advisory_recheck` never use more than `B` looks.
6. Every existing design gives exactly the results it gave before on an old
   seed: fingerprints of who-searches architecture paths and option-supply human-AI paths,
   recorded from the unchanged code after this amendment is committed.
7. `CR(A)` equals `human_recheck` with `B` = `A` draw for draw (with and
   without a move cost).
8. Part `R`'s reference designs equal Part `A` exactly (checked after the run).

Part B:
1. No setting is in both the training and the test set.
2. Training never reads seed 10011: with the 10011 columns removed, training
   gives the same models and picks.
3. Performance lost is never negative, and zero for a perfect picker.
4. The same seed gives the same model and the same picks.
5. The prediction function flags a setting outside the training ranges.
6. The exact Shapley values add up to the prediction minus the background
   mean, and match known values for a linear function.

### 14.11 Labels and wording

- **Specified after a prototype, tested on new seeds:** V1-V6 (on 10109 and
  10110), L1-L4 (on 10011 scores).
- **Exploratory:** the second-look maps and the revised P2 answer, the looks
  table, the country results, all of A2, all of Tool 2, the range tests
  beyond L4, the learning curve, the importances and SHAP values.
- Wording: illustration, not estimation; "firms with Nigeria's profile",
  never advice to real firms. Repeated checking and fallible evaluation are
  established topics in organization theory. The second-look result is not
  called new before the literature check; it is listed "to check"
  against Knudsen and Levinthal (2007) and Sah and Stiglitz's work on
  hierarchies and polyarchies, without describing what those papers find
  unless they have been read.
- Part B's models learn what the simulation favours, not what real firms
  should do. This is said in the memo, the notebook and the README.

### 14.12 Disclosure: prototypes were seen

Before this amendment, prototypes were run outside the repo (other seeds,
separate code). Their results shaped V1-V6 and L1-L4. They are disclosed,
not targets to match. Readers should discount these predictions accordingly:
they were written by someone who had seen the prototypes and expected them
to pass.

*Part A* (200 landscapes, 20 starts, `rho` = 1):

| Structure, K, `sigma` | C, A 12 | CR, A 12 | M1 capped, A 12 | C, A 4 | CR, A 4 | M1 capped, A 4 | D | DR |
|---|---|---|---|---|---|---|---|---|
| block 2, 0.02 | 0.969 | 0.965 | 0.968 | 0.953 | 0.945 | 0.968 | 0.970 | 0.968 |
| block 2, 0.05 | 0.933 | 0.950 | 0.953 | 0.904 | 0.927 | 0.953 | 0.913 | 0.954 |
| block 2, 0.10 | 0.867 | 0.906 | 0.890 | 0.827 | 0.876 | 0.888 | 0.819 | 0.894 |
| block 4, 0.05 | 0.916 | 0.925 | 0.924 | 0.889 | 0.897 | 0.922 | 0.834 | 0.892 |
| block 4, 0.10 | 0.842 | 0.887 | 0.856 | 0.803 | 0.858 | 0.853 | 0.747 | 0.824 |
| random 4, 0.02 | 0.939 | 0.930 | 0.922 | 0.923 | 0.910 | 0.920 | 0.779 | 0.825 |
| random 4, 0.05 | 0.917 | 0.924 | 0.911 | 0.888 | 0.900 | 0.905 | 0.725 | 0.785 |
| random 4, 0.10 | 0.842 | 0.885 | 0.824 | 0.803 | 0.857 | 0.820 | 0.690 | 0.738 |

`CR` minus centralized, `A` 12, `sigma` 0.10, at `r` = 0, 0.5, 0.8, 0.95:
block K 4: +0.045, +0.023, +0.008, −0.000; random K 4: +0.043, +0.022,
+0.007, −0.002.

*Part B, Tool 1* (1,200 settings, no `r`, other seeds; mean performance lost):

| | 5-fold | `sigma` > 0.10 left out | `A` ≤ 3 left out |
|---|---|---|---|
| Best single design | 0.0135 | 0.0224 | 0.0329 |
| Hand rule | 0.0067 | 0.0066 | 0.0145 |
| Logistic regression | 0.0007 | 0.0010 | 0.0017 |
| Tree, depth 3 | 0.0027 | 0.0062 | 0.0139 |
| Random forest | 0.0005 | 0.0016 | 0.0057 |
| Gradient boosting | 0.0002 | 0.0007 | 0.0033 |

Tool 2 and Part A2 were not prototyped.

## 15. Amendment 6 (24 December 2026): voting with a second look, and the final version of the two tools

*Written and committed after the second-look runs (commit `e1c4a6b`) and before
any code change or run for the joint second look. Sections 3-6 and 10-14 are not changed;
the second-look results stay as they are, and its two tools are kept and called
"first version". The reporting rules of 11.9 and 14 carry over: a lead below
0.005 is called small even when its CI excludes zero, statistically clear and
practically meaningful are reported separately, failed predictions are
reported as plainly as supported ones, and 95% intervals are paired across
landscapes (15.3) or bootstrapped over test settings (15.4).*

### 15.1 Why

Two gaps are left by the second-look runs.

1. *Voting never got a second look.* Advisory with a recheck beat voting for
   firms with Nigeria's profile (section 5 of the memo). That compared a
   manager who checks twice with a vote in which nobody does, the same kind
   of unequal comparison the second-look runs were meant to remove.
2. *The tools leave out conditions that matter.* Tool 2 assumed a fresh
   second look (`r` = 0), and `advisory_recheck` won 60% of its settings under
   that assumption, while the profile results at `r` = 0.8 were much closer.
   Tool 1 had no move cost and no limit on the units' attention, both of which
   the country profiles have.

**After this amendment the list of designs is closed.** No design is added to
the project beyond the one in 15.3.

### 15.2 Seeds, samples and pairing

| Use | Seed |
|---|---|
| A1 (voting with a recheck), main | **11109** |
| A1, replication | **11110** |
| A2 (tools), training labels | **11010** |
| A2, scores | **11011** |
| A2, Latin hypercube of settings | 11012 (Tool 1), 11013 (Tool 2) |
| A2, split into development and test set | 11014 |
| A2, everything else: CV folds, model random states, bootstrap, permutation importance, learning-curve subsamples, SHAP background | 11015 |

No earlier run and no prototype used any of them. A1 uses
`_cell_seed(seed, 2, "random", K)` as in 14.2 (random structure, 200
landscapes × 20 starts per cell). A2 uses `SeedSequence([seed, 6, j, i])` for
setting `i` of tool `j` as in 14.2 (100 landscapes × 20 starts per setting per
seed).

### 15.3 Part A1: voting with a recheck

**The design `voting_recheck`** (`hybrid_coupling.py`; same total budget `B`):

1. The options are the AI's proposal and `B` − 2 own options; `B` − 1 own
   options if the AI proposes nothing. (The options of `hybrid_voting` with a
   budget of `B` − 1, and exactly those of `advisory_recheck`.)
2. Options are scored as in voting: (1 − w) × (the manager's evaluation −
   current F) + w × (the AI's rating of the option − its rating of the current
   configuration) − move cost, with w = 0.5. The best one is the pick, if its
   score is above 0.
3. The manager looks at the pick a second time. The second error is `r` × the
   first + √(1 − `r`²) × fresh, both of sd `sigma_h`. The score is recomputed
   with the second evaluation *in place of* the first; the AI's part and the
   cost are unchanged, since the AI's rating does not change within a period.
   The change is adopted only if this score is also above 0.

The fresh error is the period's `B`-th standard normal, which the `B` − 1
options do not use, as for `human_recheck` and `advisory_recheck`. So the three
recheck designs see the same draws. Looks: `B` − 1, plus 1 if the pick's first
score is above 0. Needs `B` ≥ 2; at `B` = 2 with an AI proposal no own option
is left, so `B` = 2 (5 settings of set L, Ethiopia's profile) is reported
separately as in 14.3.

**Runs.** Set L (40 settings) and the eight profiles (12.3 calibration,
default magnitudes, linear maps), both at K 2, 4, 6: 144 conditions. Ten
designs: the six registered, `shortlist_always`, `human_recheck`,
`advisory_recheck`, `voting_recheck`. Both seeds, `r` = 0 and `r` = 0.8. At
`r` = 0.8 only the three recheck designs are rerun: no other design depends on
`r`, and a design run alone gives what it gives in a joint run (tested).

**Not prototyped, so no prediction.** The question: *when both get a second
look, is it better for the manager to decide with the AI's advice, or for the
two to vote?*

**What is reported**, fixed now, for each seed and each `r`:

- `advisory_recheck` − `voting_recheck`, with its paired 95% interval, for all
  24 profile cells and for the three set L averages (K 2, 4, 6; paired across
  landscapes after averaging over the 40 settings).
- *Advisory wins* a cell if the interval lies above zero, *voting wins* if it
  lies below, otherwise the two are *not told apart*. The counts of each, and
  the count of cells whose absolute difference is below 0.005 (*small*), are
  both given.
- *Firms with Nigeria's profile, separately*: the three K cells by the same
  rule. "Advisory is better" (or "voting is better") is said for the profile
  as a whole only if it wins at K 2, 4 and 6 on both seeds; otherwise the
  answer is given K by K. Leads below 0.005 are called small in the same
  sentence.
- The 14.7 tables (every profile's best design by the 12.4 rule, set L
  averages, looks) redone with ten designs.
- Every earlier statement that changes, with the new number beside the old.

### 15.4 Part A2: the final version of the two tools

| | Tool 1: who searches | Tool 2: who decides, human or AI |
|---|---|---|
| Designs | as in 14.8: `C(A)`, `CR(A)`, `D`, `DR`, `M4cap(A)`, `M1cap(A)` | the eight of 14.8 plus `human_recheck` and `voting_recheck` (ten, in the order of 14.8 with these two added last) |
| Settings | 1,200, new sample (seed 11012) | 800, new sample (seed 11013) |
| Latin hypercube columns, in order | the seven of 14.8, then move cost = 0.04u; units' attention = 2 + min(⌊3u⌋, 2) | the seven of 14.8, then `r` = 0.95u |
| New features | move cost, units' attention | `r` |
| Fixed | `d` 0, 60 periods, level 21-60 | random structure, every other setting as in the corrected decision-rights runs |

*Units' attention* is `unit_attention` of section 13: each unit studies its
first m own options in the period's permutation. As in 14.4, `DR`'s recheck
comes on top. The move cost enters as in 12.3: whoever decides counts it, and
it is paid in the period of the change.

**Everything else is as in 14.8**: 100 landscapes × 20 starts per setting on
each seed; labels only from 11010 and scores only from 11011; 20% of settings
(240 and 160) as the final test set, scored once; the same seven pickers in
the same order, with the hand rules exactly as fixed in 14.8; the same
hyperparameter grids, **not widened**, although the first tools chose values at their
edge; 5-fold cross-validation on performance lost; the same scores; the same
three range tests per tool; the learning curve at 100, 200, 400 and all
development settings; permutation importance, exact Shapley values for the
same two leads (Tool 2: voting over advisory) and the depth-3 tree. The
ranges, closed as in 14.8, set the out-of-range flag; units' attention is an
integer feature.

**Country check.**

- *Tool 1*: the same 192 cells as in 14.8, scored against the same second-look
  runs (Part `E`, seed 10109, 10110 beside it) among the same six designs. The
  features now include the profile's move cost and the units' attention: 4
  with full attention, min(budget, 4) with budget attention.
- *Tool 2*: the 24 profile cells at `r` = 0, scored among the ten designs
  against A1 (seed 11109, 11110 beside it), because the second-look runs do not
  contain `voting_recheck`. The same 24 cells at `r` = 0.8 are reported beside
  them.

**How often each design wins in the new Tool 2 sample** (highest mean on seed
11010, with 11011 beside it): over all 800 settings, and separately for `r`
below 0.5 and `r` of 0.5 or more. How often AI only and AI authority win is
stated in a sentence of its own, whatever the number, together with how often
each comes within 0.005 of the best design.

**The two versions are not compared as if they differed only in their
features.** The settings, seeds, ranges and (Tool 2) designs differ too, so
test-set losses are shown side by side as description, not as a test. The one
like-for-like comparison is W1, on the same 192 cells and the same simulated
values.

### 15.5 One prediction

| | Prediction | Rule |
|---|---|---|
| **W1** | On the 192 profile cells, the new Tool 1's gradient boosting loses less on average than the first version did | New mean loss on seed 10109 below the first version's 0.002136 (`prediction_tools_first.csv`): supported; otherwise not supported. The same on seed 10110 (first version 0.002215), and a paired bootstrap interval over the 192 cells, are reported beside it but do not enter the verdict |

Not prototyped. The cells share landscapes within a K and structure, so the
bootstrap interval over cells is descriptive.

### 15.6 Files

`data/processed/ml_architectures_v2.csv`, `ml_human_ai_v2.csv`,
`ml_hyperparameters_v2.json`; `reports/tables/joint_second_look.csv`,
`prediction_tools.csv`. The files and results of the first tools are kept and labelled "first
version", and the code still reproduces them. `recommend()` uses the new
version.

### 15.7 Tests written before the runs

1. `voting_recheck` never uses more than `B` looks.
2. With `sigma_h` = 0 its second look never changes the decision:
   `voting_recheck` with budget `B` equals `hybrid_voting` with budget `B` − 1
   (the same options), path for path. The same with `r` = 1 at any noise.
3. The second look decides as written in 15.3 (rebuilt independently from the
   draws), and `voting_recheck` run alone equals the joint run.
4. Existing designs give identical results on an old seed: the fingerprints
   of 14.10 test 6, with `voting_recheck` run beside them, and new ones for the
   recheck designs of the second-look runs recorded from the unchanged code after this
   amendment is committed.
5. Training code never reads the scoring seed 11011 (the 14.8 test, on the new
   tables), and no setting is in both the training and the test set.
6. The first version's settings, features and models are unchanged by the new
   code.
7. `recommend()` flags the new features outside their ranges.

If the simulation code is made faster for these runs, its results must stay
identical bit for bit, checked by the fingerprints of test 4.

### 15.8 Labels and wording

- **Fixed in advance, not prototyped:** W1.
- **Exploratory:** everything else in A1 and A2.
- Wording as in 14.11: "firms with Nigeria's profile", illustration and not
  estimation, never advice to real firms or governments. Nothing is called new
  before the literature check. The tools learn what the simulation
  favours, not what real firms should do.
- The dashboard shows these results; it is not an experiment. The
  small simulations a visitor can start in it use their own seeds, none of
  those above, and are not used as evidence anywhere.

## 16. Amendment 7 (24 December 2026): validation

*Written and committed after the work on the joint second look (commit `f9f390e`)
and before any code change or run for the validation. Sections 3-6 and 10-15 are not changed.
The reporting rules of 11.9, 14 and 15 carry over: a lead below 0.005 is
called small even when its CI excludes zero, statistically clear and
practically meaningful are reported separately, results that weaken a finding
are reported as plainly as results that support it, and 95% intervals are
paired across landscapes. **No design is added.***

### 16.1 Why

1. *The stability warning is out of date.* "7 of 24 country results were
   stable" comes from the first country runs (12.5), with six designs. The country results now
   shown compare ten.
2. *AI alone and AI authority never win (0 of 800 settings), but only one kind
   of AI was run.* With a perfect AI the answer must change. Where it changes
   was never measured.
3. *The head-office findings were tested in one frame*: 60 periods, turbulence
   0.05, Normal errors, 12 decisions.

### 16.2 Seeds, samples and pairing

| Use | Seed |
|---|---|
| Part A | 9009, the draws of the first country runs, landscapes and starts (12.5) |
| Parts B and C, main | **12009** |
| Parts B and C, replication | **12010** |

No earlier run used 12009 or 12010, and nothing in this amendment was
prototyped. Part B uses `_cell_seed(seed, 2, "random", K)` and Part C
`landscape_streams(seed, structure, K)`, as before. 200 landscapes × 20 starts
per cell in Parts B and C.

### 16.3 Part A: country stability with ten designs

**Runs.** The 106 specifications of 12.5 (baseline, 100 magnitude draws, two
shapes, three index variants), 100 landscapes × 20 starts, eight profiles,
K 2, 4, 6, with the ten designs of 15.3. `r` = 0 for all ten. `r` = 0.8 for the
three designs that check twice; the other seven do not depend on `r` and keep
their `r` = 0 values. If the timed estimate for the whole part is above 5
hours, `r` = 0.8 uses the first 50 draws, and this is stated with the result.

**Check.** The six registered designs and the always-on shortlist must equal
the saved values of the first country runs, draw by draw.

**Verdict rule**, as in 12.5: *stable* if the most frequent winner wins at
least 80% of the draws, *leaning* at 60-80%, *open* below 60%. The winner of a
draw is the design with the highest mean among the ten.

**Families.** Many of the ten differ only by a second check, so the same rule
is applied to families. A family wins a draw if the winning design belongs to
it.

| Family | Designs |
|---|---|
| Manager alone | `human_only`, `human_recheck` |
| AI advises | `ai_advisory`, `advisory_recheck` |
| Joint decision | `hybrid_voting`, `voting_recheck` |
| AI lists options | `shortlist_always` |
| AI proposes, manager approves | `human_contestation` |
| AI decides | `ai_only`, `ai_authority` |

**Reported** for each `r`: the counts of stable, leaning and open cells for
designs and for families, beside the counts of the first country runs (7, 14 and 3 of 24);
Nigeria's profile separately; the share of draws in which the winner leads the
best design of *another* family by at least 0.005; the winner under each shape
and index variant. The table of the first country runs is kept and labelled "six designs". A
family count that is higher than the design count is partly mechanical,
because six groups split the draws less than ten designs do, and this is said
beside it.

### 16.4 Part B: how good must the AI be before it should decide?

**B1. The accuracy dial.** A test mode of the existing model, not a design.
The AI's rating of every configuration is its true current F plus an error.
The error is Normal with sd `s`, independent across configurations, fixed for
each firm and configuration, and redrawn at every retraining (every 20
periods). When the landscape changes, the rating changes with it, so this AI
never goes stale. Everything else (the radius of 3, the ten designs, the
manager) is unchanged. The same standard normal errors are used at every `s`,
so the dial changes only their scale.

- `s` 0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08; the manager's noise 0.02, 0.05,
  0.10; K 2, 4, 6; `B` 4; turbulence 0.05; move cost 0; `r` 0 and 0.8 (only
  the three designs that check twice are rerun at 0.8). Both seeds.

*Break-even point*, for each K, manager noise, `r` and seed. *AI-decides* is
the better of `ai_only` and `ai_authority` by mean level, *the rest* is the
best of the other eight.
- *Best up to*: the largest `s` of the grid at which AI-decides has the
  highest mean.
- *Within half a point up to*: the largest `s` at which it is at most 0.005
  behind the rest.
- "Not at any `s`" if it fails at `s` = 0 as well. If the condition holds at
  some `s` but fails at a smaller one, the cell is marked and all values are
  shown.
- Beside each, the crossing point found by linear interpolation of the gap
  between grid values, as description.

*Where the project's own AI sits.* The error of its rating, rating minus true
current F, on the options of periods 21-60 along the paths of `ai_only` and
`ai_advisory`:
- *Nearby error*: over the 298 configurations within 3 flips of the current
  one. Both the root mean square and, per firm and period, the sd around that
  neighbourhood's mean error. The second is the number that corresponds to `s`,
  because an error shared by all options does not change their order.
- *Proposal error*: on the option it proposes, in periods with a proposal: the
  mean (how far it oversells its own proposal) and the root mean square. A
  proposal is chosen for its high rating, so its error is not a draw from the
  error's distribution. The same two numbers are therefore measured for the
  dial AI at every `s`, and the `s` with the same root mean square is given.
- *Performance*: the `s` at which the dial's `ai_only` reaches the same mean
  level as the learning AI's `ai_only`. Description only.
- Settings: K 2, 4, 6, turbulence 0.05, and four AIs: little and noisy data
  (`n_train` 100, label noise 0.10), the midpoint of the project's settings
  (450, 0.02), rich data (800, 0.01) and the AI of B2. 50 landscapes × 20
  starts, both seeds.
- *A limit of the comparison, stated with the result:* the dial's errors are
  independent across configurations. A learning AI's errors are not: similar
  options get similar errors, and they grow after the landscape changes.

**B2. A better learning AI.** The project's AI with three-way terms, retrained
every 5 periods, 1,600 training cases, label noise 0.01, tuned penalty.
Same K, manager noise, `B`, move cost and `r` as B1; turbulence 0 and 0.05; the
ten designs; both seeds; 200 landscapes × 20 starts. If the timed estimate is
above 5 hours, 100 landscapes are used and this is stated. Reported: every
cell in which `ai_only` or `ai_authority` has the highest mean, or is within
0.005 of it, with its interval.

**No prediction.** Nothing here was prototyped.

**How finding 3 is reworded, fixed now.** The new sentence states the limit:
that the count holds for an AI that learns from the firm's own noisy data, the
range of `s` below which letting the AI decide becomes best, and the nearby
error of the project's AI. If any B2 cell has an AI-decides design with the
highest mean on both seeds, the Overview page says so.

### 16.5 Part C: do the head-office findings survive a change of setting?

**Cells.** `sigma` 0.05 and 0.10; K 2, 4, 6; block and random; `A` 4 and 12;
`rho` 1; both seeds: 24 cells per seed. The frame of the second-look runs (60 periods,
measured over 21-60, turbulence 0.05, `d` 0, Normal errors, 12 decisions) is
rerun on the same seeds as the reference. Then one change at a time:

| Change | What is run |
|---|---|
| Longer | 200 periods, measured over 161-200 |
| Calm, turbulent | Turbulence 0; turbulence 0.30 |
| Heavy-tailed errors | Every look's error, of head office and units, first and second, is a Student t with 3 degrees of freedom divided by √3, so its sd is unchanged. It is obtained from the same Normal draw by matching quantiles, so runs stay paired |
| Larger firm | 15 decisions in three units of five. Each unit studies its own five; `A` stays 4 and 12, so `A` = 12 is no longer every option |

Designs: `C(A)`, `CR(A)`, `D`, `DR`, and `CR(A)` at `r` = 0.95.

**Finding 1, the second check.** Two parts.
- *1a.* `CR(A)` − `C(A)` is above zero (24 cells). `DR` − `D` is reported
  beside it (12 cells).
- *1b.* The gain is smaller when the second look almost repeats the first:
  (`CR(A)` at `r` 0) − (`CR(A)` at `r` 0.95) is above zero (24 cells).

**Finding 2, head office against the units.** The better of `C(A)` and `CR(A)`
minus the better of `D` and `DR`, as in 14.6. The finding states a direction
only where the links between units are clear, so the direction is set by the
number of a decision's links that cross units: *more than one*, head office is
ahead; *none*, the units are ahead. Cells with exactly one crossing link carry
no direction and are listed separately with their values.
- 12 decisions: block K 2 has none, block K 4 one, block K 6 three, random K
  2, 4, 6 have 1.5, 2.9 and 4.4 on average.
- 15 decisions: a unit of five leaves room for four links inside, so block K 2
  and 4 have none and block K 6 has two; random K 2, 4, 6 have 1.4, 2.9 and
  4.3. The cell block K 4 therefore changes its meaning, and is judged by its
  own number of links.

**Reported** for each change and seed: the share of cells whose mean
difference has the finding's direction, the share with an interval on that
side of zero, and every cell in which the difference has the *other* sign by
more than 0.005 (a *flip*).

### 16.6 The independent check (Part D)

Not an experiment, but its rule is fixed here too. A second implementation is
written from the memo's text only, in `tests/independent/`, importing nothing
from `src/`. It uses its own random draws, so the two versions are compared as
independent samples. Twelve cells: for each a design's mean level from both
versions, the difference and its standard error. The versions *agree* if no
|difference| exceeds 3 standard errors and the sum of squared standardized
differences is below the 99% point of its chi-square distribution. A failure
is traced to its cause and reported, whether the cause is the code, the check
or the memo's text.

### 16.7 Tests written before the runs

1. With `s` = 0 the AI's rating equals true current F exactly, in every period
   and for every configuration, also after the landscape has changed.
2. The dial's errors have sd `s`, stay fixed between retrainings, are redrawn
   at each retraining, and are the same draws at every `s`.
3. With the dial off, every existing result is unchanged (the fingerprints of
   14.10 and 15.7).
4. AIs reused across the manager's noise and `r` give the same result as AIs
   trained again.
5. The rescaled t errors have the sd of the Normal ones and keep their order;
   with Normal errors every path is unchanged.
6. The larger firm's three shares still add up to F, and its landscape has the
   number of crossing links stated in 16.5.
7. The Part A runs equal the saved draws of the first country runs where the designs overlap
   (checked after the run, 16.3).

### 16.8 Labels and files

Everything in this amendment is **exploratory** or a check; there is no
prediction. Tables: `reports/tables/country_stability.csv`,
`ai_accuracy.csv`, `other_settings.csv`. Code:
`src/simulation/validation_experiments.py` and `validation_analysis.py`. Per-landscape
results are saved in `outputs/validation/` (not committed). At most 8 workers.
Wording as in 14.11 and 15.8.

## 17. Amendment 8 (25 December 2026): is it the second look, or being harder to convince?

*Written and committed after the validation (commit `3bf6a9a`) and before
any code change or run for the thresholds. Sections 3-6 and 10-16 are not changed.
The reporting rules of 11.9 and 14-16 carry over: a lead below 0.005 is too
close to call even when its interval excludes zero, failed predictions are
reported as plainly as supported ones, and 95% intervals are paired across
landscapes. **No design is added.***

### 17.1 Why

Finding 1 says that with noisy data a head office gains 3.7 to 5.7 points by
checking its choice a second time. In every design so far an actor changes
something as soon as the best option it sees looks better than today by any
amount. A second look does two things at once: it brings new information, and
it makes the firm harder to convince. A firm can also be harder to convince
without a second look, by asking for a larger seen gain before it changes
anything. That rival explanation was never tested.

It comes from published work that, according to the working plan for the thresholds, was
read in full after the validation. The summaries here are the working plan's and were not checked
against the papers in this session: Csaszar (2013,
*Organization Science* 24(4), 1083-1101, section 4.1), where one decision maker
with a different approval threshold can copy some, but not all, of the effects
of organizational structure; and Sah and Stiglitz (1986, *American Economic
Review* 76(4), 716-727, section III), where evaluators set their own threshold
and very poor information can favour the structure without the second check.

### 17.2 The bar `m`

An actor changes something only if the gain it sees, after the move cost, is
above `m` times the sd of the noise in the number it is judging. `m` = 0 is
every result so far. `m` is a setting of the existing designs, not a design.

| Actor | What `m` multiplies |
|---|---|
| Head office, human manager, one look | `sigma` |
| A unit | `rho` x `sigma` |
| Both looks of a recheck design | the same sd for each look; each look must pass the bar |
| Joint decision (voting), each look | (1 - weight) x `sigma`, the manager's part of the score |
| Contestation (B looks at one option) | `sigma` / sqrt(B) |
| AI only | the AI's own leave-one-out error (below) |
| AI authority | nothing: the 0.10 loss flag stays, and it is reported with `m` = 0 only |

- *Order.* The move cost comes off first, the best option is picked on the net
  gain, and that net gain must then be above the bar.
- *The modular firm, `M1cap`.* A unit's proposal must pass the unit's bar and
  head office's choice among the combinations must pass head office's bar, with
  the same `m`.
- *A proposal by the AI is not a change.* In advice, contestation, the joint
  decision and the shortlist the AI proposes exactly as before. Whoever makes
  the change applies the bar.
- *The AI alone.* Its bar is `m` times the square root of the leave-one-out
  mean squared error of the penalty it chose, per firm and training (11.4). A
  firm can work this out from its own data. It includes the noise in the
  training labels. It does not depend on the manager's noise, so with
  `sigma` = 0 it is still above zero. The code can provide it for the AI of all
  runs of this section. It is not defined for the accuracy dial (16.4), which is not
  run.
- *What the sd is not.* For the joint decision it leaves out the error of the
  AI's part, and for the AI alone it is the error of one rating, not of a
  difference of two. So the same `m` is not equally strict for every design.
  This matters for the simple rule. The tuned bar adjusts for it.

Grid: `m` = 0, 0.5, 1, 1.5, 2, 2.5. It is not widened if a choice falls on its
edge; how often that happens is reported.

**Three versions, always side by side.**

1. *No bar:* `m` = 0.
2. *Simple rule:* `m` = 1 everywhere (AI authority: 0).
3. *Tuned bar:* for each cell and design (and each `r` for the designs that
   check twice), the `m` with the highest mean level on seed 12109; ties go to
   the smaller `m`. It is scored on 12110 and 12111 only.

The tuned bar assumes that the firm knows how noisy its data are, and which
multiple of that noise suits its problem. The simple rule needs a rough idea of
the noise. The second look needs neither. This is said wherever the tuned bar
is reported.

### 17.3 Seeds, samples and pairing

| Use | Seed |
|---|---|
| Choosing the bar | **12109** |
| Scoring, main | **12110** |
| Scoring, replication | **12111** |

No earlier run used them (searched in the repository and in `outputs/`). 200
landscapes x 20 starts per cell on each seed. Parts 1 and 2 use
`landscape_streams(seed, structure, K)` (13.2), Part 3
`SeedSequence([seed, 6, 2, i])` for setting `i` (14.2), so all bars and designs
of a cell face the same landscapes and draws.

### 17.4 Runs

- **Part 1, the second look.** `C(A)` and `CR(A)`, `A` 4, 6, 12; `sigma` 0.02,
  0.05, 0.10, 0.15; K 2, 4, 6; both structures; `r` 0, 0.5, 0.8; turbulence
  0.05, periods 21 to 60.
- **Part 2, head office or units.** The 640 conditions behind finding 2:
  `sigma` 0.02, 0.05, 0.10, 0.15; K 0, 2, 4, 6, 8; both structures; the four
  `rho`; `A` 12, 6, 4, 2; `r` 0; the same frame. Designs `D`, `DR`, `C(A)`,
  `CR(A)` and `M1cap(A)` (`M1` at `A` = 12), each with its own bar.
- **Part 3, the human-AI designs.** The first 200 of the 800 settings of 15.4,
  in their stored order (`data/processed/ml_human_ai_v2.csv`), on the new
  seeds, with the ten designs. All 800 are run if the timed estimate for the
  runs of this whole section with all 800 is at most 6 hours on 8 workers.
- The two prediction tools are not retrained and the country results are not
  redone. Both use `m` = 0, and this is stated.

### 17.5 Predictions (specified after a prototype, tested on new seeds)

Cells: `sigma` 0.10, K 2, 4, 6, both structures, `A` 4 and 12, turbulence 0.05:
12 cells per seed. A prediction is **supported** only if it holds in every cell
on both 12110 and 12111. The count and the closest cell are reported either
way. Below, `C` and `CR` without a note have no bar.

| | Prediction | Holds in a cell if |
|---|---|---|
| **X1** | `r` = 0: one look with a tuned bar beats one look without a bar by at least 0.02 | tuned `C` - `C`: mean at least 0.02, interval above zero |
| **X2** | `r` = 0: the tuned bar gives at least 60% of the second look's gain | (tuned `C` - `C`) / (`CR` - `C`), a ratio of means, at least 0.60, and tuned `C` - `C` has its interval above zero. The interval of (tuned `C` - `C`) - 0.6 (`CR` - `C`) is reported beside it |
| **X3** | `r` = 0.8: the tuned bar beats the second look by at least 0.01 | tuned `C` - `CR` at `r` 0.8: mean at least 0.01, interval above zero |
| **X4** | `r` = 0: a second look with a tuned bar beats one look with a tuned bar | tuned `CR` - tuned `C`: interval above zero (a lead below 0.005 counts and is reported as small) |

### 17.6 The other findings with a bar (exploratory), rules fixed now

**Finding 2.** Per condition, the better of `C(A)` and `CR(A)` against the
better of `D` and `DR`, as in 14.6, for each of the three versions, with the
same three groups and the same counts as the README (several links, one link,
none; won if the interval excludes zero). It *holds* in a version if, on both
seeds, head office wins more than 95% of the conditions with several links and
the units more than 90% of those with none, the limits the dashboard test
already uses. Beside it: how often each of the five designs has the highest
mean.

**Finding 3.** It *holds* in a version if `ai_only` and `ai_authority` have the
highest mean of the ten designs in no setting on either seed. How often they
are within 0.005 of the best is reported too.

**Finding 4.** Advice minus joint decision, both checking twice, averaged over
the settings in the five noise bands of the joint second look, intervals over settings. It
*holds* in a version if, on both seeds, the interval is above zero in both bands
up to 0.06 and below zero in the band above 0.10. The one-look pair (`ai_advisory`
- `hybrid_voting`) is shown beside it.

*Does a joint decision win only because it is harder to convince?* In the band
above 0.10, and in the others for comparison:
1. joint without a bar minus advice with a tuned bar, and minus the manager
   alone with a tuned bar;
2. the same with the joint decision tuned as well.

If the lead over advice in (1) is gone or reversed, a bar alone gives what the
joint decision gave. If a lead remains in (2), the AI's view adds something
that a bar does not. Both are shown for the one-look and the check-twice pairs.

**How often the best design changes.** The share of settings whose best design
differs from the one without a bar, and the share in which the old best design
is then at least 0.005 behind the new one. As a yardstick: how often the best
design differs between seeds 12110 and 12111 without a bar.

### 17.7 What happens to the four findings

The README and the dashboard are corrected in this work, from the results. If X1
to X4 hold, finding 1 says that a manager with noisy data should be harder to
convince, that asking for a clearly larger gain gives most of the benefit of
checking twice, and that checking twice adds more only when the second look is
fresh. If they do not all hold, the wording follows what was found. A finding
that fails its rule in 17.6 with a bar is changed, and what changed is stated.

### 17.8 Tests written before the runs

1. `m` = 0 reproduces every existing design path for path (the fingerprints of
   13.4, 14.10 and 15.7).
2. With a very large `m` nothing ever changes, for every design with a bar.
3. With `sigma` = 0 the bar has no effect, for every design whose bar is a
   multiple of the manager's or the units' noise. The AI alone is the exception
   (17.2) and is tested separately.
4. The move cost and the bar are both applied, in the order of 17.2.
5. The recheck designs apply the bar to each look.
6. The choosing seed never appears in a scored result.

### 17.9 Disclosure: a prototype was seen

A separate quick version in C, head office only, was run before this amendment
(12 cells per row: K 2, 4, 6, both structures, 4 or 12 looks; turbulence 0.05,
periods 21 to 60). Average gain over one look without a bar, in points:

| `sigma` | `r` | Second look | Simple rule (`m` = 1) | Tuned bar | Second look and tuned bar |
|---|---|---|---|---|---|
| 0.02 | 0 | -0.9 | -0.9 | 0.0 | -0.5 |
| 0.05 | 0 | +1.1 | +1.0 | +1.1 | +1.5 |
| 0.10 | 0 | +4.8 | +3.6 | +4.1 | +5.7 |
| 0.15 | 0 | +5.3 | +3.5 | +4.9 | +7.1 |
| 0.10 | 0.5 | +2.6 | +3.6 | +4.1 | +4.6 |
| 0.10 | 0.8 | +1.0 | +3.6 | +4.1 | +4.0 |
| 0.15 | 0.8 | +0.9 | +3.5 | +4.9 | +4.9 |

A second prototype compared head office with the units, both with a tuned bar
(periods 101 to 200, `rho` 0.25, 0.5, 1). With several links to other units
head office was better in 62 of 72 cells (68 without the bar). With separate
problems the units were better in 30 of 36 (26 without the bar). Part 2 uses
other periods and other `rho`, so its counts are not comparable one to one.

X1 to X4 were written by someone who had seen these numbers and expected them
to hold. Readers should discount them accordingly. Part 3 was not prototyped.

### 17.10 Labels and files

- **Specified after a prototype, tested on new seeds:** X1 to X4.
- **Exploratory:** everything else.
- Files: `src/simulation/thresholds_experiments.py`, `thresholds_analysis.py`,
  `tests/test_thresholds.py`, `reports/tables/thresholds.csv`, one figure.
  Per-landscape results go to `outputs/thresholds/` (not committed). At most 8
  workers. Wording as in 14.11 and 15.8.

## 18. Amendment 9 (25 December 2026): a wider bar for the units, and the country profiles with a bar

*Written and committed after the threshold work (commit `3d45ca8`) and before
any code change or run for the threshold checks. Sections 3-6 and 10-17 are not changed.
The reporting rules of 11.9 and 14-17 carry over. **No design is added, and
there is no prediction. Both checks are exploratory.***

### 18.1 Why

1. *The units may have been held back.* The largest bar tried in 17.2 (2.5) was
   the best one in 34 of the 160 choices for units searching alone, and in 4
   of the 160 for units that check twice.
2. *The country results assume that any gain is enough.* In 17.6 the best of
   the ten human-AI designs changed in 122 of 200 simulated settings once each
   design had a bar that suits its noise. The 24 country results (eight
   profiles, K 2, 4, 6) were never run with a bar.

### 18.2 Check 1: a wider bar for the units

- **Runs.** `D` and `DR`, the four `rho`, with `m` = 3, 3.5 and 4, in the 160
  cells of Part 2 (17.4), on the same three seeds, landscapes and draws. The
  results are added to the saved ones, so the units choose from nine bars.
- **Unchanged:** `C(A)`, `CR(A)` and `M1cap(A)` keep the bars of 17.2. The bar
  is chosen on 12109 and scored on 12110 and 12111, ties go to the smaller.
- **Reported:** the counts of finding 2 with the tuned bar, by number of links
  and seed, old beside new; how often each of the five designs has the highest
  mean; how often the units' best bar is still the largest one.
- **Rule.** If any count changes, the README and the dashboard use the wider
  grid and say that it was widened after the first result was seen. If the
  largest bar is still chosen, that is stated. The grid is not widened again.
- *The advantage this gives.* Only the units get the wider grid. How often the
  other designs were at the edge of theirs is reported beside it.

### 18.3 Check 2: the eight country profiles with a bar

**Designs and versions.** The ten designs of 16.3, `r` 0 for all and `r` 0.8
for the three that check twice, with no bar, the simple rule (`m` = 1) and the
tuned bar, as defined in 17.2. AI authority has no bar.

**Seeds.** 13109 chooses the bar, 13110 and 13111 score it. No earlier run used
them. Landscapes come from `_cell_seed(seed, 2, "random", K)`, as in 16.3.

**Part a, the 24 results.** The baseline calibration, eight profiles, K 2, 4,
6, 200 landscapes x 20 starts on each seed, all six bars of 17.2. For each
cell, design and `r` the tuned bar is the `m` with the highest mean on 13109.
- *The result of a cell* is the design with the highest mean over the 400
  landscapes of both scoring seeds. Each seed is reported too.
- *Changed:* it differs from the result without a bar. Reported for the simple
  rule and the tuned bar and for both `r`, with the number of cells in which
  the old best design is at least 0.005 behind the new one. As a yardstick:
  how often the best design without a bar differs between the two seeds.
- The same counts are given for the families of 16.3.

**Part b, stability.** The rule of 12.5 and 16.3 (*stable* from 80% of the
draws, *leaning* from 60%, *open* below), on the same landscapes and draws as
16.3 (seed 9009, 100 landscapes x 20 starts), with the simple rule and the
tuned bar. The results without a bar are the saved ones of 16.3.
- *All 100 draws of the calibration*, the same as in 16.3, so the verdicts can
  be compared directly.
- *One multiple `m` per profile, K, design and `r`,* the one chosen in part a.
  The bar is `m` times the noise of each draw, so it moves with the draw, but
  `m` does not. A new choice in each draw would need as many runs again. This
  is a limit: a draw far from the baseline may suit another `m`.
- This part is expected to take 4 to 6 hours. The limit of 3 hours for the
  checks does not apply to it.

**Rule for the text, fixed now.** If more than 12 of the 24 results change with
the tuned bar at either `r`, the country section says that the results depend
on how firms decide, and names no best design for any country. If fewer
change, the number is stated beside the results.

### 18.4 Tests written before the runs

1. The wider bars give the same paths as a separate run of the same design and
   bar, and a bar of the old grid gives the values of the Part 2 code.
2. Part a without a bar equals the validation code on the same seed, and each bar
   equals a separate run with it.
3. In part b every design runs with the bar chosen for it, and with `m` = 0
   the runner gives the values of the validation code.
4. The choosing seed never appears in a scored result.

### 18.5 Disclosure

The results of section 17 were known, including the counts of finding 2 and
the 122 of 200. Neither check was prototyped. Eight country cells and one cell
of check 1 were timed on seed 77 before this was written. Only the seconds were
printed.

### 18.6 Files

`src/simulation/threshold_checks_experiments.py`, `threshold_checks_analysis.py`,
`tests/test_threshold_checks.py`, `reports/tables/threshold_checks.csv`. Per-landscape
results go to `outputs/threshold_checks/` (not committed). At most 8 workers.

## 19. Amendment 10 (25 December 2026): a head office that remembers

*Written and committed after the runs of Amendment 9 had ended and before any
run described here. Sections 3-6 and 10-18 are not changed. The reporting
rules of 11.9 and 14-18 carry over. **No design is added.** Memory is a
setting of two existing designs, `C` and `CR`.*

### 19.1 Why

Albert (2025), read in full on 25 December, is the clearest published challenge
to finding 1, and partly its precedent.

- *Firms that do not learn* (his section 4.1) change something only if the seen
  gain is above 0.5, 1 or 2 times the noise, on an NK landscape with N = 12 and
  K = 0 or 3. The highest threshold is best in the long run, from about period
  45 to 50, and the lowest one early on. This is the bar of 17.2. It agrees
  with finding 1 and is cited as earlier work.
- *Firms that remember* and update their beliefs do best at K = 3 when they
  underestimate the noise, and at K = 0 when they judge it correctly.

Head office remembers nothing between periods in this project, so finding 1 was
never tested for a firm that does.

*Two differences to his model remain.* His firms also see their own current
performance with noise. Here it is known exactly. And conditions change here in
half of the runs.

### 19.2 The setting

`memory` is off (every earlier result) or on.

- Head office keeps every look it has taken at each configuration. Its rating
  of an option is the plain average of all its looks at it, the new one
  included.
- It studies `A` options, picks the one with the best rating, and changes if
  that rating is above current performance by more than
  `m` x `sigma` / sqrt(looks at that option so far).
- `CR` studies `A` - 1 options, picks the best rating, looks at that option
  again, adds the look to the average and applies the bar once.
- Current performance is known exactly, as before. When the firm leaves a
  position it does not keep that exact knowledge. If the position comes up as
  an option later, only its looks count.
- After a turbulence shock the old looks stay, because the firm does not know
  that something changed.

*The learner with a prior,* after Albert: a normal prior with the mean and the
variance of the starting landscape, and an assumed noise of `alpha` x `sigma`.
It picks the option with the best updated belief and changes if that belief is
above current performance. No bar. `alpha` below 1 means that the firm
underestimates the noise.

*What this does not test.* A plain average gives an old look the same weight as
a new one, so a firm with many looks at an option hardly reacts to a new one.
Levinthal and Schliesmann (2025) name this as a problem when conditions change.
A firm that forgets old looks, or trusts them less, is not tested. Also, with
memory `CR` averages its two looks, while without memory each look must pass on
its own. So the second look differs in two ways between the two kinds of firm.

### 19.3 Runs

- Head office only: `C(A)` and `CR(A)`, `A` 4 and 12, `r` 0.
- `sigma` 0.05, 0.10, 0.15. K 2, 4, 6. Both structures. Turbulence 0 and 0.05.
  No delay, and a change costs nothing.
- `m` = 0, 0.25, 0.5, 1, 1.5, 2, 2.5, with memory off and on. `alpha` = 0.25,
  0.5, 1, 2, 4, for `C` and `CR`.
- 60 periods. Mean level over periods 21 to 60, as usual, and over periods 1 to
  20 separately, because a bar may cost something early.
- Seeds: **13209** chooses the bar, **13210** and **13211** score it. No earlier
  run used them. 200 landscapes x 20 starts per cell and seed, from
  `landscape_streams(seed, structure, K)` (13.2), so all versions of a cell face
  the same landscapes and draws. The firms are worked through in groups of 5
  landscapes, because one memory holds 4,096 values per firm.
- *The tuned bar:* per cell, design and memory setting, the `m` with the highest
  mean over periods 21 to 60 on seed 13209. Ties go to the smaller `m`. The same
  bar is used for periods 1 to 20, since a firm would not know when to switch.
  Beside it, exploratory: the best single `m` for periods 1 to 20. How often
  the largest bar is chosen is reported.

### 19.4 Predictions (specified after a prototype, tested on new seeds)

Cells: K 2, 4, 6, both structures, `A` 4 and 12: 12 cells per seed. Turbulence
0.05, one look (`C`), periods 21 to 60.

| | Prediction | Supported if |
|---|---|---|
| **Y1** | With memory, `sigma` 0.15: a tuned bar beats no bar by at least 2 points in every cell | in every cell, on both scoring seeds, the mean difference is at least 0.02 and its interval is above zero |
| **Y2** | `sigma` 0.10, on average over the cells: the bar gains less with memory than without | on both scoring seeds, the average of (gain with memory - gain without) has its whole interval below zero |

*Averages over cells.* `A` 4 and 12 share landscapes, so each landscape is first
averaged over them. The six combinations of K and structure are independent.
The interval uses the variance within each of the six.

Everything else is exploratory.

### 19.5 What finding 1 says afterwards, fixed now

Turbulence 0.05, `sigma` 0.10 and 0.15, one look, averages over the 12 cells.

1. *Does being harder to convince still pay in a firm that remembers?* Yes, if
   the tuned bar gains at least 0.005 over no bar, with the interval above
   zero, at both noise levels and on both seeds. Then finding 1 says that it
   holds for both kinds of firm and gives both sizes. If not, finding 1 is
   limited to firms that judge each option afresh.
2. *Is it still about as good as a second look?* The gain of the bar and the
   gain of the second look are shown side by side for firms that remember. A
   sentence that compares the two names the kind of firm it holds for.
3. *Early periods.* If the tuned bar costs at least 0.005 in periods 1 to 20 at
   either noise level, for either kind of firm and on both seeds, finding 1 or
   the text next to it says so.
4. *Learners.* It is reported which `alpha` has the highest mean, how often, and
   whether underestimating the noise is best, whatever the answer.

### 19.6 Tests written before the runs

1. Memory off gives the paths of the threshold code exactly.
2. With memory, and as a learner, every step equals a separate version written
   with plain lists, for one and two looks, `r` 0 and 0.8, and after a change
   of the landscape.
3. Known cases: the first period is the same with and without memory; without
   noise and change memory adds nothing; a very large bar stops every change; a
   learner that expects no noise is memory without a bar; one that expects huge
   noise changes only when its position is below the prior mean.
4. Every version uses `A` looks per period when memory is on.
5. The two groups of periods, the landscape groups and the seeds are kept apart.

### 19.7 Disclosure: a prototype was seen

A separate version in C was run before this amendment: random structure,
turbulence 0.05, periods 21 to 60, 100 landscapes x 20 starts, averages over
K 2, 4, 6 and `A` 4, 12. Gain in points over one look without memory or bar:

| `sigma` | Bar only | Second look only | Memory only | Memory and bar | Memory and second look | All three | Learner, `alpha` 0.5 / 1 / 2 |
|---|---|---|---|---|---|---|---|
| 0.05 | +1.2 | +1.3 | +1.3 | +1.5 | +1.5 | +1.5 | +1.4 / +0.9 / -1.1 |
| 0.10 | +4.2 | +4.9 | +4.1 | +6.5 | +6.1 | +7.1 | +6.6 / +6.4 / +3.1 |
| 0.15 | +4.9 | +5.4 | +3.4 | +8.4 | +5.8 | +9.5 | +8.7 / +8.9 / +5.1 |

At `sigma` 0.10 the bar added 2.4 points with memory instead of 4.2, and 0.3 to
2.0 when head office studied all 12 options. Y1 and Y2 were written by someone
who had seen these numbers and expected them to hold. Readers should discount
them accordingly. The block structure, turbulence 0 and periods 1 to 20 were not
in the prototype. Before this was committed the code here was run on seed 77
only, for tests and timing.

### 19.8 Labels and files

- **Specified after a prototype, tested on new seeds:** Y1, Y2.
- **Exploratory:** everything else.
- Files: part `M` of `src/simulation/threshold_checks_experiments.py`, the setting in
  `noisy_architectures.py`, `memory_analysis.py`,
  `tests/test_memory.py`, `reports/tables/memory.csv`.
  Per-landscape results go to `outputs/threshold_checks/` (not committed). At most 8
  workers.

## 20. Amendment 11 (26 December 2026): the other 600 human-AI settings

*Written, committed and pushed after the threshold checks and the memory runs (commit `d450f77`) and
before any run described here. Sections 3-6 and 10-19 are not changed. The
reporting rules of 11.9 and 14-19 carry over. **No design is added, and no code
is changed for the run.***

### 20.1 Why

Part 3 of Amendment 8 (17.4) compared the ten human-AI designs with every bar in
the first 200 of the 800 settings of 15.4. The other 600 were left out only
because of a time limit. That limit is dropped.

### 20.2 Runs

- Settings 201 to 800, in their stored order (`data/processed/ml_human_ai_v2.csv`,
  column `setting`, 200 to 799).
- Everything else is Part 3 of Amendment 8, unchanged: the same code (`task_p3`
  in `src/simulation/thresholds_experiments.py`), seeds (12109 chooses the bar, 12110
  and 12111 score it), 200 landscapes x 20 starts per setting and seed, ten
  designs, `m` = 0, 0.5, 1, 1.5, 2, 2.5, the versions of 17.2 and the measures of
  17.6.
- The first 200 settings are read from the saved results.
- Command: `python -m src.simulation.thresholds_experiments P3 --settings 800`, at
  most 8 workers. Finished tasks are saved and skipped, so a stopped run resumes.
- **Reported first: the 600 new settings on their own.** Then all 800.

### 20.3 Predictions (the author's own, made without a prototype)

"Suitable threshold" is the tuned bar of 17.2. "First" means the highest mean of
the ten designs over the 200 landscapes of a setting. All three are judged on the
600 new settings only.

| | Question | The author's answer | Holds if |
|---|---|---|---|
| **A1** | With suitable thresholds, will an arrangement in which the AI decides come first in any of the 600 settings? | "Yes" | with the tuned bar, `ai_only` or `ai_authority` is first in at least one setting on at least one of the two scoring seeds |
| **A2** | With suitable thresholds and a second look on both sides, will the joint decision's lead over advice at noise above 0.10 stay below 0.5 points? | "Yes" | the mean of `voting_recheck` - `advisory_recheck`, both with the tuned bar, over the 216 new settings with `sigma_h` above 0.10 is below 0.005 on both scoring seeds. Being behind counts as below |
| **A3** | Will the best design change in more than half of the 600 settings when each design gets a suitable threshold? | "Yes" | the first design with the tuned bar differs from the first one without a bar in more than 300 settings on both scoring seeds |

If the two seeds disagree on A2 or A3, the prediction is reported as not supported
and the split is shown. Everything else is exploratory.

### 20.4 What was known when the predictions were made

- **No trial run was made** of any bar in settings 201 to 800, at any size. The
  author chose from "yes", "no" and "I don't know" and was given the rules above,
  but no expected answer.
- The results of the first 200 settings with bars were known: `ai_only` and
  `ai_authority` first in none, a lead of the joint decision of 0.4 points, and
  another best design in 122 (125 on the other seed) of 200.
- All 800 settings had been run *without* a bar on other seeds (15.4). There
  too the two designs in which the AI decides were first in none.

### 20.5 Files

Per-landscape results go to `outputs/thresholds/tasks/P3/` (not committed). The
analysis is Part 3 of `src/simulation/thresholds_analysis.py`, extended so that it
can report a range of settings. That extension changes no rule above.

## 21. Amendment 12 (26 December 2026): three objections to the paper

*Written, committed and pushed after Amendment 11 (commit `a5be6f7`) and before
any code or run described here. Sections 3-6 and 10-20 are not changed. The
reporting rules of 11.9 and 14-20 carry over. **No design is added.** The tests
below add ways to set a bar, a limit on looks, and a prior view to existing
designs.*

### 21.1 Why

A reader of the paper raised three objections.

1. A suitable threshold assumes that a firm knows its noise and the best multiple
   of it. A second look needs neither. The comparison leaves that out.
2. "Units propose, head office picks" came first most often, but it may use 19
   looks in a period and head office alone only 12.
3. A learner with a prior view and no threshold did about as well as a firm with
   memory and a suitable threshold (19, exploratory). Does a firm with a prior
   view need a threshold at all?

### 21.2 Common to all three

- 200 landscapes x 20 firms per cell and seed, 60 periods, turbulence 0.05, no
  delay, a change costs nothing. Main measure: the mean level over periods 21 to
  60. Periods 1 to 20 are reported separately.
- Seeds: **14109** chooses, **14110** (main) and **14111** (replication) score. No
  earlier run used them. Landscapes from `landscape_streams(seed, structure, K)`
  (13.2), so everything in a cell faces the same landscapes and draws.
- *A suitable threshold* (tuned bar): the `m` with the highest mean over periods
  21 to 60 on seed 14109, per cell and version. Ties go to the smaller `m`.
- A difference below 0.005 (half a point) is too close to call.
- Averages over cells use the interval of 19.4: each landscape is first averaged
  over the values of `A`, and the six combinations of K and structure are
  independent.

### 21.3 B1: a firm that does not know its noise

Head office without memory, one look (`C(A)`). K 2, 4, 6; both structures; `A` 4, 6,
12; `sigma` 0.02, 0.05, 0.10, 0.15: 18 cells per noise level.

**Learns from disappointment.** The bar is a gain in performance, not a multiple of
the noise. After each change the firm notes the gain it saw minus the gain it got
in that period. Turbulence comes before the firm acts, so this difference is
exactly the error of the look at the chosen option. The bar is the mean of all
differences so far, or zero if that mean is negative. It starts at zero and is
updated only after a change. Nothing is tuned.

**Tests its own data.** In periods 1 to 10 the firm uses the last of its `A` looks
on its current configuration, whose performance it knows, and studies `A` - 1
options. The error it sees is a sample of its noise. The bar is the root mean
square of the errors so far, that of the same period included, so it is the simple
rule (`m` = 1) with an estimated noise. In period 1, with a single test look, there
is no bar. From period 11 on the firm studies `A` options and the bar stays at the
root mean square of its ten errors. *Assumption:* errors are equally large for a
known and an unknown option.

**Compared with,** on the same landscapes and draws: no bar; the simple rule
(`m` = 1); the tuned bar (`m` = 0, 0.5, 1, 1.5, 2, 2.5); and a fresh second look
without a bar (`CR(A)`, `r` = 0).

**Reported:** all gains over no bar for every noise level, both groups of periods;
each firm's share of the tuned bar's gain; the average bar in each period as a
multiple of the true noise.

### 21.4 B2: the same limit of 12 looks for all

| Arrangement | Version | Looks |
|---|---|---|
| Head office alone | one look | 12 |
| | with a second look | 11 + 1 |
| Units alone | one look | 4 per unit |
| | with a second look | 3 + 1 per unit |
| Units propose, head office picks | more looks for units | 3 per unit + 3 for head office |
| | more looks for head office | 2 per unit + 6 for head office |

- K 0, 2, 4, 6, 8; both structures; `sigma` 0.02, 0.05, 0.10, 0.15; `rho` 1, 0.8, 0.58,
  0.4: **160 conditions**. `r` = 0. Head office's results do not depend on `rho`.
- These are `C12`, `CR12`, `D`, `DR` and `M1cap` with the number of options per unit
  set for each design (`unit_attention` was one value for a whole run). A unit that
  studies fewer than its four options studies those of its decisions that come first
  in the period's permutation. Head office looks at the combination of all proposals
  first and at the others in random order, as before (13.2).
- *Bars:* 0 to 2.5 as in 17.2, and also 3, 3.5 and 4 for units alone (both versions),
  as in 18.2. How often a choice falls on the largest bar is reported for every
  version.
- Each version gets the bar with the highest mean on 14109. The better of an
  arrangement's two versions, each with its bar, is also chosen on 14109, never on
  the scoring seeds.
- *First* is the arrangement with the highest mean in a condition on a scoring seed.
- **Reported:** first places over all conditions and by number of links to other units
  (none, one, several, as in 17.6); how often the lead is at least 0.005; the mean
  distance to the best; the looks really used. A unit without a proposal saves looks.
  The same without bars, for comparison.

### 21.5 B3: a prior view and a threshold

Head office with memory, one look (`C(A)`), the code of 19.2. K 2, 4, 6; both
structures; `A` 4, 12; `sigma` 0.05, 0.10, 0.15: 12 cells per noise level.

**Learner with a threshold.** Assumed noise 0.5 and 1 times the true noise (`alpha`).
It picks the option with the best belief and changes only if that belief is above
current performance by more than `m` x `sigma` / sqrt(looks at that option).
`sigma` is the true noise for both `alpha`. `m` = 0, 0.25, 0.5, 1, 1.5, 2, 2.5 (19.3),
tuned as in 21.2.

**Learner whose prior view is wrong.** `alpha` = 1, no threshold. The mean of its
prior is one standard deviation of the starting landscape too high (too hopeful) or
too low (too gloomy). The spread of the prior stays right.

**Compared with,** all on the new seeds: one look without memory or bar, memory
alone, memory with a tuned bar, and the learner of 19.2 (`m` = 0).

### 21.6 Predictions (the author's own, made without a prototype)

All at `sigma` 0.10 unless stated, periods 21 to 60, and judged on both scoring
seeds. *Not supported* covers everything that does not meet the rule, also a split
between the seeds, which is then shown.

| | Question | The author's answer | Holds if, on both scoring seeds |
|---|---|---|---|
| **B1a** | What share of the suitable threshold's gain will the firm that learns from disappointment get: under half, half to 80%, or over 80%? | "Over 80%" | (this firm - no bar) / (tuned bar - no bar), each averaged over the 18 cells first, is above 0.80 |
| **B1b** | The same for the firm that tests its own data | "Over 80%" | the same rule for this firm |
| **B1c** | Will the firm that learns from disappointment do better than a fresh second look? | "No" | its lead over the second look, averaged over the 18 cells, is below 0.005. A smaller lead, a tie and being behind all count as "no" |
| **B1d** | With nearly clean data (0.02), will either firm lose more than half a point against no threshold? | "No" | averaged over the 18 cells at `sigma` 0.02, neither firm is more than 0.005 below no bar |
| **B2a** | Which will come first most often over all 160 conditions: head office alone, units alone, or units propose and head office picks? | "Units propose" | this arrangement has more first places over the 160 conditions than each of the others |
| **B2b** | Which will come first most often when decisions have several links to other units? | "Units propose" | the same over the 96 conditions with several links |
| **B3a** | Will a suitable threshold add at least half a point to a learner that knows its noise? | "No" | tuned bar - no bar for the learner with `alpha` = 1, averaged over the 12 cells, is below 0.005 |
| **B3b** | Which wrong view will cost more: too hopeful or too gloomy about untried options? | "About the same" | the costs of the two wrong views, averaged over the 12 cells, are less than 0.005 apart |

Everything else is exploratory.

### 21.7 What was known when the predictions were made

- **No trial run was made** of any of the three tests, at any size.
- The author chose from the answers printed in the questions, "I don't know" among
  them. "About the same" was offered for B3b in addition to the two views. The rules
  above were part of the questions. No answer was suggested.
- Earlier results were known, among them those in the paper: the gains of the simple
  and the suitable threshold and of a second look (17), the first places at unequal
  numbers of looks (17, 18), and the learner without a threshold (19).

### 21.8 Tests written before the runs

1. Every new setting switched off gives the old paths exactly.
2. Without noise, both firms of B1 keep a bar of zero.
3. No arrangement of B2 ever uses more than 12 looks in a period.
4. A learner with `m` = 0 equals the learner of 19.2, and a prior shift of zero
   changes nothing.
5. One small case of each new rule equals a separate version written plainly in a
   test.
6. The choosing seed never appears in a scored result, neither for a bar nor for a
   version.

Before the runs the new code is used only for such tests and for timing, which prints
seconds and no level.

### 21.9 Files

`src/simulation/objections_experiments.py`, `objections_analysis.py`, `tests/test_objections.py`,
`reports/tables/objections.csv`. The settings are in `noisy_architectures.py`.
Per-landscape results go to `outputs/objections/` (not committed). At most 8 workers. The
runs start only after those of Amendment 11 have ended.

## 22. Amendment 13 (26 December 2026): equal looks at smaller limits

*Written, committed and pushed after Amendment 12 and its results (commit
`6288a8c`) and before any code or run described here. Sections 3-6 and 10-21 are not
changed. The reporting rules of 11.9 and 14-21 carry over. **No design is added.** The
test repeats 21.4 with two smaller limits.*

### 22.1 Why

With at most 12 looks for each arrangement, "units propose, head office picks" came
first in 14 of 160 conditions and head office alone in 108 [109] (21.4). Twelve looks
let head office study every single change, which is the best case for it. In the runs
without a common limit, the first places of "units propose" depended strongly on what
head office could study: 110, 91 [95], 57 [59] and 28 [26] of 160 with 2, 4, 6 and 12
looks. The finding may therefore not hold when attention is scarce.

### 22.2 E: the same limit of 9, and of 6, looks for all

| Arrangement | Version | Limit 9 | Limit 6 |
|---|---|---|---|
| Head office alone | one look | 9 | 6 |
| | with a second look | 8 + 1 | 5 + 1 |
| Units alone | one look | 3 per unit | 2 per unit |
| | with a second look | 2 + 1 per unit | 1 + 1 per unit |
| Units propose, head office picks | more looks for units | 2 per unit + 3 for head office | 1 per unit + 3 for head office |
| | more looks for head office | 1 per unit + 6 for head office | not possible |

- **With 6 looks "units propose" has only one version,** because each unit needs at
  least one look and three are left. The other two arrangements still choose the
  better of two versions, which can only help them.
- **As in 21.4:** the 160 conditions (K 0, 2, 4, 6, 8; both structures; `sigma` 0.02,
  0.05, 0.10, 0.15; `rho` 1, 0.8, 0.58, 0.4), `r` = 0, 200 landscapes x 20 firms per
  cell and seed, 60 periods, turbulence 0.05, no delay, no cost of a change. A unit or
  a head office that cannot study all its options studies those that come first in the
  period's permutation. Head office looks at the combination of all proposals first and
  at the others in random order.
- **Bars** as in 21.4: 0 to 2.5, and up to 4 for units alone. How often a choice falls
  on the largest bar is reported for every version.
- **Seeds: 15109 chooses, 15110 (main) and 15111 (replication) score.** No earlier run
  used them. Both limits use the same landscapes and draws.
- Bars and versions are chosen on 15109 over periods 21 to 60, for each condition and
  each limit separately, never on the scoring seeds. *First* is the arrangement with the
  highest mean over periods 21 to 60 in a condition on a scoring seed. Ties in the
  choice go to the smaller `m` and to the version listed first.

**Reported for each limit:** first places over all conditions and by number of links to
other units (none, one, several, as in 17.6); how often the lead is at least 0.005; the
mean distance to the best; the looks really used; the same without bars, and for
periods 1 to 20. Then the order at 6, 9 and 12 looks side by side. The numbers for 12
looks are those of 21.4, from other landscapes, so that comparison is not paired.

### 22.3 Predictions (the author's own, made without a prototype)

Suitable bars, periods 21 to 60, judged on both scoring seeds. *Not supported* covers
everything that does not meet the rule, also a tie and a split between the seeds, which
is then shown.

| | Question | The author's answer | Holds if, on both scoring seeds |
|---|---|---|---|
| **E1** | With 9 looks each, which comes first most often over all 160 conditions: head office alone, units alone, or units propose and head office picks? | "Head office alone" | this arrangement has more first places than each of the others |
| **E2** | The same with 6 looks each | "Units propose" | the same rule |
| **E3** | With 6 looks each and several links to other units, which comes first most often? | "Units propose" | the same over the 96 conditions with several links |
| **E4** | Does "units propose" come first in more conditions with 6 looks than with 12 (14 of 160 on both seeds)? | "I don't know" | *no prediction, exploratory* |

Everything else is exploratory as well.

### 22.4 What was known when the predictions were made

- **No trial run was made** with a limit of 6 or 9, at any size.
- The author chose from the answers printed in the questions, "I don't know" among them.
  The table of looks and the rules above were shown with the questions. No answer was
  suggested.
- The results of 21.4 and the counts in 22.1 were known.

### 22.5 Tests written before the run

1. No arrangement ever uses more than its limit in a period, and every version can reach
   it.
2. With a limit of 12 the new code gives exactly the designs of 21.4.
3. One case of each version with units equals a separate version written plainly in a
   test, also at the smaller limits.
4. The choosing seed never appears in a scored result, neither for a bar nor for a
   version.
5. Invented results in which every prediction holds, and in which none does, give the
   right verdicts. One seed is not enough.

Before the run the new code is used only for such tests and for timing, which prints
seconds and no level.

### 22.6 Files

`src/simulation/equal_looks_experiments.py`, `equal_looks_analysis.py`, `tests/test_equal_looks.py`,
`reports/tables/equal_looks.csv`. Per-landscape results go to `outputs/equal_looks/`
(not committed). At most 8 workers.
