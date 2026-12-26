# African Firm Adaptation Lab

**How much evidence should a firm ask for before it changes something? And who should judge it: head
office, its units, a manager or an AI?**

![A city of 4,096 towers, one for each way to run a simulated company](site/preview.png)

- **The website** explains the findings in plain words, with a small game and a simulation that runs in
  the browser: <!-- address of the website -->[Open the website](https://peterr-ad.github.io/african-firm-adaptation-lab/)<!-- end -->
- **The dashboard** has every design,
  setting and table: <!-- address of the dashboard -->[Open the full research dashboard](https://african-firm-adaptation-lab.streamlit.app/)<!-- end -->.
  It sleeps when nobody visits, so it may need a minute to start.
- **Read:** the [paper](reports/paper.pdf) · the [two-page summary](reports/summary.pdf) ·
  the [technical report](reports/technical_report.md) with every result

This is a simulation study in organization design. Simulated firms search for better combinations of
twelve linked decisions. Their data are noisy, their attention is limited, and conditions change. Nothing
here was measured in real firms.

## Four findings

1. With noisy data, a firm does better if it asks for a clearly bigger gain before changing anything. If
   it knows its noise and the best multiple of it, this rule gives 75% to 93% of a fresh second look's
   benefit. A firm that first has to measure its noise gets about 71% on average.
2. When decisions have several links to other units, head office usually beats units working alone (352
   of 384 conditions). When problems are separate, the units win (191 of 192). If everyone has the same
   6, 9 or 12 looks, "units propose, head office picks" seldom comes first (1, 6 and 14 of 160).
3. An AI that learns from the firm's own noisy data was never the best one to hold the final say, in 800
   simulated settings, with or without thresholds. A much more accurate AI could be, but only by less
   than 0.1 points.
4. Advice from the AI works better while the manager sees clearly. With very noisy data a joint decision
   leads, but most of that lead goes away (0.9 to 0.35 points) when both sides ask for a gain that suits
   their noise.

A *look* is one noisy evaluation of one option. One *point* is 1% of the best possible performance. The
percentages in finding 1 are for a noise of 0.10, a little more than the usual spread between random
options. The range covers twelve cases, each run with two sets of random numbers.

## How the project was done, in steps

1. **The question and the model.** A firm makes twelve decisions that depend on each other. It changes
   them step by step and sees each result only with an error. Seven propositions were written down before
   any code ([the text](reports/model_design_and_propositions.md)).
2. **The country data and the index.** Public indicators for eight African countries (power, finance,
   digital access, friction, turbulence) were turned into an index. It inspires eight illustrative firm
   profiles, not estimates for any country ([data](data/README.md)).
3. **Who should search.** Head office, units working alone, and mixed designs were compared, with clear
   and with noisy data, and after shocks.
4. **Human or AI.** A manager with limited attention and an AI that learns from the firm's own noisy data
   share the work in different ways: advice, a joint decision, a veto, or the AI decides.
5. **Why a second look helps, and what a threshold does.** Checking twice helped when data were noisy. But
   checking twice also makes a firm harder to convince. So every design was run again with a *threshold*:
   change only if the gain you see is clearly larger than the noise. For head office, this rule alone gave
   most of the benefit.
6. **Objections and other settings.** What if the firm does not know its noise, remembers earlier looks,
   or everyone has the same number of looks? What if the settings change? Some claims became weaker, and
   the text says so ([corrections](reports/technical_report.md), section 10).
7. **Two comparisons.** A second version of the model was written separately, and a published
   model was rebuilt, to see whether the results agree.
8. **Website and dashboard.** Both take their numbers from the saved tables. The website runs the same
   model in the browser, and tests compare it with the Python code.

![The first page of the dashboard: four findings, each with a chart](reports/figures/dashboard/readme_overview.png)

## What was already known

Most of the general ideas are not new: noisy evidence calls for a stricter rule (Rasmusen, 1992; Sah and
Stiglitz, 1986; Albert, 2025), checking helps poor judges and hurts good ones (Knudsen and Levinthal,
2007), and units do well when their problems are separate (Siggelkow and Rivkin, 2005). This project adds
a comparison of these protections inside one model. The
[literature check](reports/literature_check.md) also lists published results that disagree.

## What is where

| Folder | What it holds |
|---|---|
| `reports/` | paper, summary, technical report, plan, literature check, and all tables and figures |
| `src/` | the model, the experiments, the prediction tools and the checks |
| `site/` and `app/` | the website and the dashboard |
| `data/` | the country indicators, the index and the training data of the prediction tools |
| `tests/` | the tests, and in `tests/independent/` the second version of the model |
| `notebooks/` | one notebook, on the index |
| `outputs/` | where new runs save their results (empty here) |

## How to run it

Python 3.13.

```bash
pip install -r requirements-lock.txt
python -m src.site.build --serve      # the website, at http://localhost:8000
streamlit run app/streamlit_app.py    # the dashboard, at http://localhost:8501
python -m pytest -q                   # the tests
python -m src.simulation.quick_check  # reruns a few cells of every main experiment
```

[REPRODUCE.md](REPRODUCE.md) gives the command, seeds and running time behind every table and figure.

## About this repository

This repository starts with the finished project. The work was done in a private repository, where each
plan was stored before its runs. The identifier of its last version is
`a88bfd5122f9af4fbc6470dc1452270f3017f440`. If that history is shown, it can be compared with this
identifier.

## How it was checked

- **Plans first.** Seeds, predictions and decision rules were written down before each experiment
  ([plan and log of deviations](reports/experiment_plan.md)). Their order can be checked only in the private
  history. Most predictions were written after a small trial version, so passing them is weaker evidence
  than it sounds. The last fourteen were written without one. Four of seven propositions were not supported.
- **Repeats.** The main results were run again with new random numbers.
- **A second version** of the core model, written separately, agrees with the first in all 12 conditions
  compared.
- **Published work.** The pattern of Knudsen and Levinthal (2007) is reproduced, but not their exact levels.
- **Numbers in the text** are compared with the saved tables by a test
  (`python -m src.checks.claims_check` writes the list).

## Limits

- The firms are simulated and small, and the AI is one simple model. The results are no advice to real
  firms or governments.
- Asking for the right gain assumes that a firm knows how noisy its data are. A second look does not need
  that, and it stays ahead of a firm that first has to measure its noise.
- Findings 2 to 4 were tested for firms that do not remember earlier looks.
- No best design is named for any country: 13 of 24 results change when firms use a stricter rule.

## How this was made

This project was made with Claude (Anthropic).

- **Done with Claude:** the code, the experiment plans, the simulation runs and their analysis, the notes on
  published papers, and the drafts of all texts, including this page.
- **How the results were checked:** as listed above. The second version of the model was also written with
  Claude, after the first had been read, so it is not a blind replication.

**What I did.** The idea and the direction are mine. My earlier research used applied machine learning,
and I wanted to connect those skills with management research. The unevenness of institutions in Africa
gave me the starting point: how should firms there divide decisions between people and AI? The question
then changed as results came in and as I found related papers. I went through the texts and the
references, and checked for false claims, claims that go too far, and missing citations. I also made sure
that the tests were run in full, not on smaller samples to save time, and I wrote the predictions for the
last fourteen tests before they were run; six held and eight failed. I used Claude for most of the
technical work, above all for writing and editing the code.

## License

MIT, see [LICENSE](LICENSE). The country data and the fonts have their own licenses:
[data/README.md](data/README.md), `assets/fonts/`, `site/fonts/`, `app/static/` and `site/vendor/`. Built by
Peter Adepoju.
