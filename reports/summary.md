# How Much Evidence Before a Change? A Two-Page Summary

**Peter Adepoju**

## The question

A firm that wants to improve must often act on noisy data. Some of the options that look best are only lucky. Firms protect themselves in several ways: they look twice, let head office screen what the units propose, or decide jointly with an AI. Each of these brings new information. Each also does something simpler: it makes the firm harder to convince. A firm can have that second effect without any new information, by asking for a bigger gain before it changes anything. **How much of the benefit of a second look, of screening and of a joint decision can such a rule give on its own?**

## How it was studied

Simulated firms search for better combinations of twelve linked decisions. They see options with an error, can study only a few per period, and face conditions that change. All designs meet the same problems with the same random numbers. The rule is a threshold: change only if the seen gain is larger than a multiple of the noise. The suitable multiple was chosen on one set of problems and tested on others. One *point* is one hundredth of the best possible performance. A *look* is one noisy evaluation of one option.

## Four findings

1. With noisy data, a firm does better if it asks for a clearly bigger gain before changing anything. If it knows its noise and the best multiple of it, this rule gives 75% to 93% of a fresh second look's benefit. A firm that first has to measure its noise gets about 71% on average.
2. When decisions have several links to other units, head office usually beats units working alone (352 of 384 conditions). When problems are separate, the units win (191 of 192). If everyone has the same 6, 9 or 12 looks, "units propose, head office picks" seldom comes first (1, 6 and 14 of 160).
3. An AI that learns from the firm's own noisy data was never the best one to hold the final say, in 800 simulated settings, with or without thresholds. A much more accurate AI could be, but only by less than 0.1 points.
4. Advice from the AI works better while the manager sees clearly. With very noisy data a joint decision leads, but most of that lead goes away (0.9 to 0.35 points) when both sides ask for a gain that suits their noise.

![Figure](figures/paper/fig3_repeated_errors.png)

*Gain of head office over one look without a threshold, at noise 0.10.*

**A closer look at the first finding.** On average a suitable threshold adds 4.1 points at noise 0.10, and a fresh second look 4.9. A second look that mostly repeats the first error adds only 1.0. A fresh second look on top of the threshold still adds 0.4 to 1.4 points over both seeds, so it is more than strictness. These gains assume that the firm knows its noise and the best multiple of it. Two firms that have to find their own threshold gain less at this noise, 71% and 59% of what a fresh second look adds. In a firm that remembers what it saw, the threshold adds 2.4 points and the second look 2.0, which is too close to call. At noise 0.15 the threshold is clearly ahead, with 5.0 against 2.5 points. A firm that also starts from a good prior view of untried options and knows its noise gains nothing from a threshold.

**A closer look at the second.** With at most 12 looks per period for everyone, head office alone comes first in 108 of 160 conditions and units alone in 38. The order is the same with at most 9 looks (114 and 40) and with at most 6 (121 and 38). Without a common limit, units that propose while head office picks came first most often (286 of 640), but could use up to 19 looks. How much of the benefit of screening can a threshold give? A calculation made after the runs suggests: a large part, but not all. With several links between units and noise of 0.10, letting head office pick among the units' proposals adds 13.5 points over units alone. A suitable threshold for the units alone adds 9.9 points. Head office still adds 6.4 points on top of it.

**A closer look at the fourth.** When the manager's data are very noisy, a joint decision with the AI leads advice by 0.9 points if any seen gain is enough. With a suitable threshold for both, the lead is 0.35 points, too close to call. Part of what the joint decision did was to make the firm harder to convince.

## What was known, and what this adds

Most of the general ideas are known. Noisy evidence calls for a stricter threshold (Rasmusen, 1992; Sah and Stiglitz, 1986), also in models of firms that search step by step (Baumann and Martignoni, 2011; Albert, 2025). Checking helps poor judges and hurts good ones (Knudsen and Levinthal, 2007). Units do well when their problems are separate and badly when they are linked (Siggelkow and Rivkin, 2005). This study adds the comparison of these protections in one model. A threshold and a second look are compared with the same attention. Screening is compared both ways, with more looks and with the same number.

Some results point the other way. In six data sets an AI alone was more accurate than a method that combined people and AI (Berger and colleagues, 2026). In Albert (2025), firms that learn do better in complex settings when they underestimate the noise. The paper explains how these results and the present ones can both hold.

## What it does not show

- Nothing here was measured in a real firm. The results are no advice to firms or governments.
- The suitable threshold assumes that a firm knows how noisy its data are. A second look does not need that, and it stays ahead when the firm has to measure its noise.
- Findings 2 to 4 were tested for firms that do not remember earlier looks.
- The AI is one simple model that learns from the firm's own noisy records.
- Most predictions were written after a small trial version had been seen, so a prediction that held is weaker evidence than it looks. The author wrote the last fourteen without one: six held and eight failed. Four of seven propositions were not supported. The paper reports all of them.

## Read more

The paper (`reports/paper.md`) gives the model, all tests and the references. The technical report (`reports/technical_report.md`) is the full record. Code and data: https://github.com/Peterr-AD/african-firm-adaptation-lab. Website: https://peterr-ad.github.io/african-firm-adaptation-lab/

*The code, the plans, the runs and the drafts were produced with Claude (Anthropic) under the author's direction. The paper says how the results were checked.*
