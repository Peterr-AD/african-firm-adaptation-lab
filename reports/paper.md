# How Much Evidence Before a Change? Thresholds, Second Looks and Decisions Shared with AI in a Model of Organizational Search

**Peter Adepoju**

## Abstract

Firms often decide on noisy evidence. A second look, a head office that screens proposals, or a decision shared with an AI can protect them from bad changes. Each brings new information, but each also makes the firm harder to convince. This paper asks how much of the benefit a threshold alone can give: a rule to change only if the seen gain is clearly larger than the noise. In simulated firms with noisy data, a suitable threshold gives 75% to 93% of the gain of a fresh second look (over both seeds), if the firm knows its noise and the best multiple of it. A firm that first has to measure its noise gets about 71%. A second look that mostly repeats the first error gives much less than a threshold. If head office remembers what it saw, the threshold adds more than the second look, clearly so only when data are very noisy. A firm that starts from a sensible prior view and knows its noise gains nothing from a threshold. When the manager's data are very noisy, a threshold on both sides also cuts the lead of a joint human-AI decision over AI advice from 0.9 to 0.35 points of the best possible performance. An AI trained on the firm's own noisy data was never the best one to hold the final decision. Most of the general ideas are known. The contribution is the comparison. Nothing here was measured in real firms.

## 1. Introduction

A firm that wants to improve has to change things before it knows whether the change is good. If the data are noisy, some of the best-looking options look good only by luck. A firm that acts on every promising number will make many changes that harm it.

Organizations can protect themselves in several ways. They can look at an option a second time. They can let units propose changes and let head office screen them. They can ask an AI system for its view and act only if the joint view is favorable. Research has studied each of these, but mostly one at a time.

Each of these protections also makes the firm harder to convince. An option that must pass two looks or two levels is accepted less often than an option that must pass one. When two judges average their views, the lucky error of one counts only half. A firm can have this second effect without any new information, by asking for a bigger gain before it changes anything. That costs no extra attention, no extra level and no AI, although the firm needs some idea of how noisy its data are.

The question of this paper is therefore **how much evidence a firm should ask for before it changes something, and who should judge it.** More precisely, how much of the benefit of a second look, of screening and of a joint decision can a firm get from a threshold alone?

The question matters for how designs are compared. If a design with a check performs better than one without, it is tempting to credit the information that the check brought. But if the other design accepted any gain it saw, however small, part of its disadvantage may be a badly chosen threshold. The comparison then says little about the value of the check.

The study uses a simulation. Firms search for better combinations of twelve linked decisions. They see options with noise, can study only a few per period, and face conditions that change. Each design is run without a threshold, with one simple threshold for all, and with the threshold that suits its own noise.

The paper makes three claims.

1. **A threshold and a second look, at the same effort.** With noisy data, a suitable threshold gives most of the gain of a second look that is really fresh. It gives more than a second look that mostly repeats the first error. A fresh second look on top of the threshold still adds something. A firm that does not know its noise, and has to find its own threshold, gets less: 59% to 71% of the gain of a fresh second look at a noise of 0.10.
2. **The order depends on memory.** In a firm that judges every option afresh, a fresh second look adds a little more than a threshold. In a firm that remembers but has no prior view, the threshold adds more. That reversal is large only when data are very noisy. A firm that starts from a sensible prior view of untried options does about as well with no threshold, and adding one gives it nothing.
3. **A joint decision with an AI.** When the manager's data are very noisy, deciding jointly with an AI beats taking its advice. Much of that lead disappears once both designs use a suitable threshold.

Some things are not claimed. That noisy evidence calls for a stricter threshold is an old result, and section 2 names who showed it. Nor is a second look or a joint decision only a matter of being strict. Both bring information, and the runs show how much a threshold can replace, not that nothing else is left. The claims about memory were tested for head office only, not for units or firms with an AI. And no result here was measured in a real firm.

Section 2 reviews related research, section 3 describes the model and section 4 the tests. Section 5 gives the results, including the expectations that failed, section 6 asks whether they hold under other conditions, and sections 7 and 8 discuss them and their limits.

## 2. Related research

**Noisy evidence calls for a stricter threshold.** This is well established. Rasmusen (1992) shows it for a single choice. If estimates of new projects are noisy but unbiased, and current practice is better than a random new project, it is rational to reject everything that does not look clearly better. The required gain rises with the noise. The argument depends on one condition that also holds here: the firm knows the value of its current practice better than the value of the alternatives. Sah and Stiglitz (1986) find that noisier information makes a strict screening structure stricter still, and that people who know they will be checked by others use a lower threshold than people who will not. Smith and Winkler (2006) explain why the problem grows with the number of options. Whoever picks the best of several noisy estimates is disappointed on average, and more so the more estimates there are.

Other studies use firms that search step by step on a landscape of linked decisions. In Levinthal (1997, section 5.1) firms judge options with an error that grows with distance. At the higher of two noise levels, about 80% of the firms still make local changes late in the run. Without noise almost none do. Near a peak, a worse option often looks better. This is the harm that a threshold prevents, but he proposes none. Levitan and Kauffman (1995) report that noise can drive a search off the peaks of such a landscape, while a little noise helps. Baumann and Martignoni (2011) add a fixed bias to what such firms see. With exact judgment a slight bias in favor of change is best in complex and stable settings in the long run. With random error the best bias falls, and it can turn into a bias against change. In Albert (2025) firms change only if the seen gain is larger than a multiple of the noise, which is also the rule used here. When they do not learn, the lowest threshold does best early on and the highest in the long run. The threshold is therefore not a new idea.

**When a looser threshold is better.** In the same paper, Albert (2025) lets firms remember and update beliefs about every configuration they have seen. In complex settings, firms that *underestimate* the noise then do best after an early phase. They make more wrong changes, but they correct them, because they see good options again. Research on online experiments warns against the other extreme. If trying ideas is cheap, a company should adopt whatever has a positive expected value once prior knowledge is included, and the usual 5% significance rule is then too strict (Azevedo and colleagues, 2020; Sudijono and colleagues, 2024). In both cases the threshold should come from the noise and from how good ideas usually are, not from a fixed convention.

**Checking twice.** Knudsen and Levinthal (2007) separate the generation of alternatives from their evaluation. On a landscape of linked decisions, strict checking by several people helps poor judges and hurts good ones. Sah and Stiglitz (1986) compare one approval with two in a row. The second approval lets fewer bad projects through and rejects more good ones. When people set their own thresholds and information is very poor, the structure without the second approval can do better. Christensen and Knudsen (2010) give general rules for building decision structures from people who make mistakes. In 609 mutual funds, structures that needed more agreement approved less, made fewer wrong purchases and missed more good ones, with about the same total error (Csaszar, 2012). Csaszar (2013) shows that a stricter threshold copies some, but not all, effects of a structure with more approvals. This paper takes up that last point and asks how large the copied part is.

Karim and Keon (2026, a preprint) let AI agents split a fixed number of noisy measurements between untried options and second looks. Most agents tested the same options again too often, and one too rarely. Whether a second look pays depends on the noise and on the landscape. They compare no threshold.

**When the second look repeats the first error.** A second opinion is worth less the more its errors resemble the first (Csaszar, 2013). The same holds for one person who judges twice. Vul and Pashler (2008) asked people the same factual questions twice. A second guess given at once was worth about a tenth of another person's guess, and after three weeks about a third. Herzog and Hertwig (2009) found that a plain repeat improved an average estimate by 0.3 points, while asking people to consider why they might be wrong improved it by 4.1. How a second look is made decides whether it is fresh.

**Who should search.** With judgment free of error, search by separate units does well when their problems are separate, and badly when decisions are linked across units. Siggelkow and Rivkin (2005) show this at an equal number of evaluations. An active head office is worth more when decisions depend strongly on each other, but only if enough proposals reach it (Rivkin and Siggelkow, 2003). A firm that is divided for a while and then joined can beat both permanent forms (Siggelkow and Levinthal, 2003). Csaszar and Eggers (2013) compare ways of combining several people's views. Delegation is best when people know different things and each project reaches the right person. Averaging is best when all know about the same things.

**People and AI.** In a review of 106 experiments, people working with AI did worse on average than the better of the two alone. Combinations gained where people alone were better, and lost where the AI alone was better (Vaccaro and colleagues, 2024). Choudhary and colleagues (2025) argue that joining the judgments of people and AI helps when both are better than chance and their errors differ. In the data of Berger and colleagues (2026), a method that combined people and an AI beat groups of people in six data sets, but the AI alone was more accurate in all six. Athey, Bryan and Gans (2020) add an argument about effort. A person who holds the decision puts at least as much effort into learning about the options, so it can pay to leave the decision with the person even when the AI would choose better.

**What is missing.** Thresholds, second looks, screening and shared decisions all respond to noise. No paper among those read for this study compares them on one scale, on linked decisions. That comparison is the aim here. It does not follow that no such paper exists.

## 3. Model

### 3.1 The problem and its landscape

The model is an NK landscape (Kauffman and Weinberger, 1989), a standard tool in this field (for example Levinthal, 1997; Rivkin and Siggelkow, 2003; Knudsen and Levinthal, 2007). A firm makes *N* = 12 decisions, each with two possible states. A *configuration* is one choice of all twelve. Every decision makes a contribution to performance that depends on its own state and on the states of *K* other decisions. For each combination of these *K* + 1 states the contribution is drawn once from a uniform distribution between 0 and 1. Performance *F* is the average of the twelve contributions. With *K* = 0 every decision can be improved on its own. The larger *K* is, the more a change in one decision alters the value of others.

The twelve decisions are divided into three units of four. In *random* structures the *K* links of a decision go to any other decisions. In *block* structures they go to the decision's own unit first, and to other units only when the unit is used up. What matters below is how many links of a decision go to other units: none (*K* = 0, and block with *K* = 2), exactly one (block with *K* = 4), or several (all other cases, more than one on average).

With 4,096 configurations the best one can be found exactly on every landscape. Results are reported as a share of this best possible performance. **One point is one hundredth of the best possible performance.**

### 3.2 One period

A run has 60 periods and starts from a random configuration. In each period the following happens (Figure 1).

1. *Conditions may change.* With probability *turbulence*, the contribution table of one random decision is drawn again. The best configuration may then be another one.
2. *Options are proposed.* An option is a configuration that differs from the current one. People consider changes of a single decision. The AI can reach up to three changes at once.
3. *Someone looks.* **A look is one noisy evaluation of one option.** It shows the option's true performance plus an error, drawn from a Normal distribution with mean zero and standard deviation σ, the *noise*. The performance of the current configuration is known exactly.
4. *Someone decides.* The option with the best rating is picked. The firm changes if the seen gain passes the threshold, and otherwise stays as it is.
5. *Performance is recorded.* It is the true performance of the new configuration. If a change has a cost, it is paid now.

![Figure 1](figures/paper/fig1_one_period.png)

*Figure 1. One period of the model. The designs in Table 1 differ only in who proposes, who looks and who decides. The threshold in step 4 can be combined with all of them.*

How large is the noise? The performance of random configurations has a standard deviation of about 0.083. Noise of 0.02 is a quarter of that, noise of 0.10 a little more than all of it.

### 3.3 The threshold

Let *g* be the seen gain of the picked option, after any cost of the change. Let *s* be the standard deviation of the noise in the number that is judged. **The threshold rule is: change only if**

> *g* > *m* × *s*

The *threshold* *m* says how many standard deviations of noise the seen gain must exceed. With *m* = 0 any seen gain is enough. The size of *s* depends on who judges what. It is σ for head office and the manager, ρ × σ for a unit, σ/2 for a joint decision, whose rating gives the manager half the weight, and σ/√*B* when the manager spends *B* looks on one proposal. An AI that decides alone uses its own estimated prediction error. Three versions are compared.

- **No threshold.** *m* = 0 for everyone.
- **Simple threshold.** *m* = 1 for everyone: the gain must be larger than the noise.
- **Suitable threshold.** For each design and each condition, the best of *m* = 0, 0.5, 1, 1.5, 2 and 2.5. It is chosen on one set of landscapes and tested on others.

A suitable threshold assumes that the firm knows how noisy its data are and which multiple suits its problem. A second look needs neither. This is a real advantage of the second look. Two more versions therefore start without this knowledge. They were run for a head office that judges every option afresh, and nothing in them was tuned.

- **Learns from disappointment.** After each change the firm compares the gain it saw with the gain it got. Its threshold is the average of all these differences so far, and never below zero. It is a size of gain, not a multiple of the noise, and it starts at zero.
- **Tests its own data.** In each of periods 1 to 10 the firm spends one of its looks on its current configuration, whose performance it knows. The error it sees is a sample of its noise. From the second such look on, its threshold is the typical size of these errors (the root mean square). This is the simple threshold with an estimated noise. From period 11 on the firm has all its looks again. The test assumes that errors are as large for a known option as for an unknown one.

### 3.4 The second look

An actor with a second look studies its options, picks the best one, and looks at it again. The change is made only if both looks pass. The second look counts against the same attention: with room for four looks, the actor studies three options and keeps one look for the check.

The error of the second look may repeat the first. If *e*₁ is the error of the first look, the error of the second is *r* × *e*₁ plus fresh noise, scaled so that its size stays the same. With *r* = 0 the second look is *fresh*. With *r* = 0.8 it *mostly repeats* the first error.

### 3.5 Who searches, and who decides

Table 1 lists the designs. The upper part divides search between head office and units. A head office sees the performance of the whole firm. It studies *A* of the twelve single changes per period and makes at most one change. A unit sees only its own share of performance, with noise ρ × σ. With ρ = 1 units see no more clearly than head office does, with ρ = 0.4 much more clearly. Each unit studies its own four single changes, and all three units may change at the same time.

The lower part divides one decision between a manager and an AI. The manager has *B* looks per period. The AI is a ridge regression that learns from *n* past cases: random configurations whose performance was recorded with noise. It uses the twelve decisions (coded −1 and +1) and all pairs of them, and it chooses its penalty by cross-validation on its own data. It rates all 298 configurations within three changes of the current one and proposes the best, if it rates that one above the current configuration. If it proposes nothing, the manager looks at own options only. It is trained before the first period and again after periods 20 and 40. Its errors are of another kind than the manager's. It cannot represent links among more than two decisions, and it keeps outdated beliefs after conditions change. It repeats the same error until it is trained again.

**Table 1. The designs and the looks each may use per period**

| Design | How it works | Looks |
|---|---|---|
| Head office alone | Studies *A* single changes, makes the best one | *A* |
| ... with a second look | Studies *A* − 1, looks again at its pick | up to *A* |
| Units alone | Each unit makes its own best change | 4 per unit |
| ... with a second look | Each unit looks again at its pick | up to 5 per unit |
| Units propose, head office picks | Each unit proposes its best change. Head office looks once at each combination of proposals and makes the best | 4 per unit, plus up to *A* (at most 7) |
| Units alone, coordinated every fourth period | As units alone, but in every fourth period head office picks among the combinations | 4 per unit, plus up to 7 every fourth period |
| Manager alone | Studies *B* own options | *B* |
| Advice | Studies the AI's proposal and *B* − 1 own options, then decides | *B* |
| Joint decision | Same options. The rating is the average of the gain the manager sees and the gain the AI expects | *B* |
| Manager alone, advice and joint decision, each with a second look | One option less. The manager looks again at the pick | up to *B* |
| AI lists options | The manager judges the AI's *B* best-rated options, also when the AI doubts them | *B* |
| AI proposes, manager approves | All looks go to the AI's one proposal | *B* |
| AI decides, manager can block | As above, but only a seen loss of more than 0.10 stops the change | *B* |
| AI decides | The AI's proposal is carried out | 0 |

In the tests of head office with *memory*, it keeps every look it has taken. Its rating of an option is the average of all its looks at it, and *s* in the threshold rule is σ divided by the square root of their number. With memory, the two looks of a check are averaged and the rule is applied once. Head office does not notice when conditions change, so old looks stay in the average.

In some of these tests head office also starts from a *prior view* of the options it has not tried. It expects each of them to be as good as the average configuration of its landscape, and it knows how widely performance is spread around that average. Every look moves this view toward what was seen, and moves it more the less noise the firm believes its data to have (a normal prior, updated by Bayes' rule). An option that was seen once and looked very good is therefore rated lower than it looked. In what follows this firm is called a *learner*. Unless stated otherwise it knows the true average, the true spread and its true noise.

**Table 2. Parameters**

| Parameter | Meaning | Values |
|---|---|---|
| *N*, units | Decisions, units | 12, three units of four |
| *K* | Links per decision | 0, 2, 4, 6, 8 (each test names its values) |
| σ | Noise of head office or manager | 0.02, 0.05, 0.10, 0.15 (AI settings: 0.01 to 0.15) |
| ρ | Noise of a unit relative to head office | 1, 0.8, 0.58, 0.4 |
| *A* | Looks of head office per period | 2, 4, 6, 12 (also 9 in the test with equal looks) |
| *B* | Looks of the manager per period | 2 to 6 |
| *r* | How far a second look repeats the first error | 0, 0.5, 0.8 (AI settings: 0 to 0.95) |
| *m* | Threshold | 0 to 2.5 (units alone in the test with equal looks: 0 to 4) |
| *n* | Past cases of the AI | 60 to 800, recorded with noise 0.01 to 0.15 |
| Turbulence | Chance of a changed table per period | 0.05 (AI settings: 0 to 0.30) |
| Cost of a change | Per changed decision | 0 (AI settings: 0 to 0.04) |

## 4. How the tests were run

**Measure and sample.** The main measure is average performance in periods 21 to 60. Each condition uses 200 landscapes with 20 firms each, unless stated otherwise. All designs of a condition face the same landscapes, starting points, changes and noise draws, so every comparison is paired. Intervals are 95% intervals across landscapes, or across settings where an average is taken over settings.

**Seeds.** Thresholds were chosen on one random seed and tested on two others. All other main results were run on a main seed and repeated on a second one. Numbers below come from the main seed. Square brackets give the repeat where it differs after rounding. Some ranges cover both seeds, and the text then says so.

**The settings for the human-AI designs.** Head-office results use a fixed grid of conditions. The human-AI designs were compared in 800 settings drawn by Latin hypercube sampling from the ranges in Table 2, with *K* from 2 to 8, on 100 landscapes each. In all of them the links are random. All 800 were run again with thresholds, and once more without, on 200 new landscapes each. The first 200 were run before the other 600, so section 5.4 also reports the 600 on their own.

**Plans before runs.** The seeds, conditions, predictions and decision rules of each experiment were written down and stored in the version history of the project before its runs began. That history is private, so readers cannot check the dates and their order themselves. The public repository holds the plan with its dates, the log of later changes, and the identifier of the last private version. With it, the original history can be compared if it is shown. Failed predictions are reported in the same way as supported ones. "Supported" means that a prediction held on both seeds, in every condition it names or by the average rule stated for it.

**Predictions with and without a prototype.** Most predictions are weaker evidence than this procedure suggests. In almost every experiment a small trial version had been run before the predictions were fixed, so they were expected to hold. This is true of every prediction in the upper part of Table 6. Propositions P4 to P7 were worded before any human-AI code existed, but their tests were fixed after a trial version had been seen. A supported prediction of this kind shows mainly that other code and other random numbers repeat the prototype.

The last fourteen predictions are different. The author made them before any run they concern, and without a prototype. For each of fourteen questions he chose one of the possible answers, and the rule that decides whether the answer holds was fixed at the same time. To a fifteenth question he answered that he did not know. The earlier results of this paper were known by then. **Six of the fourteen held and eight failed.** One prediction in the technical report (W1) was also fixed without a prototype. Results that do not belong to a proposition or prediction in Tables 5 and 6 are exploratory.

**The cutoff for a small lead.** A lead of less than half a point (0.005) is called too close to call, even if its interval excludes zero. This cutoff was chosen after the first human-AI results had been seen. All later experiments used it unchanged.

**Corrections.** Two corrections changed results. In the first human-AI runs the AI shrank its estimates by a fixed amount. With few data it then predicted worse than a plain average. The rule was replaced by cross-validation, the runs were repeated on new seeds, and one conclusion was reversed: the AI's advice is no longer worse than a random suggestion in any condition. The second correction concerns fairness. Early comparisons let one design check its choices twice and not its rivals. Later runs gave the second look, and then the threshold, to every design.

**Checks.** The numbers of the results are compared with the saved tables by an automatic test. Section 6 describes a second, separately written version of the model.

## 5. Results

### 5.1 A threshold and a second look

Earlier work (section 2) leads one to expect that a threshold helps when data are noisy. It does. The open question is its size next to a second look. The comparison uses a head office that judges every option afresh, in twelve cases: *K* of 2, 4 and 6, both structures, and 4 or 12 looks. The same runs also include 6 looks, where the shares reported below lie in the same range (80% to 89% on the main seed).

**Table 3. Average gain of head office over one look without a threshold, in points**

| Noise | Second look | *r* | Simple threshold | Suitable threshold | Second look, no threshold | Second look and suitable threshold |
|---|---|---|---|---|---|---|
| 0.02 | fresh | 0 | −0.8 [−0.9] | 0.0 | −0.9 | −0.9 |
| 0.05 | fresh | 0 | +1.0 [+0.9] | +1.1 | +1.1 | +1.1 |
| 0.10 | fresh | 0 | +3.7 | +4.1 [+4.2] | +4.9 | +5.1 [+5.0] |
| 0.10 | half repeated | 0.5 | +3.7 | +4.1 [+4.2] | +2.6 [+2.7] | +4.3 [+4.4] |
| 0.10 | mostly repeated | 0.8 | +3.7 | +4.1 [+4.2] | +1.0 [+1.1] | +3.9 |
| 0.15 | fresh | 0 | +3.5 [+3.4] | +4.8 [+4.9] | +5.3 | +6.3 |
| 0.15 | mostly repeated | 0.8 | +3.5 [+3.4] | +4.8 [+4.9] | +0.8 | +4.8 [+4.7] |

**With noisy data, most of the gain of a fresh second look can be had by a threshold alone.** At noise 0.10 a suitable threshold adds 4.1 points on average, and a fresh second look 4.9 (Table 3). In the twelve cases the threshold adds between 2.8 and 5.2 points over both seeds. That is 75% to 93% of what the fresh second look adds in the same case (75% to 91% on the main seed), if the firm knows its noise and the best multiple of it.

**A second look that mostly repeats the first error is worth much less than a threshold.** At *r* = 0.8 the second look adds 1.0 point. The threshold leads it by 2.4 to 3.5 points in every one of the twelve cases, over both seeds (Figure 3).

**A fresh second look still brings something a threshold cannot.** On top of a suitable threshold it adds 0.4 to 1.4 points at noise 0.10, over both seeds. The gain is clear of zero in every case, although the smallest one is below half a point. No threshold that was tried replaces this part.

![Figure 2](figures/paper/fig2_strictness.png)

*Figure 2. Average gain of head office by threshold, with one look and with two. With one look, a threshold that fits the noise comes close to a fresh second look. With two looks, a high threshold quickly does harm.*

The threshold has to fit (Figure 2). With nearly clean data (0.02) the best threshold is zero, and asking for more costs 0.8 points. At noise 0.05 the best value is 0.5 or 1, at 0.10 it is 1 or 1.5, and at 0.15 it is 1.5 or 2. A second look with nearly clean data costs 0.9 points, because it uses attention that could have gone to another option. Both protections together can be too much: adding the simple threshold to a fresh second look lowers its gain at every noise level.

A firm may also misjudge its noise. At noise 0.10 the simple threshold adds 3.7 points. It adds only 1.9 if the firm thinks its noise is half as large, and 2.4 if it thinks it is twice as large. At noise 0.05 a firm that takes its noise to be twice as large as it is loses 1.6 [1.7] points.

**A firm that does not know its noise can still gain from a threshold, but less.** Table 4 shows the two firms of section 3.3 that have to find their own threshold. They were compared with the other rules in runs with seeds of their own and with 4, 6 and 12 looks, so the gains differ slightly from Table 3. The suitable threshold gives 74% to 93% of the fresh second look's gain here, over both seeds.

**Table 4. Average gain of firms that do and do not know their noise, over one look without a threshold, in points**

| Noise | Learns from disappointment | Tests its own data | Simple threshold | Suitable threshold | Fresh second look |
|---|---|---|---|---|---|
| 0.02 | −0.7 | −0.9 | −0.9 | 0.0 | −0.9 |
| 0.05 | +0.1 [+0.2] | +0.9 | +1.0 [+1.1] | +1.1 | +1.2 [+1.3] |
| 0.10 | +3.0 | +3.6 | +3.9 [+3.8] | +4.3 | +5.1 [+5.0] |
| 0.15 | +3.6 [+3.7] | +3.4 | +3.6 | +5.0 | +5.4 |

*The first two firms do not know their noise. A second look does not need to know it. Averages of 18 cases: K of 2, 4 and 6, both structures, and 4, 6 or 12 looks.*

At noise 0.10 the firm that tests its own data gains 3.6 points. That is about 71% of what a fresh second look adds, and 83% [84%] of what the suitable threshold adds. The firm that learns from disappointment gains 3.0 points, about 59% [60%] of the second look's gain. With nearly clean data both lose 0.7 to 0.9 points, about as much as a second look does. At noise 0.05 the firm that learns from disappointment gains almost nothing. At 0.15 it is slightly ahead of the firm that tests its data. The averages hide large differences between cases. At noise 0.10 the firm that tests its own data gets between 42% and 83% of the second look's gain over both seeds, and on average least when head office can study all twelve options.

A threshold thus helps even a firm that is not told its noise, but the knowledge is worth something. A fresh second look leads the suitable threshold by 0.7 points at noise 0.10, the firm that tests its own data by 1.5 [1.4], and the firm that learns from disappointment by 2.1 [2.0]. The firms also need time. In periods 1 to 20 the firm that learns from disappointment gains only 0.3 points and the one that tests its data 1.2, against 2.2 for the second look.

**Learning from disappointment makes the firm too strict.** At noise 0.10 its threshold grows during the whole run and ends at 1.9 times the noise, above the best values of 1 to 1.5. One possible reason, which was not tested, lies in what the firm can compare. It learns the true gain only of options it has adopted, and these are the ones whose error was lucky. Such errors are larger than the typical error, for the reason that Smith and Winkler (2006) give. Once the threshold is higher, only still luckier errors pass it.

![Figure 3](figures/paper/fig3_repeated_errors.png)

*Figure 3. Average gain at noise 0.10 by how far the second look repeats the first error. The fresh second look (r = 0) beats the threshold. At r = 0.5 and 0.8 the threshold is ahead. Values in between were not run.*

### 5.2 The same comparison with memory

A head office that remembers can average its looks at the same option over time. This is a protection of its own. Memory alone adds 4.1 points at noise 0.10 and 3.4 [3.3] at 0.15. These runs used seeds of their own, so the gains without memory differ slightly from Table 3.

**With memory a threshold still helps, but less at middle noise.** At noise 0.10 it adds 2.4 points instead of 4.2, and at 0.05 it adds 0.2 instead of 1.0. At noise 0.15 it adds 5.0 points with memory and 4.9 [4.8] without, so there the help is not smaller. If head office remembers and can study all twelve single changes in every period, the threshold adds 0.9 points at noise 0.10. Such a firm sees the same options again and again, and its memory may already average out much of the noise. This reason was not tested.

**The order of the two protections turns around** (Figure 4). Without memory a fresh second look adds more than the threshold: by 0.8 [0.7] points at noise 0.10 (0.7 to 0.8) and by 0.4 [0.5] at 0.15 (0.4 to 0.5), which is about the cutoff for a small lead. With memory the threshold adds more than the second look. At noise 0.10 the lead is 0.4 [0.3] points (0.3 to 0.5), which is too close to call by the cutoff of this study. At noise 0.15 it is 2.5 [2.4] points (2.4 to 2.6). The reversal is therefore clear only when data are very noisy. A second look on top of the threshold still adds 0.6 [0.7] and 1.1 points.

![Figure 4](figures/paper/fig4_memory.png)

*Figure 4. What a suitable threshold and a fresh second look each add, without and with memory. The 95% intervals are smaller than the markers. In a firm that remembers, the second look loses more of its value than the threshold does.*

**A sensible prior view protects about as well as a threshold.** The same runs include the learner of section 3.5, a head office with memory and a prior view of untried options, without a threshold. At noise 0.10 it gains 6.3 [6.2] points over one look without memory. Memory alone gains 4.1, and memory with a suitable threshold 6.5 [6.4]. At noise 0.15 it gains 8.9 [8.8], against 3.4 [3.3] and 8.4 [8.3]. Only at noise 0.05 is it clearly behind the threshold, with 0.6 against 1.3 points. The case for a threshold in a firm that remembers is therefore a case for firms without such a view. The prior view used here is a very good one, however, because this learner knows the true average and spread of its landscape and its true noise.

**A threshold adds nothing to a learner that is right about its options and its noise.** Further runs with seeds of their own gave the learner a threshold as well, with the best value chosen as before. That value was zero in every case, at noise 0.05, 0.10 and 0.15. A prior view and a threshold are thus two ways to get the same caution. A learner that takes its noise to be half as large as it is trusts its looks more, and a threshold then helps again: by 0.4 [0.3] points at noise 0.10 and by 0.7 [0.8] at 0.15.

**A view that is too gloomy costs, and one that is too hopeful helps.** Two more learners had a wrong idea of the average option, too low or too high by one standard deviation of performance on the landscape. At noise 0.10 the gloomy learner loses 1.2 [1.1] points against the learner with the right view. It is then 1.4 [1.3] points behind memory with a suitable threshold. The hopeful learner does better than the one with the right view, by 0.9 points, and also at noise 0.05 (0.5 points) and 0.15 (1.0 points).

This result is a surprise, since the author had predicted that the two wrong views would cost about the same. The reason was not tested. One possibility is that the right average is that of the whole landscape. A firm that has improved for some time mostly looks at options close to a good configuration, and these tend to be better than the average option. The result points the same way as Albert (2025), where firms that underestimate their noise, and are therefore less cautious, do best in complex settings. It agrees only in part with Baumann and Martignoni (2011). They too find a slight bias in favor of change best, but only when judgment is exact.

**Early periods differ.** In periods 1 to 20 the second look leads the threshold without memory, by 0.6 [0.5] points at noise 0.10 and 1.2 [1.3] at 0.15. With memory the two are within 0.2 points at 0.10, and the threshold leads by 0.7 [0.6] at 0.15.

One caution: without memory each of the two looks must pass, and with memory the two are averaged. The second look thus changes in two ways, and the runs cannot separate them.

### 5.3 Head office or units

The comparison covers 640 conditions: all values of *K*, ρ and *A* in Table 2, four levels of noise and both structures. Head office and units may each check twice, and the better version of each side counts.

**Links between units decide the direction, with or without a threshold.** With suitable thresholds head office beats the units alone in 352 of the 384 conditions with several links to other units, and the units win 23. When the units' problems are separate, the units win 191 [190] of 192 conditions and head office none. With exactly one link the result is mixed: the units win 37 [35] of 64 and head office 24 [26]. The pattern as such is known for judgment without error (Siggelkow and Rivkin, 2005).

**Thresholds help the units more.** If any gain is enough, head office wins 375 of the 384 conditions with several links instead of 352, and 33 of the 64 with one link instead of 24 [26]. A rule fixed in advance asked for more than 95% of the conditions with several links. With thresholds the share is 92%, so the finding fails that rule although its direction stays. The units' 23 wins come where they see their own results more clearly than head office does. Where they see no more clearly (ρ = 1), head office wins all 96 conditions with several links.

**With the same number of looks, "units propose, head office picks" seldom comes first.** In the 640 conditions above the arrangements do not use the same number of looks. A further test therefore gave each of them at most 12 looks per period. Head office alone studies twelve options, or eleven and checks its pick. Each unit alone studies four options, or three and checks its pick. When units propose, either each unit studies three options and head office looks at three combinations, or each unit studies two and head office looks at six. The better of the two versions and all thresholds were chosen on other landscapes. The 160 conditions cover all values of *K*, ρ and noise in Table 2, and both structures.

Head office alone comes first in 108 [109] of the 160 conditions, units alone in 38 [37], and units that propose in 14 (Figure 5). With several links to other units, head office is first in 94 of 96. With one link it is first in 12 of 16. When problems are separate, units alone are first in 37 [36] of 48, and units that propose in 9.

![Figure 5](figures/paper/fig5_who_searches.png)

*Figure 5. Head office alone, units alone, and units that propose while head office picks, with the same limit of looks per period for each. Each has suitable thresholds. Left and middle, at most 12 looks: how often each comes first, and the average distance to the best of the three. Right: how often each comes first in all 160 conditions with at most 6, 9 and 12 looks. Head office alone does best when decisions have links to other units, and units alone when their problems are separate. Fewer looks for everyone do not change the order.*

**The order is the same with fewer looks for everyone.** Twelve looks let head office study every single change, which is the best case for it. The test was therefore repeated on other landscapes with at most 9 and at most 6 looks for each arrangement. With 9 looks head office alone studies nine options and each unit alone three, or one fewer and a second look. When units propose, each unit studies two options and head office looks at three combinations, or each unit studies one and head office looks at six. With 6 looks head office alone studies six options and each unit alone two, again with the choice of a second look. For units that propose only one version is left: one option per unit and three combinations.

Head office alone comes first in 114 [115] of the 160 conditions with 9 looks and in 121 with 6. Units alone come first in 40 [39] and 38, and units that propose in 6 and 1 (Figure 5, right). With several links to other units, head office is first in 94 of 96 conditions with 9 looks and in all 96 with 6. When problems are separate, units alone are first in 39 [38] and 36 of 48. So scarce attention does not favor units that propose, although the author had expected it for 6 looks (Table 6). They fall further behind. In the conditions with several links they are 2.0 points behind the best arrangement with 12 looks, 2.2 with 9 and 2.7 with 6.

**Without a common limit the same arrangement came first most often.** That was the reason for the test. In the 640 conditions "units propose" has the highest average in 286 [290], against 138 [140] without thresholds. It leads the best other design by at least half a point in 202 conditions and trails it by as much in 205. But it may use up to 19 looks per period. Counted in runs without thresholds, with ρ = 1 and full attention for head office, it used 15.5 looks per period at noise 0.05 and 17.2 at 0.10. Head office alone never used more than 12, and units with a second look used 14.2 and 14.6.

Most of these first places come from conditions in which head office can study little. With two looks for head office, "units propose" comes first in 110 of 160 conditions, although it may then use 14 looks in total. A fair comparison keeps the looks of head office alone the same and takes away the extra looks of the others. With twelve looks for head office, "units propose" comes first in 28 [26] of 160 conditions without the common limit and in 14 with it. With six looks it comes first in 57 [59] without it and in 1 with it. The large earlier count is therefore no sign of an advantage at the same effort.

**The limits were not used up.** On average head office alone really used 11.9, 8.8 and 5.7 looks per period under the limits of 12, 9 and 6. Units alone used 10.5, 7.6 and 5.0, and units that propose 10.2, 7.1 and 3.7. A unit that finds nothing to propose saves looks, and the rules of this arrangement do not let anyone spend them elsewhere. Part of its distance to the best with 6 looks may come from this. A version that uses up its looks was not tested.

**How much of screening's benefit could a threshold give?** This calculation was not planned. It was made afterwards from the saved averages, without intervals, and is exploratory. It starts from units alone with one look and no threshold, at noise 0.10 and with several links to other units. Letting head office pick among their proposals adds 13.5 points. A suitable threshold for the units alone adds 9.9 points, about 73% as much. Both together add 16.4 [16.3] points. A threshold thus gives a large part of what screening gives, but head office still adds 6.4 points on top. It sees effects across units that no unit sees, however strict the unit is. These runs had no common limit on looks, so part of what screening adds here may come from the additional looks. It does not all come from them. With at most 12 looks for each and suitable thresholds, units that propose are 2.0 points behind the best arrangement in the conditions with several links, and units alone 6.9 [7.0] (Figure 5).

### 5.4 The manager or the AI

**An AI trained on the firm's own noisy data was never the best one to decide.** Letting it decide, alone or with a manager who can only block large losses, was the best of ten designs in none of the 800 settings, with or without thresholds. With suitable thresholds the better of the two designs was 11.6 points behind the best design on average. This result depends on the quality of the AI, which section 6.3 varies.

**Advice or a joint decision? Noise decides.** When both designs let the manager check twice, advice leads while the manager sees fairly clearly: by 1.2 points (1.1 to 1.3) at noise up to 0.04, with thresholds or without. Between 0.04 and 0.06 it leads by 0.8 points (0.7 to 1.0) without thresholds and by 0.9 with them. When the manager's noise is above 0.10, the joint decision leads by 0.9 points (0.8 to 1.0), if any gain is enough.

![Figure 6](figures/paper/fig6_joint_decision.png)

*Figure 6. Lead of the joint decision over advice, by the noise in the manager's data. All 800 settings. Both let the manager check twice. Bars are 95% intervals over settings, and in the gray band a lead is too close to call. With very noisy data the joint decision leads clearly without a threshold, and barely with one.*

**Much of the joint decision's lead disappears when both designs use a suitable threshold.** At noise above 0.10 the lead falls from 0.91 to 0.35 points (0.29 to 0.41), which is too close to call (Figure 6). If nobody checks twice, it falls from 1.8 to 0.5 points. With the simple threshold and a second look the difference is below 0.1 points. A direct comparison points the same way. A joint decision without a threshold is behind advice with a suitable one, by 0.3 points (0.2 to 0.4). This suggests that part of what the joint decision did was to make the firm harder to convince.

The AI's view is still worth something. With suitable thresholds and a second look on both sides, the joint decision beats a manager without any AI by 2.6 points (2.3 to 2.9) at noise above 0.10.

**The best design often changes with the threshold.** With suitable thresholds the best of the ten designs is another one in 462 [458] of the 800 settings. In 268 [263] the former best is then at least half a point behind. Between the two seeds, without thresholds, only 75 change. Designs in which someone checks twice are best in 83 [82] settings instead of 450 [444].

**With suitable thresholds a list of options from the AI comes first as often as advice.** "AI lists options" is best in 286 [291] of the 800 settings, and advice with a single look in 287 [283]. Without thresholds the list was best in only 22 [21], and advice in 189 [193]. This suggests that once managers are strict enough, a steady list of options is often worth as much as advice. On average advice is still a little better: it is 0.6 points behind the best design of a setting, and the list 1.0 points.

**The 600 added settings are the real test.** The results of the first 200 settings with thresholds were known when the author made the predictions for the others. In the 600 others alone, the joint decision's lead falls from 0.8 to 0.3 points, the best design changes in 340 [333], and an AI that decides is again never first.

### 5.5 Who supplies the options

This experiment used no thresholds and no second looks. Noise, attention, the AI's data and turbulence got worse together, from good conditions to hard ones. A manager who may only approve or reject the AI's single proposal did badly when decisions were linked. The reason lies in the supply of options. The AI stays silent when it rates nothing above the current configuration. At *K* = 4 this happened in 40% of the periods in good conditions and in 71% in the hardest ones, and the firm then stood still.

If the AI instead always lists its best options, also those it doubts, performance rises by 1.7 to 2.9 points at *K* = 4 and by 1.3 to 3.5 points at *K* = 6, compared with a list that stops. In mixed conditions, whether the manager adds own ideas then matters little. Advice, which includes them, leads the better list by 0.4 points at *K* = 6 and trails it by 0.3 at *K* = 4. With an AI that proposes only what it expects to be a gain, search can stop. This is related to a known mechanism: a head office that receives too few proposals can lock a firm in early (Rivkin and Siggelkow, 2003).

### 5.6 What was expected and what was found

Table 5 lists every proposition and Table 6 the numbered predictions that this paper uses. Ten others, all supported, are in the technical report: C1, C2, S1 to S3, L1 to L4 and W1. Four of the seven propositions were not supported. Eight of the fourteen predictions that the author made without a prototype also failed (the lower part of Table 6). Some propositions were tested in earlier experiments with settings of their own, which the technical report describes: P1 with judgment free of error, and P3 with a shock that changes four decisions at once.

**Table 5. Propositions**

| | Proposition | Verdict |
|---|---|---|
| P1 | As links increase, units alone lose more against head office (known result, a check of the model) | Reproduced |
| P2 | How do difficult conditions shift the balance between head office and units? (a question) | It depends on links, on how clearly units see, and on head office's attention |
| P3 | Units coordinated every fourth period recover best after a shock | **Not supported.** They did in 8 [5] of 96 conditions |
| P4 | An AI that decides, with a manager who can block, has the highest peak in stable, data-rich settings (a) and falls fastest under change (b) | **Not supported**, both parts. Best in none of six settings |
| P5 | A manager who approves the AI's proposals gives the best protection against bad outcomes | **Not supported.** Behind the best design at every *K* |
| P6 | Advice gives the best average over mixed conditions | **Supported by small margins:** 0.1 points at *K* = 4 and 0.2 at *K* = 6. At *K* = 2 the joint decision leads by 0.8 |
| P7 | The value of combining manager and AI rises and then falls as conditions get worse | **Not supported.** Seen only at *K* = 4 |

**Table 6. Numbered predictions**

| | Prediction, in short | Prototype seen | Verdict |
|---|---|---|---|
| C3 | In the worst conditions AI advice is worse than a random suggestion | yes | **Fails** after the correction of the AI |
| U1 to U6, D1 | Who searches better by links, clarity and attention; a little noise helps head office; delay changes no leader; coordination helps after a shock | yes | Supported |
| V1 to V6 | A second look pays at noise 0.10, costs at 0.02, and loses most of its value at *r* = 0.8 | yes | Supported |
| X1 to X4 | A threshold gains at least 2 points, at least 60% of a fresh second look and at least 1 point more than a repeated one; a fresh second look adds to it | yes | Supported |
| Y1, Y2 | With memory a threshold gains at least 2 points at noise 0.15, and at 0.10 less than without memory | yes | Supported |
| A1 | With thresholds, an AI that decides comes first in at least one of the 600 added settings | **no** | **Fails.** In none |
| A2, A3 | With thresholds, the joint decision's lead over advice stays below half a point when data are very noisy; the best design changes in more than half of the 600 settings | **no** | Supported |
| B1a | A firm that learns from disappointment gets over 80% of the suitable threshold's gain | **no** | **Fails.** 69% [71%] |
| B1b, B1c | A firm that tests its own data gets over 80% of that gain; one that learns from disappointment does not beat a fresh second look | **no** | Supported |
| B1d | With nearly clean data neither firm loses more than half a point | **no** | **Fails.** They lose 0.7 to 0.9 points |
| B2a, B2b | At 12 looks each, "units propose, head office picks" comes first most often, over all conditions (a) and with several links between units (b) | **no** | **Both fail.** In 14 of 160 and 2 of 96. Head office alone comes first most often |
| B3a | A suitable threshold adds less than half a point to a learner that knows its noise | **no** | Supported |
| B3b | A prior view that is too hopeful and one that is too gloomy cost about the same | **no** | **Fails.** The gloomy view costs 1.2 [1.1] points, the hopeful one gains 0.9 |
| E1 | At 9 looks each, head office alone comes first most often over all conditions | **no** | Supported |
| E2, E3 | At 6 looks each, "units propose, head office picks" comes first most often, over all conditions (E2) and with several links between units (E3) | **no** | **Both fail.** In 1 of 160 and none of 96. Head office alone comes first most often |

*B1 and B3 are judged at noise 0.10, except B1d (0.02). B2 and E1 to E3 cover all four levels of noise. A1 to A3 are judged on the 600 added settings.*

Some of the failures share a theme. P4, P5, P7 and A1 expected more from arrangements led by the AI than they gave. Such arrangements depend on an AI that goes out of date when conditions change. B2a, B2b, E2 and E3 expected more from units that propose than they gave at equal effort.

## 6. Do the results hold?

### 6.1 A published model

The setting of Knudsen and Levinthal (2007) was written again from the text of their paper, without code from the main model. There, one random change is proposed per period, and it is accepted with a probability that rises with its true gain. A parameter alpha says how good the judge is. A *hierarchy* needs six approvals, a *polyarchy* one of six.

**Table 7. Performance in period 250, here and in the published figure**

| alpha | One judge: here / paper | Hierarchy: here / paper | Polyarchy: here / paper | Two looks minus one, same effort |
|---|---|---|---|---|
| 1 | 0.630 / 0.64 | 0.814 / 0.78 | 0.530 / 0.54 | +0.097 |
| 3 | 0.890 / 0.89 | 0.881 / 0.82 | 0.778 / 0.82 | +0.027 |
| 10 | 0.930 / 0.88 | 0.896 / 0.83 | 0.934 / 0.89 | −0.011 |
| perfect | 0.896 / 0.83 | 0.899 / 0.83 | 0.899 / 0.83 | +0.001 |

*Paper values are read by eye from Figure 8 of that paper. 100 landscapes with 100 firms each.*

The pattern is repeated (Table 7). Strict checking helps poor judges and hurts good ones, and a second look that uses up the next period behaves in the same way. The levels are not repeated. Over all values of alpha they differ from the published figure by 0.04 on average and by up to 0.07. The reason is not known, so this is not an exact replication.

### 6.2 Other settings

Two results were run again with one thing changed at a time: 200 periods, no turbulence, much more turbulence, errors with heavy tails, and 15 decisions. The first result is that a second look pays, and pays less when it repeats the first error. The second is that head office does better with several links between units, and units do better with none. The direction held in 675 of the 688 comparisons under changed settings, both seeds counted. All clear reversals were one and the same case, which the original settings show as well. When problems are separate, data are very noisy, and head office can study everything twice, head office is ahead of the units. These runs used no thresholds.

### 6.3 How accurate must an AI be?

The finding that an AI should not decide cannot hold for every AI. So the learning AI was replaced by one whose error can be set. It never goes out of date, and its errors are independent of each other. An arrangement in which this AI decides came first only if the error was 0.02 or less, and then by less than 0.1 points. The learning AI has errors of 0.04 to 0.08 on the same scale.

A learning AI with much better data, a richer regression (all groups of three decisions as well) and more frequent training was also tried. It came first in 5 of 18 settings, all with *K* = 2, by less than 0.1 points. With *K* of 4 and 6 it was 1.0 to 7.1 points behind, over both seeds. In this model a very accurate AI may hold the final decision, but little is gained by it: designs in which a manager judges the proposals of such an AI do nearly as well. These runs used no thresholds.

### 6.4 An independent version

A second version of the core model was written from the written description alone, with its own random numbers. In all twelve conditions compared, the two versions agree. The largest difference is 0.14 points. The check covers head office, units, manager alone and advice, without thresholds and memory. It is not blind: the same AI tool wrote it after reading the first code.

### 6.5 Eight country profiles

The project also built eight illustrative firm profiles. Public indicators for eight African countries set the noise, the attention, the AI's data, the cost of a change and the turbulence. The step from an indicator to a parameter is a choice, not an estimate. The profiles are used here only as an example of how much results depend on the way firms decide.

Eight profiles at three values of *K* give 24 results. When every design received its own suitable threshold instead of none, the best of the ten designs changed in 13 of the 24 with a fresh second look, and in 16 when the second look mostly repeated the first error. Without thresholds, only 1 of the 24 differed between two seeds. The results also move when the step from indicators to parameters is redrawn. Without thresholds, 6 of 24 were stable over 100 such draws.

It would therefore be wrong to name a best design for any of these countries. The general lesson is about method. A ranking of designs that assumes that any gain is enough may say more about that assumption than about the designs.

## 7. Discussion

**Checks and thresholds.** An extra check does two things: it brings information, and it makes acceptance stricter. The results suggest that a check should be compared with a stricter threshold before its information gets the credit. In this model a suitable threshold alone gives most of the benefit of a fresh second look, and it removes most of the lead of a joint decision with an AI. This agrees with Csaszar (2013), for whom a threshold copies some but not all effects of a structure with more approvals, and with Sah and Stiglitz (1986), for whom a second approval can lose its value when people set their own thresholds. The present study adds the size of the effect in one setting. It also shows where the copy ends. A fresh second look keeps an advantage, and a head office that sees links between units adds something that no strict unit can replace.

The two protections make different demands. A threshold needs knowledge of the noise. A second look needs attention, and it needs to be fresh. The tests of section 5.1 show that the first demand can be met in part from inside: a few looks at something whose value is known were enough for most of the threshold's gain. A firm without any idea of its noise is still better protected in this model by a second look, as long as that look does not repeat the first error. Repeated guesses suggest that this is hard, at least for questions of general knowledge (Vul and Pashler, 2008; Herzog and Hertwig, 2009).

**The closest study.** Albert (2025) is the closest to this one, and the two seem to disagree. When firms do not learn, both find that a threshold set as a multiple of the noise pays in the longer run and that a lower one suits the early periods better. When firms learn, Albert finds that underestimating the noise is best in complex settings, which sounds like a call for a *looser* rule. Here a threshold still pays for a head office that remembers but has no prior view.

Both can hold, for three reasons. First, Albert's firms also see their own current performance with noise, so staying is uncertain too, and they sample three options per period. Here current performance is known exactly, which favors caution (Rasmusen, 1992). Second, Albert's firms start from a prior view. This is itself a form of caution, because it pulls every rating toward the average. In the present model, too, a threshold added nothing to a firm with a right prior view (section 5.2). When such a firm could misjudge its noise, underestimation of the noise was often best here too, and it was not slight. At noise 0.05 the best firm assumed a quarter of the true noise in 8 [7] of 12 cases and half of it in the other 4 [5]. At 0.10 it assumed a quarter in 2 cases, half in 6 [8] and the true noise in 4 [2]. At 0.15 the true noise was best in 7 cases and half of it in 5. Overestimation was never best. Third, a firm that corrects its errors quickly can afford more of them. This is Albert's own explanation. He adds that a bias toward action suits changes that are cheap to reverse. In sections 5.1 to 5.3 a change costs nothing, so the setting does not favor the threshold in this respect. In both models the right degree of caution depends on what else already protects the firm: memory, a prior view, or the chance to correct an error.

**Who should search.** The role of links between units is known, and it survives noise, limited attention and thresholds. An apparent disagreement with the literature mostly disappears at equal effort. In Siggelkow and Rivkin (2005), who hold the number of evaluations equal, firms in which units propose and head office picks do poorly when conditions change and decisions are complex. Without a common limit on looks, this arrangement came first most often here. With the same limit for everyone it comes first in only 2 of the 96 conditions with several links, both at 12 and at 9 looks, and in none at 6. On average it is then 2.0 to 2.7 points behind the best arrangement there. This agrees with their result, although judgment is free of error in their study and noisy here.

Thorough search inside the units can also hurt, because they screen out options that would have helped the whole firm (Siggelkow and Rivkin, 2006). The units here study only single changes, so that harm could hardly appear.

**Who holds the final say.** The results favor people, but only for an AI like the one modeled. Berger and colleagues (2026) find that the AI alone was more accurate than a combination in six data sets. In those data the AI judges single cases. Here it learns from a firm's own noisy records and goes out of date, which may explain the difference. Both results fit the view that the decision should go to whoever judges better.

The model leaves out another reason to let people decide. In the theory of Athey, Bryan and Gans (2020), a person who holds the decision has more reason to learn about the options, and a better AI can lower that effort. It can then pay to leave the decision with a person whose choice is less accurate, unless the person's goals differ too much from the firm's. Here effort is fixed: the manager takes the same number of looks whoever decides. So the model can neither support nor reject this argument. It may understate what is lost when an AI decides, and it says nothing about managers who stop looking once an AI advises them.

**What the results do not show.** They do not show that second looks or joint decisions are only a form of strictness. They do not show that real firms accept changes too easily, or that managers should be stricter. The findings on units and on AI were obtained for firms without memory. The shares reported here, such as 75% to 93% over both seeds, belong to this model and its settings. They are not estimates of what a second look is worth in practice.

## 8. Limits and open questions

- **A simple world.** Firms have twelve decisions, 60 periods and one goal. People do not learn (except in the memory runs), hide information, bargain or tire. A second look costs one look and nothing else. Costs of head office staff or of the AI are not counted.
- **A known noise level.** The suitable threshold assumes that a firm knows its noise and the best multiple of it. Section 5.1 shows what a wrong idea of the noise costs. The two firms that find their own threshold were tested for head office without memory only.
- **One kind of AI.** The AI is a regression on pairs of decisions. Apart from the richer regression of section 6.3, no other learner was tried.
- **Random links in the AI results.** All human-AI results reported here come from random structures. One earlier check on one seed used block structures, without thresholds or second looks. It gave the same verdicts on P4 to P6 and no clear one on P7.
- **Memory without forgetting.** The remembering head office gives old looks the same weight as new ones. Levinthal and Schliesmann (2025) warn that such firms stop reacting to change. A firm that forgets was not tested.
- **Many comparisons.** The tables cover thousands of conditions, and no correction was made for that. The main guard is the second seed.
- **Predictions after prototypes,** as described in section 4. Only the last fourteen were made without one.

The most useful next step is measurement in real organizations. For each finding some quantity decides whether it could matter (Table 8).

**Table 8. What to measure in real organizations**

| Finding | What would have to be measured |
|---|---|
| Threshold against second look | *Noise:* the spread between forecast and realized effects of past changes. *Freshness:* the correlation between errors of a first and a second evaluation of the same proposal by the same person |
| The role of memory | Whether evaluators look up earlier evaluations of the same option, and how much weight they give them |
| Head office or units | How often a change in one unit alters results in another, and whether units forecast their own results better than head office does |
| Who decides, manager or AI | The errors of both on the same decisions, before and after conditions change, and the effort managers make with and without the right to decide |
| Joint decision or advice | The seen gain at which each arrangement approves a change. If the joint decision approves less, its threshold should be made equal before the results are compared |

Two questions remain for the model. Do the results on units and on AI hold when everyone remembers? And why does a prior view that is too hopeful do better than the right one?

## Data and code

Code, experiment plans, tables and a technical report with all results are in the project repository, https://github.com/Peterr-AD/african-firm-adaptation-lab. A website, https://peterr-ad.github.io/african-firm-adaptation-lab/, explains the findings in plain words and links to a dashboard with the detailed results. The figures and numbers of this paper are rebuilt from the saved tables by script.

## Statement on the use of AI tools

The code, the experiment plans, the simulation runs, the analysis, the literature notes and the drafts of this text were produced with Claude (Anthropic) under the author's direction. The results were checked in four ways: automatic tests of the code, a repeat of the main results with new random numbers, a second version of the core model written separately (also with Claude), and an automatic comparison of the numbers in the text with the saved tables. The cited papers were read with the same tool, in full or in the parts that are used, but Kauffman and Weinberger (1989) and Levitan and Kauffman (1995) only in the abstract, and the references were checked against Crossref, arXiv or the printed pages.

The author chose the topic and set the direction of the research, from its starting point in the uneven institutions around African firms to its present question. He went through the texts and their references, and checked that the claims do not go beyond the results and that sources are cited properly. He also decided that the runs should be done in full and not shortened to save time, and he wrote the predictions for the last fourteen tests before they were run; six held and eight failed. Claude was used for most of the technical work, above all for writing and editing the code.

## References

- Albert, D. (2025). Rapid learning and adaptive search in complex environments: How underestimating noise in performance feedback can leverage and resolve errors of commission. *Strategy Science* 10(4), 316-337. doi 10.1287/stsc.2024.0246
- Athey, S. C., Bryan, K. A., and Gans, J. S. (2020). The allocation of decision authority to human and artificial intelligence. *AEA Papers and Proceedings* 110, 80-84. doi 10.1257/pandp.20201034. Read in the working paper version of 10 January 2020 (SSRN 3517287)
- Azevedo, E. M., Deng, A., Montiel Olea, J. L., Rao, J., and Weyl, E. G. (2020). A/B testing with fat tails. *Journal of Political Economy* 128(12), 4614-4672. doi 10.1086/710607
- Baumann, O., and Martignoni, D. (2011). Evaluating the new: The contingent value of a pro-innovation bias. *Schmalenbach Business Review* 63(4), 393-415. doi 10.1007/BF03396826
- Berger, J., Analytis, P. P., Andersen, F., Lorenzen, K. P., Satopää, V., and Kurvers, R. H. J. M. (2026). The hybrid confirmation tree: A robust strategy for hybrid intelligence. arXiv 2602.02375
- Choudhary, V., Marchetti, A., Shrestha, Y. R., and Puranam, P. (2025). Human-AI ensembles: When can they work? *Journal of Management* 51(2), 536-569. doi 10.1177/01492063231194968
- Christensen, M., and Knudsen, T. (2010). Design of decision-making organizations. *Management Science* 56(1), 71-89. doi 10.1287/mnsc.1090.1096
- Csaszar, F. A. (2012). Organizational structure as a determinant of performance: Evidence from mutual funds. *Strategic Management Journal* 33(6), 611-632. doi 10.1002/smj.1969
- Csaszar, F. A. (2013). An efficient frontier in organization design: Organizational structure as a determinant of exploration and exploitation. *Organization Science* 24(4), 1083-1101. doi 10.1287/orsc.1120.0784
- Csaszar, F. A., and Eggers, J. P. (2013). Organizational decision making: An information aggregation view. *Management Science* 59(10), 2257-2277. doi 10.1287/mnsc.1120.1698
- Herzog, S. M., and Hertwig, R. (2009). The wisdom of many in one mind: Improving individual judgments with dialectical bootstrapping. *Psychological Science* 20(2), 231-237. doi 10.1111/j.1467-9280.2009.02271.x
- Karim, A., and Keon, M. (2026). Explore or confirm? LLM agents misallocate measurements under noise. arXiv 2610.25111
- Kauffman, S. A., and Weinberger, E. D. (1989). The NK model of rugged fitness landscapes and its application to maturation of the immune response. *Journal of Theoretical Biology* 141(2), 211-245. doi 10.1016/S0022-5193(89)80019-0
- Knudsen, T., and Levinthal, D. A. (2007). Two faces of search: Alternative generation and alternative evaluation. *Organization Science* 18(1), 39-54. doi 10.1287/orsc.1060.0216
- Levinthal, D. A. (1997). Adaptation on rugged landscapes. *Management Science* 43(7), 934-950. doi 10.1287/mnsc.43.7.934
- Levinthal, D. A., and Schliesmann, D. (2025). Cautious exploitation: Learning and search in problems of evaluation and discovery. *Organization Science* 36(2), 903-917. doi 10.1287/orsc.2023.17538
- Levitan, B., and Kauffman, S. (1995). Adaptive walks with noisy fitness measurements. *Molecular Diversity* 1(1), 53-68. doi 10.1007/BF01715809
- Rasmusen, E. (1992). Managerial conservatism and rational information acquisition. *Journal of Economics & Management Strategy* 1(1), 175-201. doi 10.1111/j.1430-9134.1992.00175.x
- Rivkin, J. W., and Siggelkow, N. (2003). Balancing search and stability: Interdependencies among elements of organizational design. *Management Science* 49(3), 290-311. doi 10.1287/mnsc.49.3.290.12740
- Sah, R. K., and Stiglitz, J. E. (1986). The architecture of economic systems: Hierarchies and polyarchies. *American Economic Review* 76(4), 716-727
- Siggelkow, N., and Levinthal, D. A. (2003). Temporarily divide to conquer: Centralized, decentralized, and reintegrated organizational approaches to exploration and adaptation. *Organization Science* 14(6), 650-669. doi 10.1287/orsc.14.6.650.24840
- Siggelkow, N., and Rivkin, J. W. (2005). Speed and search: Designing organizations for turbulence and complexity. *Organization Science* 16(2), 101-122. doi 10.1287/orsc.1050.0116
- Siggelkow, N., and Rivkin, J. W. (2006). When exploration backfires: Unintended consequences of multilevel organizational search. *Academy of Management Journal* 49(4), 779-795. doi 10.5465/amj.2006.22083053
- Smith, J. E., and Winkler, R. L. (2006). The optimizer's curse: Skepticism and postdecision surprise in decision analysis. *Management Science* 52(3), 311-322. doi 10.1287/mnsc.1050.0451
- Sudijono, T., Ejdemyr, S., Lal, A., and Tingley, M. (2024). Optimizing returns from experimentation programs. arXiv 2412.05508
- Vaccaro, M., Almaatouq, A., and Malone, T. (2024). When combinations of humans and AI are useful: A systematic review and meta-analysis. *Nature Human Behaviour* 8(12), 2293-2303. doi 10.1038/s41562-024-02024-1
- Vul, E., and Pashler, H. (2008). Measuring the crowd within: Probabilistic representations within individuals. *Psychological Science* 19(7), 645-647. doi 10.1111/j.1467-9280.2008.02136.x
