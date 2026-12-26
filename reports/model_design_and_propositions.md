# Model Design and Propositions

This document fixes what the simulation claims and how it is built, before any code is written. Everything that follows depends on the choices made here. It was written as a draft at the start of the project. Later work added dated notes and the verdicts under each proposition, and kept the wording of the propositions.

---

## 1. What the model represents

**The landscape.** The organization faces a set of `N` strategic decisions. Each decision is binary (0 or 1), which keeps the model tractable and standard. A full configuration is a string of `N` bits, so there are `2^N` possible organizations.

**Interdependence.** Each decision's contribution to performance depends on `K` other decisions. `K` is the interdependence parameter. Low `K` means decisions are nearly separable and can be improved one at a time. High `K` means the landscape is rugged, with many local peaks, and improving one decision can spoil others. This is the standard NK formulation used in organizational adaptation research.

**Performance.** The organization's performance is the average of the `N` per-decision contributions, each drawn as a function of that decision and its `K` dependencies. Performance is bounded in [0, 1]. Higher is better. The organization does not know the landscape in advance and learns it only by trying configurations and observing outcomes.

## 2. What an agent is

An agent is a decision-maker that evaluates candidate configurations and adopts moves. The core search behavior is **local search**: flip one decision, keep the change if performance improves. Some agent types are allowed occasional **long jumps** (flip several decisions at once) to escape local peaks.

Agents are **myopic hill-climbers by default.** They do not plan several moves ahead. This is a deliberate simplification and a stated limitation, not an oversight.

## 3. What the organization is, and how architectures differ

The organization is one configuration of `N` decisions. Architectures differ in **who holds search rights over which decisions, and how those decisions are coordinated.**

| Architecture | Search rights | Coordination | Signal used to evaluate a move |
|---|---|---|---|
| Centralized | One agent controls all `N` | Full, by construction | Whole-organization performance |
| Decentralized | `N` split among local agents, each owning a subset | None | Each agent's own local payoff |
| Modular | Same units as decentralized: each proposes its best own move | Every `tau` periods headquarters adopts the combination of unit proposals (8 options incl. no change) with the best whole-organization performance; units move as decentralized in between. Default `tau = 4`, also `tau = 1` | Local payoff for proposals; whole-organization performance on coordination steps |
| Human-AI hybrid | Human and AI agents search jointly (see section 6) | Depends on coupling mode | Depends on coupling mode |

The three non-hybrid architectures are the foundation. The hybrid is the contribution.

## 4. Time and dynamics

Time is discrete. In each period, agents propose and evaluate moves, then adopt according to their architecture's rules. Performance is tracked across `T` periods. A run is one organization adapting over `T` periods on one landscape under one parameter setting. Every reported result is an average over many runs with different random seeds, so nothing rests on a lucky landscape.

## 5. Environment: unevenness, turbulence, shocks, feedback

Institutional unevenness enters the model by changing how hard search is, not by changing the architectures. Four channels:

- **Feedback noise and delay.** Weak infrastructure makes observed performance a noisy or lagged signal of true performance, so agents sometimes adopt bad moves or reject good ones.
- **Search budget.** Weak finance access limits how many moves an organization can attempt per period.
- **Move cost and payoff delay.** Institutional friction taxes each move and delays when its payoff is realized.
- **Turbulence and shocks.** Regulatory turbulence periodically re-shuffles parts of the landscape. Discrete shocks (power, finance, regulatory, digital) drop performance or change parameters at set times, and resilience is measured by recovery afterward.

> **Later note.** This is the first plan. Since the country runs the mapping from the institutional index has five channels, one per sub-index: noise in performance data, options that can be studied per period, the AI's training data, cost per change, and turbulence. Delays, power shocks and lagged payoffs are not in the country mapping (technical report, section 6). Delay was tested on its own in the runs on who searches.

## 6. Human and AI agents (the hybrid layer)

> **Revision note (21 December 2026).** This section replaces the
> first sketch. That sketch described the human as "stronger at local and
> contextual moves" with "noisier" evaluation. It described the AI as
> "stronger at exploiting learned structure and making longer, better-targeted
> jumps", with an advantage that "collapses under misspecification", produced
> through turbulence and capped information quality. It listed four coupling
> modes. Four things changed, and the propositions' wording did not.
>
> 1. **The AI is a learned model, not a noise parameter.** Its failures now
>    come out of the model: a pairwise regression cannot represent
>    higher-order interactions, and its beliefs go stale between retrainings.
>    Before, they were imposed through an "information quality" dial. The
>    argument depends on why the AI fails, so the failure has to be generated,
>    not assumed.
> 2. **Two single-agent benchmarks were added**, human only and AI only. The
>    relevant test of a human-AI combination is against the better of the two
>    agents alone, not only against the human (Vaccaro, Almaatouq and Malone,
>    2024).
> 3. **Every design gets the same human attention budget B.** An early
>    prototype gave the advisory design one extra option for free, which built
>    in its advantage.
> 4. **The coupling modes are defined as allocations of proposal rights and
>    decision rights**, following the split between generating and evaluating
>    alternatives in Knudsen and Levinthal (2007).
>
> Code: `src/simulation/hybrid_coupling.py`. Experiment plan:
> `reports/experiment_plan.md`.

**Question.** When a firm uses an AI system, who should hold the right to
propose and the right to decide, and how does the answer depend on the
environment? This is an organization-design question about allocating
decision rights, not a question about interfaces.

**Setting.** One firm on an NK landscape with N = 12 makes one decision per
period, for T = 60 periods. It knows the raw performance F of its current
configuration from operating, but not the performance of alternatives. Each
period, with probability `turb`, one randomly chosen decision has its
contribution table redrawn. The dependency structure is kept. Performance is
reported as a fraction of the current landscape's optimum, averaged over
periods 21-60.

**Human manager.**

- *Generates* `B` randomly chosen single flips per period. B stands for
  limited attention.
- *Evaluates* each option as its true F plus fresh Normal(0, `sigma_h`)
  noise. The manager sees today's landscape, but imprecisely.
- Each evaluation is one "look". No design spends more than B looks a period.

**AI system.**

- *Learns* by ridge regression (intercept not penalized; since the correction of the AI the
  penalty is chosen at every training by leave-one-out cross-validation
  from 0.3 to 3000, plan Amendment 2; the first runs fixed it at 1) on 12
  main effects and 66 pairwise interactions, with inputs coded −1/+1. It is
  trained on `n_train` random configurations with label noise 0.02, and
  retrained every 20 periods.
- *Generates* every configuration within 3 flips of the current one, 298
  options. It proposes the one it rates highest, if that rating beats its
  rating of the current configuration.
- *Fails* in two ways, both produced by the model. It is misspecified when
  K ≥ 2, increasingly so as K rises, because it cannot represent interactions
  above pairs. It is also stale after turbulence until it is retrained. Its
  error is systematic and repeats every period. The human's noise is fresh at
  every look.

**Designs.** All six designs share the same human budget B:

| Design | Who proposes | Who decides |
|---|---|---|
| Human only | Human, `B` own options | Human: best noisy evaluation, if it beats current F |
| AI only | AI | AI |
| AI advisory | Human, `B − 1` own options, plus the AI proposal (`B` own if the AI has none) | Human, by noisy evaluation |
| AI authority | AI | AI, unless the human sees a loss larger than `flag` = 0.10 |
| Human contestation | AI | The human can veto: the proposal goes ahead only if the human sees a gain |
| Hybrid voting | Same options as advisory | Equal-weight average of the human's and the AI's estimated gains |

In authority and contestation the manager spends all B looks on the single
AI proposal, so the noise is averaged over B draws.

**Pairing.** Every design faces the same landscapes, starts, turbulence, AI
training data and noise draws. A design run alone reproduces its result in
the joint run, and a test checks this.

**Metrics.**

- Mean normalized performance over periods 21-60.
- The 10th percentile across firms, as downside protection.
- Two gaps with paired 95% CIs: *augmentation* (hybrid − human only) and
  *synergy* (hybrid − the better of human only and AI only).

**Link to the institutional channels (section 5).** Four parameters carry
institutional conditions into the hybrid layer:

- `sigma_h` for feedback noise (infrastructure);
- `B` for the search budget (finance);
- `n_train` for the AI's information (digital);
- `turb` for turbulence.

Move cost and delays are not part of the hybrid layer yet. The mapping to the
calibration outputs, with its mismatches, is in section 9 of the experiment
plan.

## 7. Outcome metrics

Every architecture is judged on four metrics, not just one, so the story is about tradeoffs rather than a single winner:

1. **Final performance** (peak reached by period `T`).
2. **Speed of adaptation** (periods to reach a set share of final performance).
3. **Variance** (spread across runs, a measure of reliability).
4. **Resilience** (performance recovery after a shock).

## 8. Simplifying assumptions, stated honestly

Each of these is a modeling choice with a cost. Naming them now is what makes the limitations section of the technical report credible later.

- Decisions are binary and `N` is fixed. Real strategic choices are richer and can be added or dropped.
- Agents are myopic hill-climbers with no multi-period planning.
- The organization is a single adapting entity on a landscape, not a population of competing firms. Different countries are represented as different landscape and parameter settings, not as a market of firms.
- `K` is set to a chosen interdependence structure rather than estimated from data.
- The calibration from indicators to parameters is illustrative, not estimated. This is stated openly and defended by sensitivity analysis, not hidden.

---

## Propositions

Each proposition states the claim, the mechanism behind it, and how the simulation tests it. P1 is a validation anchor: it is a known result used to confirm that the model behaves correctly before anything else is claimed. P2 and P3 are the organization-design contributions. P4 through P7 are the human-AI hybrid contributions and the headline of the project.

### Foundation

**P1 (validation anchor).** As interdependence `K` rises, decentralized architectures lose more performance than centralized ones, with modular between them.
*Mechanism:* local search on a rugged landscape misses complementarities that only whole-organization evaluation can see.
*Test:* sweep `K`, compare final performance by architecture. Expected to reproduce established results; if it does not, the model is wrong and gets fixed.

### Organization design under unevenness

**P2 (open question).** How does institutional unevenness shift the balance between centralized and localized search? Two mechanisms pull in opposite directions, and the simulation adjudicates rather than assuming a winner in advance.
*Localization mechanism:* noisy and delayed feedback poisons whole-organization evaluation more than it poisons narrow local evaluation, which would favor decentralized and modular designs.
*Coordination mechanism:* unevenness compounds the uncertainty and interdependence that local units cannot see past, which would favor centralized designs that act on the whole picture.
*Test:* hold `K` fixed, raise feedback noise and delay, and trace the centralized-versus-localized performance gap. The proposition is supported whichever way the ranking runs, and the result worth reporting is the crossover point where the best architecture flips.

> **Answer (24 December 2026, who searches, seeds 9109 and 9110; a question, so no verdict).** The answer depends on three assumptions: how clear the units' own information is compared with head office's (ρ), how many options head office can study (A), and whether dependencies cross units. Head office and units saw each option through fresh noise (units' payoffs rescaled to their share of performance). When dependencies cross units (random structure, or block K ≥ 6), centralized search beats decentralized and modular τ4 at every ρ down to 0.4, with full attention and almost always with only four options. The *coordination mechanism* holds there. When dependencies stay inside units, the *localization mechanism* appears. At block K = 2 the units win once their information is somewhat clearer (ρ below 0.71-0.87 with full attention) or head office studies four options or fewer. At block K = 4 they need both clearer information and a constraint on head office (ρ below about 0.52-0.72). Delay narrowed the gaps but never reversed a clear lead. The most common winner under noise was neither pure form: units proposing and head office screening every period (modular τ1) was best in 495 of 800 cells. All seven predictions fixed in advance (U1-U6, D1) held on both seeds. They were written from a prototype that the new runs match to within 0.009. Details: `reports/technical_report.md`, section 4; plan Amendment 4 (section 13 of `reports/experiment_plan.md`).

> **Note (24 December 2026, the second look, seeds 10109 and 10110; the answer above is kept and read as "without a second look").** The runs behind it never included a firm that checks its own choice twice, so modular τ1's lead could have come from a change passing two noisy checks rather than from its structure. Two designs were added: centralized with a recheck (head office studies A − 1 options and looks again at its pick, never more than A looks) and decentralized with a recheck (each unit looks again at its own pick). All six predictions fixed in advance (V1-V6) held on both seeds. They were written from a prototype that the runs match closely. With a second look allowed on both sides, modular τ1 is best in 168 [163] of 800 map cells instead of 499 [500] on the same seeds. Centralized wins 201 [200] cells (almost all with σ ≤ 0.02), centralized with a recheck 198 [200], decentralized with a recheck 165 [169], and 328 [322] winners are tied. Modular τ1's remaining wins are mostly where head office studies few options (92 of them at A = 2). The revised answer: where dependencies cross units, a head office that searches itself stays ahead of the units alone, and under noise it does best by looking twice. Where dependencies stay inside units, the units win more often than the answer above said (block K = 2, full attention, σ = 0.05: at every ρ), because they gain more from a second look. The answer now also turns on whether a second look is fresh or repeats the first error: at r = 0.95 it adds almost nothing. The result is not called new and is to be checked against Knudsen and Levinthal (2007) and Sah and Stiglitz. Details: `reports/technical_report.md`, section 4, "The second look"; plan Amendment 5 (section 14 of `reports/experiment_plan.md`).

> **Note (25 December 2026, thresholds, seeds 12110 and 12111; the answers above are kept and hold when everyone acts on any gain they see).** Head office and the units were also allowed to ask for a larger seen gain, a bar of m times the noise, chosen per design and condition on other landscapes. Head office then wins 352 [352] of the 384 conditions with several links across units instead of 375 [375], the units 23 [23] instead of 6 [6]. With one link the units win 37 [35] of 64 and head office 24 [26]. With separate problems the units win 191 [190] of 192. So the direction of the answer stays, but how big a gain each side asks for matters too. Units proposing and head office screening is again the most frequent winner, in 286 [290] of 640 conditions instead of 138 [140]. Details: `reports/technical_report.md`, section 4, "Or simply harder to convince?"; plan Amendment 8 (section 17).

> **Note (26 December 2026, three objections, seeds 14110 and 14111; the notes above are kept).** The count for units proposing and head office screening came with more looks in total. With at most 12 looks per period for every arrangement, head office alone comes first in 108 [109] of 160 conditions, the units alone in 38 [37], and units that propose in 14 [14]. With several links across units head office is first in 94 [94] of 96. So the last arrangement is not the most frequent winner at the same effort. Equal limits below 12 looks were not tested. Details: `reports/technical_report.md`, section 4, "Three objections"; plan Amendment 12 (section 21).

> **Note (26 December 2026, equal looks, seeds 15110 and 15111; the notes above are kept).** The test at equal limits was repeated with fewer looks. With at most 9 looks per period head office alone comes first in 114 [115] of 160 conditions, the units alone in 40 [39] and units that propose in 6 [6]. With at most 6 looks these numbers are 121 [121], 38 [38] and 1 [1]. With several links across units head office is first in 94 [94] and 96 [96] of 96. So the order does not change when attention is scarcer. Details: `reports/technical_report.md`, section 4, "Equal looks at smaller limits"; plan Amendment 13 (section 22).

**P3.** Modular architectures dominate on resilience across most unevenness levels, trading a small amount of peak performance for faster recovery after shocks.
*Mechanism:* periodic coordination lets modules re-adapt locally after a shock without a full central re-search.
*Test:* apply shocks, measure recovery time and post-shock performance by architecture.

> **Status note (21 December 2026, first architecture runs).** Not supported so far. With perfect, free, whole-organization feedback, the centralized architecture recovers best after a shock (four decisions' contribution tables redrawn after period 50) whenever the units are coupled: at K ≥ 4 on block landscapes and K ≥ 2 on random ones. Modular and decentralized designs recover faster only when the units are fully separable (K = 0, block K = 2). The result rests on the centralized firm's perfect feedback, which the noisy and delayed feedback of the later runs removes, so P3 stays open. The wording above is kept as originally stated. Details: `reports/technical_report.md`, section 4.

> **Verdict (24 December 2026, who searches, seeds 9109 and 9110): not supported.** The test used noisy head-office and unit evaluation, limited head-office attention and no turbulence, with the shock of the first architecture runs after period 50 of 100. It covered 96 cells: σ 0-0.10, K 2-6, both structures, ρ 1 and 1/√3, A 12 and 4. Modular τ4 had both the highest level in the five periods after the shock and the shortest recovery time, against centralized and decentralized firms, in 8 of 96 cells (seed 9109) and 5 of 96 (seed 9110). The rule fixed in advance required more than half. All of those cells are on block landscapes with K ≤ 4. By ρ and A: 0 [0] at ρ 1, A 12; 3 [2] at ρ 1, A 4; 1 [0] at ρ 1/√3, A 12; 4 [3] at ρ 1/√3, A 4. Modular τ4 had the shortest recovery in 66 of 96 cells, but centralized had the highest level after the shock in 76. The modular firm drops less (0.024 against 0.032 on average), but it stays lower: 0.815 against 0.867 after the shock. Its coordination sawtooth also makes its recovery look fast. Capping its head office at A looks gives 8 [7]. Details: `reports/technical_report.md`, section 4; plan Amendment 4 (section 13 of `reports/experiment_plan.md`).

### Human-AI coupling (headline)

**P4 (H1).** AI-authority coupling maximizes peak performance in stable, high-digital, low-turbulence environments, and degrades fastest under shocks.
*Mechanism:* the AI's pattern exploitation pays off when the landscape is stable and its information is good, and misfires when the landscape moves.
*Test:* compare coupling modes across a stability-turbulence sweep.

> **Verdict (23 December 2026, tuned AI): not supported, both parts, on both seeds (8010, 8011), and never supported in any of the 15 robustness runs. With own-history training the degradation part becomes "not distinguished".** *Peak (P4a):* AI authority is the best design in none of the six stable, data-rich cells. Another design beats it in all six, by 0.004 to 0.117 of the optimum, and AI advisory is the strongest rival in four of them. *Degradation (P4b):* as turbulence rises from 0 to 0.3, authority loses 0.067, 0.055 and 0.041 at K = 2, 4 and 6. Human contestation loses as much at K = 2 and more at K = 4 and 6 (0.067, 0.066, 0.055), and the human alone loses about 0.02. The AI-led designs are fragile, but authority is not the most fragile. Details: `reports/technical_report.md`, section 5; tests fixed in advance in `reports/experiment_plan.md`, corrected AI under its Amendment 2.*

> **Verdict (22 December 2026, untuned AI; superseded by Amendment 2): not supported, both parts, on both seeds. It is never supported under any robustness change; at flag 0.02 the degradation part becomes "not distinguished".** *Peak (P4a):* AI authority is the best design in none of the six stable, data-rich cells. Another design beats it in all six, by 0.004 to 0.121 of the optimum, and AI advisory is the strongest rival in four of them. *Degradation (P4b):* as turbulence rises from 0 to 0.3, authority loses 0.066, 0.055 and 0.037 at K = 2, 4 and 6. Human contestation loses more (0.066, 0.063, 0.052), and the human alone loses about 0.02. The AI-led designs are fragile, but authority is not the most fragile. The wording above is kept as originally stated. Details: `reports/technical_report.md`, section 5; tests fixed in advance in `reports/experiment_plan.md`.*

**P5 (H2).** Human-contestation gives the best downside protection under high turbulence, at some cost to peak performance.
*Mechanism:* the human veto blocks the AI's confidently wrong moves when its learned pattern has gone stale.
*Test:* measure worst-case and variance under high turbulence by coupling mode.

> **Verdict (23 December 2026, tuned AI): not supported, on both seeds and in all 15 robustness runs.** At turbulence 0.3, contestation's 10th percentile is below the best design's at every K: 0.836 against 0.859 for voting at K = 2, 0.750 against 0.812 for advisory at K = 4, and 0.696 against 0.791 for advisory at K = 6. At K = 4 and 6 it is also below the human alone. Because the manager spends every look on the AI's proposal, a stale AI's proposals are rejected and the firm stands still. Details: `reports/technical_report.md`, section 5; tests fixed in advance in `reports/experiment_plan.md`, corrected AI under its Amendment 2.*

> **Verdict (22 December 2026, untuned AI; superseded by Amendment 2): not supported, on both seeds and under every robustness change.** At turbulence 0.3, contestation's 10th percentile is below the best design's at every K: 0.832 against 0.856 for voting at K = 2, 0.745 against 0.810 for advisory at K = 4, and 0.688 against 0.787 for advisory at K = 6. At K = 4 and 6 it is also below the human alone. Because the manager spends every look on the AI's proposal, a stale AI's proposals are rejected and the firm stands still. The wording above is kept as originally stated. Details: `reports/technical_report.md`, section 5; tests fixed in advance in `reports/experiment_plan.md`.*

**P6 (H3).** AI-advisory coupling yields the best average adaptation across mixed conditions.
*Mechanism:* keeping human judgment in the decision seat while adding AI suggestions captures most of the upside with less of the downside, so it is robust rather than peak-optimal.
*Test:* average performance across the full range of institutional settings by coupling mode.

> **Verdict (23 December 2026, tuned AI): supported on both seeds, by small margins, and not robust.** Over 40 mixed settings, advisory has the highest average at K = 4 (+0.0014 over voting, 95% CI 0.0011 to 0.0017) and K = 6 (+0.0022 over voting, 0.0020 to 0.0025). Both leads are below 0.005, the cutoff below which a lead is called small (chosen after seeing the first decision-rights results). Voting beats advisory at K = 2 by 0.0078. Advisory is the best design in 15%, 50% and 73% of settings at K = 2, 4 and 6, and voting in 45%, 43% and 28%. The verdict holds in 11 of the 15 robustness runs, in 9 of them with leads below 0.005. It fails when the AI is retrained every 5 periods (contestation best at K = 2 and 4, by 0.020 and 0.004), every 10 periods (not distinguished), when it can propose only single changes (voting best at every K, by 0.003 to 0.014) and when it has three-way terms (voting ahead at K = 4 by 0.0009). Details: `reports/technical_report.md`, section 5; tests fixed in advance in `reports/experiment_plan.md`, corrected AI under its Amendment 2.*

> **Verdict (22 December 2026, untuned AI; superseded by Amendment 2): supported on both seeds, but not robust.** Over 40 mixed settings, advisory has the highest average at K = 4 (+0.0085 over voting, 95% CI 0.0081 to 0.0089) and K = 6 (+0.015 over the human alone, 0.014 to 0.016). Voting beats it at K = 2 by 0.0065. Advisory is the best design in 25%, 60% and 83% of settings at K = 2, 4 and 6. The verdict changes under two robustness checks. When the AI is retrained every 5 periods, contestation has the best average at K = 2 and 4. When the AI is limited to single changes, voting is level with advisory at K = 4. The wording above is kept as originally stated. Details: `reports/technical_report.md`, section 5; tests fixed in advance in `reports/experiment_plan.md`.*

> **Note (24 December 2026, the second look and the joint second look, seeds 10109-10110 and 11109-11110; the verdicts above are kept).** The verdict compares the six registered designs, in which the manager looks once at each option. Two later designs let the manager look twice at the pick, with the same number of looks: advisory with a recheck and voting with a recheck. Over the same 40 mixed settings, and with the second look fresh, advisory with a recheck has the highest average of all ten designs at K = 2, 4 and 6, by 0.001, 0.007 and 0.003 over voting with a recheck. So the direction of P6 holds at K = 4 and 6 when both look twice, and now at K = 2 as well, by a very small margin. When the second look mostly repeats the first (r = 0.8), voting is ahead of advice at K = 2 by 0.004 and advice is ahead at K = 4 and 6 by 0.004. The verdict's wording, "supported by small margins, and not robust", still describes the result. The averages hide a pattern: in the wider sample of settings used for the prediction tools (technical report, section 7), advice leads while the manager's performance data are fairly clear, and voting with a recheck leads once their noise passes about 0.10. All of this holds if any gain is enough. With a bar that suits the noise most results per country profile change, so none of them is named here (technical report, section 6). P4, P5 and P7 are not affected: neither new design hands the decision to the AI or limits the manager to a veto, and P7 was not rerun. Details: `reports/technical_report.md`, section 5, "When both look twice"; plan Amendment 6 (section 15 of `reports/experiment_plan.md`).

**P7 (H4).** The value of coupling is non-monotonic in institutional unevenness: it rises with unevenness, then falls once unevenness makes both the human and the AI signals unreliable.
*Mechanism:* coupling helps when the two agents' errors are partly independent, and stops helping when unevenness corrupts both signals at once.
*Test:* plot the coupling benefit against the institutional unevenness index and look for the rise-then-fall shape.

> **Verdict (23 December 2026, tuned AI): not supported on both seeds; not robust; mechanism not as stated.** The rise-then-fall appears only at K = 4. There, the peak at u = 0.625 exceeds u = 0 by 0.017 (0.013 to 0.021) and u = 1 by 0.015 (0.012 to 0.019) on held-out landscapes. At K = 2 the benefit is largest at u = 0, and at K = 6 it dips and then rises, staying positive everywhere. The verdict holds in 9 of the 15 robustness runs, becomes "not distinguished" in 4, and becomes supported when the AI is retrained every 10 periods or limited to single changes. The K = 4 peak passes the shape test in 10 of the 12 runs other than the flag runs. The stated mechanism also fails: coupling helps least where both signals are bad at no K. The fall at the unfavourable end at K = 4 and 6 comes from the AI's shrinking data and from turbulence, while more human noise raises the value of coupling. Details: `reports/technical_report.md`, section 5; tests fixed in advance in `reports/experiment_plan.md`, corrected AI under its Amendment 2.*

> **Verdict (22 December 2026, untuned AI; superseded by Amendment 2): not supported on both seeds; not robust; mechanism not as stated.** The rise-then-fall appears only at K = 4. There, the peak at u = 0.75 exceeds u = 0 by 0.018 (0.014 to 0.022) and u = 1 by 0.030 (0.027 to 0.033) on held-out landscapes. At K = 2 and 6 the benefit is largest at u = 0. The verdict changes to supported when the AI can propose only single changes (all three K) or is trained on the firm's own history (K = 2 and 4). The stated mechanism also fails: coupling helps least where both signals are bad at no K. The fall at the unfavourable end comes from the AI's shrinking data, while more human noise raises the value of coupling. The wording above is kept as originally stated. Details: `reports/technical_report.md`, section 5; tests fixed in advance in `reports/experiment_plan.md`.*

---

## Design decisions, as taken

*This list replaces the open questions of the first draft.*

1. **A single organization, not a population of firms.** One organization adapts on a landscape. Countries are represented as different parameter settings.
2. **P2 is an open question, not a bet.** The draft leaned toward localized search under unevenness. P2 was framed as a question instead, and its answer above does not support a general advantage for localized search.
3. **Human-AI coupling is the main topic, organization design the foundation.** How the results compare with published work is set out in `reports/literature_check.md`.

## Countries

Nigeria, Kenya, Ghana, South Africa, Rwanda, Ethiopia, Senegal, Tanzania. Diverse across fintech maturity, institutional capacity, region, and data availability. All eight are used.
