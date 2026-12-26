# African Firm Adaptation Lab: Technical Report

*This is the full record of the project, by topic: every experiment, every table and every correction. Notes say where a result was changed by a later test, and section 10 has a list of all corrections. A reader who wants the argument and the main results should start with the paper (`reports/paper.md`) or the two-page summary (`reports/summary.md`). Terms differ slightly: the "bar" of this report is the "threshold" of the paper. The rules fixed before each run are in `reports/experiment_plan.md`. Where a section says that a plan was committed before its runs, it means the private history of the project. Readers cannot check that order themselves; the README names the last version of that history.*

---

## 1. Introduction and motivation

Institutional conditions across many African economies are usually described through their constraints: unreliable power, thin access to finance, costly informal friction, uneven digital access, and frequent regulatory change. Most research treats these as a development problem or as a drag on firm performance, an external headwind that lowers output. That framing is not wrong, but it misses something an organization theorist would notice at once. These conditions do not only lower how much a firm produces. They change the information environment in which a firm searches for good decisions. How a firm organizes that search is the heart of organization design, and that is where this project places the problem.

A long tradition in organization theory treats a firm as an entity that cannot see its best set of decisions in advance and has to find them by trying, observing, and adjusting. This runs from Simon's bounded rationality, through March's balance of exploration and exploitation, to the adaptive-search models built on rugged NK landscapes. In that tradition, the value of any organizational design depends on two things: how tangled the firm's decisions are with one another, and how reliable the feedback is that tells the firm whether a move helped. A design that thrives when feedback is clean and decisions are separable can fail when feedback is noisy and decisions are deeply interdependent. Whether decisions sit with one central unit, with independent local units, or inside semi-autonomous modules is therefore not a fixed best answer. It depends on the environment the firm is searching in.

This is the step that turns a development topic into a design problem. Institutional unevenness does not sit outside the firm's search. It acts directly on the levers that decide which design adapts best. Weak infrastructure makes performance feedback noisy and delayed, so a firm can adopt bad moves and reject good ones. Thin finance limits how much a firm can afford to experiment. Informal friction taxes and slows every change. Regulatory turbulence keeps moving the target the firm is adapting toward. Each of these should shift the comparative advantage among architectures. Whether it shifts that advantage toward central coordination or toward local autonomy is not obvious in advance, which is exactly why the question is worth modeling rather than asserting.

What makes African institutional environments especially useful for building theory is that the unevenness is not a single dial. It varies sharply across countries and within them, and it varies across dimensions. A country can combine strong mobile penetration with unreliable electricity, or good urban finance with little rural access. Firms therefore face different profiles of constraint, not just different levels of uncertainty. Different profiles should reward different designs, which gives the setting the natural variation that theory building needs. The continent is a strong context for the question, not merely a place to set an example.

The design question now extends in a way that speaks to current practice. Firms increasingly pair human judgment with algorithmic decision support, and the two have different, partly complementary failure modes. Human judgment is strong where local and contextual knowledge matters, but it is noisier and narrower in reach. Algorithmic recommendation is strong at exploiting learned patterns, but it degrades sharply when conditions shift or its information is poor, and uneven institutions produce both. So the organization-design question is no longer only how to allocate search among human units. It is also how to couple human and algorithmic agents, and under which institutional conditions that coupling helps rather than harms. This is the project's contribution: treating human-AI coupling as an organization-design choice that interacts with the institutional environment.

The project uses African firms as a context for building theory, not for empirical estimation. It does not claim to measure how any real firm performs. It builds a simulation to identify conditions, namely when human-AI organizational architectures improve or weaken adaptation under institutional unevenness. The contribution is conceptual, and its value lies in the conditions it surfaces rather than in point estimates.

---

## 2. Theory and the organization-design frame

*The propositions, with their original wording and verdicts, are in `reports/model_design_and_propositions.md`. The comparison with published work is in `reports/literature_check.md`.*

The project treats a firm as a searcher that cannot see its best set of decisions in advance. Two tasks make up that search (Knudsen and Levinthal, 2007). Someone must propose alternatives, and someone must judge them, and the judging is imperfect. An organization design is then an answer to three questions.

- **Who may propose?** Head office, the units, a manager, an AI, or a mix. Whoever proposes decides which alternatives are seen at all.
- **Who judges, and with how much attention?** Every look at an option uses attention and shows its value with an error. A second look at one option means one other option less.
- **Who decides, and how much evidence is enough?** The one who decides may act on any seen gain, or only on a gain that is clearly larger than the noise.

The third question ties the first two together. Many designs protect a firm from bad changes by adding a check: a second look, a head office that screens proposals, a decision shared with an AI. A check brings new information, and it also makes the firm harder to convince. A firm can have the second effect without the first, by asking for a bigger gain. So the benefit of a design with a check is compared here with what a stricter rule gives alone (section 4, "Or simply harder to convince?").

Three features of the environment shift the answers: how strongly decisions depend on each other, how noisy performance data are, and how often conditions change. Interdependence decides whether units can judge their own changes. Noise decides how much a check is worth. Change makes old knowledge wrong, which matters most for an AI that is trained only now and then.

## 3. Data and the institutional unevenness index

The institutional layer draws on public indicators for eight countries: Nigeria, Kenya, Ghana, South Africa, Rwanda, Ethiopia, Senegal and Tanzania. Country-level measures come from the World Development Indicators, the Global Findex and the Worldwide Governance Indicators, and firm-level measures from the World Bank Enterprise Surveys. Country-level values are the most recent year available. Firm-level values come from each country's newest survey round, 2023–2025 for seven countries and 2020 for South Africa. All firm-level values for a country come from that single round, so they are never mixed across eras. Every value carries its year, and gaps are left blank, never imputed. The indicators form four constraint sub-indexes that correspond to the channels through which the model lets institutions act on search: infrastructure, finance, digital access and institutional friction. Each combines country-level and firm-reported measures, so that, for example, electricity access sits beside the outages firms actually experience. Two governance estimates, political stability and government effectiveness, form a separate turbulence input.

Each indicator is oriented so that a higher score means a more constrained environment. Measures where a high raw value is favourable, such as access, usage, credit and the governance estimates, are inverted after scaling. Scaling is min-max across the eight countries, so a score of zero marks the least constrained country in the set, not an unconstrained one. Outage frequency is the one exception to plain scaling. It is a right-skewed count: three countries report between 6.6 and 10.9 outages a month, while the other five report between 0.75 and 2.9. On a linear scale the high values would flatten the differences within that lower cluster, so a `log1p` transform is applied first, which keeps the ordering and the size of real differences. Indicators are equal-weighted within each sub-index; no indicator is given more theoretical weight than another without a basis for doing so. Two of the planned firm-level measures, average outage losses and e-mail use, are not published for the newest survey rounds. The infrastructure and digital sub-indexes therefore rest on three indicators each, identically for every country.

The four sub-indexes can be summarised as a composite constraint score, their mean, and a dispersion score, their standard deviation. These summaries serve reporting and the later prediction module, not the simulation. The simulation receives the four sub-indexes separately, because each enters through a different mechanism: infrastructure through noise in performance data, finance through the number of options the manager can evaluate, digital access through the data the AI system learns from, and friction through the cost of each change (the repaired mapping; section 6). Collapsing them into one number would assume the very thing this project disputes, that institutional conditions vary along a single dial.

The data support that position. The composite ranges from 0.21 (South Africa) to 0.79 (Nigeria), but countries with similar overall levels differ sharply in profile. Rwanda is the most uneven case: it has the lowest friction in the set (0.09) but one of the highest digital constraints (0.75). Kenya shows the reverse shape, with low infrastructure and finance constraints (0.27 and 0.34) but the highest friction (0.88). Dispersion and composite are only weakly and negatively related (Spearman ρ = −0.36). Nigeria, the most constrained country, is constrained on every front and is the least uneven of the eight. Part of this pattern is mechanical, since min-max scaling limits how dispersed a country at either extreme can be, so it is rechecked under alternative scalings in section 6. Its substantive implication holds either way: for most of these economies, the institutional environment a firm searches in is a profile of constraints, not a level.

One value was replaced by hand. The World Development Indicators carry no figure for Ethiopia's credit to the private sector after 2008. It is replaced by the IMF's figure for fiscal year 2023/24, based on National Bank of Ethiopia data: 11.1% of GDP, excluding public enterprises. The replacement and its source are recorded alongside the original. Moving the firm-level data to the newest survey rounds also corrected a distortion in earlier drafts. South Africa's previous survey data dated from 2007, before load-shedding, and showed it as the most reliable power environment in the set. Its 2020 round records 7.7 outages a month against 0.9 in 2007. South Africa's firm-level data nonetheless remain three to five years older than the other countries', a limitation noted for Section 10.

The mapping from sub-indexes to simulation parameters is set out in the calibration protocol (`reports/calibration_protocol.md`). It is illustrative calibration, not estimation. Each sub-index moves one parameter through a linear, monotonic transform whose direction follows from theory and whose magnitudes are named, adjustable choices that the sensitivity analysis varies (section 6).

## 4. Simulation design

*The landscape and the baseline search, the organizational architectures, the test of P1, and the check against published results.*

The simulation represents an organization's strategic problem as an NK landscape, the standard formalism of the adaptive-search tradition (Kauffman, 1993; Levinthal, 1997; Rivkin, 2000). The organization faces N binary decisions, so a configuration is a string of N bits. Each decision contributes to performance in a way that depends on its own state and on the states of K other decisions. For every combination of those K + 1 states, the contribution is a fixed draw from a uniform distribution on [0, 1], held in a lookup table. Overall performance is the mean of the N contributions. K therefore indexes interdependence directly. At K = 0 each decision can be improved in isolation; as K rises, changing one decision alters the value of others, and the landscape breaks into many local peaks.

The model fixes N = 12 and sweeps K over {0, 2, 4, 6, 8}. Twelve decisions are enough to make search non-trivial, with 4,096 possible configurations. They are also few enough to enumerate every configuration and so find each landscape's global optimum exactly, rather than estimating it. All performance is reported as a fraction of that optimum, so curves are comparable across landscapes and across K. This matters because the raw height of the best peak itself rises with K (from 0.67 at K = 0 to 0.79 at K = 8 in the baseline runs). The K range runs from a fully separable problem to a highly coupled one while staying below the fully random extreme (K = N − 1). Interdependencies are assigned in one of two ways. In the default, each decision depends on K others drawn at random. In the block option, dependencies cluster within contiguous groups of decisions, so the problem has a modular structure for the modular architecture to exploit. When K exceeds a block's size, the remaining dependencies spill across blocks, so even modular problems are only nearly decomposable.

Search follows the myopic hill-climbing assumption set out in the model design. The primary rule is steepest-ascent local search: in each period the searcher evaluates every one-bit change and adopts the best strict improvement, stopping when none exists. Random-mutation hill climbing, which tests one random change per period, serves as a robustness check on the conclusions. Either rule can be given occasional long jumps, multi-bit changes adopted only if they improve performance, which let a searcher escape a local peak. These long jumps will later separate the more exploratory, algorithm-like searcher from the more local, human-like one. Every landscape and every starting point is generated from a single master seed, so each result can be reproduced exactly, and reported figures average over many landscapes and starting points (200 landscapes with 10 starts each in the baseline).

The baseline reproduces the canonical behaviour of the model, which is the precondition for trusting any later result. The mean number of local optima rises from exactly one at K = 0 to 161 at K = 8, and for the fully random case (K = 11) it matches the theoretical value of 2^N/(N + 1) ≈ 315. Steepest-ascent search always reaches the global optimum at K = 0. Its final performance then falls steadily with interdependence, to 0.955 at K = 2, 0.917 at K = 4, 0.888 at K = 6 and 0.870 at K = 8, while the share of searches that find the global optimum drops from 100% to 2%. The same ordering holds under random-mutation search and under block-structured interdependence. One feature deserves emphasis because it runs against intuition. Higher K does not make local search slower: searches on rugged landscapes stop sooner, after about two periods at K = 8 against six at K = 0. They stop because they lock in on a nearby, inferior peak. This premature lock-in, not slowness, is how interdependence defeats local search. The architectures below show that permanent decentralization does not overcome it, while temporary decentralization followed by reintegration does.

### Organizational architectures

Architectures differ in who judges a move, on what signal, and how moves are combined. The twelve decisions are split into three units of four, (0-3), (4-7) and (8-11), and the same split is used on every landscape. In the **centralized** firm one unit judges all twelve single flips on whole-firm performance and adopts the best improvement, one move per period; this is exactly the baseline searcher. In the **decentralized** firm each unit judges only its own four flips, on the sum of its own four contributions, and proposes its best improvement. All units move at once, each from last period's configuration, so a move that helps a unit can hurt the firm. There is no coordination. The **modular** firm proposes in the same way, but every `tau` periods headquarters evaluates the eight combinations of unit proposals, including no change, on whole-firm performance and adopts the best. On the other periods the units move as in the decentralized firm. It is run with `tau = 4` and `tau = 1`. Decentralized and modular firms therefore differ only in coordination. Evaluation effort is held equal: every design evaluates twelve single flips per period. A centralized firm can adopt one move per period, a decentralized or modular firm up to three, one per unit, and this asymmetry drives the speed results.

All designs face the same landscapes from the same starting points, so every comparison is paired: 200 landscapes for each structure and K, with 20 starts each, over 100 periods. After period 50 a shock redraws the contribution tables of four randomly chosen decisions and keeps the dependency structure. Firms carry their configuration across the shock, and performance after it is measured against the new global optimum. Five metrics are reported. The performance level is the mean over periods 41-50, not the last period, because decentralized firms often never settle. Speed is the first period that covers 95% of the climb from the starting point to that level. Variance is the standard deviation of the level across landscapes. Resilience is the mean performance in the five periods after the shock, together with the level over periods 91-100. Instability is the share of firms still changing at period 50. Each design is compared with centralization as a paired difference with a 95% confidence interval computed across landscapes.

### Results

![Performance level by design](figures/level_by_design.png)

The results reproduce the validation anchor P1. Relative to centralized search, the decentralized firm's loss grows with interdependence. On random landscapes it rises from 0.060 of the optimum at K = 2 to 0.126 at K = 8; on block landscapes from zero at K = 2 to 0.062 at K = 8. Modular coordination every four periods lies between the two at every K ≥ 4, although at block K = 4 it is barely ahead of the decentralized firm. The levels agree with an independent prototype implementation to within 0.007 in every cell.

The structure of interdependence matters as much as its amount. On block landscapes with K of three or less, each decision depends only on its own unit, so the units are fully separable. Every design then ends on exactly the same configuration, and decentralized firms get there in about half the time, 2.0 periods against 3.8 at K = 2, because they make three moves per period. On random landscapes the same units cut across dependencies, and decentralization already costs 0.060 at K = 2. As coupling rises, decentralized firms lose their speed advantage as well. From K = 4 on random landscapes, and K = 6 on block landscapes, they take longer than centralized firms to reach 95% of a lower level. Many never settle: at K = 6 on random landscapes, half are still changing at period 50. Their results are also less reliable across landscapes. At that setting the standard deviation of the level is 0.064, against 0.026 for centralized firms.

| K = 6 | Centralized | Decentralized | Modular, tau 4 | Modular, tau 1 |
|---|---|---|---|---|
| Level, block | 0.891 | 0.871 | 0.885 | 0.863 |
| Level, random | 0.890 | 0.792 | 0.847 | 0.853 |
| Speed (periods), block / random | 2.4 / 2.4 | 4.7 / 5.5 | 4.9 / 6.5 | 1.5 / 1.6 |
| SD across landscapes, block / random | 0.025 / 0.026 | 0.033 / 0.064 | 0.029 / 0.049 | 0.026 / 0.028 |
| Recovery, periods 51-55, block / random | 0.883 / 0.885 | 0.814 / 0.748 | 0.830 / 0.782 | 0.861 / 0.853 |
| Level, periods 91-100, block / random | 0.893 / 0.894 | 0.873 / 0.802 | 0.887 / 0.859 | 0.866 / 0.859 |
| Still changing at period 50, block / random | 0% / 0% | 18% / 50% | 10% / 28% | 0% / 0% |

How often to coordinate depends on the structure. On block landscapes with K ≥ 4, coordinating every four periods beats coordinating every period, by 0.015 to 0.022. A likely reason, not yet tested, is that on these landscapes the units' moves spill into one another only slightly, so the uncoordinated moves between coordination steps cost little and let the firm leave peaks that per-period screening would hold it on. On random landscapes the ranking is not robust. A firm coordinated every four periods follows a sawtooth: uncoordinated moves pull it down and each coordination step lifts it back. Averaged over periods 41-50, coordinating every period is ahead, significantly so at K = 6 and 8. Read just after a coordination step, coordinating every four periods is ahead at every K ≥ 4. Both patterns hold on a second, independent seed. This report therefore does not rank the two frequencies on random landscapes.

![Adaptation through a shock at K = 6](figures/shock_timeline_k6.png)

Proposition P3 is not supported so far. From K = 4, and from K = 2 on random landscapes, the centralized firm recovers best after the shock and stays highest to period 100. Localized designs recover faster only where the units are separable (K = 0 and block K = 2). This result should be read with its condition. The centralized firm here receives perfect, free and immediate whole-firm feedback, which is precisely what uneven institutions withhold. The noisy and delayed feedback of the later runs removes that advantage, so P3 remains open rather than rejected here. *(A later test with noisy feedback and limited attention: still not supported; see "Who should search when feedback is poor" below.)*

### Check against published work

Siggelkow and Levinthal (2003) find that when interactions are pervasive, a period of temporary decentralization followed by reintegration gives the highest long-term performance of the structures they compare. A fourth, benchmark-only design tests this: the firm is decentralized for `T0` periods, with `T0` in {1, 2, 5, 10, 20}, and then centralized for 40 periods. It is compared with permanent centralization from the same starting points at the same horizon, on 400 landscapes for each structure and K.

![Gain from temporary decentralization](figures/temporary_decentralization.png)

The model reproduces their result. At every K ≥ 4 and every `T0`, on both structures, temporary decentralization beats permanent centralization, and the 95% confidence interval excludes zero in every cell. The gain grows with the length of the decentralized phase, from between 0.002 and 0.007 at `T0 = 1` to between 0.009 and 0.023 at `T0 = 20`. On block landscapes at K = 4 it stops growing after `T0 = 5`, because the decentralized firms have largely settled by then. There is no gain on separable block landscapes, where decentralization finds the same peak. There is a small gain, about 0.005, on random landscapes at K = 2, where the units are already coupled. The mechanism connects to the lock-in result above. The decentralized phase makes moves that the whole firm would reject, which carries it away from the nearby peak where centralized search stops, and reintegration then climbs from a better region. Permanent decentralization explores in the same way but never consolidates. The replication is qualitative, not exact: Siggelkow and Levinthal use two divisions, while this model uses three units.

### Who should search when feedback is poor: P2 and P3

*Amendment 4 to the experiment plan (section 13; 24 December 2026), committed and pushed before any code change or run. Seeds 9109 (main) and 9110 (replication, in brackets where it differs). Code: `src/simulation/noisy_architectures.py`. Table: `reports/tables/who_searches.csv`.*

**The answer depends on three assumptions.** Whether head office or the units should search turns on (1) how clear the units' own information is compared with head office's, (2) how many options head office can study per period, and (3) whether the firm's dependencies stay inside units or cross them. Fixing any one of these quietly would decide the result. All three were varied, and everything below is stated with them. They are structured assumptions, not measured facts about African firms.

**What changed from the runs above.** There, head office saw the true change in performance of all twelve single changes every period, for free. Now:

- Every actor sees each option it studies through fresh, Normally distributed noise with mean zero. Head office sees the change in whole-firm performance with noise sd σ. A unit sees the change in its own share of performance with noise sd ρσ.
- A unit's payoff is now its share of performance, the sum of its four contributions divided by twelve, so the three units' payoffs add up to firm performance. Without this rescaling, unit noise would be twelve times too small and the localized firms would win for a false reason.
- ρ = 1 means a manager is equally unsure whatever they judge. ρ = 1/√3 (about 0.58) is what independent measurement error gives a unit that measures four of the twelve contributions. ρ was also run at 0.8 and 0.4.
- Head office studies A of the twelve single changes per period (A = 12, 6, 4, 2). With A = 4 this is, draw for draw, the human manager of section 5; a test confirms it.
- The modular head office compares the combinations of the units' proposals, one noisy look each. "No change" is known exactly.
- Turbulence redraws one decision's table with probability 0.05 per period, and performance is the mean over periods 21-60.
- With σ = 0, A = 12 and no turbulence the model reproduces the paths of the runs above exactly (a test).

**The predictions, fixed in advance.** U1-U6 and D1 were written after a prototype and tested on new seeds. "Localized" means decentralized and modular τ4. A prediction is supported only if it holds in every cell it names on both seeds. *Beats* means the paired 95% CI of the difference lies above zero.

| | Prediction | Result | Cells (each seed) | Closest cell |
|---|---|---|---|---|
| U1 | With equal noise (ρ = 1) and full attention, centralized beats both localized designs at K 2, 4, 6, both structures | **Supported** | 24 of 24 | Block K 2, σ 0.05: centralized − modular +0.013 (0.012 to 0.014) [seed 9110] |
| U2 | With ρ = 1/√3 and full attention, both localized designs beat centralized by ≥ 0.005 at block K = 2 | **Supported** | 4 of 4 | σ 0.10: decentralized − centralized +0.025 (0.023 to 0.026) |
| U3 | Block K = 4, ρ = 1/√3: centralized leads with full attention, both localized designs lead when head office studies 4 options | **Supported** | 8 of 8 | σ 0.05: decentralized − centralized(4) +0.005 (0.003 to 0.008) [+0.007] |
| U4 | When dependencies cross units (random K 2-6, block K 6), centralized with 4 options still beats both localized designs at ρ = 1/√3 | **Supported** | 16 of 16 | Random K 2, σ 0.10: +0.028 (0.025 to 0.031) [seed 9110] |
| U5 | Centralized with full attention does better at σ 0.02 than at σ 0, K 2-6, both structures | **Supported** | 6 of 6 | Block K 2: +0.011 (0.009 to 0.013) |
| U6 | Delay never changes whether centralized or decentralized leads, where the lead at d = 0 is ≥ 0.01 | **Supported** | 24 of 24 qualifying | Block K 4, σ 0.05, ρ 1/√3: centralized still ahead by 0.015 at d = 3 [seed 9110] |
| D1 | After the shock, modular τ4 beats decentralized in periods 51-55 on random landscapes at K 4 and 6 | **Supported** | 16 of 16 | Random K 4, σ 0.10, ρ 1: +0.015 (0.013 to 0.018) |

*No lead counted here is below 0.005. The closest is U3's +0.0054 on seed 9109.*

**How much weight these deserve.** Every prediction held in every cell, which is less informative than it sounds. The levels agree with the prototype's to within 0.009 in every one of its 24 cells on both seeds. The predictions were written from that prototype, so passing them shows mainly that the new code and new seeds reproduce it. The tests were designed by someone who expected them to pass.

![Best design map](figures/best_design_map.png)

*Takeaway (without a second look): under noise the best design is usually neither head office alone nor the units alone, but units proposing and head office screening every period (modular τ1). Head office alone wins with clean feedback when dependencies cross units. The units alone win only when they are independent. **Corrected later** ("The second look", below): once head office or the units may look twice at their own choice, modular τ1 is best in 168 of 800 cells, not 495, mostly where head office can study only a few options.*

**P2 answered.** P2 is a question, not a claim, so it has no verdict. Within this model:

- **When dependencies cross units, head office keeps its lead over the units alone.** On random landscapes, and on block landscapes from K = 6, decentralized and modular τ4 firms lose to centralized search at every ρ down to 0.4. This holds with full attention and almost always with limited attention. The exceptions all combine the largest noise, two or four options and ρ below 0.56: random K = 2 (A = 2 with σ ≥ 0.10, A = 4 with σ = 0.15) and block K = 6 (A = 2, σ = 0.15).
- **When dependencies stay inside units, the units can win, and the three assumptions decide when.** At block K = 2 with full attention they win at any ρ when σ = 0.02. At σ 0.05 to 0.15 they win once their information is somewhat clearer than head office's (ρ below 0.71 to 0.87). They win at any ρ once head office can study four options or fewer (up to σ = 0.10). At block K = 4 they need clearer information *and* a constraint on head office: ρ below about 0.52 with full attention and σ ≥ 0.10, or below about 0.71 when head office studies four options and σ ≥ 0.05.
- **The most common winner is a combination** *(without a second look; the next subsection changes this count)*. Units propose their own changes and head office screens the combinations every period (modular τ1). It is best in 495 of the map's 800 cells [497]. It wins in almost every cell with σ ≥ 0.05 and limited attention, and in many with full attention once σ ≥ 0.10. Centralized search is best in 231 [237] cells, mostly with σ ≤ 0.02, or with full attention when dependencies cross units. Decentralized is best in 56 [48], all on separable problems (K = 0 with clean feedback, block K = 2). Modular τ4 is best in 18 [18]. In 154 [148] cells the winner is tied with another design (within 0.005, or not told apart).

Two cautions on modular τ1:

1. *It was not among the predictions*, which concerned centralized against the two localized designs.
2. *Its head office does not obey A.* As fixed in the plan, it looks at every combination of proposals (up to seven) whatever A is. Capping it at A looks (a post hoc run, deviations log) changes the winner in 12 [12] of 800 cells and leaves it best in 485 [488]. Even capped, it uses more evaluations in total than the centralized firm: twelve by the units plus up to A by head office.

A likely reason for its strength, not tested here: a change must pass two independent noisy checks, the unit's and head office's, so fewer bad changes get through. A sign in that direction: at σ = 0.02, modular τ1 does best when the units' noise is *largest* (ρ = 1). Noisy units propose more, and head office filters.

**Crossover points.** The table gives the ρ below which the better of decentralized and modular τ4 beats centralized(A), interpolated between the four ρ levels.

| Structure, K | A = 12, σ 0.05 | A = 12, σ 0.10 | A = 4, σ 0.05 | A = 4, σ 0.10 | A = 2, σ 0.10 |
|---|---|---|---|---|---|
| block 0 | 0.77 | 0.76 [0.75] | units win at every ρ | units win at every ρ | units win at every ρ |
| block 2 | 0.87 | 0.74 [0.75] | units win at every ρ | units win at every ρ | units win at every ρ |
| block 4 | none in range | 0.52 | 0.71 | 0.72 | 0.78 [0.80] |
| block 6 | none in range | none in range | none in range | none in range | none in range |
| block 8 | none in range | none in range | none in range | none in range | none in range |
| random 0 | 0.77 | 0.76 | units win at every ρ | units win at every ρ | units win at every ρ |
| random 2 | none in range | none in range | none in range | none in range | 0.51 |
| random 4 | none in range | none in range | none in range | none in range | none in range |
| random 6 | none in range | none in range | none in range | none in range | none in range |
| random 8 | none in range | none in range | none in range | none in range | none in range |

*"None in range": centralized(A) stays ahead down to ρ = 0.4. The full table (every σ and A, and the crossovers of each localized design separately) is in `who_searches.csv`. With the modular head office capped at A, the crossovers move by at most 0.03. One entry disappears: block K = 6, A = 2, σ 0.15, crossover 0.42.*

![Gap against rho](figures/gap_against_rho.png)

*Takeaway: lowering the units' noise narrows head office's lead everywhere, but it closes the gap only where dependencies stay inside units (block K ≤ 4).*

**Where the centralized firm's lead comes from.** At ρ = 1, σ = 0.05, the gap between centralized (A = 12) and decentralized firms is split into three steps:

1. *Fewer options*: centralized with 12 options against 4.
2. *Units see only their own payoff*: centralized with 4 options against turn-taking units, one unit moving per period in rotation. This step also changes *which* four options are studied: one unit's own block instead of a random four of the twelve.
3. *Units move at the same time*: turn-taking against decentralized.

| Structure, K | Total | 1. Fewer options | 2. Own payoff only | 3. Moving at once |
|---|---|---|---|---|
| block 2 | +0.021 [+0.021] | +0.029 (0.028 to 0.031) [+0.030] | −0.002 (−0.003 to −0.000) [−0.001] | −0.006 (−0.007 to −0.005) [−0.009] |
| block 4 | +0.084 [+0.082] | +0.031 (0.029 to 0.032) [+0.030] | +0.046 (0.044 to 0.048) [+0.043] | +0.008 (0.006 to 0.009) [+0.009] |
| block 6 | +0.169 [+0.169] | +0.027 (0.025 to 0.029) [+0.028] | +0.102 (0.100 to 0.105) [+0.101] | +0.040 (0.038 to 0.041) [+0.040] |
| random 2 | +0.142 [+0.140] | +0.030 (0.029 to 0.032) [+0.030] | +0.098 (0.094 to 0.102) [+0.094] | +0.013 (0.012 to 0.015) [+0.016] |
| random 4 | +0.189 [+0.192] | +0.027 (0.026 to 0.029) [+0.029] | +0.131 (0.128 to 0.134) [+0.131] | +0.031 (0.030 to 0.032) [+0.032] |
| random 6 | +0.218 [+0.218] | +0.026 (0.024 to 0.028) [+0.025] | +0.147 (0.145 to 0.149) [+0.148] | +0.045 (0.044 to 0.047) [+0.044] |

What the steps show:

- **Fewer options costs about 0.03 everywhere.**
- **Once units are coupled, most of the gap is that units judge by their own payoff.** That step is 0.046 to 0.147, 55% to 69% of the total.
- **Moving at the same time adds 0.008 to 0.045 more.**
- **On separable problems (block K = 2) the last two steps reverse.** Units judging their own payoff lose nothing there, and moving at once helps.

**Delay and turbulence (Parts B and C).**

- **Delay.** After a change an actor waited d = 1 or 3 periods before changing again, a simple form of slow feedback, not a model of planning. Delay narrowed the centralized firm's lead by up to 0.04 at d = 1 and 0.06 at d = 3. It never reversed a lead of at least 0.01 (U6). It cost the centralized firm 0.006 to 0.034. Decentralized firms on coupled problems *gained* from it: at random K = 6, σ = 0.05, their level rose from 0.683 to 0.701 at d = 1, probably because waiting damps their oscillation.
- **Turbulence.** Raising it from 0 to 0.30 cost the centralized firm 0.013 to 0.028 and modular τ1 0.011 to 0.032. The decentralized firm lost at most 0.012 at ρ = 1 and 0.021 at ρ = 1/√3, often nothing. Leads narrowed, but no clear lead changed hands in the cells run.

**P3 not supported.** The rule was fixed in advance. Modular τ4 "dominates on resilience" in a Part D cell if, against centralized(A) and decentralized, it has both the highest mean performance in the five periods after the shock and the shortest recovery time to 95% of its own level over periods 41-50. It dominates in **8 of 96 cells [5 of 96]**, far short of the "more than half" needed on both seeds.

- By ρ and A, the counts are 0 [0] (ρ 1, A 12), 3 [2] (ρ 1, A 4), 1 [0] (ρ 1/√3, A 12) and 4 [3] (ρ 1/√3, A 4).
- Every cell where it dominates is on block landscapes with K ≤ 4, where dependencies stay mostly inside units.
- At block K = 2, σ = 0, decentralized and modular firms follow identical paths (8 cells over the two seeds). These are counted as not dominating; counting them would give 12 [9].

The two parts of the rule point different ways, and this is the trap the plan warned about:

| Mean over the 96 cells (seed 9109) | Centralized(A) | Decentralized | Modular τ4 |
|---|---|---|---|
| Level before the shock minus level after (periods 41-50 minus 51-55) | 0.032 | 0.021 | 0.024 |
| Level after the shock (51-55) | **0.867** | 0.800 | 0.815 |
| Level at the end (91-100) | **0.901** | 0.820 | 0.841 |
| Cells with the highest level after the shock | **76** | 10 | 10 |
| Cells with the shortest recovery | 16 | 14 | **66** |

The modular firm drops less and "recovers" sooner, but from a lower level. Under noise it follows a strong sawtooth (figure below): each coordination step lifts it, and the uncoordinated unit moves in between pull it down. Its own average over periods 41-50 mixes peaks and troughs, so the first coordination step after the shock usually clears 95% of it. Its short recovery time is therefore partly an artefact of the measure. The centralized firm drops more but stays well above it throughout. Read with the level beside the drop, the answer is the one the first runs gave under perfect feedback: centralized search recovers best once units are coupled, and noise does not change that.

Modular τ1 was outside the rule. After the shock it is above centralized with four options in 44 of 48 cells, and above centralized with twelve in 16 of 48, mostly on block landscapes with σ ≥ 0.05. This is descriptive only.

![Through the shock](figures/shock_under_noise.png)

*Takeaway: noise does not rescue modular τ4 after a shock. It drops less, but it sits lower throughout, and its coordination sawtooth makes its recovery look fast.*

**The fairer modular version (exploratory).** Capping modular τ4's head office at A looks, the full set of proposals first, costs it 0.0005, 0.002 and 0.0065 on average at A = 6, 4 and 2 (at most 0.032). It changes the best design in 1 [3] of 800 map cells, moves crossovers by at most 0.03, and leaves the P3 count at 8 [7]. The uncapped version used in the predictions therefore did not decide any result.

**A little noise helps the centralized firm (U5).** Raising head office's noise from 0 to 0.02 raised its level by 0.010 to 0.022 under turbulence 0.05. Noise of this size lets it accept slightly worse changes and leave a nearby peak. This is known. Levitan and Kauffman (1995, abstract only) report that a small amount of noise helps a walk on an NK landscape, and Knudsen and Levinthal (2007) find that moderately imperfect judgment beats perfect judgment whenever decisions are linked. This result agrees with them and adds nothing new. Part C did not include σ = 0, so whether the gain needs turbulence was not tested.

**Limits.**

- The units are fixed blocks of four, and the dependency structures are two stylized types.
- Delay is a simple wait, not slow information.
- In the attention-capped versions, only head office's looks are capped, not the units'.
- Unit noise is the same for every unit.
- Neither noise nor attention is measured for any real firm.

### The second look: is it the structure, or a second check?

*Amendment 5 to the experiment plan (section 14; 24 December 2026), committed and pushed before any code change or run. Seeds 10109 (main) and 10110 (replication, in brackets where it differs). Code: `src/simulation/noisy_architectures.py`. Table: `reports/tables/second_look.csv`. The results above stay as they are and are read as "without a second look".*

**The rival explanation.** In the runs above, modular τ1 (units propose, head office screens every period) was best in 495 of 800 map cells. Every change it makes passes two noisy checks, the unit's and head office's, and it uses more evaluations than the centralized firm. A firm that simply checks its own choice a second time was never run. Two new designs do that:

- **Centralized with a recheck (`CR`).** Head office studies A − 1 options. If the best of them looks like a gain, it looks at that option again and adopts it only if the second look is also a gain. It never uses more than A looks.
- **Decentralized with a recheck (`DR`).** Each unit looks a second time at its own pick, with its own noise, and moves only if both looks are gains. A unit uses at most five looks.
- **How fresh the second look is.** The second error is r × the first error plus fresh noise, scaled to the same size. With r = 0 the second look is truly fresh; near 1 the person repeats the same mistake. A check by someone else (head office checking a unit) always has fresh error. The main runs use r = 0; r = 0.5, 0.8 and 0.95 were also run.

**Looks used.** Average evaluations per period, head office and units together, at σ = 0.05 and 0.10:

| Design | Looks, σ 0.05 | Looks, σ 0.10 |
|---|---|---|
| Centralized, A = 12 / `CR`, A = 12 | 12 / 11.7 | 12 / 11.9 |
| Centralized, A = 4 / `CR`, A = 4 | 4 / 3.5 | 4 / 3.6 |
| Decentralized / `DR` (ρ = 1) | 12 / 14.2 | 12 / 14.6 |
| Modular τ1 (ρ = 1): units + head office | 12 + 3.5 | 12 + 5.2 |
| Modular τ1 capped at A = 4 (ρ = 1) | 12 + 2.7 | 12 + 3.4 |

`CR` uses fewer looks than the plain centralized firm, because it skips the recheck when nothing looks like a gain. Modular τ1 uses the most.

**The predictions, fixed in advance.** V1-V6 were written after a prototype (plan, 14.12) and tested on the new seeds. Supported only if true in every named cell on both seeds. *Beats* means the paired 95% CI of the difference lies above zero.

| | Prediction | Result | Cells (each seed) | Closest cell |
|---|---|---|---|---|
| V1 | At σ 0.10, `CR` beats centralized by at least 0.02 (A = 12, K 2-6, both structures) | **Supported** | 6 of 6 | Random K 2: +0.037 (0.035 to 0.038) |
| V2 | At σ 0.02, centralized beats `CR` (same cells) | **Supported** | 6 of 6 | Random K 2: +0.004 (0.002 to 0.005) [seed 10110], a small lead |
| V3 | Where links cross units (random K 2-6, block K 6), σ 0.05 and 0.10, ρ 1 and 1/√3: modular τ1 does not lead `CR` (A = 12) | **Supported** | 16 of 16 | Block K 6, σ 0.05, ρ 1: modular τ1 − `CR` −0.003 (−0.005 to −0.001) |
| V4 | A = 4, σ 0.05, block K 2 and 4: capped modular τ1 beats `CR` by at least 0.01 | **Supported** | 4 of 4 | Block K 4, ρ 1: +0.022 (0.020 to 0.024) |
| V5 | At σ 0.05 and 0.10, `DR` beats decentralized (K 2-6, both structures, ρ 1 and 1/√3) | **Supported** | 24 of 24 | Block K 2, σ 0.05, ρ 1/√3: +0.007 (0.006 to 0.009) |
| V6 | At r = 0.8, σ 0.10: `CR` − centralized is below 0.02 (CI entirely below) | **Supported** | 6 of 6 | Block K 6: +0.012 (0.010 to 0.013) |

As before, passing every cell is less informative than it sounds. The predictions were written from a prototype, and the levels here agree with it closely: `CR` − centralized at block K = 4, σ = 0.10 is +0.044, +0.022, +0.007 and −0.000 at r = 0, 0.5, 0.8 and 0.95, against +0.045, +0.023, +0.008 and −0.000 in the prototype. The tests mainly show that the new code and seeds reproduce it.

![Gain from a second look against noise](figures/second_look_by_noise.png)

*Takeaway: a second look costs a little with clean feedback (σ = 0.02) and pays a lot from σ = 0.05. The units gain more from it than head office, especially at moderate noise.*

- **With little noise a second look wastes attention.** At σ = 0.02, `CR` with A = 12 does worse than centralized by 0.004 to 0.011 at K 2-6 (V2). The second look rejects some good changes, and with A = 12 it costs one option.
- **With noise it pays.** At σ = 0.10, `CR` gains 0.037 to 0.048 (A = 12) and 0.048 to 0.057 (A = 4). `DR` gains more: at σ = 0.05 it gains 0.040 to 0.081 over decentralized at ρ = 1, because units that judge their own payoff with noise move often and wrongly, and a second look stops many of those moves.

![Gain from a second look against r](figures/second_look_by_r.png)

*Takeaway: the gain comes from the second look being independent. When a person mostly repeats their first error (r = 0.95), looking again adds almost nothing.*

**The best design, with a second look on both sides.** The map below counts the best design in each of the 800 cells (structure × K × σ × ρ × A), with the tie rule of the runs above:

| Design | Without a second look (seed 9109) | Same designs, new seeds | With the second look | Same, every head office capped at A |
|---|---|---|---|---|
| Centralized | 231 | 233 [232] | 201 [200] | 215 [212] |
| `CR` | — | — | 198 [200] | 211 [212] |
| Decentralized | 56 | 55 [55] | 55 [55] | 55 [55] |
| `DR` | — | — | 165 [169] | 168 [170] |
| Modular τ4 | 18 | 13 [13] | 13 [13] | 9 [9] (capped) |
| Modular τ1 | 495 | 499 [500] | **168 [163]** | 142 [142] (capped) |
| Winner tied with another design | 154 | 153 [152] | 328 [322] | 323 [324] |

*Takeaway: once each side may look twice at its own choice, no single arrangement is usually best. Modular τ1 keeps about a third of its cells, mostly where head office's attention is short.*

- **Modular τ1 loses two thirds of its cells.** Of the 499 cells it won on the new seeds without a second look, it keeps 168. `CR` takes 166 and `DR` 165. So most of its advantage without a second look came from a change being checked twice, not from the units-propose, head-office-screens structure as such.
- **Where modular τ1 still wins, head office's attention is short.** Its 168 [163] wins are at A = 2 (92 [89]), 4 (43 [42]), 6 (28 [26]) and 12 (5 [6]), all with σ between 0.02 and 0.15, mostly on coupled problems. There the units add options head office cannot study, which is V4. Its lead is below 0.005, or not told apart from the runner-up, in 41 [34] of these cells.
- **`CR` wins under noise when dependencies cross units.** It wins 31, 72 and 93 cells at σ = 0.05, 0.10 and 0.15 [28, 76, 94].
- **Centralized search wins with clean feedback.** 192 of its 201 [192 of 200] cells have σ ≤ 0.02.
- **`DR` wins on separable or nearly separable problems under noise.** These are K = 0 and block K = 2, plus 8 cells at block K = 4.
- **Many cells are close.** In 328 [322] cells the winner is within 0.005 of another design, or not told apart from it, roughly twice as many as before. The second look adds two strong rivals almost everywhere.

**P2 again, with both sides allowed a second look.** Comparing the better of centralized and `CR` (head office) with the better of decentralized and `DR` (the units alone), cell by cell:

- **Where dependencies cross units, the answer does not change.** On random landscapes and on block landscapes from K = 6, head office stays ahead of the units alone, as before. The units are ahead with a CI above zero only when their information is much clearer (ρ = 0.4) and head office studies two or four options: at block K = 6 with A = 2 and σ 0.05 to 0.15, and at random K = 2 with A = 2 and σ ≥ 0.10 or A = 4 and σ = 0.15 [same cells]. The exceptions without a second look were the random K = 2 cells and block K = 6 at σ = 0.15 only. Head office is ahead with a CI above zero in 523 [520] of 800 cells, the units in 254 [254].
- **Where dependencies stay inside units, the units gain more from a second look than head office does, so their region widens.** At block K = 2 with full attention and σ = 0.05, the units now win at every ρ (before: below ρ = 0.88 on the new seeds). At block K = 4 with four options and σ = 0.05, they win below ρ = 0.86 [0.90] (before: 0.71 [0.72]).

| Structure, K | A = 12, σ 0.05 | A = 12, σ 0.10 | A = 4, σ 0.05 | A = 4, σ 0.10 | A = 2, σ 0.10 |
|---|---|---|---|---|---|
| block 0 | 0.87 (0.77) | 0.85 [0.86] (0.76) | units win at every ρ | units win at every ρ | units win at every ρ |
| block 2 | **units win at every ρ** (0.88) | 0.90 [0.91] (0.75) | units win at every ρ | units win at every ρ | units win at every ρ |
| block 4 | none in range | 0.55 [0.56] (0.52) | **0.86 [0.90]** (0.71) | 0.75 [0.76] (0.72) | 0.99 [every ρ] (0.80) |
| block 6 | none in range | none in range | none in range | none in range | **0.48 [0.47]** (none) |
| random 0 | 0.87 (0.77) | 0.86 [0.87] (0.76) | units win at every ρ | units win at every ρ | units win at every ρ |
| random 2 | none in range | none in range | none in range | **none in range** (0.42) | 0.56 (0.52) |
| random 4-8 | none in range | none in range | none in range | none in range | none in range |

*ρ below which the better units-only design (decentralized or `DR`) beats the better head-office design (centralized or `CR`), interpolated between ρ = 1, 0.8, 0.58 and 0.4, seed 10109 [10110]. In brackets ( ): the rule without a second look (better of decentralized and modular τ4 against centralized) on the same seeds. Bold: changed by more than 0.1 or in kind.*

**Statements that change** (the text above is kept, read as "without a second look"):

1. *"Under noise the best design is usually … modular τ1."* No longer true with a second look: it is best in 168 [163] of 800 cells, against 201 for centralized, 198 for `CR` and 165 for `DR`.
2. *"It is best in 495 of the map's 800 cells … It wins in almost every cell with σ ≥ 0.05 and limited attention, and in many with full attention once σ ≥ 0.10."* With a second look: 168 [163] cells. With full attention it wins 5 [6]. Its wins are concentrated where attention is limited.
3. *"Capping it at A looks … leaves it best in 485."* Capped, it is best in 142 [142].
4. *"A likely reason for its strength, not tested here: a change must pass two independent noisy checks."* Now tested: a single actor looking twice at its own choice reproduces most of its advantage. The structure adds something mainly by supplying options when head office's attention is short.
5. *"Centralized search is best in 231 [237] cells, mostly with σ ≤ 0.02, or with full attention when dependencies cross units."* Centralized is best in 201 [200], almost all with σ ≤ 0.02. Under noise `CR` takes its place.
6. *"Decentralized is best in 56 [48], all on separable problems."* Decentralized 55 [55] and `DR` 165 [169]: the units alone win more often, still only on separable or nearly separable problems.
7. *Block K = 2: the units win "once their information is somewhat clearer than head office's (ρ below 0.71 to 0.87)".* With a second look they win at every ρ at σ = 0.05, and below ρ = 0.84 to 0.91 at σ 0.10 and 0.15. *Block K = 4: "below about 0.71 when head office studies four options and σ ≥ 0.05"*: now below 0.73 to 0.86 [0.73 to 0.90].
8. *Part E, budget attention: modular τ1 "comes first in 74 [73] of 96 cells", and every cell for the four noisiest profiles.* With a second look: 64 [63] of 96, and 39 of the 48 cells of the four noisiest profiles (`DR` 6, `CR` 3).
9. *Part E, full attention: "For the noisiest (Nigeria, Ethiopia, Tanzania), modular τ1 mostly keeps its lead."* With full attention `CR` takes those cells: modular τ1 is first in 10 [12] of 96 cells, `CR` in 44 [44].
10. *Part E: "The units alone almost never come first" (3 of 96).* With `DR`, the units alone come first in 9 [10] of 96 cells with budget attention and 6 [6] with full attention, all at block K = 2 [one at block K = 4].

**Unchanged:** U1-U6 and D1, the P3 verdict (the shock runs were not repeated with a second look), the three-step split, delay and turbulence, and the gain from a little noise (U5).

**Revised answer to P2** (qualified in the next subsection: with a bar on both sides the units win more often, and units proposing with head office screening is again the most frequent winner; and further below: with the same 6, 9 or 12 looks for everyone it seldom comes first)**.** Where the firm's dependencies cross units, a head office that searches itself stays ahead of units searching alone, under noise as under clean feedback, and under noise it does best by looking twice at its own choice. Where dependencies stay inside units, the units win more often than the runs without a second look said, because they gain more from a second look than head office does. Units proposing and head office screening is best mainly where head office can study only a few options. The answer still turns on the three assumptions (how clear local information is, how much head office can study, whether dependencies cross units), and now on a fourth: whether a second look is fresh or repeats the first error.

**Published work.** The pattern is known. On an NK landscape, strict checking helps poor judges and hurts good ones (Knudsen and Levinthal, 2007). Two approvals in a row let fewer bad projects through and reject more good ones (Sah and Stiglitz, 1986). When the errors of several people become more alike, extra checks lose their value (Csaszar, 2013). What is specific here is that the second look uses up attention that could go to another option. Details: `reports/literature_check.md`.

**Limits of the second look.** The recheck costs one look and nothing else: no delay and no extra cost per change. Its error is a fixed mix of the first error and fresh noise, the same for every option. Only the person who chose rechecks; a second person looking at a choice is the modular firm's head office, and that check is always fresh.

### Or simply harder to convince?

*Amendment 8 to the plan (section 17; 25 December 2026), committed before any run. Bars chosen on seed 12109, results from 12110 [12111 where it differs]. Table: `reports/tables/thresholds.csv`. X1 to X4 were written after a prototype; the rest is exploratory.*

**The rival explanation.** So far everyone acts on any gain they see. A second look brings new information, but it also makes a firm harder to convince. A firm can be harder to convince without it: change only if the seen gain, after the move cost, is above a bar of *m* times the standard deviation of the noise. Three versions are compared: no bar (*m* = 0, every earlier result), a simple rule (*m* = 1) and a tuned bar (the best of 0 to 2.5 for each design and condition, chosen on other landscapes).

**The tuned bar assumes that the firm knows how noisy its data are, and which bar suits its problem. A second look needs neither, which is a real advantage.**

| Noise, `r` | Second look | Simple rule | Tuned bar | Second look, tuned bar |
|---|---|---|---|---|
| 0.02, 0 | −0.9 | −0.8 [−0.9] | +0.0 | −0.9 |
| 0.05, 0 | +1.1 | +1.0 [+0.9] | +1.1 | +1.1 |
| 0.10, 0 | +4.9 | +3.7 | +4.1 [+4.2] | +5.1 [+5.0] |
| 0.10, 0.5 | +2.6 [+2.7] | +3.7 | +4.1 [+4.2] | +4.3 [+4.4] |
| 0.10, 0.8 | +1.0 [+1.1] | +3.7 | +4.1 [+4.2] | +3.9 |
| 0.15, 0 | +5.3 | +3.5 [+3.4] | +4.8 [+4.9] | +6.3 |
| 0.15, 0.8 | +0.8 | +3.5 [+3.4] | +4.8 [+4.9] | +4.8 [+4.7] |

*Head office's average gain over one look without a bar, in points (12 cells: K 2, 4, 6, both structures, 4 or 12 looks). One look does not depend on `r`.*

| | Prediction (noise 0.10) | Result | Closest cell |
|---|---|---|---|
| X1 | One look with a tuned bar beats one look without by at least 2 points | **Supported** | random K2 A12: +2.8 points (2.6 to 3.0) |
| X2 | It gives at least 60% of the gain from a fresh second look | **Supported** | random K2 A12: 75% |
| X3 | At `r` = 0.8 it beats the second look by at least 1 point | **Supported** | random K2 A12: +2.4 points (2.3 to 2.6) |
| X4 | A fresh second look with a tuned bar beats one look with a tuned bar | **Supported** | block K6 A4: +0.4 points (0.2 to 0.7) |

*Each held in 12 of 12 cells on both seeds.*

![Gain by bar, with one look or two](figures/gain_by_bar.png)

*Takeaway: with noisy data one look with the right bar comes close to a fresh second look. A bar on top of two fresh looks quickly becomes too strict.*

- **Most of the gain needs no second look, in a firm that judges each option afresh.** At noise 0.10 the tuned bar gives 75% to 93% of what a fresh second look gives, over both seeds (75% to 91% on the main seed). If the second look mostly repeats the first mistake, the bar is better by 2.4 to 3.5 points.
- **A fresh second look still adds something:** 0.4 to 1.4 points on top of a tuned bar, over both seeds.
- **The bar must fit the noise.** With nearly clean data (0.02) the best bar is zero, and the simple rule costs 0.8 [0.9] points. On top of a fresh second look the simple rule lowers the gain at every noise level.

**Head office or units, with a bar on both sides.** Conditions won by head office / by the units:

| | No bar | Simple rule | Tuned bar |
|---|---|---|---|
| Several links to other units (384) | 375 / 6 | 338 / 35 [337 / 34] | 352 / 23 |
| One link (64) | 33 / 29 [33 / 28] | 18 / 42 [19 / 41] | 24 / 37 [26 / 35] |
| No links (192) | 11 / 178 [10 / 178] | 1 / 190 | 0 / 191 [0 / 190] |

- **Finding 2 gets weaker.** It fails the rule fixed in advance (head office wins more than 95% of the conditions with several links): 92% with a tuned bar. The direction stays. The units gain more from a bar, and they win where they see their own results more clearly than head office does. Where they see no more clearly, head office wins all 96.
- **"Units propose, head office picks" is again the most frequent winner,** in 286 [290] of 640 conditions against 138 [140] without a bar. This qualifies the result of the second look above: its advantage is not only the second check. *Later note: most of its first places go away when every arrangement has the same number of looks (section "Three objections", below).*

**A wider bar for the units.** The largest bar tried, 2.5, was the best one in 34 of the 160 choices for units that look once and in 4 for units that check twice, so the units may have been held back. They were run again with bars of 3, 3.5 and 4 (plan, section 18.2; `reports/tables/threshold_checks.csv`). The best bar is now the largest one in 1 and 0 of the 160 choices. None of the counts above changes, on either seed. The better of the two units-only designs gained at most 1.1 points, in 32 of 1,280 comparisons. The text therefore keeps the first set of bars.

**Human or AI, with a bar.** Every design was rerun in the first 200 of the 800 settings of section 7 (all 800 would have taken 9 hours, over the limit set in advance). *Later note: the other 600 were run too. The numbers for all 800 are in the section "Three objections" below, and the findings now use those.* Lead of a joint decision over advice where the manager's data are very noisy (above 0.10), in points:

| | No bar | Simple rule | Tuned bar |
|---|---|---|---|
| Manager checks twice | +1.1 | −0.0 [−0.1] | +0.4 |
| Nobody checks twice | +2.0 | +0.6 [+0.7] | +0.6 |

- **Finding 3 holds.** A design in which the AI decides is best in none of the 200 settings, whichever rule is used.
- **Finding 4 holds with a tuned bar, but its second half becomes weak.** It passes the rule fixed in advance, yet with a second check the joint decision's lead is too close to call. With the simple rule it fails. Against advice with a tuned bar, a joint decision without one has no lead left (−0.2 points with a second check, −2.4 without). So most of its lead was being harder to convince. When both have a tuned bar a small lead remains, so the AI's view still adds a little. Over a manager alone with a tuned bar it keeps 2.7 to 2.8 points.
- **The best design changes in 122 [125] of 200 settings** (between seeds, without a bar: 21). In 72 [74] the old best is at least half a point behind. Designs in which someone checks twice are best in 15 [14] settings instead of 115. Once the bar fits, a second check costs 0.6 to 0.8 points on average.

**Limits.** The prediction tools (section 7) use *m* = 0, so a bar could change their answers. For the country profiles this was tested: a bar changes more than half of the results (section 6). The same *m* is not equally strict in every design: a joint decision's bar leaves out the AI's own error. 

### And if head office remembers what it saw?

*Plan Amendment 10 (section 19), committed before any run. Bars chosen on seed 13209, results from 13210 [13211 where it differs]. Table: `reports/tables/memory.csv`. Y1 and Y2 were written after a prototype; the rest is exploratory.*

So far head office judges every option afresh. A firm might also keep what it saw. With a **memory**, its rating of an option is the average of all its looks at that option, and the bar shrinks as looks add up: *m* times the noise, divided by the square root of their number. Old looks stay when conditions change, because the firm does not know that they did.

| Noise | Bar | Second look | Memory | Memory and bar | Memory and second look | All three |
|---|---|---|---|---|---|---|
| 0.05 | +1.0 | +1.2 [+1.1] | +1.1 | +1.3 | +1.3 | +1.3 |
| 0.10 | +4.2 | +4.9 | +4.1 | +6.5 [+6.4] | +6.1 | +7.1 [+7.2] |
| 0.15 | +4.9 [+4.8] | +5.3 | +3.4 [+3.3] | +8.4 [+8.3] | +5.9 | +9.5 [+9.4] |

*Head office's average gain over one look without memory or bar, in points (12 cells: K 2, 4, 6, both structures, 4 or 12 looks; turbulence 0.05, periods 21 to 60, `r` = 0, tuned bars).*

| | Prediction | Result |
|---|---|---|
| Y1 | With memory and noise 0.15, a tuned bar adds at least 2 points in every cell | **Supported** in 12 of 12 cells on both seeds. Closest: random K6 A12, +2.5 points (2.3 to 2.8) |
| Y2 | At noise 0.10 the bar adds less with memory than without, on average | **Supported.** −1.7 [−1.8] points |

*Each held on both seeds.*

- **Being harder to convince pays in both kinds of firm, but not equally.** If head office remembers, at noise 0.10 it adds 2.4 points instead of 4.2, at 0.15 5.0 instead of 4.9 [4.8], and at 0.05 0.2 instead of 1.0.
- **It adds little if head office remembers and can study all 12 options:** at noise 0.10 the bar then adds 0.9 points, against 4.0 [3.8] if it studies four. In 2 of the 12 cells, both with 12 options, it adds less than half a point. There the smallest gain is 0.1 points. A likely reason, not tested: such a firm sees the same options again in every period, so its own memory already averages the noise out.
- **The bar should be lower with memory.** At noise 0.10 it is 0.7 times the noise on average, against 1.3 without memory. The largest bar of the grid was never chosen.
- **Against a second look the order turns around.** In a firm that judges each option afresh, a fresh second look adds a little more than the bar. In a firm that remembers, the bar adds more than a second look: 2.4 points against 2.0 at noise 0.10, and 5.0 against 2.5 at 0.15. With 12 options at noise 0.10 the two are level (−0.2 points). A second look on top of the bar still adds 0.6 [0.7] and 1.1 points.
- **Early periods.** In periods 1 to 20 the tuned bar adds 1.6 [1.5] and 1.3 [1.2] points without memory, and 1.2 and 2.1 [2.0] with it, at noise 0.10 and 0.15. So on average it costs nothing early. In one of the 72 cells it costs 1.4 [1.5] points (no memory, no turbulence, block K = 2, 12 options, noise 0.15). A lower bar suits the early periods better, as in Albert (2025). At noise 0.15 the best bar without memory is 1.2 times the noise on average for periods 1 to 20 and 1.6 for periods 21 to 60.
- **Without turbulence the picture is the same.** Without turbulence the bar adds 2.6 [2.5] and 5.5 [5.4] points with memory at 0.10 and 0.15.

**A learner with a prior.** Albert's firms start from a belief about how good an average option is and update it. The same was done here, with no bar. `alpha` is the noise the firm assumes, as a multiple of the true noise.

| Noise | `alpha` 0.25 | 0.5 | 1 | 2 | 4 |
|---|---|---|---|---|---|
| 0.05 | +1.2 | +1.2 | +0.6 | −1.3 | −4.8 [−4.9] |
| 0.10 | +5.0 [+4.9] | +6.5 | +6.3 [+6.2] | +3.0 [+2.9] | −1.6 |
| 0.15 | +5.2 [+5.1] | +8.6 | +8.9 [+8.8] | +5.1 [+5.0] | +0.7 [+0.6] |

*One look, same cells and yardstick as above.*

- **Underestimation is often best, as in Albert's complex setting, and it is not slight.** A learner that underestimates the noise has the highest mean in 12 of 12 cells at noise 0.05, 8 [10] at 0.10 and 5 at 0.15. In the other cells one that judges it correctly does. At noise 0.05 the best learner assumed a quarter of the true noise in 8 [7] cells and half of it in 4 [5]. At 0.10 it assumed a quarter in 2 and half in 6 [8], and at 0.15 half in 5. One that overestimates it is never best.
- **This does not contradict the bar.** The prior pulls every rating toward the average, so such a learner is already hard to convince. One that judges the noise correctly does about as well as a memory with a tuned bar (−0.3 and +0.5 points at 0.10 and 0.15). That the prior is the reason is an interpretation, not a tested result.

**Limits.** The memory gives an old look the same weight as a new one, so with many looks it hardly reacts to change (Levinthal and Schliesmann, 2025). A firm that forgets was not tested. When head office leaves a position it does not keep its exact performance. With memory the two looks of a second check are averaged, without memory each must pass, so the two kinds of firm differ in that too. The learner knows the mean and spread of its starting landscape. Memory was tried for head office only, not for units or for the human-AI designs of findings 2 to 4.

**Published work.** That noisy estimates call for a stricter bar is known, both for a single choice (Rasmusen, 1992; Sah and Stiglitz, 1986) and on an NK landscape (Baumann and Martignoni, 2011; Albert, 2025). Albert sets the bar as a multiple of the noise, as here, and finds that the highest one is best in the long run and the lowest one early on. Sah and Stiglitz also show that a second approval can lose its value when people set their own bars and information is very poor. This section adds a comparison of the size of the two at the same effort. One result points the other way: when Albert's firms remember what they saw, those that underestimate the noise do better in complex settings (K = 3). The runs with a learner above point the same way at low and middle noise, and a bar still pays in a firm that remembers. A change is free in these runs, which should favour a looser bar. Details: `reports/literature_check.md`.

### Three objections, and all 800 human-AI settings

*Amendments 11 and 12 to the plan (sections 20 and 21; 26 December 2026), committed before any run. The author made the eleven predictions without a prototype. Bars of the 600 settings chosen on seed 12109, results from 12110 [12111 where it differs]; bars of B1 to B3 chosen on 14109, results from 14110 [14111]. Tables: `reports/tables/all_settings.csv` and `objections.csv`. Everything outside the prediction table is exploratory.*

| | Prediction | Result |
|---|---|---|
| A1 | With a tuned bar, an AI that decides comes first in at least one of the 600 added settings | **Not supported.** In none |
| A2 | With a tuned bar and a second check on both sides, the joint decision's lead over advice at noise above 0.10 stays below 0.5 points | **Supported.** 0.33 [0.32] points |
| A3 | The best design changes in more than half of the 600 settings with a tuned bar | **Supported.** 340 [333] |
| B1a | A firm that learns from disappointment gets over 80% of the tuned bar's gain | **Not supported.** 69% [71%] |
| B1b | A firm that tests its own data gets over 80% of it | **Supported.** 83% [84%] |
| B1c | The firm that learns from disappointment does not beat a fresh second look | **Supported.** It is 2.1 [2.0] points behind |
| B1d | With nearly clean data (0.02) neither firm loses more than half a point | **Not supported.** They lose 0.7 and 0.9 points |
| B2a | At 12 looks each, "units propose, head office picks" comes first most often over all 160 conditions | **Not supported.** Head office alone does |
| B2b | The same with several links to other units | **Not supported.** Head office alone does |
| B3a | A tuned bar adds less than half a point to a learner that knows its noise | **Supported.** It adds nothing |
| B3b | A prior view that is too hopeful costs about as much as one that is too gloomy | **Not supported.** Too gloomy costs more, by 2.0 points |

*Five of eleven held. B1 to B3 are judged at noise 0.10, except B1d and B2 (all four levels).*

**B1. A firm that does not know its noise.** The tuned bar assumes that a firm knows its noise and the best multiple. Two firms start without either. One *learns from disappointment*: its bar is the average difference between the gain it saw and the gain it got, over all its changes so far. The other *tests its own data*: in periods 1 to 10 it spends one look per period on its current configuration, whose performance it knows, and its bar is the root mean square of the errors it saw. Head office judges every option afresh. Gain over one look without a bar, in points (18 cells: K 2, 4, 6, both structures, 4, 6 or 12 looks; periods 21 to 60):

| Noise | Learns from disappointment | Tests its own data | Simple rule | Tuned bar | Fresh second look |
|---|---|---|---|---|---|
| 0.02 | −0.7 | −0.9 | −0.9 | +0.0 | −0.9 |
| 0.05 | +0.1 [+0.2] | +0.9 | +1.0 [+1.1] | +1.1 | +1.2 [+1.3] |
| 0.10 | +3.0 | +3.6 | +3.9 [+3.8] | +4.3 | +5.1 [+5.0] |
| 0.15 | +3.6 [+3.7] | +3.4 | +3.6 | +5.0 | +5.4 |

- **Both gain without being told the noise, but less.** At noise 0.10 the firm that tests its own data gets 71% of the gain of a fresh second look, and the one that learns from disappointment 59% [60%]. Per cell and over both seeds this is 42% to 83% and 30% to 72%. The tuned bar gets 74% to 93% in these runs. No cell has either firm ahead of the fresh second look.
- **The firm that tests its own data finds the simple rule.** From period 10 on its bar is 0.98 times the noise. It cannot learn which multiple is best.
- **The firm that learns from disappointment becomes too strict.** At noise 0.10 its bar is 1.6 times the noise in period 10 and 1.9 in period 60, above the best values of 1 to 1.5. A possible reason, not tested: it learns only from options it adopted, whose errors were lucky.
- **Both need time.** In periods 1 to 20 at noise 0.10 they gain 0.3 and 1.2 points, against 2.2 for a second look.

**B2. The same 12 looks for everyone.** Head office alone studies 12 options, or 11 and checks its pick. Each unit alone studies 4, or 3 and checks its pick. When units propose, each studies 3 and head office looks at 3 combinations, or each studies 2 and head office looks at 6. The better version and all bars were chosen on the choosing seed. Conditions in which each comes first, with a tuned bar:

| | Head office alone | Units alone | Units propose, head office picks |
|---|---|---|---|
| Several links to other units (96) | 94 | 0 | 2 |
| One link (16) | 12 | 1 | 3 |
| No links (48) | 2 [3] | 37 [36] | 9 |
| All (160) | 108 [109] | 38 [37] | 14 |

- **"Units propose, head office picks" is no longer the most frequent winner.** Its 286 [290] first places of 640 above came with more looks. Most of them came where head office could study little: 110 of 160 conditions with 2 looks, 91 [95] with 4, 57 [59] with 6, and 28 [26] with 12. Only the last number can be compared with the 14 here.
- **It is still the second best with several links.** There it is 2.0 points behind the best on average, and units alone 6.9 [7.0].
- **Limits.** Twelve looks let head office study every single change. The next subsection repeats the test with 9 and 6 looks. The looks really used per period are 11.9 for head office, 10.5 for units alone and 10.2 when units propose, because a unit without a proposal saves looks.

**B3. A learner with a bar, and a learner with a wrong view.** Head office remembers and starts from a prior view of untried options, as in the subsection on memory above. Gain over one look without memory, in points (the same 12 cells):

| Noise | Memory | Memory and bar | Learner | Learner and bar | Learner that halves the noise | The same with a bar | Too hopeful | Too gloomy |
|---|---|---|---|---|---|---|---|---|
| 0.05 | +1.1 | +1.3 | +0.6 [+0.7] | +0.6 [+0.7] | +1.2 | +1.2 [+1.3] | +1.1 [+1.2] | +0.1 |
| 0.10 | +4.0 | +6.5 [+6.4] | +6.2 | +6.2 | +6.5 | +6.9 | +7.1 | +5.1 [+5.0] |
| 0.15 | +3.3 | +8.3 | +8.8 [+8.9] | +8.8 [+8.9] | +8.6 | +9.3 | +9.8 | +7.2 |

- **A right prior view leaves nothing for a bar to do.** The best bar was zero in every cell. A learner that takes its noise to be half as large gains 0.4 [0.3] and 0.7 [0.8] points from a bar at noise 0.10 and 0.15.
- **Too gloomy costs, too hopeful helps.** The view was moved by one standard deviation of performance on the landscape. Too gloomy costs 0.5, 1.2 [1.1] and 1.7 points at noise 0.05, 0.10 and 0.15. Too hopeful gains 0.5, 0.9 and 1.0. The reason was not tested. One possibility is that options near a good configuration are better than the average option of the whole landscape.

**A. All 800 human-AI settings.** The time limit that had stopped the first threshold runs at 200 settings was dropped. The 600 added settings are the test, because the first 200 had been seen. Lead of a joint decision over advice at noise above 0.10, in points:

| | No bar | Simple rule | Tuned bar |
|---|---|---|---|
| 600 added, manager checks twice | +0.8 | −0.1 | +0.3 |
| All 800, manager checks twice | +0.9 | −0.1 | +0.4 |
| 600 added, nobody checks twice | +1.7 | +0.6 | +0.5 |
| All 800, nobody checks twice | +1.8 | +0.6 | +0.5 |

- **Finding 3 holds.** An AI that decides is best in none of the 800 settings, whichever rule is used. With a tuned bar the better of its two designs is 11.6 points behind the best on average.
- **Finding 4 holds with a tuned bar, and fails with the simple rule,** as in the first 200. With a second check on both sides the lead falls from 0.91 to 0.35 points (0.29 to 0.41). A joint decision without a bar is 0.3 points behind advice with a tuned one. Over a manager alone with a tuned bar and a second check it keeps 2.6 points.
- **The best design changes in 462 [458] of the 800 settings** (between seeds, without a bar: 75). In 268 [263] the old best is at least half a point behind. Designs in which someone checks twice are best in 83 [82] settings instead of 450 [444]. Once the bar fits, a second check costs 0.6 to 0.8 points on average.
- **With a tuned bar a list of options from the AI comes first as often as advice:** in 286 [291] settings against 287 [283]. Without a bar it was 22 [21] against 189 [193]. On average the list is 1.0 points behind the best of a setting, and advice 0.6.

### Equal looks at smaller limits

*Amendment 13 to the plan (section 22; 26 December 2026), committed before any code or run. The author made the predictions without a prototype. Bars and versions chosen on seed 15109, results from 15110 [15111 where it differs]. The rows for 12 looks repeat B2 of the section above (seeds 14110 and 14111, other landscapes). Table: `reports/tables/equal_looks.csv`. Everything outside the prediction table is exploratory.*

| | Prediction | Result |
|---|---|---|
| E1 | At 9 looks each, head office alone comes first most often over all 160 conditions | **Supported.** In 114 [115] |
| E2 | At 6 looks each, "units propose, head office picks" comes first most often over all 160 conditions | **Not supported.** In 1. Head office alone does, in 121 |
| E3 | The same with several links to other units | **Not supported.** In none of 96. Head office alone is first in all of them |

*One of three held. On a fourth question (E4: does "units propose" come first more often with 6 looks than with 12?) the author answered "I don't know". The answer is no: 1 against 14.*

**The test.** Twelve looks let head office study every single change, which is the best case for it. So B2 was repeated with at most 9 and at most 6 looks for each arrangement. Limit 9: head office alone studies 9 options, or 8 and checks its pick; each unit alone studies 3, or 2 and checks; when units propose, each studies 2 and head office looks at 3 combinations, or each studies 1 and head office looks at 6. Limit 6: head office alone 6, or 5 and a check; each unit alone 2, or 1 and a check; units that propose have one version, 1 per unit and 3 combinations. Conditions, bars, landscapes per condition and rules for choosing are those of B2.

| Links (conditions) | Limit | First: head office alone | First: units alone | First: units propose | Behind the best, points: head office alone | Units alone | Units propose |
|---|---|---|---|---|---|---|---|
| All (160) | 6 | 121 | 38 | 1 | 0.6 | 4.4 [4.5] | 2.1 |
| All (160) | 9 | 114 [115] | 40 [39] | 6 | 0.7 [0.6] | 4.3 [4.4] | 1.7 |
| All (160) | 12 | 108 [109] | 38 [37] | 14 | 0.7 | 4.4 | 1.5 [1.4] |
| Several links to other units (96) | 6 | 96 | 0 | 0 | 0.0 | 7.0 | 2.7 |
| Several links to other units (96) | 9 | 94 | 0 | 2 | 0.0 | 6.9 | 2.2 |
| Several links to other units (96) | 12 | 94 | 0 | 2 | 0.0 | 6.9 [7.0] | 2.0 |
| One link (16) | 6 | 13 | 2 | 1 | 0.3 | 2.0 | 1.6 [1.7] |
| One link (16) | 9 | 12 | 1 | 3 | 0.4 | 1.9 [2.0] | 1.1 [1.0] |
| One link (16) | 12 | 12 | 1 | 3 | 0.4 [0.5] | 1.8 | 0.8 |
| No links (48) | 6 | 12 | 36 | 0 | 1.9 | 0.1 | 1.1 [1.0] |
| No links (48) | 9 | 8 [9] | 39 [38] | 1 | 2.0 | 0.0 | 0.8 |
| No links (48) | 12 | 2 [3] | 37 [36] | 9 | 2.0 [2.1] | 0.1 | 0.5 [0.6] |

- **The order does not change with the limit.** Head office alone comes first most often, then the units alone, then units that propose. With several links to other units head office alone is ahead almost everywhere. When problems are separate, the units alone are.
- **Units that propose do worse as looks become scarce,** both in first places and in distance to the best. In runs without a common limit it was the other way round: there they won most often where head office could study little, with looks that head office alone did not have.
- **The limits were not used up.** Looks really used per period at 6, 9 and 12: head office alone 5.7, 8.8 and 11.9; units alone 5.0, 7.6 and 10.5; units that propose 3.7, 7.1 and 10.2. A unit without a proposal saves looks, and the rules of this arrangement do not let anyone spend them elsewhere. Part of its distance at 6 looks may come from this. A version that uses up its looks was not tested.
- **Without bars** units that propose come first in 1 of 160 conditions with 6 looks and in 2 [1] with 9.
- **In periods 1 to 20** they do better: with a tuned bar they come first in 10 [8] conditions with 6 looks, 29 [27] with 9 and 15 [13] with 12. Head office alone is still first most often at every limit.
- **The largest bar** was the choice in 1 of 160 conditions for each version of units alone at both limits, and never for the other arrangements.

## 5. Human-AI coupling and results

*The question, the literature, the agents and the designs come first. The results follow, under the criteria fixed in advance in `reports/experiment_plan.md`: the tests of P4-P7 with the corrected AI (Amendments 1 and 2), who supplies the options (Amendment 3), and a second look for the manager and then for the vote (Amendments 5 and 6).*

### The question

When a firm adopts an AI system, someone still has to hold the right to decide. This section asks who should hold it, and how the answer depends on the environment the firm searches in. The question belongs to organization design. It is about how to allocate two rights between a human manager and an algorithm: the right to propose a change and the right to decide whether it is made. It is not a question about interfaces or about how a recommendation is displayed. The organizational architectures of section 4 allocated search across units. This section allocates proposal and decision rights across two kinds of agent that fail in different ways.

### Related work

Five pieces of work frame the design. `reports/literature_check.md` compares the results with more of them.

Knudsen and Levinthal (2007, *Organization Science* 18(1), 39-54) separate the two faces of search. Alternatives must first be generated, because choice sets have to be constructed. They must then be evaluated, and that evaluation is imperfect. This project uses the same split. The human and the AI differ both in which alternatives they can generate and in how accurately they can evaluate them. The designs differ in who holds each right.

Vaccaro, Almaatouq and Malone (2024, *Nature Human Behaviour* 8, 2293-2303) meta-analyse 106 experimental studies reporting 370 effect sizes. On average, human-AI combinations performed worse than the better of humans or AI alone (Hedges' g = −0.23, 95% CI −0.39 to −0.07). Combinations lost performance on decision tasks and gained on content-creation tasks. They gained when the human alone was better than the AI and lost when the AI alone was better. The implication for this project is the benchmark. A human-AI design is judged against the *better* of the two agents alone, not only against the human.

Choudhary, Marchetti, Shrestha and Puranam (2025, *Journal of Management* 51(2), 536-569) argue, without data, that joining the judgments of people and an AI helps when both are better than chance and each has information of their own. If people hold no information of their own, an AI can match or beat them. In this model the manager always has their own, current information.

Berger and colleagues (2026, arXiv:2602.02375) test a method in which a second person settles disagreements between a person and an AI. It beat groups of people in six data sets, but the AI alone was more accurate than the method in all six. That points the other way from the results below. The AI's accuracy may explain the difference (section 10): there it judges single cases well, here it learns from a firm's own noisy records and goes out of date.

Sen and Jakkaraju (2025, arXiv:2504.20903, "When Should AI Follow? Task Structure and Joint Adaptation by Human and AI Agents") study joint sequential adaptation by human and AI agents. They borrow NK/NKC notation, but their model is not an NK landscape. The payoff is additive, the share of sub-decisions resolved well, with a single global optimum. There is no epistasis in the payoff function (their sections 3.2 and 3.5). Their K is the number of past decisions that condition the next one, the depth of path dependence in adaptation, not interdependence among decisions in the payoff (section 3.4). Their C is the length of history one agent inherits from the other. Their agents differ in one respect: how past decisions shape later ones. A recency-weighted memory stands for the human; a uniform memory over a window of past outcomes stands for the algorithm. The design variable is how tasks are divided and sequenced between the agents. They find that joint performance is highest when the algorithmic agent follows a high-performing human, not under an "AI-first" sequence. This project differs from theirs in five respects:

- performance depends on interactions among decisions (an NK landscape), so the task itself is rugged;
- the AI holds a model of the landscape that it learns from data;
- that model can be misspecified and can become outdated;
- the environment itself changes during a run;
- the design variable is the allocation of proposal and decision rights, not the order of work.

### The agents

The firm faces the same NK problem as in section 4, with N = 12. It makes one decision per period over 60 periods. It knows the performance of its current configuration from operating, but not the performance of any alternative. In each period, with probability `turb`, one randomly chosen decision has its contribution table redrawn, so the landscape the firm is climbing moves under it. The order within a period is fixed: the landscape may change, the AI proposes, the firm decides, performance is recorded, and at the end of periods 20 and 40 the AI, first trained before period 1, is retrained on the landscape of that moment.

The **human manager** has limited attention and an imprecise but current view. Each period they can look at `B` randomly chosen single changes. They see each change's true performance plus fresh, Normally distributed noise with mean zero and standard deviation `sigma_h`. The noise is drawn anew at every look, and it is noise about today's landscape.

The **AI system** is a learned model. It is a ridge regression on the twelve decisions, coded −1 and +1, and the 66 products of two decisions, trained on `n_train` randomly drawn configurations whose performance it observes with small Normal noise. At every training it chooses how strongly to shrink its estimates (the ridge penalty) by leave-one-out cross-validation on its own training data, as any firm tuning such a model would (plan, Amendment 2). The nine candidate penalties are 0.3, 1, 3, 10, 30, 100, 300, 1,000 and 3,000. The intercept is not penalized. The coding matters: with decisions coded 0 and 1, the same penalty shrinks other things, and the AI is a different model (section 10). It is retrained every 20 periods. It can reach further than the manager. It rates every configuration within three changes of the current one, 298 options in all, and proposes the one it rates highest if it rates it above the current configuration.

The AI's errors differ from the manager's in kind. They are systematic, repeated every period until it is retrained, and they arise from the model itself in two ways:

- *Misspecification.* A model of pairwise interactions cannot represent interdependence of a higher order. As K rises, the AI is increasingly wrong about the landscape however much data it has. With 800 training configurations its error is 0.007 at K = 0 and 0.062 at K = 4. From K = 6 its error is about as large as the spread of performance itself, so the tuned AI then predicts little better than the average (figure below). The untuned AI of the first runs, with its penalty fixed at 1, did worse than the average when its data were short: with 100 configurations its error at K = 6 was 0.151, against 0.083 tuned (dashed lines in panel b).
- *Staleness.* After the environment changes, the AI keeps its old beliefs until it is next retrained.

![AI prediction error](figures/ai_prediction_error.png)

### The designs

Six designs allocate the two rights. All six give the manager the same budget of `B` looks per period. An early version gave the advisory design one extra option for free, and that alone built in its advantage.

| Design | Who proposes | Who decides |
|---|---|---|
| Human only | The manager, `B` options | The manager, by noisy evaluation |
| AI only | The AI | The AI |
| AI advisory | The manager, `B − 1` options, plus the AI's proposal | The manager, by noisy evaluation |
| AI authority | The AI | The AI, unless the manager sees a loss larger than 0.10 |
| Human contestation | The AI | The manager, who lets the proposal through only on seeing a gain |
| Hybrid voting | As in advisory | The equal-weight average of the two agents' estimated gains |

In advisory and voting the manager's own options never repeat the AI's proposal. In a period in which the AI proposes nothing, the manager looks at `B` options of their own.

In authority and contestation the manager spends all `B` looks on the AI's single proposal, which averages out part of the noise.

All designs face the same landscapes, starting points, environmental changes, training data and noise draws, so every comparison is paired. Performance is the mean fraction of the current optimum over periods 21-60. Downside protection is the 10th percentile across firms. Two gaps carry the argument:

- *augmentation*, a hybrid design minus human only;
- *synergy*, a hybrid design minus the better of human only and AI only.

The second gap is the stricter test, following Vaccaro et al.

Institutional conditions enter through four parameters: the manager's noise `sigma_h`, the attention budget `B`, the AI's training data `n_train` and turbulence `turb`. Propositions P4-P7 are tested by varying them one at a time, in pairs, jointly along a single unevenness dial, and over a sample of mixed conditions. The calibrated countries do not lie on that single dial. They combine low turbulence with tight budgets (experiment plan, section 9), which is why the dial's results are read as one diagonal through the space and not as a summary of institutions.

### How the tests were run

The tests of P4-P7 were fixed in `reports/experiment_plan.md` before any decision-rights run. Amendment 1 to that plan added two control designs, a country-range check and wider robustness. It was committed on its own before the first run. Amendment 2 corrected the AI (section 10, "Corrections") and was likewise committed before any corrected run. The corrected runs use main seed 8010, and every test is repeated on seed 8011. Each condition uses 200 landscapes with 20 starting configurations, and performance is the mean fraction of the current optimum over periods 21-60. Mean differences are paired across landscapes, with 95% t intervals. P4-P7 are confirmatory. The two controls were specified after a prototype and are tested here on new seeds. Everything else is exploratory. Per-firm results are saved in `outputs/decision_rights/`, and every number below is in `reports/tables/decision_rights.csv`.

A difference can be statistically clear without being large enough to matter. This section calls a lead of less than 0.005 of the optimum *small*, even when its confidence interval excludes zero. That cutoff was chosen after seeing the first decision-rights results.

### The corrected AI

These results use the corrected AI. The first runs used an AI that was badly tuned. What was wrong, how it was found and what changed is told in section 10, "Corrections".

### Verdicts on P4-P7

Of the four propositions, only P6 is supported, and only by small margins: advisory's lead on average is 0.0014 at K = 4 and 0.0022 at K = 6. Both seeds give the same verdict on each. Across the 15 robustness runs, P4a, P4b and P5 are never supported. P6 holds in 11 runs and P7's "not supported" in 9; their sizes are given under Robustness.

| Proposition | Verdict | Main evidence (seed 8010; seed 8011 in brackets where it differs) |
|---|---|---|
| **P4a**, authority has the highest peak in stable, high-digital settings | Not supported | Authority is the best design in none of the six cells. In all six, another design beats it with a CI above zero: by 0.004 (contestation, K = 2, `turb` 0 and `n_train` 800) to 0.117 (advisory, K = 6, u = 0). Advisory is the strongest rival in four cells, voting and contestation in one each. The final-period reading gives the same best design in every cell [in five of six]. |
| **P4b**, authority degrades fastest under shocks | Not supported | When turbulence rises from 0 to 0.3 (`n_train` 800), contestation degrades most at K = 4 and 6: 0.066 and 0.055 [0.062, 0.053]. At K = 2, AI only, authority and contestation all lose 0.067. Authority loses 0.067, 0.055 and 0.041 at K = 2, 4 and 6, and AI only 0.067, 0.050 and 0.030. Human only loses about 0.02. The AI-led designs degrade two to three times as fast as the human, but authority is not the fastest. |
| **P5**, contestation gives the best downside under high turbulence | Not supported | At `turb` 0.3, contestation's 10th percentile is below the best design's at every K: voting at K = 2 (0.859 against 0.836), advisory at K = 4 (0.812 against 0.750) and K = 6 (0.791 against 0.696). At K = 4 and 6 it is also below human only (0.778, 0.771). The best downside protection comes from advisory, not from a veto. |
| **P6**, advisory gives the best average across mixed conditions | **Supported**, by small margins | Over the 40 mixed settings, advisory has the highest average at K = 4 (+0.0014 over voting, CI 0.0011 to 0.0017) and K = 6 (+0.0022 over voting, 0.0020 to 0.0025). Both leads are small. At K = 2 voting beats it by 0.0078 (0.0075 to 0.0081) [0.0075]. Advisory is the best design in 15%, 50% and 73% of the settings at K = 2, 4 and 6 [18%, 48%, 75%], and voting in 45%, 43% and 28%. Advisory loses where the manager's evaluations are noisy: to voting and, at K = 2, to contestation. Over the dial its lead at K = 4 and 6 is 0.003. Over the one-factor sweeps it is 0.002 at K = 6, and at K = 4 it cannot be told apart from voting (+0.0003, CI −0.0002 to 0.0008) [voting ahead by 0.0003]. |
| **P7**, the value of coupling rises, then falls with unevenness | Not supported | The rise-then-fall appears only at K = 4. There, synergy goes from +0.026 at u = 0 to a peak of +0.042 at u = 0.625 and back to +0.030 at u = 1. On the held-out half, the peak exceeds both ends: by 0.017 (0.013 to 0.021) over u = 0 and by 0.015 (0.012 to 0.019) over u = 1 [0.018 and 0.009]. At K = 2 the largest gap is at u = 0 (+0.017), and it falls to +0.003 to +0.005 at the poor end, so the shape counts against P7. At K = 6 synergy dips, then rises, from +0.014 at u = 0.25 to +0.025 at u = 0.875; the held-out peak exceeds neither end. It stays positive at every u, so coupling no longer stops paying in the worst conditions. The mechanism is also not the stated one (below). |

The design-by-design numbers for P4 and P5 tell a consistent story. The AI-led designs, AI only, authority and contestation, are fragile, and the veto does not protect against that fragility. In contestation, the manager spends all B looks on the AI's proposal. That leaves them no options of their own, and a stale AI's proposals are often rejected, so the firm stands still while the landscape moves. Advisory keeps the manager's own options alongside the AI's, which is why it protects the downside better. Tuning the AI did not change any of this: a better-tuned AI is still a stale and misspecified one between retrainings.

### The headline: who should hold decision rights

![Decision-rights map](figures/decision_rights_map.png)

*Takeaway: the manager should keep the decision and take the AI as an adviser where the manager's own evaluations are precise. Where they are noisy, rights should shift toward sharing the decision (voting) or, at K = 2, a human veto (contestation). The AI should not hold the decision anywhere. Most of these leads are small: in 49 of the 75 cells the winner is ahead by less than 0.005 (bracketed numbers; the cutoff was chosen after seeing the first decision-rights results).*

The map varies the manager's noise and the AI's training data, holding turbulence at 0.15 and the budget at 4. In 70 of the 75 cells the winner can be told apart from the runner-up, and seed 8011 gives the same winner in 74 of the 75. Being told apart is not the same as mattering, though: 44 of those 70 leads are below 0.005. AI only, AI authority and human only win no cell. Three regions stand out:

- *Precise manager* (`sigma_h` 0.02): advisory wins at every K and every data level. At K = 2 and 4 these are the largest leads on the map, 0.009 to 0.013.
- *Noisy manager:*
  - at K = 2, contestation wins from `sigma_h` 0.095 and voting at 0.045 and 0.07, all by small leads (0.001 to 0.007);
  - at K = 4, voting wins from 0.095, and at 0.07 when the AI has 625 or more configurations;
  - at K = 6, voting wins from 0.095, except at 0.095 with the least AI data.
- *Little AI data* no longer hands the cell to the human. With the tuned AI, advisory or voting beats the human alone in every cell, including 100 training configurations at K = 6, where the human drew level with advisory when the AI was untuned.

*Later note. The map compares designs in which each person looks once at each option. A later test adds a manager who may look twice at their own pick. Where voting wins on mixed settings and for the noisy country profiles, advisory with a fresh recheck does better (section 5, "A second look for the manager"). The map itself was not rerun. Section 10 asks how accurate an AI would have to be before it should hold the decision.*

### Why AI advice helps: information or breadth

The AI adviser differs from the manager in two ways at once. It knows something about the landscape, and it can suggest moves of up to three changes, where the manager looks only at single changes. Two controls separate these. A *random adviser* proposes a random move of up to three changes. A *short-range AI adviser* proposes the AI's best single change. Both use the advisory rule with the same budget. The *breadth effect* is random adviser minus human only. The *information effect* is AI adviser minus random adviser.

| K | u | Human only | AI adviser | Short-range AI | Random adviser | Information effect | Breadth effect |
|---|---|---|---|---|---|---|---|
| 2 | 0 | 0.964 | 0.981 | 0.970 | 0.968 | +0.014 (0.012, 0.015) | +0.003 (0.002, 0.004) |
| 2 | 0.5 | 0.856 | 0.917 | 0.903 | 0.854 | +0.063 (0.062, 0.065) | −0.002 (−0.004, −0.000) |
| 2 | 1 | 0.773 | 0.857 | 0.842 | 0.774 | +0.083 (0.081, 0.085) | +0.001 (−0.001, 0.003) |
| 4 | 0 | 0.932 | 0.958 | 0.938 | 0.939 | +0.019 (0.016, 0.021) | +0.008 (0.006, 0.009) |
| 4 | 0.5 | 0.839 | 0.873 | 0.866 | 0.838 | +0.036 (0.034, 0.037) | −0.001 (−0.003, 0.001) |
| 4 | 1 | 0.755 | 0.798 | 0.790 | 0.755 | +0.044 (0.042, 0.046) | −0.001 (−0.002, 0.001) |
| 6 | 0 | 0.906 | 0.928 | 0.911 | 0.917 | +0.011 (0.009, 0.013) | +0.010 (0.009, 0.012) |
| 6 | 0.5 | 0.833 | 0.849 | 0.845 | 0.831 | +0.018 (0.016, 0.020) | −0.002 (−0.004, −0.000) |
| 6 | 1 | 0.748 | 0.771 | 0.765 | 0.750 | +0.022 (0.020, 0.023) | +0.001 (−0.000, 0.003) |
| 8 | 0 | 0.884 | 0.899 | 0.885 | 0.899 | −0.000 (−0.002, 0.002) | +0.016 (0.014, 0.017) |
| 8 | 0.5 | 0.825 | 0.834 | 0.831 | 0.824 | +0.010 (0.008, 0.012) | −0.001 (−0.003, 0.001) |
| 8 | 1 | 0.748 | 0.756 | 0.750 | 0.748 | +0.009 (0.007, 0.010) | −0.000 (−0.002, 0.002) |

*Seed 8010, 200 landscapes per cell. The full grid (u in steps of 0.25) and seed 8011 are in the notebook and the summary table.*

![Breadth and information effects](figures/breadth_information.png)

*Takeaway: wherever AI advice helps, it helps because the AI knows something, not because it suggests bigger moves. The one exception is K = 8 in good conditions, where a random distant suggestion helps just as much. A tuned AI's advice is never worse than a random suggestion.*

Two of the three patterns suggested by the prototype hold on both seeds. The third does not:

- *Information drives the gain at low and moderate K (C1, holds).* At K = 2 and 4, the information effect exceeds the breadth effect in all 10 cells. It grows with unevenness up to u = 0.75 (+0.084 at K = 2, +0.048 at K = 4) and then levels off (+0.083 and +0.044 at u = 1). With the untuned AI it fell at u = 1, to +0.062 and +0.014.
- *Breadth alone suffices at K = 8 in good conditions (C2, holds).* At u = 0, the random adviser beats the human by 0.016, and the AI adviser adds nothing beyond it (−0.000, CI −0.002 to 0.002). The pairwise model cannot represent a K = 8 landscape: tuned, it predicts little better than the average (section 5, agents). What helps there is any suggestion that lets the manager step off a local peak. From u = 0.5 the information effect is positive again (+0.009 to +0.010).
- *AI advice worse than random (C3, fails).* At u = 1 the information effect is positive: +0.022 (0.020 to 0.023) at K = 6 and +0.009 (0.007 to 0.010) at K = 8 [+0.022, +0.010]. With the untuned AI it was −0.002 and −0.007. That result came from an AI that predicted worse than a constant with little data, not from AI advice as such.

The reach effect (AI adviser minus short-range AI adviser) is +0.011 to +0.020 at u = 0 and +0.006 to +0.015 at u = 1. With a tuned AI, reach pays in every cell.

### Who supplies the options

*Amendment 3 to the plan (section 12; 23 December 2026), committed and pushed before any of these runs. Seeds 9009 (main) and 9010 (replication, in brackets where it differs), 200 landscapes × 20 starts per cell, move cost 0 as above. The predictions S1-S3 were specified after a prototype had been seen (plan, 12.7).*

The runs above left one result unexplained. Where decisions interact (K = 4 to 8), contestation, in which the manager only approves or rejects the AI's single proposal, does far worse than advisory, by 0.058 at K = 4 and 0.086 at K = 6 in good conditions. Two explanations fit. The manager may need to bring their *own* options, or the firm may simply need a *steady supply* of options to judge, whoever supplies them. In contestation the supply stops whenever the AI's model rates nothing above the current configuration. Three new designs separate the two. In each, the manager judges only options the AI supplies, with the same budget of `B` looks and no options of their own:

| Design | Options the manager judges |
|---|---|
| Shortlist, stops | The AI's top `B` options within three changes, but only those it rates above the current configuration |
| Shortlist, always on | The AI's top `B` options within three changes, even those it rates below the current configuration |
| Ranked single changes, always on | The `B` single changes the AI rates highest |

**How often the supply stops.** In contestation the AI offers nothing in 40% of periods 21-60 at K = 4 in good conditions (u = 0), rising to 71% at u = 1. At K = 6 the share is 26% to 63%, and at K = 2 it is 69% to 84% (seed 9010 within two points). With the manager's own options beside it, the AI in advisory is silent in only 11% to 28% of periods at K = 4, because the firm keeps moving to places where the AI again sees something better.

![Who supplies the options](figures/who_supplies_the_options.png)

*Takeaway: once the AI's options keep coming, a manager who only judges them does about as well as one who also brings their own ideas, at K = 4 over the dial and, by a small margin, over mixed conditions. Supply that stops (dash-dot) falls toward contestation (dashed) as conditions worsen. The manager's own options add something only at K = 6 in good conditions.*

The three predictions:

| Prediction | Verdict | Evidence (seed 9009 [9010]) |
|---|---|---|
| **S1.** Always-on beats stops, for the shortlist, at K = 4 and 6 | **Supported** on both seeds | Always-on is ahead with a CI above zero in all five dial cells at both K: by 0.017 to 0.029 at K = 4 and 0.013 to 0.035 at K = 6 [0.017 to 0.029 and 0.014 to 0.033]. |
| **S2.** At K = 4, advisory and the better always-on design differ by less than 0.010 over the dial | **Supported** on both seeds | Advisory minus ranked single changes, averaged over the five cells: +0.0006 (CI −0.0003 to +0.0015) [−0.0005, CI −0.0012 to +0.0003]. The two cannot be told apart. |
| **S3.** At K = 6 with u = 0 or 0.25, advisory beats both always-on designs | **Supported** on both seeds | Advisory leads the always-on shortlist by 0.015 and 0.025 and ranked single changes by 0.019 and 0.009 [0.016, 0.024, 0.021, 0.007]. None of the leads is small. |

**How much of the gap a steady supply closes.** The *supply share* is the part of advisory's lead over contestation that the better always-on design recovers without any of the manager's own options. At K = 4 it is 0.89, 0.98, 1.38, 1.69 and 1.18 from u = 0 to 1, so from u = 0.5 a steady supply does better than advisory. At K = 6 it is 0.83, 0.88, 1.00, 1.06 and 0.73, and at K = 8 between 0.70 and 0.87. Seed 9010 gives the same pattern, within 0.05 of these values except at K = 4, u = 1 (1.36). A shortlist that stops helps only in good conditions: at u = 0 it beats contestation by 0.034 (K = 4) and 0.059 (K = 6). From u = 0.5 at K = 4 and 6 it is no better than contestation or slightly worse (by up to 0.008), because its supply stops even more often (73% of periods at K = 4, u = 0.5, against contestation's 62%).

**Mixed conditions (set L, 40 settings).** The plan fixed a rule for when the text may say that managers must bring their own ideas: S3 must hold *and*, on set L, advisory must beat the better always-on design by at least 0.005 with a CI above zero, at K = 4 and 6. It does not pass:

- At K = 6 advisory leads ranked single changes by 0.0042 (CI 0.0038 to 0.0046) [0.0039]. The lead is statistically clear but small.
- At K = 4 ranked single changes beat advisory by 0.0026 (0.0022 to 0.0031) [0.0032].
- At K = 2 the always-on shortlist is the best of all eleven designs, 0.932 against 0.927 for voting and 0.919 for advisory [0.932, 0.926, 0.919].

**Under a stronger or fresher AI the manager's own options matter less still** (seed 9009):

- *Three-way AI.* S1 holds, but S2 fails and S3 counts against. The always-on shortlist beats advisory by 0.0135 at K = 4 over the dial, and at K = 6 it beats advisory at u = 0 (by 0.007) and u = 0.25 (by a small 0.003). On set L the always-on shortlist is the best design at all three K, ahead of advisory by 0.015, 0.014 and 0.007.
- *Retraining every 5 periods.* S1 and S2 hold (the always-on shortlist is ahead of advisory by 0.007 at K = 4, inside the 0.010 band). S3 is not supported: at K = 6, u = 0, advisory's lead over the shortlist is 0.002 with a CI that includes zero. On set L, contestation is the best design at K = 2, the always-on shortlist at K = 4 (by 0.009 over advisory), and advisory and the shortlist cannot be told apart at K = 6 (+0.0004, CI −0.0001 to 0.0009).

**What this means.** A sign-off manager does badly mainly because the options dry up, not because the manager's own ideas are missing. Contestation gives the manager one option, and only when the AI's model sees something better than the status quo. Under a stale model that happens in a minority of periods once decisions interact. If the manager is shown a few of the AI's best options every period, including ones the model rates slightly below the status quo, their noisy but current judgement turns that steady supply into roughly advisory's performance. The manager's own ideas add something only with a pairwise AI at K = 6 in good conditions, by 0.007 to 0.025, and over mixed conditions their value is small (0.004 at K = 6) or negative (K = 4). In decision-rights terms, the right that matters is the right to judge a steady stream of options. Who supplies them matters less. This is a statement about the model's AI, which ranks every nearby option by a learned score. It does not show that managers' own ideas have no value in real firms, where an AI cannot rate every alternative.

### P7 along the dial and what drives it

![Synergy by unevenness](figures/synergy_by_unevenness.png)

*Takeaway: the value of coupling has a clear interior peak only at K = 4. At K = 2 it is highest in the best conditions and falls along the dial. At K = 6 and 8 it stays positive all along the dial and does not fall at the poor end.*

The mechanism behind P7 predicts that coupling helps least where both signals are bad. On the noise-by-data map, it does not. The corner where both are bad (`sigma_h` 0.12, `n_train` 100) has the smallest synergy gap at no K. At K = 2 and 4, its gap is larger than the average of the two corners where only one signal is bad (+0.003 and +0.021, CIs above zero). Only at K = 6 is it smaller, by a small 0.002 (CI −0.004 to −0.001).

![One-factor sweeps](figures/one_factor_sweeps.png)

*Takeaway: the value of AI advice is driven by the two signals pulling in opposite directions. More noise in the manager's judgement raises it, and less data for the AI lowers it, while turbulence and attention matter less.*

From the base case (K = 4, `sigma_h` 0.05, `n_train` 400, `turb` 0.1, B 4), moving one channel at a time shows which drives the result:

- *Human noise raises the value of advice.* The information effect rises from 0.015 to 0.067 as `sigma_h` goes from 0.02 to 0.12. The best design changes from advisory to voting at 0.07 and to contestation at 0.12.
- *Less AI data lowers it, but far less than with the untuned AI.* The information effect falls from 0.025 to 0.015 as `n_train` falls from 800 to 100 (untuned AI: 0.025 to 0.005).
- *Turbulence and attention matter less.* Turbulence lowers the effect slightly (0.025 to 0.019). A smaller attention budget raises it (0.018 to 0.032).
- *Breadth stays near zero* everywhere except with a very precise manager or a calm environment (+0.003).

The registered sweeps from the dial midpoint show the same thing at K = 4 and 6. Synergy falls toward the unfavourable end of the AI's data channel (by 0.016 and 0.010) and of turbulence (by 0.017 and 0.006). Human noise and a smaller budget push the other way. At K = 2 the signs flip, because there the better single agent is the AI alone: less AI data weakens that benchmark and raises synergy, and more human noise lowers it. In neither case is the fall caused by "both signals becoming unreliable", so the mechanism is reported as not the stated one, as the plan required.

### The country range

The calibrated countries lie off the dial: calm environments, very small budgets. Set LC samples that region, with `sigma_h` 0.03-0.09, B 1-4, `turb` 0-0.05 and `n_train` 100-800 (exploratory). The results by K:

- *K = 4 and K = 6:* advisory is the best design on average, by 0.0051 (CI 0.0046 to 0.0057) over voting at K = 4 and by 0.0056 (0.0052 to 0.0060) over voting at K = 6. It wins 72% and 98% of the settings.
- *K = 2:* contestation is best on average, but only by a small 0.0008 (0.0003 to 0.0013) over voting. It wins 55% of the settings.

Excluding B = 1, where the advisory design loses its meaning, leaves the winners unchanged, but advisory's lead at K = 4 drops below the small cutoff (0.0043). Seed 8011 gives the same winners. This is a region of parameter space, not a set of countries. Section 6 settles the mapping from indicators to parameters and reports what the eight country profiles show. With the repaired mapping no profile has B = 1, and the budgets run from 2 to 5.

### Robustness

Each robustness run changes one thing and repeats sets D, O and L and the two P4 cells, on seed 8010 only (plan, sections 7, 10.5 and 11.7). There are 15 runs:

- block interdependence;
- retraining every 5, 10 or 40 periods, or never;
- flag thresholds of 0.02, 0.05 and 0.20;
- AI radius 1, 2 or 4;
- a stronger AI with three-way terms;
- training on the firm's own history;
- T = 120;
- the untuned AI of the first runs (penalty fixed at 1), added by Amendment 2.

The plan calls a verdict robust if its direction is unchanged under every change. By that rule, the three negative verdicts on P4a, P4b and P5 are robust, and the P6 and P7 verdicts are not. The paragraphs below give the sizes.

| Change | P4a | P4b | P5 | P6 | P7 | C1 | C2 | C3 |
|---|---|---|---|---|---|---|---|---|
| Main run | not supported | not supported | not supported | supported | not supported | holds | holds | fails |
| Block structure | = | = | = | = | not distinguished | = | = | = |
| Retrain every 5 | = | = | = | **not supported** | = | = | fails | = |
| Retrain every 10 | = | = | = | **not distinguished** | **supported** | = | fails | = |
| Retrain every 40 | = | = | = | = | not distinguished | = | = | = |
| Never retrained | = | = | = | = | = | = | = | = |
| Flag 0.02, 0.05, 0.20 | = | = | = | = | = | = | = | = |
| AI radius 1 | = | = | = | **not supported** | **supported** | = | fails | = |
| AI radius 2 | = | = | = | = | not distinguished | = | = | = |
| AI radius 4 | = | = | = | = | = | = | = | = |
| Three-way AI | = | = | = | **not supported** | = | = | fails | = |
| Own-history training | = | not distinguished | = | = | = | = | = | = |
| T = 120 | = | = | = | = | not distinguished | = | = | = |
| Untuned AI (penalty 1) | = | = | = | = | = | = | = | **holds** |

*"=" means the same as the main run. Seed 8010. The per-cell numbers are in `reports/tables/decision_rights.csv` and `outputs/decision_rights/tables/robustness.csv`.*

**Robust negatives: P4a, P4b and P5.** None becomes supported in any of the 15 runs.
- Authority is never the best design in the stable, data-rich cells.
- Contestation never gives the best downside.
- With own-history training, P4b becomes "not distinguished": AI only and authority degrade almost equally (0.1775 against 0.1765 at K = 2) and more than contestation, so the result reads "the AI degrades fastest", not "authority does".

**P6 holds in 11 of the 15 runs, but mostly by small margins.**
- *Where it holds*, advisory's lead at K = 4 and 6 is below 0.005 in 9 of the 11 runs (0.0004 to 0.0047). It is larger only with no retraining (0.011 and 0.006) and with the untuned AI (0.009 and 0.016). The untuned AI flattered advisory, probably because its poor ratings hurt voting, which uses the AI's ratings directly, more than advisory, where the manager evaluates the AI's proposal.
- *Retraining every 5 periods:* contestation has the best average at K = 2 (by 0.020) and K = 4 (by 0.004, small). Advisory still wins at K = 6, by 0.002.
- *Retraining every 10 periods:* contestation is best at K = 2 (by 0.014), and at K = 4 voting and advisory cannot be told apart (voting +0.0002, CI −0.0002 to 0.0005).
- *Radius 1:* voting is best at all three K, by 0.014, 0.006 and 0.003.
- *Three-way AI:* voting is ahead at K = 4 by a small 0.0009 (CI 0.0007 to 0.0012). Advisory still wins at K = 6, by 0.003.

The common thread is that a better or more frequently updated AI makes it worth giving the AI more weight in the decision, through voting or a veto-only human. The 5-period interval was not among the registered values (10, 40 and never are). It was added in Amendment 1.

**P7's "not supported" holds in 9 of the 15 runs, becomes "not distinguished" in 4 and "supported" in 2.**
- *The K = 4 peak is the stable part.* It passes the shape test in 10 of the 12 runs other than the flag runs, which change only the authority design. It fails only with no retraining and with the three-way AI.
- *Retraining every 10 periods:* the rise-then-fall also passes at K = 6 (peak over the ends by 0.011 and 0.004).
- *Radius 1:* it also passes at K = 2 (by 0.017 and 0.014). As with the untuned AI, a single-change AI removes the large gap at u = 0 that a three-change AI produces in good conditions.
- Whether P7 counts as supported therefore depends on modelling choices the proposition says nothing about: how often the AI is retrained and how far it can reach.

**The prototype checks.**
- *C1* (information beats breadth at K = 2 and 4) holds under every change.
- *C2* (breadth alone at K = 8, u = 0) fails in 4 runs. With retraining every 5 or 10 periods and with the three-way AI, the AI adviser adds information there (+0.009, +0.004 and +0.010). At radius 1 the random adviser proposes single changes, so it has no breadth to offer (breadth −0.001).
- *C3* (AI advice worse than random at K = 6 and 8, u = 1) fails in 14 of the 15 runs. It holds only with the untuned AI (−0.003 and −0.008), the same AI as in the first runs. It comes close with no retraining at all: the information effect at K = 8 is −0.005 (CI −0.006 to −0.003), but at K = 6 the interval includes zero (−0.002, CI −0.004 to 0.000). A stale AI can still mislead, but a well-tuned AI that is retrained does not.

### A second look for the manager

*Later note. The gains below hold when any seen gain is enough. With a bar that suits the noise they are gone on average (section 4, "Or simply harder to convince?").*

*Later note. The results per country profile in this part hold only if any seen gain is enough. With a bar that suits the noise more than half of them change, so they name no best design for any country (section 6). They are kept as the record of the tests.*

*Note. In this subsection only the manager's designs get a second look; voting does not. The next subsection gives voting one too, and lists the statements that change.*

*Plan Amendment 5, Part A2 (section 14.7): exploratory, not prototyped, no predictions. Seeds 10109 [10110], 200 landscapes × 20 starts per condition. Set L (40 mixed settings) and the eight profiles under the calibration of section 6, at K = 2, 4, 6. Table: `reports/tables/second_look.csv` (`h_nigeria`, `h_profiles`, `h_set_l`).*

Section 4 found that much of modular τ1's lead came from a change being checked twice. Voting has the same feature: an option is adopted only on two evaluations, the manager's and the AI's. Two designs test whether a single person who checks twice does as well:

- **Human with a recheck (`human_recheck`).** The manager studies B − 1 of their own options, picks the best and looks at it again. The change is adopted only if both looks are gains. It is the centralized-with-a-recheck rule of section 4 with A = B (the code paths are identical, test 7 of plan 14.10).
- **Advisory with a recheck (`advisory_recheck`).** As advisory, but the manager studies B − 1 options (the AI's proposal and their own) and looks again at their pick.

Both use at most B looks, and in practice fewer, because the recheck is skipped when nothing looks like a gain: 2.5 instead of 3 for Nigeria's profile. The second error is fresh (`r` = 0) on both seeds, and mostly repeats the first (`r` = 0.8) on seed 10109. A *single-person design* is one in which one person's noisy evaluation decides: human only, human with a recheck, advisory, advisory with a recheck, the always-on shortlist and contestation.

**Firms with Nigeria's profile: does voting still win?** Voting minus the best single-person design:

| K | `r` = 0, seed 10109 | `r` = 0, seed 10110 | `r` = 0.8, seed 10109 |
|---|---|---|---|
| 2 | **loses** to advisory with a recheck: −0.018 (−0.020 to −0.017) | **loses**: −0.017 (−0.019 to −0.016) | **tied** with contestation: +0.001 (−0.001 to +0.003) |
| 4 | **loses** to advisory with a recheck: −0.026 (−0.028 to −0.024) | **loses**: −0.025 (−0.027 to −0.023) | **loses** to advisory with a recheck, small: −0.003 (−0.005 to −0.001) |
| 6 | **loses** to advisory with a recheck: −0.026 (−0.028 to −0.023) | **loses**: −0.029 (−0.031 to −0.026) | **loses** to advisory with a recheck, small: −0.003 (−0.005 to −0.001) |

*Rule fixed in 14.7: still wins if the CI lies above zero, tied if it includes zero, loses if it lies below. Small: below 0.005.*

- **With a fresh second look, voting no longer wins for Nigeria's profile.** A manager who takes the AI's advice and checks their own pick a second time beats voting by about two points, at every K and on both seeds. Advisory with a recheck gains 0.035 to 0.041 over plain advisory, and human with a recheck gains 0.044 to 0.052 over human only.
- **When the second look mostly repeats the first error (`r` = 0.8), voting and the recheck designs are close.** Voting is tied at K = 2 and behind by 0.003 at K = 4 and 6. The recheck gains shrink to 0.014 to 0.018.
- So the earlier result that joint decisions came first for firms with Nigeria's profile is mostly the gain from a second, independent evaluation in noisy conditions, which voting supplies through the AI. A manager who looks twice supplies it too, and more of it, as long as the second look does not repeat the first error.

**All eight profiles** (nine designs, the 12.4 rule):

- At `r` = 0, advisory with a recheck has the highest mean in 14 [15] of 24 cells: every profile at K = 2; Nigeria, South Africa, Senegal and Tanzania at K = 4 [and Rwanda, by 0.001]; Nigeria and Tanzania at K = 6. It wins 12 [11] of them by at least 0.005 with a CI above zero; the exceptions are Kenya at K = 2 and Tanzania at K = 6 on seed 10109, and Kenya and Ghana at K = 2 and Nigeria at K = 6 (0.0048 over human with a recheck) on seed 10110. Plain advisory wins 8 [7]: Kenya, Ghana and Rwanda at K = 4 [Kenya and Ghana], and Kenya, Ghana, South Africa, Rwanda and Senegal at K = 6, always by less than 0.005. Voting wins 2 [2]: Ethiopia's profile at K = 4 and 6, the only profile with a budget of 2, by 0.001 and 0.003 [0.000 and 0.004].
- Voting beats the best single-person design in 1 [1] of 24 cells (Ethiopia, K = 6, by a small 0.003 [0.004]), is tied in 3 [2] and loses in 20 [21].
- **A recheck is not always worth an option.** For Kenya's, Ghana's and Rwanda's profiles (the least noisy) at K = 4 and 6, giving up one of four or five options for a second look costs the manager alone 0.008 to 0.014, and costs the advisory design up to 0.012 (one cell is a wash). With Ethiopia's budget of 2, a recheck leaves one option and costs the advisory design 0.004 to 0.011. The trade pays where performance data are noisy and costs where they are clean, as for head office in section 4.
- At `r` = 0.8 no design wins any profile cell by 0.005 or more. Voting has the highest mean in 9 cells, advisory in 8 and advisory with a recheck in 7, all within 0.005 of the runner-up.
- Among the six registered designs alone the winners are unchanged from the runs without a second look: voting in 14 cells and advisory in 10, on both seeds.

**Mixed conditions (set L).** At `r` = 0, advisory with a recheck has the highest mean of the nine designs at every K: 0.936 [0.937], 0.894 [0.894] and 0.865 [0.866] at K = 2, 4 and 6, ahead of voting by 0.009 to 0.019 [0.008 to 0.018] and of the next design by 0.003 at K = 2 (the always-on shortlist) and 0.014 to 0.017 at K = 4 and 6. With B = 2 (5 of 40 settings) a recheck leaves only one option. There the always-on shortlist (K = 2) and plain advisory (K = 4 and 6) are best, and advisory with a recheck is behind plain advisory at K = 4 and 6 (by 0.002 and 0.017). At `r` = 0.8, advisory with a recheck stays best at K = 4 and 6 by small margins (0.004 and 0.002 over plain advisory), and the always-on shortlist is best at K = 2.

**What this means.** In this model, the value of sharing a decision with the AI under noisy feedback comes largely from a second evaluation that is independent of the first. When one person can check twice with fresh error, the shared decision loses its edge. Whether real managers' second looks are fresh or mostly repeat their first judgement is an empirical question the model cannot answer, and the answer decides the comparison. As in section 4, this is not called new: repeated and independent evaluation is an established topic, to be checked against Knudsen and Levinthal (2007) and Sah and Stiglitz. **Limits:** a recheck costs one look and nothing else, its error correlation is the same for every option, and only `r` = 0 and 0.8 were run.

### When both look twice: advice or a vote?

*Later note. The results per country profile in this part hold only if any seen gain is enough. With a bar that suits the noise more than half of them change, so they name no best design for any country (section 6). They are kept as the record of the tests.*

*Later note. Here everyone acts on any gain they see. If each design asks for the gain that suits its noise, the joint decision's lead at high noise falls from 1.1 to 0.4 points, and a second check no longer helps on average (section 4, "Or simply harder to convince?").*

*Plan Amendment 6, Part A1 (section 15.3), committed and pushed before any code change or run: exploratory, not prototyped, no predictions. Seeds 11109 [11110], 200 landscapes × 20 starts per condition. Set L and the eight profiles at K = 2, 4, 6. Table: `reports/tables/joint_second_look.csv`.*

The comparison above was not equal. It set a manager who checks twice against a vote in which nobody does. One more design closes the gap, and with it the list of designs:

- **Voting with a recheck (`voting_recheck`).** The manager and the AI score the same options as in advisory with a recheck: the AI's proposal and B − 2 of the manager's own (B − 1 if the AI proposes nothing). The option with the best average score is the pick, if that score is a gain. The manager then looks at the pick again, the score is recomputed with the second look in place of the first, and the change is made only if it is still a gain. It never uses more than B looks.

**The question.** When both get a second look, is it better for the manager to decide with the AI's advice, or for the two to vote? The table gives advisory with a recheck minus voting with a recheck. A design *wins* a cell if the 95% interval excludes zero.

| | Fresh second look (`r` = 0) | Second look mostly repeats the first (`r` = 0.8) |
|---|---|---|
| 24 profile cells: advisory wins / voting wins / not told apart | 18 / 0 / 6 [18 / 0 / 6] | 15 / 6 / 3 [16 / 6 / 2] |
| ... cells with a difference below 0.005 | 15 [13] | 17 [17] |
| ... wins of at least 0.005, advisory / voting | 9 / 0 [11 / 0] | 5 / 2 [5 / 2] |
| ... average difference | +0.004 [+0.004] | +0.002 [+0.002] |
| Set L, K = 2 | +0.001 [+0.001] | **−0.004** [−0.004] |
| Set L, K = 4 | **+0.007** [+0.007] | +0.004 [+0.004] |
| Set L, K = 6 | +0.003 [+0.003] | +0.004 [+0.004] |

- **With a fresh second look, advice is better or level, never worse.** Its lead is mostly small. It reaches half a point mainly at K = 4, where advisory wins all eight profiles, by 0.003 to 0.009 [0.002 to 0.009].
- **When the second look mostly repeats the first, voting wins some cells at K = 2.** At `r` = 0.8 it wins four profiles there (Nigeria, South Africa, Senegal and Tanzania) and the set L average. At K = 4 and 6 advice still wins or draws for every profile but one.
- **The exception is the noisiest profile, Nigeria's** (next table).

**Firms with Nigeria's profile**, advisory with a recheck minus voting with a recheck:

| K | `r` = 0 | `r` = 0.8 |
|---|---|---|
| 2 | −0.001 (−0.002 to +0.001), not told apart [−0.001, not told apart] | **−0.009** (−0.011 to −0.008) [−0.009] |
| 4 | +0.003 (+0.001 to +0.004), small [+0.004, small] | −0.004 (−0.006 to −0.003), small [−0.004, small] |
| 6 | +0.002 (+0.001 to +0.004), small [+0.001, not told apart] | **−0.006** (−0.008 to −0.004) [−0.006] |

- *Fresh second look:* no real difference. Advice leads by a small margin at K = 4 on both seeds, the two cannot be told apart at K = 2, and at K = 6 the seeds disagree on whether the small lead is clear.
- *Second look that mostly repeats the first:* **voting is better at K = 2, 4 and 6 on both seeds**, by 0.004 to 0.009. Voting with a recheck is then the best of all ten designs for this profile.

**What the second look adds to each.** For Nigeria's profile at `r` = 0 it adds 0.036 to 0.042 to advisory [0.037 to 0.040] and 0.017 to 0.027 to voting [0.019 to 0.028]. At `r` = 0.8 it adds 0.016 to 0.017 [0.014 to 0.016] and 0.006 to 0.010 [0.006 to 0.010]. Voting gains less, which fits the reading that the AI's score already supplies part of what a second look supplies. When the manager's second look mostly repeats the first, the AI's view is the more independent of the two, and giving it weight in the decision then helps most where the manager is noisiest. This is an interpretation; no run separates it from other explanations.

**Among all ten designs.** At `r` = 0 advisory with a recheck has the highest mean in 14 [14] of 24 profile cells, plain advisory in 8 [8], voting in 1 [1] and voting with a recheck in 1 [1]. Only 5 [6] of these leads reach 0.005 with an interval above zero, all of them advisory with a recheck. At `r` = 0.8 the wins are spread over plain advisory 8 [8], advisory with a recheck 7 [7], voting with a recheck 6 [6], voting 2 [3] and the always-on shortlist 1 [0], and the only leads of at least 0.005 are voting with a recheck for Nigeria's profile at K = 2 and 6. On set L, advisory with a recheck is best at every K when the second look is fresh, now by 0.001, 0.007 and 0.003 over voting with a recheck. At `r` = 0.8 the always-on shortlist is best at K = 2 and advisory with a recheck at K = 4 and 6, by 0.004 and 0.001 [0.002] over plain advisory.

**Earlier statements that change** (the text above is kept):

1. *"A manager who takes the AI's advice and checks their own pick a second time beats voting by about two points."* True only against a vote in which nobody checks twice. Against voting with a recheck the lead is 0.004 or less, and absent at K = 2.
2. *"When the second look mostly repeats the first error, voting and the recheck designs are close"*, voting tied at K = 2 and behind by 0.003 at K = 4 and 6. With a recheck on both sides, voting is ahead at all three, by 0.004 to 0.009.
3. *"When one person can check twice with fresh error, the shared decision loses its edge."* It loses its edge, but it does not fall behind by a margin that matters for Nigeria's profile, and it regains the lead when the second look is not fresh.
4. *Advisory with a recheck "wins 12 [11] of them by at least 0.005".* With voting with a recheck among the rivals, 5 [6].

**Answer.** In this model, when both get a second look, advice is the better default for the profiles and for set L: it wins most cells, mostly by less than half a point. For the noisiest profile there is no real difference if the manager's second look is fresh, and sharing the decision is better if it is not. **This does not extend to noisier managers than the profiles have.** In the wider sample of section 7, voting with a recheck leads once the manager's noise passes about 0.10, by 0.006 when the second look is fairly fresh and by 0.013 when it is not (in that case from about 0.08). So the answer to the question depends on the noise: advice while the manager sees fairly clearly, a vote when they do not. **Limits:** as for the manager's recheck above, a second look costs one look and nothing else. The vote gives the AI and the manager equal weight throughout, and only the manager looks twice. The AI's view does not change within a period, so a second AI opinion would add nothing here.

### Limits

- **One stylised AI and one stylised manager.** The AI is a regression on main effects and pairwise interactions with a tuned penalty. The three-way robustness run (above) tests a stronger one, but not a different kind of learner. With own-history training the leave-one-out choice of penalty is optimistic, because repeated configurations stay in the sample (plan, 11.4). The manager evaluates options with independent noise and has no memory or learning.
- **The dial is one diagonal.** P7 is tested along a single composite of four channels, which the project's own protocol says is not how institutions work (section 3). The map and the one-factor sweeps show that the channels pull in different directions, so a verdict along the dial depends on how the diagonal is drawn.
- **Small landscapes and short runs.** N = 12 and T = 60, with T = 120 as a check. The magnitudes are differences of up to about twelve percentage points of the optimum between designs, but the leads that decide the best design are often below half a point. They are precise, but whether they matter in practice depends on a calibration not yet done.
- **Many comparisons.** The confirmatory tests are four propositions with fixed criteria. The map, the country range and the sweeps involve many cells, and no correction for multiple comparisons is applied to them. The near-identical replication on a second seed is the main guard.
- **A prototype was seen first.** P6, P7 and the controls were specified by someone who had seen prototype results. New seeds, fixed criteria and the reporting of every cell limit that risk, but do not remove it.
- **The AI was corrected after results were seen.** Amendment 2 changed the AI after the first decision-rights results. The rule was chosen on prediction error, the standard way to tune such a model, and committed before the rerun, but a small prototype of the corrected outcomes had been seen. The small-lead cutoff of 0.005 was also chosen after seeing the first decision-rights results.
- **Country profiles are illustrations.** The mapping from indicators to parameters was repaired (section 6), but its endpoints and shapes are choices, not estimates. With all ten designs, six of the 24 profile-by-K verdicts are stable across them when the second look is fresh and one when it mostly repeats the first (section 6), and K has no data source at all. With a bar that suits the noise, more than half of the results change, so no best design is named for any country.

## 6. African calibration and sensitivity

**The answer.** The country results depend on how firms decide, so no best design is named here for any country. When every firm asks for the gain that suits its noise, 13 of the 24 results change if a second look is fresh, and 16 if it mostly repeats the first. The rule that a count above 12 leads to this conclusion was fixed before the runs (plan Amendment 9, section 18.3).

**What these results are.** The eight profiles below are simulated firms whose parameters are inspired by each country's indicators. "Firms with Nigeria's profile" means firms in the model with the parameters Nigeria's sub-indexes map to, not Nigerian firms. This is illustration, not estimation. Nothing here is advice to real firms or governments.

**What was taken out.** Earlier versions of this section named a best design for each profile. Those statements hold only if any seen gain is enough, and are withdrawn. The results per profile are still in the tables: `country_profiles.csv`, `country_sensitivity.csv`, `who_searches.csv`, `joint_second_look.csv`, `country_stability.csv` and `threshold_checks.csv`, all in `reports/tables/`.

### The repaired calibration

The first human-AI check found seven mismatches between the calibration and the human-AI model (experiment plan, section 9). They are settled with one principle: **one institutional channel, one mechanism in the model.** Each sub-index now drives exactly one parameter, and each parameter has a clear job.

| Sub-index | Mechanism in the model | Least → most constrained |
|---|---|---|
| Infrastructure | Noise in performance data, for the manager's evaluations **and** the AI's training labels | sd 0.01 → 0.10 |
| Finance | Options the manager can evaluate per period, `B` | 6 → 2 |
| Digital | The AI's training data, `n_train` | 800 → 100 |
| Institutional friction | Cost per changed decision, paid once when the change is made | 0.002 → 0.02 |
| Turbulence | Chance per period that one decision's payoff table is redrawn | 0.005 → 0.05 |

Four changes matter most:

- **The AI's data now suffer from poor infrastructure too.** Its label noise follows the manager's evaluation noise instead of staying at 0.02.
- **No profile falls to `B` = 1**, where advisory and voting lose their meaning. The countries also spread out more, from 2 to 5.
- **Digital capacity now sets how much the AI learns from.** It replaces an "information quality" share that had no meaning in the model.
- **Friction enters as a cost per change.** Whoever decides weighs the cost, and it is paid once, in the period of the change. With a cost of zero, every earlier result is reproduced exactly; a test checks this.

Five outputs of the first mapping are retired, each for a stated reason:

- *Feedback and payoff delays* need a model of planning over time, which these firms do not have.
- *Power shocks* would give infrastructure a second mechanism.
- *AI information quality* had no counterpart in the model.
- *The local-knowledge weight* is already built in: the manager sees today's landscape, while the AI relies on past data.

The first mapping is kept in the calibration protocol, marked superseded. Interdependence, K, has no data source, so no country is assigned one. Every country is reported at K = 2, 4 and 6.

![Country profiles](figures/country_profiles.png)

*Takeaway: the profiles are not a single dial. Nigeria's profile combines the noisiest performance data with the highest turbulence. Kenya's combines precise data and a large budget with the highest cost per change. Ethiopia's has the tightest budget and the least AI data, and Rwanda's has precise data but little AI data.*

### The country results depend on how firms decide

*Plan Amendment 9, section 18.3, committed before any run. Eight profiles at K = 2, 4 and 6 give 24 results. All ten human-AI designs of section 5, 400 landscapes per result. The bar was chosen on seed 13109 and tested on seeds 13110 and 13111. Table: `threshold_checks.csv`.*

Three ways of deciding were compared. In the first, any seen gain is enough, as in all earlier country runs. In the second, every design has the same simple bar: change only if the seen gain is larger than the noise (*m* = 1). In the third, each design has the bar that suited its own noise best on separate landscapes.

| Of 24 results | Fresh second look: simple bar | own bar | Mostly repeats the first: simple bar | own bar |
|---|---|---|---|---|
| The best design changes | 21 | 13 | 20 | 16 |
| ... and the old one is at least 0.005 behind | 16 | 5 | 14 | 11 |
| The best kind of arrangement changes | 15 | 10 | 16 | 12 |
| ... and the old one is at least 0.005 behind | 7 | 3 | 7 | 6 |

*"Fresh": the errors of the second look are independent of the first (`r` = 0). "Mostly repeats": `r` = 0.8. "Kind" joins designs that differ only in whether someone checks twice.*

How often each design comes first:

| Of 24 results | Fresh: any gain | simple bar | own bar | Mostly repeats: any gain | simple bar | own bar |
|---|---|---|---|---|---|---|
| Advice | 7 | 11 | 12 | 8 | 11 | 15 |
| Advice, manager checks twice | 14 | 0 | 4 | 7 | 0 | 0 |
| Joint decision | 2 | 4 | 0 | 3 | 4 | 1 |
| Joint decision, both checked twice | 1 | 0 | 0 | 6 | 0 | 0 |
| AI lists options, always on | 0 | 9 | 8 | 0 | 9 | 8 |

- **The limit of 12 is passed.** With each design's own bar, 13 results change with a fresh second look and 16 when it mostly repeats the first. This is far more than chance between seeds: without a bar the best design differs between the two test seeds in 1 of 24 results at either `r`, and with each design's own bar in 4 and 5.
- **All eight results at K = 2 change.** At K = 4 and 6, 5 of 16 change with a fresh second look and 8 of 16 when it mostly repeats the first.
- **Checking twice loses its place.** With any gain enough, a design in which someone checks twice comes first in 15 and 13 results. With its own bar it does so in 4 and 0. This repeats what section 4 found ("Or simply harder to convince?").
- **Many leads are small.** The first design leads the second by at least 0.005 in 5 and 1 results without a bar, 8 and 8 with the simple bar, and 3 and 6 with each design's own bar. Several changes are therefore between designs that are nearly level.
- **One thing does not change.** A design in which the AI decides, alone or with a manager who can only block large losses, comes first in none of the 24 results, whatever the bar and however fresh the second look. This holds for the AI modelled here (section 10, "How accurate must an AI be before it should decide?").

### How much the results depend on the mapping

The end points of the five maps, such as noise from 0.01 to 0.10, are choices, not estimates. They were redrawn 100 times by Latin hypercube sampling, each draw over 100 landscapes. A result is **stable** if one design wins at least 80% of the draws, **leaning** at 60-80% and **open** below 60% (plan, 12.5). The same 100 draws were used for every row of the table.

| Stable / leaning / open, of 24 results | Any gain is enough | Simple bar | Own bar |
|---|---|---|---|
| Six designs, nobody checks twice (first runs) | 7 / 14 / 3 | not run | not run |
| Ten designs, fresh second look | 6 / 11 / 7 | 15 / 5 / 4 | 7 / 6 / 11 |
| Ten designs, second look mostly repeats the first | 1 / 9 / 14 | 15 / 5 / 4 | 11 / 6 / 7 |
| Six kinds, fresh second look | 14 / 8 / 2 | 15 / 5 / 4 | 18 / 5 / 1 |
| Six kinds, second look mostly repeats the first | 10 / 8 / 6 | 15 / 5 / 4 | 13 / 6 / 5 |

- **A bar makes the results steadier, but they are other results.** With the simple bar 15 of the 24 exact designs are stable, against 6 and 1 without a bar. With each design's own bar 7 are stable and 11 open if a second look is fresh, and 11 are stable and 7 open if it mostly repeats the first. The design that wins most draws is the same as without a bar in only 4 and 7 of the 24 results with the simple bar, and in 10 and 8 with each design's own bar. So a stable result is stable for one way of deciding, not for all.

- **More designs, less stability.** Part of this is arithmetic: more designs that resemble each other split the draws. With any gain enough, the winner of the ten leads the second by at least 0.005 in only 24% of the draws, and in 14% when the second look mostly repeats the first.
- **The kind of arrangement is more stable than the exact design.** With a fresh second look and any gain enough, some form of AI advice wins most often in 23 of 24 cells. When the look mostly repeats the first, it wins most often in 13, and a joint decision in 11.
- **An arrangement in which the AI decides won no draw in any cell** with any gain enough. It won none with the simple bar or with each design's own bar either.
- **The shape of the maps matters.** Two other curve shapes and three other versions of the index were tried without a bar. At least one of the five changes the winning kind of arrangement in 11 of 24 cells, and in 16 when the second look mostly repeats the first.
- **A limit.** The bar of each design was chosen once per profile and K, as a multiple of the noise. It moves with the noise of each draw, but the multiple does not. A draw far from the starting values may suit another multiple.

### Who should search, by profile

*Plan Amendment 4, Part E (exploratory: not prototyped, no predictions). Seeds 9109 [9110]. Each profile's noise in performance data (`sigma_h`), turbulence, cost per change and budget come from the calibration above. No bar was tried for these runs, so any seen gain is enough. The bar changes many of the other country results, so these too are given as counts only.*

Each profile was run with the architectures of section 4: centralized, decentralized, modular τ4 and modular τ1 (units propose, head office screens every period), at K = 2, 4, 6 on both structures, with units as noisy as head office (ρ = 1) or clearer (ρ = 1/√3). With *full* attention head office studies all 12 options. With *budget* attention it studies as many as the profile's budget, 2 to 5, and each unit studies at most that many of its own four. Delay has no country value and was set to zero.

| Highest mean, of 96 cells | Budget attention | Full attention |
|---|---|---|
| Centralized | 19 [20] | 48 [47] |
| Decentralized | 1 [2] | 1 [2] |
| Modular τ4 | 2 [1] | 2 [1] |
| Modular τ1 | 74 [73] | 45 [46] |

With a second look allowed, capped modular τ1 comes first in 58 [59] of 96 cells with budget attention and in 10 [12] with full attention (seeds 10109 [10110]). The arrangement that suits a profile in these runs depends mainly on how noisy its performance data are and how much head office can study. Neither is measured for real firms.

## 7. Machine learning prediction

*Final version, under Amendment 6 to the experiment plan (sections 15.4-15.5; 24 December 2026), committed and pushed before any code change or run. Code: `src/models/prediction_tools.py` (the pipeline of `prediction_tools_first.py` on new settings), `train_predictor.py`, `explainability.py`, `recommend.py`. Table: `reports/tables/prediction_tools.csv`; training data `data/processed/ml_architectures_v2.csv` and `ml_human_ai_v2.csv`. One prediction, W1, was fixed in advance without a prototype; everything else here is exploratory. The first version is summarised at the end of the section.*

**What the models learn.** The models in this section learn **what the simulation favours, not what real firms should do**. They summarise a model, and they are only as good as the model and the ranges it was run over.

### The question

Sections 4-6 answer "which design is best?" one cell at a time, and each answer takes minutes to hours of simulation. The question here is whether a model trained on simulated settings can give the same answer instantly for a setting it has not seen, how much is lost by trusting it, and what it responds to. The dashboard (`app/`) uses the answer through `recommend(setting)` in `src/models/recommend.py`, and lets a visitor check it with a small fresh simulation. The website (`site/`) tells the four findings in plain words and runs the model itself, translated to JavaScript, in the visitor's browser. Tests compare it with the Python code period by period. `REPRODUCE.md` says how both are built.

The first version of the tools left out conditions that matter: Tool 2 assumed that a second look is always fresh, and Tool 1 knew neither a move cost nor a limit on the units' attention, which the country profiles have. The final version adds them, and adds the two designs Tool 2 was missing.

### The data

| | Tool 1: who searches | Tool 2: who decides, human or AI |
|---|---|---|
| Designs | centralized, centralized with a recheck (`CR`), decentralized, decentralized with a recheck (`DR`), modular τ4 and τ1 with head office capped at A looks | human only, AI only, advisory, authority, contestation, voting, the always-on shortlist, advisory with a recheck, **human with a recheck, voting with a recheck** |
| Settings | 1,200, new sample | 800, new sample |
| Features | structure, K, σ, ρ, A, turbulence, `r`, crossing links per decision, **move cost (0 to 0.04), units' attention (2, 3 or 4 options)** | K, the manager's noise, the AI's label noise, budget B, AI training data, turbulence, move cost, **`r` (0 to 0.95)** |

*New in the final version in bold.* Every setting was simulated with 100 landscapes × 20 starts on two seeds. Training labels and cross-validation use only seed 11010 and all scores use only seed 11011, so a model is never scored on the noise it was trained on. The two seeds give the same winner in 97% (Tool 1) and 88% (Tool 2) of settings. A fifth of the settings (240 and 160), drawn with seed 11014, were set aside as the final test set and scored once, after all choices had been made. The pickers, the grids and the tests are those of the first version, unchanged.

**The score is performance lost**: the best design's mean level minus the picked design's, both on seed 11011. It is zero for a perfect pick and is in the same units as every other result in this report.

### How often each design wins

Tool 2, number of settings in which a design has the highest mean, seed 11010 [11011]:

| Design | All 800 | `r` below 0.5 (421) | `r` of 0.5 or more (379) |
|---|---|---|---|
| Voting with a recheck | **307** [314] | **153** [157] | **154** [157] |
| Advisory | 185 [186] | 94 [102] | 91 [84] |
| Advisory with a recheck | 127 [115] | 91 [83] | 36 [32] |
| Voting | 112 [113] | 47 [45] | 65 [68] |
| Human only | 28 [27] | 16 [14] | 12 [13] |
| Always-on shortlist | 21 [23] | 9 [8] | 12 [15] |
| Human with a recheck | 13 [14] | 11 [12] | 2 [2] |
| Contestation | 7 [8] | 0 [0] | 7 [8] |
| AI only | **0** [0] | 0 [0] | 0 [0] |
| Authority | **0** [0] | 0 [0] | 0 [0] |

- **AI only and AI authority never win: 0 of 800 settings each, on both seeds**, as in the first version (0 of 600). They come within 0.005 of the best design in 8 [5] and 9 [8] settings, about 1%. This holds for the AI modelled here, which learns from the firm's own noisy and limited data. It is not a statement about AI in general. Section 10 shows how accurate an AI would have to be for this to change.
- **A design in which the manager looks twice wins 447 [443] of 800**, 255 [252] of 421 when the second look is fairly fresh and 192 [191] of 379 when it mostly repeats the first.
- **Voting with a recheck wins most settings here, although advisory with a recheck won most profile cells in section 5.** The two results do not conflict. Which one leads depends on how noisy the manager's data are, and the profiles (noise 0.03 to 0.09) cover only the lower part of the range sampled here (0.01 to 0.15):

| Manager's noise | Advisory minus voting, both with a recheck: `r` < 0.5 | `r` ≥ 0.5 |
|---|---|---|
| 0.01 to 0.04 | +0.012 [+0.012] | +0.011 [+0.011] |
| 0.04 to 0.06 | +0.009 [+0.009] | +0.007 [+0.007] |
| 0.06 to 0.08 | +0.005 [+0.005] | −0.001 [−0.000], not told apart |
| 0.08 to 0.10 | +0.000 [+0.000], not told apart | **−0.008** [−0.008] |
| 0.10 to 0.15 | **−0.006** [−0.006] | **−0.013** [−0.013] |

*Mean over the settings in the band; "not told apart" means the 95% interval over settings includes zero. This table was added after the runs to explain the counts, and is exploratory. Above 0.10, voting with a recheck is the best of the ten designs in 232 [231] of 286 settings.* In the lowest two bands neither recheck design is usually the best: plain advisory wins most of those settings.

- **Tool 1:** capped modular τ1 wins 504 [504] of 1,200, `CR` 297 [296], centralized 250 [252], `DR` 101 [100], decentralized 43 [41], capped modular τ4 5 [7]. When the second look is fairly fresh (`r` below 0.5) `CR` wins most often, 211 [215] of 632, ahead of modular τ1's 176 [171]. When it mostly repeats the first, modular τ1 wins 328 [333] of 568 and `CR` 86 [81].

### The comparison

Seven pickers, in the order fixed in advance:
- the best single design (the one with the highest mean over the development settings: capped modular τ1 for Tool 1, advisory with a recheck for Tool 2);
- the hand rule written before the runs of the first version, unchanged;
- logistic regression;
- a depth-3 decision tree;
- a random forest;
- gradient boosting (LightGBM, which predicts every design's level and picks the highest);
- the training-seed winner of the same setting, which shows how much is lost to sampling noise alone.

![Performance lost by model](figures/ml_loss_by_model_v2.png)

*Takeaway: any of the flexible models picks a design within half a point of the best in 93-96% of unseen settings, and loses less than a tenth of a point on average. Always choosing the same design, or following the hand rule, loses roughly eight to twenty-two times as much as gradient boosting does.*

| Picker | Tool 1: mean loss (95% CI) | 95th pct | Within 0.005 | *First version* | Tool 2: mean loss (95% CI) | 95th pct | Within 0.005 | *First version* |
|---|---|---|---|---|---|---|---|---|
| Best single design | 0.0085 (0.0072 to 0.0100) | 0.031 | 58% | *0.0065* | 0.0093 (0.0080 to 0.0107) | 0.024 | 38% | *0.0082* |
| Hand rule | 0.0062 (0.0049 to 0.0077) | 0.030 | 68% | *0.0068* | 0.0135 (0.0115 to 0.0156) | 0.040 | 38% | *0.0157* |
| Logistic regression | 0.0008 (0.0005 to 0.0012) | 0.006 | 93% | *0.0006* | **0.0006** (0.0003 to 0.0008) | 0.004 | 96% | *0.0009* |
| Tree, depth 3 | 0.0033 (0.0023 to 0.0044) | 0.018 | 82% | *0.0031* | 0.0014 (0.0010 to 0.0019) | 0.008 | 89% | *0.0009* |
| Random forest | 0.0010 (0.0006 to 0.0014) | 0.007 | 93% | *0.0004* | 0.0007 (0.0004 to 0.0010) | 0.004 | 96% | *0.0008* |
| Gradient boosting | **0.0007** (0.0005 to 0.0011) | 0.005 | 95% | *0.0004* | **0.0006** (0.0004 to 0.0009) | 0.005 | 96% | *0.0006* |
| Training-seed winner (noise floor) | 0.0000 (0.0000 to 0.0000) | 0.000 | 100% | *0.0000* | 0.0001 (0.0000 to 0.0001) | 0.000 | 100% | *0.0001* |

*Final test set, scored on seed 11011: 240 settings (Tool 1) and 160 (Tool 2). Intervals: 2,000 bootstrap resamples of test settings. The columns of the first version come from other settings, features and (Tool 2) designs, so they are shown beside the new ones as description, not as a test.*

Paired differences with gradient boosting (picker minus boosting, 95% bootstrap CI):
- *Tool 1:* best single +0.0078 (0.0065 to 0.0093), hand rule +0.0055 (0.0041 to 0.0069), tree +0.0025 (0.0016 to 0.0036), forest +0.0002 (−0.0002 to 0.0007), logistic +0.0001 (−0.0003 to 0.0005).
- *Tool 2:* hand rule +0.0129 (0.0108 to 0.0151), best single +0.0087 (0.0073 to 0.0101), tree +0.0008 (0.0003 to 0.0013), forest +0.0000 (−0.0003 to 0.0004), logistic −0.0001 (−0.0004 to 0.0003).

**The prediction, fixed in advance.**

| | Prediction | Result | Evidence |
|---|---|---|---|
| W1 | On the 192 profile cells, the new Tool 1's gradient boosting loses less on average than the first version did | **Supported** | 0.0009 against 0.0021 on seed 10109: 0.0012 less (0.0007 to 0.0018). On seed 10110, 0.0009 against 0.0022: 0.0013 less (0.0007 to 0.0019) |

W1 was not prototyped. The cells share landscapes, so the intervals over cells are descriptive. The new version also has a new sample of settings, so the gain cannot be credited to the two new features alone.

**Findings.**
- **A flexible model is worth having; which one matters little.** Gradient boosting, the random forest and logistic regression cannot be told apart on either tool. All three lose about 0.001 or less on average, against 0.006 to 0.013 for a fixed design or the hand rule.
- **No fixed choice is good for Tool 2 any more.** Always choosing advisory with a recheck, the best single design, is within half a point of the best in 38% of test settings, down from 63% in the first version. Which design is best now depends on the setting far more than the first version suggested, because voting may look twice too and the second look need not be fresh.
- **The depth-3 tree falls behind on Tool 2**, by a small 0.0008. In the first version it could not be told apart from gradient boosting there.
- **More data are needed than for the first version.** Retrained on 100, 200, 400 and all development settings, gradient boosting lost 0.0029, 0.0017, 0.0010 and 0.0007 (Tool 1) and 0.0018, 0.0010, 0.0006 and 0.0006 (Tool 2).

### Outside the training range

Each model was retrained without one region and scored on every setting in it (development and test; seed 11011), after the test-set evaluation.

| Left out | Settings scored | Best single | Hand rule | Logistic | Tree | Forest | Boosting |
|---|---|---|---|---|---|---|---|
| Tool 1: σ > 0.10 | 400 | 0.0072 | 0.0089 | 0.0036 | 0.0054 | 0.0029 | **0.0012** |
| Tool 1: A ≤ 3 | 218 | 0.0030 | 0.0143 | **0.0022** | 0.0076 | 0.0030 | 0.0026 |
| Tool 1: K ≥ 7 | 266 | 0.0137 | 0.0053 | 0.0018 | 0.0043 | 0.0011 | **0.0010** |
| Tool 2: manager's noise > 0.10 | 286 | 0.0235 | 0.0235 | **0.0007** | 0.0019 | 0.0039 | 0.0033 |
| Tool 2: B = 2 | 160 | 0.0183 | 0.0051 | **0.0020** | 0.0040 | 0.0037 | 0.0031 |
| Tool 2: K ≥ 7 | 228 | 0.0101 | 0.0142 | 0.0012 | 0.0019 | 0.0007 | **0.0006** |

*Mean performance lost. The best single design is re-chosen on the settings kept.*

- **Most models lose more outside their range,** and the losses are larger than in the first version. Gradient boosting's worst case is five times its test-set loss (Tool 2, the noisiest managers and a budget of 2), and with A ≤ 3 it is barely better than always choosing capped modular τ1.
- **As in the first version, trees extrapolate badly to noisier managers and logistic regression does not** (0.0033 and 0.0039 against 0.0007). What changed is the fixed choice. In the first version "always advisory with a recheck" lost only 0.0002 above 0.10, because the design that is now best there, voting with a recheck, had not been run.
- The dashboard therefore flags any setting outside the sampled ranges (`recommend` returns `out_of_range` and the features responsible).

### What the models respond to

![SHAP summary](figures/ml_shap_summary_v2.png)

*Takeaway: in Tool 1, whether decisions are linked across units decides most of the lead of head office over the units alone; in Tool 2, the manager's noise decides most of voting's lead over advisory. The features added in the final version fine-tune the answer.*

**Top features by permutation importance** (rise in mean test-set loss when the column is shuffled; gradient boosting):
- *Tool 1:* σ (0.0074), crossing links (0.0062), head office's attention A (0.0022), `r` (0.0021). The first two were in the opposite order in the first version. The new features add almost nothing by this measure: move cost 0.0000 and units' attention −0.0000.
- *Tool 2:* the manager's noise (0.0116), K (0.0014), the budget B (0.0011), move cost (0.0010). `r` changes the loss by 0.0003.

A feature can matter for the levels and still score low here: importance counts only what a shuffled column costs in the choice of design.

**SHAP values** (exact interventional Shapley values computed by the project's own code, over all feature coalitions, background 100 development settings):
- *Tool 1,* predicted lead of the better head-office design (centralized or `CR`) over the better units-only design (decentralized or `DR`). Crossing links matter most (mean |SHAP| 0.047), then ρ (0.016), structure (0.009) and A (0.009). More crossing links, noisier units (higher ρ), random structure and more head-office attention raise head office's lead. Of the new features, move cost (0.003) lowers it, and more units' attention (0.002) goes with a slightly larger lead for head office.
- *Tool 2,* predicted lead of voting over advisory, both with one look. The manager's noise matters most (0.011): more noise favours voting. Then move cost (0.004, higher favours voting), K (0.002, higher favours advisory) and budget (0.002, larger favours voting). `r` should not matter, since neither design looks twice. It gets 0.0004, which shows the size of the model's own noise.

These describe what the simulation responds to over the sampled ranges. They are not causal claims about firms.

**The depth-3 trees as plain rules.**

*Tool 1* (loses 0.0033 on the test set, 0.0025 more than gradient boosting, CI 0.0016 to 0.0036):
1. If noise is low (σ ≤ 0.038): let the units search alone if their decisions are almost unlinked (at most 0.36 crossing links per decision) and head office can study at most 7 options. Otherwise let head office search.
2. If noise is higher and crossing links are few (at most 1.2 per decision): let the units search with a recheck if a second look is fresh (`r` ≤ 0.30), otherwise units propose and head office screens (capped modular τ1).
3. If noise is higher and crossing links are many: head office searches and rechecks (`CR`) if it can study at least 6 options, otherwise units propose and head office screens.

*Tool 2* (loses 0.0014, 0.0008 more than gradient boosting, CI 0.0003 to 0.0013):
1. If the manager's noise is at most 0.046: advisory.
2. If it is between 0.046 and 0.077: advisory with a recheck when changes are cheap (move cost at most 0.015), otherwise voting.
3. If it is above 0.077: voting with a recheck. The exception is a budget of 2 with noise up to 0.111, where voting without a recheck is better.

### The country check

Each tool picked a design for the eight profiles, scored against the profiles' directly simulated results. Tool 1: the same 192 cells and second-look runs as the first version (seed 10109 [10110]). Tool 2: the 24 cells of section 5, "When both look twice", ten designs (seed 11109 [11110]).

| | Tool 1: 192 cells | | Tool 2: 24 cells, `r` = 0 | | Tool 2: `r` = 0.8 |
|---|---|---|---|---|---|
| Picker | Mean loss | Within 0.005 | Mean loss | Within 0.005 | Mean loss |
| Best single design | 0.0080 [0.0079] | 54% | 0.0029 [0.0026] | 71% [75%] | 0.0037 [0.0035] |
| Hand rule | 0.0047 [0.0048] | 68% [67%] | 0.0072 [0.0072] | 50% [46%] | 0.0024 [0.0022] |
| Logistic regression | 0.0025 [0.0024] | 81% [82%] | 0.0024 [0.0022] | 75% [79%] | 0.0012 [0.0015] |
| Tree, depth 3 | 0.0041 [0.0040] | 75% [73%] | 0.0031 [0.0031] | 67% [71%] | 0.0029 [0.0028] |
| Random forest | **0.0009** [0.0009] | 91% [92%] | 0.0016 [0.0017] | 79% | 0.0014 [0.0013] |
| Gradient boosting | **0.0009** [0.0009] | 91% [92%] | **0.0011** [0.0014] | 92% | **0.0010** [0.0011] |

- **Tool 1 now transfers as well as it does to its own test set** (0.0009 against 0.0007). It picks the simulated best design in 147 of 192 cells, and loses more than 0.01 in one of them, against 13 in the first version.
- **Tool 2 transfers well, a little less so than the first version** (0.0011 against 0.0007), with two more designs to choose from. It picks the simulated best in 16 of 24 cells and loses more than 0.005 in two, both at K = 2.
- **Both tools learned from runs in which any gain is enough.** With a bar that suits the noise, 13 or 16 of the 24 country results change (section 6). So what a tool picks for a country's profile is not a best design for that country.

### Limits

- **It learns the simulation.** Every limit of sections 4-6 carries over. A model that predicts the simulation well says nothing about real firms.
- **Fixed ranges.** The models are reliable only inside the sampled ranges. Out of range they lose up to five times more, and the ranking of models changes.
- **Hyperparameters at the edge of the grid.** Cross-validation again chose the most boosting rounds (1,000) for both tools and the largest logistic C (100) for Tool 1. The grids were fixed in advance and were not widened.
- **Labels carry sampling noise.** The two seeds disagree on the winner in 3% (Tool 1) and 12% (Tool 2) of settings, mostly near-ties. For Tool 2 it is therefore better to read "these designs are close" than a single winner.
- **How often a design wins depends on the sampled ranges.** The counts above spread every condition evenly over its range. They are not frequencies among real firms.
- **Small test sets.** 240 and 160 settings. Differences between the flexible models are mostly below what they can resolve.
- **Not estimates.** "Firms with Nigeria's profile" means simulated firms with the parameters Nigeria's indicators map to. Nothing here is advice to real firms or governments.

### The first version, in short

*Kept as a record; replaced by the tools above. Table: `reports/tables/prediction_tools_first.csv`; training data `ml_architectures.csv` and `ml_human_ai.csv`. The code still reproduces it (`recommend(..., version=1)`).*

The first version used 1,200 and 600 settings. Tool 1 had no move cost and no limit on the units' attention. Tool 2 assumed a fresh second look and had eight designs. Its test-set losses are in the comparison table above. Four predictions, written after a prototype, were all supported:

| | Prediction | Result | Evidence |
|---|---|---|---|
| L1 | Gradient boosting loses at least 0.005 less than the best single design, and less than the hand rule (Tool 1) | **Supported** | +0.0061 (0.0050 to 0.0073) and +0.0064 (0.0050 to 0.0077) |
| L2 | Logistic regression is within 0.002 of gradient boosting | **Supported** | +0.0002 (−0.0001 to +0.0005) |
| L3 | Crossing links and noise are the two most important features | **Supported** | Permutation importance 0.0085 and 0.0054, then A 0.0018 |
| L4 | With A ≤ 3 left out, the random forest's loss there is at least three times its test-set loss | **Supported** | 0.0019 against 0.0004: ratio 4.4 |

Two of its results do not carry over to the final version:
- *Advisory with a recheck won 359 of 600 settings* and was best "almost everywhere" above a noise of 0.10. It wins 127 of 800 once voting may look twice too and the second look need not be fresh.
- *Tool 1 lost 0.0021 on the country cells* and the random forest did better there (0.0012). The final version loses 0.0009 with either model.

## 8. Results

### The four findings in full

1. With noisy data, a head office does better when it is harder to convince. If
   it judges every option afresh, at a noise of 0.10, asking for a clearly
   bigger gain before it changes anything adds 2.8 to 5.2 points over both
   seeds, 75% to 93% of what a fresh second check adds with the same attention.
   For that it must know its noise and the best multiple of it. A head office
   that first has to measure its noise gets about 71% on average, and one that
   only learns from its disappointments about 59%. Checking twice adds more only
   when the second look is really fresh. If head office also remembers
   everything it has seen, the rule still helps, but less: 2.4 points on average
   instead of 4.2, and only 0.9 when it can study every option. If it also
   starts from a sensible view of untried options and knows its noise, the rule
   adds nothing.
2. When each decision has several links to other units, a head office that
   searches itself usually does better than units searching alone: in 352 of 384
   simulated conditions if each side asks for the gain that suits its noise, and
   in 375 if any gain is enough. With a single such link the units do better a
   little more often: in 37 of 64, against 24 for head office. When the units'
   problems are separate, the units do better in 191 of 192. In a mix of the
   two, units propose and head office picks. If everyone may use the same
   number of looks per period, this mix seldom comes first: with 6, 9 and 12
   looks in 1, 6 and 14 of 160 conditions. Head office alone comes first in 121,
   114 and 108 of them, and the units alone in 38, 40 and 38. Without a common
   limit the mix came first most often, in 286 of 640 conditions, but it could
   then use more looks than the others.
3. With an AI that learns from the firm's own noisy data, letting it decide,
   alone or with a manager who can only block large losses, was never the best
   of ten arrangements in 800 simulated settings. That holds if any gain is
   enough, and also if each arrangement asks for the gain that suits its noise.
   A much more accurate AI can come first, with an error of 0.02 or less against
   0.04 to 0.08 for this one, but only by less than 0.1 points. A better
   learning AI got there only when each decision depended on just two others.
   Both of these assume that any gain is enough.
4. Taking the AI's advice works better while the manager sees results fairly
   clearly. Once the manager's data are very noisy, deciding jointly with the AI
   works better, by 0.9 points on average if any gain is enough. If both ask for
   the gain that suits their noise, that lead shrinks to 0.35 points, too close
   to call.

One point is 1% of the best possible performance. All four hold in the main run
and in a repeat with new random numbers. Asking for the gain that suits the
noise assumes that a firm knows how noisy its data are. A second look does not
need that. The prediction tools were made without such a rule: there, any gain
is enough. The results for the eight country profiles depend on how firms
decide, so no best design is named for any country: with such a rule 13 of 24
results change, and 16 if a second look mostly repeats the first. These are
results of a model, not measurements of real firms, and give no advice to real
firms or governments.

The limits are in section 10.

### What was already known

Most of the general ideas behind these findings were published before.

- **Finding 1.** Noisy information calls for a stricter bar, for a single choice (Rasmusen, 1992; Sah
  and Stiglitz, 1986) and in models of firms that search step by step (Baumann and Martignoni, 2011;
  Albert, 2025, who also sets the bar as a multiple of the noise).
  Strict checking helps poor judges and hurts good ones (Knudsen and Levinthal, 2007). This project
  adds a comparison: how much the bar and the second look are each worth with the same effort.
- **Finding 2.** Units alone do well when their problems are separate and badly when they are linked,
  also at the same effort (Siggelkow and Rivkin, 2005). Here this is tested with noisy judgment.
- **Findings 3 and 4.** Who should decide depends on who sees more clearly, and averaging two useful
  judgments helps when their errors differ. Here part of the joint decision's lead turns out to be
  strictness.

Some published results disagree. In six data sets an AI alone was more accurate than a method that
combined people and AI (Berger and colleagues, 2026). In Albert (2025), firms that remember what they saw
do better in complex settings when they underestimate the noise. The same was
often true here. A head office that remembers still gained from a stricter bar, but not if it also had a
right prior view of untried options. The full comparison is in
`reports/literature_check.md`.

### Results by topic

The latest results come first. Earlier ones are kept, with the conditions that later checks added. All of
them describe simulated firms and give no advice to real firms or governments.

**Three objections, and all 800 settings.** The author made fourteen predictions without a prototype, three of them for a later test with fewer looks. Six held and eight failed.
- *Does the bar only win because the firm knows its noise?* In part. At noise 0.10 a firm that first measures its noise gets 71% of what a fresh second look gives, and one that learns from its disappointments 59% [60%].
- *Does "units propose, head office picks" win only because it uses more looks?* Partly. With the same 12 looks for everyone it comes first in 14 of 160 conditions, and head office alone in 108 [109]. With 12 looks for head office and more in total it was 28 [26]. Its other wins came where head office could study little. With the same 9 or 6 looks for everyone it comes first in 6 and 1 of 160 conditions.
- *Does a firm with a prior view need a bar?* Not if its view and its noise are right. A view that is too gloomy costs 1.2 [1.1] points at noise 0.10, and one that is too hopeful gains 0.9.
- *Do the human-AI results hold in all 800 settings?* Yes. An AI that decides is never first, and the joint decision's lead falls from 0.9 to 0.35 points with a tuned bar. The best design changes in 462 [458] settings.

**Does this still hold if head office remembers what it saw?** Albert (2025) finds that firms which remember do best in complex settings when they underestimate the noise. So head office was given a memory: it rates an option by the average of all its looks at it. The predictions were fixed before the runs but written after a prototype, and both held.
- *Being harder to convince still pays, but less at middle noise:* the rule adds 2.4 points on average at noise 0.10 instead of 4.2, and 5.0 instead of 4.9 [4.8] at 0.15. If head office can study every option, it adds 0.9 points at noise 0.10.
- *It then adds more than a second look on average,* and a lower bar is enough.
- *A firm with beliefs that it updates* often does best when it underestimates the noise, by half or more, and never when it overestimates it.
- *Not tested:* firms that forget old results, and units or human-AI designs with a memory.

**Is it the second look, or being harder to convince?** A second look brings new information, but it also makes a firm harder to convince. So every design was also run with a bar: change only if the seen gain is larger than *m* times the noise. The bar was chosen on one set of simulated problems and tested on others. All four predictions fixed in advance held, but they were written after a prototype.
- *Finding 1 is reworded.* With noisy data (0.10), and a head office that judges each option afresh, one look with the right bar gives 75% to 93% of what a fresh second look gives, and beats a second look that mostly repeats the first by 2.4 to 3.5 points, over both seeds.
- *Finding 2 is weaker.* With a bar on both sides head office wins 352 of the 384 conditions with several links instead of 375, which fails the limit of 95% set in advance. With one link the units now win more often than head office.
- *Finding 3 holds.* An AI that decides was best in none of the 200 settings run again (later: of all 800).
- *Finding 4 holds, but its second half is weak.* At high noise the joint decision's lead over advice falls from 1.1 to 0.4 points when both have the right bar (all 800 settings: 0.9 to 0.35).
- *The best human-AI design often changes:* in 122 of the 200 settings, and in 72 of them by at least half a point. Designs in which someone checks twice are best in 15 settings instead of 115.

**Do the results survive a careful check?** No design was added. Five things were checked.
- *Country results with all ten designs.* When the step from country indicators to the model is redrawn 100 times, 6 of 24 results are stable, 11 lean one way and 7 are open. If a second look mostly repeats the first, only 1 is stable, 9 lean and 14 are open. With the six original designs it was 7, 14 and 3. The kind of arrangement (for example, any form of AI advice) is steadier than the exact design: 14 and 10 of 24 are stable. All of this holds if any gain is enough. If each arrangement asks for the gain that suits its noise, 13 of the 24 results change, and 16 if a second look mostly repeats the first. So no best design is named for any country. With the same simple rule for every arrangement (the gain must be larger than the noise) 15 of 24 results are stable, but mostly with another winner than before.
- *How accurate must an AI be before it should decide?* Only if it is very accurate: its error must be 0.02 or less, against 0.04 to 0.08 for the AI of this project, and even then it gains less than 0.1 points. A better learning AI came first in 5 of 18 settings, all with K = 2, by less than 0.1 points, and was 1.0 to 7.1 points behind at K = 4 and 6. So the word "never" in finding 3 holds for an AI like the one modelled here, not for AI in general.
- *Other settings.* The head-office findings kept their direction in 675 of 688 changed cells (98%): longer runs, no or more turbulence, heavy-tailed errors, 15 decisions. All eight flips are one case, which the original settings show too: with separate problems and very noisy data, a head office that can study everything twice does better than the units.
- *A second version of the model*, written from the text of this report, gave the same numbers in all 12 cells compared.
- *Every number in the text* was compared with its table (section 10, "Corrections"), and the wrong or overstated ones were corrected.

**Advice or a vote, when both check twice? (Any seen gain is enough here. With a bar that suits the noise the gaps are smaller, see above.)** An earlier test compared a manager who checks twice with a vote in which nobody does. This one gives the vote a second check too. For the eight country profiles, a manager who takes the AI's advice then comes out ahead or level if the second look is fresh, mostly by less than half a point. If it mostly repeats the first, advice wins 15 of the 24 profile results and voting 6. The size of the noise decides the answer. While the manager sees results fairly clearly, advice is better. When the data are very noisy, sharing the decision with the AI is better, and more so when the second look mostly repeats the first mistake. **Letting the AI decide alone, or with a manager who can only block large losses, was never the best arrangement in 800 simulated settings.** This holds for the AI modelled here, which learns from the firm's own noisy data. The two prediction tools were rebuilt with the conditions they were missing. The who-searches tool now loses less than half as much on the country profiles as before (0.09 instead of 0.21 points), as predicted in advance. The list of designs is now closed. These are illustrations from a model, not measurements of real firms, and give no advice to real firms or governments.

**The second look. (Qualified above: the vote had no second check here, and most of the gain comes from being harder to convince.)** An earlier test found that units proposing changes and head office screening them was usually the best arrangement under noisy feedback. But every change in that arrangement is checked twice, and that test never tried a firm that simply checks its own choice a second time. This one did. Once head office or the units may look twice at their own pick, the units-propose, head-office-screens arrangement is best in about a fifth of the conditions instead of about three fifths. It still wins mainly where head office can study only a few options. Head office searching alone and checking twice does best under noise when the firm's decisions depend on each other across units. Units checking twice do best when the units' problems are largely separate. The second look helps only if it is fresh: when it mostly repeats the first mistake, it adds almost nothing. The same holds for human-AI decisions: with very noisy data a fresh second look at one's own pick did better than a joint decision without one, and a repeated one did not. All six predictions fixed in advance held on both seeds. They were written from a prototype that the runs match closely. The general pattern was known (see "What was already known"). These are illustrations from a model, not measurements of real firms, and give no advice to real firms or governments.

**Predicting the best design (first version of the tools).** Two machine-learning tools were trained on 1,800 simulated settings to answer instantly which design the simulation favours: one for who searches (head office or units), one for who decides (manager or AI). They learn **what the simulation favours, not what real firms should do**. On settings held back until the end, the best models (gradient boosting, a random forest, logistic regression) picked a design within half a point of the best in 93-98% of cases. Always choosing the same design, or following a hand-written rule, lost about fourteen to twenty-six times as much as gradient boosting. All four predictions fixed in advance held. What decides the answer most in the simulation is whether decisions are linked across units (who searches) and how noisy the manager's performance data are (who decides). The models are less reliable outside the ranges they were trained on, and the who-searches tool transfers less well to the country profiles, which include features it never saw. `recommend(setting)` in `src/models/recommend.py` gives the answer for one setting and flags settings outside the training ranges. No fitted model is stored: it is refitted from the committed training tables.

**Who should search? (Without a second look; corrected above.)** Who should search for better decisions, head office or the firm's units, when everyone sees results imprecisely? In the model, the answer depends on three things:
- how clear the units' own information is compared with head office's;
- how many options head office can study;
- whether the firm's decisions depend on each other across units.

When decisions depend on each other across units, head office searching alone still beats the units searching alone, even when the units see more clearly and head office can study only a third of the options. The units win only when their problems are largely separate. The most common winner under noisy feedback was a combination: units propose changes and head office screens them every period. All seven predictions fixed in advance held on both seeds, but they were written from a prototype that the new runs match closely. Modular firms did not prove the most resilient after a shock. They often recovered fastest, but to a lower level than head office. These are illustrations from a model, not measurements of real firms, and give no advice to real firms or governments.

**Who supplies the options? (Any gain is enough here, and nobody checks twice.)** A manager who can only sign off on the AI's proposals did badly in the first human-AI runs mainly because of how the options reached them, not because they lacked ideas of their own. The AI often stays silent when it sees nothing better than the current choice: in 40-71% of periods at moderate interdependence. Keeping a shortlist of AI options always on closed most of the gap to the adviser arrangement. At moderate interdependence, a manager who judges the AI's top-ranked options did as well as one who adds their own ideas. Only at higher interdependence and with even conditions did the manager's own ideas add a clear margin, and in mixed settings that margin was small (under half a point). For eight simulated firm profiles inspired by African countries' indicators, under a repaired calibration (one institutional channel, one mechanism), the best arrangement was always either the manager deciding with AI advice or deciding jointly with the AI. Which of the two came first depended mostly on how noisy the performance data were. Across 100 redraws of the calibration's endpoints, 7 of 24 profile results were stable with the six original designs (with all ten designs, see above). These are illustrations from a model, not estimates for any country, and give no advice to real firms or governments.

**Who should decide? (First results, after a correction of the AI.)** In simulated firms, the manager keeping the final decision and using the AI as an adviser, whose suggestions sit alongside the manager's own ideas, worked best in most conditions, but deciding jointly with the AI often came within half a percentage point of it, and did better where the manager's judgement was unreliable. Handing the decision to the AI never came out best, the arrangements led by the AI suffered most when conditions changed, and once the AI was properly tuned its advice was never worse than a random suggestion. These results come from a model and shift with how the AI is built and how often it is updated, so they are questions to test, not yet advice for real firms.

## 9. Implications for organization design

These are implications for theory about a model, not advice to firms. The paper discusses them against published work (`reports/paper.md`, section 7).

- **Compare a check with a stricter rule before crediting the check.** A design that adds a check looks good under noise partly because it changes less often. In these runs a stricter rule alone gave most of the gain of a second look, and removed most of the lead of a joint decision with an AI (section 4).
- **The rule is part of the design.** Results on who should search or decide moved when everyone could ask for a bigger gain: 462 of 800 best human-AI designs changed, and 13 of 24 country results. A comparison of designs in which every actor accepts any seen gain compares designs that are badly tuned to different degrees.
- **A second look is worth its attention only if it is fresh.** What matters is how far it repeats the first error, and that is a property of how the look is made.
- **Memory is a partial substitute.** A head office that remembers what it saw needs a lower bar, and at middle noise the bar adds less. If it also starts from a right view of untried options, it needs none.
- **Links decide where search belongs, noise how much checking it needs.** This was known for judgment without error, and it holds here with noise.
- **The right to decide should follow accuracy, and accuracy depends on the task.** The AI of this project cannot represent higher-order links and goes out of date, so it was never the best one to decide. Neither point holds for every AI.

## 10. Robustness and limitations

*Amendment 7 to the experiment plan (section 16; 24-25 December 2026), committed and pushed before any code change or run for these checks. No design was added and nothing was predicted. Tables: `reports/tables/country_stability.csv`, `ai_accuracy.csv`, `other_settings.csv`, `independent_check.csv`. Seeds: 9009 for the country results, 12009 [12010] for the rest.*

This section asks four questions about the results of sections 4 to 7. Do the country results survive when the mapping behind them changes? How accurate would an AI have to be before it should decide? Do the results about head office hold in other settings? And does a second, separately written version of the model give the same numbers?

The short answers:

- **Country results: mostly not stable.** With all ten designs, 6 of 24 results are stable, and 1 when a second look mostly repeats the first. The kind of arrangement is steadier than the exact design (14 and 10 of 24).
- **AI that decides: only if it is very accurate, and then with almost no gain.** Its error must be 0.02 or less. This project's AI is at 0.04 to 0.08. A better learning AI came first at K = 2 only, by at most 0.05 points.
- **Other settings: the direction holds in 98% of the changed cells.** One case goes the other way, and it does so in the original settings too.
- **A second version of the model gives the same numbers** in all twelve cells compared.

### Country results with ten designs

*Plan 16.3 and 18.3. Counts in section 6.*

The mapping from country indicators to the model was redrawn 100 times with all ten designs. With any gain enough, 6 of 24 results are stable, 11 lean one way and 7 are open. If a second look mostly repeats the first, the counts are 1, 9 and 14. With each design's own bar they are 7, 6 and 11, and 11, 6 and 7. With the simple bar 15 are stable in both cases, but most of them name another design than without a bar.

A bar matters even more than the mapping's end points: it changes 13 of the 24 results, and 16 when the second look mostly repeats the first. So the choice of one exact design is not settled by the country data, and none is named. Arrangements in which the AI decides came first in none of the 24 results.

### How accurate must an AI be before it should decide?

*Plan 16.4. K 2, 4 and 6, manager's noise 0.02, 0.05 and 0.10, a budget of 4, turbulence 0.05, no cost of change, 200 landscapes with 20 starts per cell.*

In the decision-rights map of section 5 and the 800 settings of section 7, letting the AI decide, alone or with a manager who can only block large losses, never came first. Only one kind of AI had been run, and with a perfect AI the answer has to change. So the AI was replaced by one whose accuracy is set directly. Its rating of each option is the true performance plus an independent error with standard deviation *s*, and it is never out of date. The table gives the largest *s* at which one of the two designs in which the AI decides has the highest mean of all ten.

| Manager's noise | Best up to *s*: K = 2 | K = 4 | K = 6 | Within half a point up to *s*: K = 2 | K = 4 | K = 6 |
|---|---|---|---|---|---|---|
| 0.02 | 0 [never] | never | never | 0.01 | 0.01 | never |
| 0.05 | 0.005 | never [0.005] | never | 0.02 | 0.02 | 0.02 |
| 0.10 | 0.01 | 0.01 | 0.02 | 0.03 | 0.03 | 0.03 |

*Seed 12009 [12010 where it differs], fresh second look (`r` = 0). With `r` = 0.8 every entry is the same. "Never": not even with a perfect AI. Values tried: 0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08.*

- **An AI should decide alone only if it is very accurate, and then it hardly matters.** The AI-led designs come first in 54 of 252 cells, by at most 0.001. Even a perfect AI gains almost nothing from deciding, probably because a manager who approves, votes on or picks from its proposals mostly lets the good ones through.
- **With a precise manager and linked decisions a perfect AI should not decide either.** At a manager's noise of 0.02 the best shared design is ahead at K = 4 and 6 by 0.004 and 0.008 [0.007] at *s* = 0. An AI that decides stops when nothing within three changes looks better. That it gets stuck on a local peak is the likely reason, but this was not tested.
- **A poor AI is costly.** At *s* = 0.08 the AI-led designs are 0.027 to 0.072 [0.027 to 0.071] behind.

**Where this project's AI sits.** Its error was measured in the same way, as the spread of its misjudgements over the options within three changes of the firm's current position.

| AI | K = 2 | K = 4 | K = 6 |
|---|---|---|---|
| Little, noisy data (100 cases, label noise 0.10) | 0.066 | 0.077 to 0.079 | 0.082 to 0.083 |
| Middle (450 cases, 0.02) | 0.038 to 0.039 | 0.064 to 0.065 | 0.077 to 0.078 |
| Rich data (800 cases, 0.01) | 0.036 to 0.037 | 0.062 to 0.063 | 0.076 to 0.077 |
| Better AI (1,600 cases, 0.01, three-way terms) | 0.012 | 0.041 | 0.064 |

*Standard deviation of the nearby error along the paths of the AI-only and advisory firms, both seeds. "Better AI" is described below.*

The AI of sections 5 to 7 is off by 0.04 to 0.08, almost two to four times the largest error at which an AI that decides came first in any cell. Deciding alone, with middle or rich data, it does as well as an AI with independent errors of 0.04 to 0.05 at K = 2, and worse than one with 0.08 at K = 4 and 6. The comparison is a guide and not an exact threshold: the errors of a learning AI are shared between similar options and grow after the landscape changes, and with middle or rich data it does worse than an AI with independent errors of the same size.

**A better learning AI.** The learning AI was then given better conditions: 1,600 past cases, label noise 0.01, three-way terms in its model, and retraining every 5 periods instead of 20. It was run without turbulence and with turbulence 0.05.

| Manager's noise | K = 2: no turbulence | 0.05 | K = 4: no turbulence | 0.05 | K = 6: no turbulence | 0.05 |
|---|---|---|---|---|---|---|
| 0.02 | +0.01 | −0.04 | −3.62 [−3.84] | −3.69 [−3.68] | −6.70 [−7.15] | −6.81 [−7.07] |
| 0.05 | +0.01 | +0.01 [+0.02] | −2.15 [−2.45] | −2.04 [−2.12] | −5.75 [−6.17] | −5.49 [−5.56] |
| 0.10 | +0.01 | +0.04 [+0.05] | −1.07 [−1.25] | −1.00 [−0.99] | −4.05 [−4.39] | −3.81 [−3.80] |

*Lead in points (1 point is 0.01 of the optimum) of the better design in which the AI decides over the best of the eight others. Seed 12009 [12010 where it differs], fresh second look.*

- **A better learning AI does come first, but only when decisions are little linked, and by almost nothing.** With this AI, a design in which the AI decides has the highest mean in 5 of 18 settings, all at K = 2, by at most 0.05 points. The count is the same on both seeds and at both values of `r`. In all five the best other design is the one in which the AI proposes and the manager only approves, which with an AI this good does nearly the same thing.
- **At K = 4 and 6 the AI-led designs are 1.0 to 7.1 points behind,** even with this AI. The gap is largest where the manager sees most clearly.
- **This fits the accuracy dial.** The better AI's error is 0.012 at K = 2, below the 0.02 at which an AI can come first, and 0.041 and 0.064 at K = 4 and 6, well above it. At K = 2 each decision's effect depends on three decisions, which is what a model with three-way terms can describe exactly. At higher K it cannot.

So the finding of sections 5 and 7 has to be stated with its condition. It is not "an AI should never decide". It is: an AI that learns from the firm's own noisy data was never best when it decided. A much more accurate one can be, but in these runs it then gained less than 0.1 points over the best shared design.

### Do the head-office results hold in other settings?

*Plan 16.5. Noise 0.05 and 0.10, K 2, 4 and 6, both structures, 4 or 12 looks for head office, units as noisy as head office (`rho` = 1).*

Two results were rerun with one thing changed at a time: (1) a second check pays, and pays much less when it repeats the first mistake; (2) head office does better when decisions are linked across units, and the units do better when their problems are separate. The table counts the cells in which the mean difference has the stated direction.

| Setting | 1a. The second check pays | 1b. It pays less when it repeats the first mistake | 2. Head office or units, by links between units | Flips |
|---|---|---|---|---|
| Reference (frame of the second-look runs) | 24 of 24 | 24 of 24 | 19 of 20 | 1 |
| 200 periods, last 40 measured | 24 of 24 | 24 of 24 | 18 of 20 [19] | 1 |
| No turbulence | 24 of 24 [23] | 23 of 24 [24] | 19 of 20 | 1 |
| Turbulence 0.30 | 24 of 24 | 24 of 24 | 19 of 20 | 0 |
| Heavy-tailed errors | 24 of 24 | 24 of 24 | 20 of 20 | 0 |
| 15 decisions, units of five | 24 of 24 | 24 of 24 | 22 of 24 | 2 |

*Seed 12009 [12010 where it differs]. Result 2 has a direction only where a decision has no link or more than one link to other units. "Flips": cells with the opposite sign by more than 0.005.*

- **The direction holds in 675 of 688 changed cells (98%),** with an interval on the same side of zero in 660.
- **All flips are one and the same case, and it is in the reference too.** When the units' problems are separate, noise is 0.10, head office may look at all 12 options and check twice, and units see no more clearly than head office, head office is ahead, not the units: by 0.011 in the reference, 0.018 [0.017] over 200 periods, 0.014 [0.013] without turbulence, and with 15 decisions 0.009 [0.006] at K = 2 and 0.009 at K = 4. So "the units do better when their problems are separate" needs a condition: not if data are very noisy and head office has the attention to look at everything twice. This is why the count in section 4 is not all of the conditions.
- **With several links between units, head office is ahead in all 192 cells,** reference included, by at least 0.031.
- **The gain from the second check is small where noise is moderate.** At noise 0.10 it is at least 0.026 in every setting. At noise 0.05 with 12 looks it is between about zero and 0.023. It is smallest with turbulence 0.30, where it is 0.001 to 0.042.
- **With exactly one link between units (block, K = 4) nothing general can be said.** At `rho` = 1 head office is ahead in 36 of 40 such cells (by up to 0.073), but at noise 0.05 with four looks it is behind under turbulence 0.30 (−0.006 [−0.005]) and level or slightly behind under heavy-tailed errors (−0.003 [−0.001]).

### An independent version of the model

*Plan 16.6. Code: `tests/independent/`, `tests/compare_independent.py`. Table: `reports/tables/independent_check.csv`.*

A second version of the model was written from the text of sections 4 and 5 alone. It imports nothing from the project's code and uses its own random numbers, so the two versions are compared as independent samples of 200 landscapes with 20 starts each.

| Cell | Design | Landscape | Settings | Independent version | Main code | Difference | In standard errors |
|---|---|---|---|---|---|---|---|
| 1 | centralized | random, K = 4 | noise 0.05, looks 12 | 0.9151 | 0.9161 | −0.0009 | −0.9 |
| 2 | centralized | block, K = 6 | noise 0.1, looks 4 | 0.7912 | 0.7917 | −0.0005 | −0.5 |
| 3 | centralized | random, K = 2 | noise 0.02, looks 2 | 0.9365 | 0.9354 | +0.0012 | +0.9 |
| 4 | centralized, rechecks | random, K = 4 | noise 0.1, looks 12 | 0.8848 | 0.8858 | −0.0010 | −0.8 |
| 5 | centralized, rechecks | block, K = 4 | noise 0.05, looks 4 | 0.8994 | 0.8986 | +0.0008 | +0.6 |
| 6 | centralized, rechecks | random, K = 6 | noise 0.1, looks 4, r 0.8 | 0.8091 | 0.8083 | +0.0008 | +0.6 |
| 7 | decentralized | random, K = 4 | noise 0.05, rho 1 | 0.7232 | 0.7241 | −0.0009 | −0.5 |
| 8 | decentralized | block, K = 2 | noise 0.1, rho 0.577 | 0.8949 | 0.8935 | +0.0014 | +1.3 |
| 9 | human only | random, K = 4 | noise 0.07, looks 4 | 0.8410 | 0.8396 | +0.0013 | +1.3 |
| 10 | AI advisory | random, K = 2 | noise 0.07, looks 4, cases 450, label_noise 0.02 | 0.9162 | 0.9167 | −0.0005 | −0.5 |
| 11 | AI advisory | random, K = 4 | noise 0.05, looks 4, cases 450, label_noise 0.02 | 0.9114 | 0.9107 | +0.0007 | +0.5 |
| 12 | AI advisory | random, K = 6 | noise 0.1, looks 3, cases 100, label_noise 0.1 | 0.7962 | 0.7967 | −0.0005 | −0.4 |

All twelve cells agree. The largest difference is 0.0014 of the optimum, no difference is more than 1.35 standard errors, and the sum of the squared standardised differences is 7.5, against a limit of 26.2 fixed in advance.

The exercise also tested the text. Seven points could not be settled from it, or could be read in two ways. The text of sections 4 and 5 now states them:

1. *How the AI codes a decision* (−1 and +1, not 0 and 1). This matters. With 0 and 1 the penalty falls on different terms, and with little and noisy data (cell 12) the AI-advised firm ends 0.0086 lower, six standard errors. In the other two cells with an AI it makes no visible difference.
2. *Which penalties are tried* when the AI is tuned.
3. *That the constant term is not penalised.*
4. *What the manager looks at when the AI proposes nothing*: a full budget of their own options.
5. *That the manager's own options never repeat the AI's proposal.*
6. *That the errors are Normal.*
7. *The order of events in a period.*

One caveat. The author of the second version had read the main code before, because the work required it. The check shows that the text describes the model and that a separate piece of code gives the same numbers. It is not a blind replication by someone else.

### Corrections

What was wrong, or claimed too much, and how it was found. The plan and its log (`reports/experiment_plan.md`) hold the dates and the rules.

**The AI was badly tuned.** The first decision-rights runs gave the AI a fixed ridge penalty of 1, a choice written into the experiment plan, not a coding error. With about 100 training configurations for 78 coefficients, that AI nearly reproduced its noisy training data and predicted worse than a constant: at K = 6 its out-of-sample error was 1.8 times the spread of performance. The problem surfaced as an anomaly: the three-way AI did better with 100 training configurations than with 275 (0.772 against 0.678 at K = 6), which a working learner should not do. Amendment 2, written before any new run, lets the AI choose its penalty at every training by leave-one-out cross-validation on its own training data, and the full set was rerun on new seeds with the tests, conditions and criteria unchanged.

With the untuned AI, on seeds 8008 and 8009, P4a, P4b, P5 and P7 were not supported either, and P6 was supported by larger margins: advisory led by 0.0085 at K = 4 and 0.015 at K = 6. That AI's advice seemed worse than a random suggestion at u = 1 (C3). With the tuned AI, C3 no longer holds and the lead under P6 is small. In 14 robustness runs with the untuned AI the verdicts on P4a and P5 never changed, and P4b became "not distinguished" once. P6 failed when the AI was retrained every 5 periods and was not distinguished with single changes. P7 became supported with single changes or own-history training, and was not distinguished in three more runs. These runs are kept as the variant "untuned AI" (`reports/tables/decision_rights_untuned_ai.csv`), and their verdicts stand beside the corrected ones in `reports/model_design_and_propositions.md`.

**One arrangement was checked twice, the others once.** "Units propose, head office screens every period" was best in 495 of 800 cells, but every change it makes passes two noisy checks, and no firm that checks its own choice twice had been run. Once head office or the units may look twice, it is best in 168. The ten statements that changed are listed in section 4, "The second look".

**The same mistake with the vote.** A manager who checks twice was compared with a vote in which nobody does. With a second check for the vote too, voting leads advice when the manager's data are very noisy (section 5, "When both look twice").

**A second look, or being harder to convince?** A second check also makes a firm harder to convince. When everyone may ask for a bigger gain, one look gives 75% to 93% of what a fresh second look adds. Finding 1 was reworded, finding 2 became weaker (352 instead of 375 of 384 conditions), and most of the joint decision's lead in finding 4 goes away (section 4, "Or simply harder to convince?").

**More looks in total.** With thresholds, "units propose, head office picks" was the most frequent winner again, in 286 of 640 conditions. It used more looks than the others. With the same 12, 9 or 6 looks for everyone it seldom comes first (section 4, "Three objections" and "Equal looks at smaller limits").

**Best designs were named for countries.** The first country runs (seeds 9009 [9010]) had six designs, and nobody checked twice. Advice or voting had the highest mean in all 24 results, with the same winner on both seeds: advice in 11 and voting in 13. The lead was at least 0.005 with an interval above zero in 8 [7]. When one channel at a time was set to the eight-country median, noise changed the gap between voting and advice the most in 18 [16] of the 24 results. Earlier versions of this report named a best design for each profile. More than half of the results change when firms use a stricter rule, so those statements are withdrawn (section 6).

**Wrong numbers and unclear sentences.** Every result sentence and number was compared with its table, and the tests now repeat that comparison (`python -m src.checks.claims_check` writes the list to `outputs/claims_check.md`). The first comparison found these errors:

- **Section 4.** Two average numbers of looks were off by 0.1 and are corrected. One crossover point lacked the value of the repeat run. Two sentences gave a cause for the modular firm's smaller drop that no run had tested, and now state only what was measured. The time structure and the form of the noise are now spelled out.
- **Section 5.** Three values were wrong by 0.001 because of rounding and are corrected. The coding of the AI's inputs, its penalties and what a manager does when the AI proposes nothing are now stated.
- **Section 7.** One loss (0.0020, not 0.0021) and one range ("eight to twenty-two times", not "eight to twenty") are corrected.

**What the checks of this section changed.** No verdict on a proposition changed. Three conclusions now carry a condition: the country results (they depend on how fresh a second look is, and no best design is named), units doing better when problems are separate (not when data are very noisy and head office can check everything twice), and an AI that decides never coming first (for an AI with errors as large as this one's).

### Main limitations

- **It is a model.** No result was measured in a real firm. Every number is a share of the best performance possible on an artificial problem, and nothing in the project says how large the effects are outside it.
- **The noise is assumed, not measured.** Most results turn on how noisy performance data are, how fresh a second look is (`r`), how linked decisions are (K) and how much clearer units see than head office (`rho`). None of these has been measured for any firm. The country profiles set the noise from an index of infrastructure, and that step is a choice.
- **The country profiles are illustrations.** The step from an indicator to a parameter is a choice, not an estimate. With ten designs only six of 24 results are stable when that step changes, and one if the second look mostly repeats the first. Asking for a bigger gain before a change alters more than half of them (section 6).
- **Any gain is enough in most results.** Sections 5 to 7 and this section let everyone act on any gain they see (*m* = 0), the prediction tools included. Only the country results were run again with a bar (section 6). With a bar that suits the noise the best design changes in 462 of 800 settings (section 4, "Three objections"). That bar in turn assumes that the firm knows how noisy its data are. A firm that first has to measure its noise gains less.
- **One simple manager.** The manager judges options with independent errors, never learns, and has no interests of their own. A memory was tried for head office only (section 4). With it a bar adds less at noise 0.10. Whether findings 2 to 4 hold for firms that remember was not tested. Units do not bargain or hide information.
- **One family of learning AI.** The AI is a penalised regression. A stronger version of it was run above, but no other kind of learner, and no AI that learns from people or asks for data.
- **Small firms and short runs.** Twelve decisions and 60 periods. The head-office results hold over 200 periods and with 15 decisions (above). The human-AI results were rerun with 120 periods (section 5), and not with more decisions.
- **Average performance is the yardstick.** Designs are ranked by mean performance over the second part of a run. Costs of head office staff, of the AI or of a second look, other than the attention it uses, are not counted.
- **Many leads are small.** A lead below 0.005 is called small. That limit was chosen after the first human-AI results had been seen.
- **Predictions were often written after a prototype.** In most experiments a small trial run was seen before the predictions were fixed, so a prediction that held is weaker evidence than it looks. Only W1, the eleven of "Three objections" and the three of "Equal looks at smaller limits" were made without one. The validation runs of this section carried no predictions.
- **Many comparisons.** The maps and tables hold thousands of cells, and no correction is made for that. The guard is a second seed, which repeats almost every pattern.
- **Most of the general ideas were known before.** `reports/literature_check.md` compares each finding with published work, including work that disagrees. For some papers only the abstract could be read.
- **South Africa's firm-level data are older** than those of the other seven countries (2020 against 2023-2025; section 3).

## 11. Open questions for further research

- **What if every firm remembers?** A bar still pays for a head office that remembers what it saw, but less at middle noise (section 4). Units, managers with an AI, and firms that forget old results were not tested.
- **How would a firm find the best multiple?** Two firms that find their own bar were tested (section 4). One ends too strict, the other finds its noise but not the best multiple of it.
- **Why does a view that is too hopeful do better than the right one?** The reason was not tested.
- **How fresh are second looks in real firms?** The value of checking twice turns on how far the second look repeats the first mistake. Experiments with general knowledge questions suggest that it mostly does. Business decisions have not been measured here.
- **How noisy are the data of real firms, and how linked are their decisions?** Forecasts could be compared with results for the first, and records of which changes affect which units could be used for the second.
- **When is an AI accurate enough to decide?** The limit found here holds for one kind of model error. It could be compared with measured errors of AI tools in one kind of business decision.
- **What if people respond to the design?** Units may hide information, managers may stop making an effort when an AI advises them, and an AI may learn from the decisions it influences. None of this is in the model.
