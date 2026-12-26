# How to reproduce the results

Everything here is a simulation. Random numbers come from fixed seeds, so a
rerun gives the same numbers up to the last digits, which can change with the
processor or the library versions. One case is more sensitive: the
robustness runs in which the AI learns from the firm's own history. There a
last digit can decide between two options, and single runs moved by up to 0.2%
between Windows and Linux, processor types or library versions.

## Install

Python 3.13. The exact versions used are in `requirements-lock.txt`:

```bash
pip install -r requirements-lock.txt
```

`requirements.txt` has the same packages with version ranges.
`app/requirements.txt` has only what the dashboard needs. On Windows without
`make`, run the commands behind the `make` targets (see `Makefile`).

## Quick check (a few minutes)

```bash
make quick        # python -m src.simulation.quick_check
```

This reruns one or two cells of every main experiment, from "Who should decide" on, at full size
and refits both prediction tools. It prints the largest difference from the
committed tables and fails if one is above 0.0005. GitHub Actions runs it at
every push, with the test suite.

```bash
make test         # python -m pytest -q
make claims       # python -m src.checks.claims_check
```

`make claims` compares the numbers in the README, the paper, its summary, the
technical report, the propositions file, the website and the dashboard with the
committed tables, and writes the list to `outputs/claims_check.md`.

## Full runs

Times are for 8 parallel processes on a Windows laptop with 16 GB of memory,
rounded. The raw results go to `outputs/`, which is not in the repository. The
second command of a row builds the tables and figures from them. The tables in
`reports/tables/` are in the repository, so the text, the dashboard and the
prediction tools can be checked without any full run.

| Experiment | Commands, in order | Seeds | Time | Tables in `reports/tables/` |
|---|---|---|---|---|
| Baseline and architectures | `python -m src.simulation.run_experiments`, `python -m src.checks.architectures_table` | 2026, 7007 | 6 min | `architectures.csv` |
| Who should decide | `python -m src.simulation.decision_rights_experiments all`, `python -m src.simulation.decision_rights_report` | 8010, 8011 | 8 to 9 h, of which 7 h are 15 robustness runs | `decision_rights.csv` |
| Option supply and country profiles | `python -m src.simulation.supply_and_countries_experiments` with `A`, `A-variants`, `C`, `D` in turn, `python -m src.simulation.supply_and_countries_report` | 9009, 9010 | about 5 h | `option_supply.csv`, `country_profiles.csv`, `country_sensitivity.csv` |
| Who should search | `python -m src.simulation.who_searches_experiments A B C D E A_M1cap E_M1cap`, `python -m src.simulation.who_searches_report` | 9109, 9110 | 30 min | `who_searches.csv` |
| The second look | `python -m src.simulation.second_look_experiments A R E H H_r08`, `python -m src.simulation.second_look_report` | 10109, 10110 | 1 h | `second_look.csv` |
| First prediction tools | `python -m src.simulation.prediction_tools_first_experiments ML1 ML2 tables`, `python -m src.models.prediction_tools_first` (reads the raw runs of the second look for the country check) | 10010 to 10013 | 2.5 h | `prediction_tools_first.csv` |
| Voting with a second look | `python -m src.simulation.joint_second_look_experiments H`, `python -m src.simulation.joint_second_look_analysis` | 11109, 11110 | 50 min | `joint_second_look.csv` |
| Final prediction tools | `python -m src.simulation.prediction_tools_experiments ML1 ML2 tables`, `python -m src.models.prediction_tools` (reads the raw runs of the second look and of voting with a second look) | 11010 to 11013 | 2.5 h | `prediction_tools.csv` |
| Country stability with ten designs | `python -m src.simulation.validation_experiments A`, `python -m src.simulation.validation_analysis A` (compares with the runs of the row on country profiles, so run those first) | 9009 | 3 h | `country_stability.csv` |
| How accurate the AI must be | `python -m src.simulation.validation_experiments B1 BE B2`, `python -m src.simulation.validation_analysis B` | 12009, 12010 | 70 min | `ai_accuracy.csv` |
| Changed settings | `python -m src.simulation.validation_experiments C`, `python -m src.simulation.validation_analysis C` | 12009, 12010 | 20 min | `other_settings.csv` |
| Is it the second look, or being harder to convince? | `python -m src.simulation.thresholds_experiments P1 P2 P3`, `python -m src.simulation.thresholds_analysis` | 12109 (chooses the bar), 12110, 12111 | 2 h 45 min | `thresholds.csv` |
| A wider bar for the units, and the country profiles with a bar | `python -m src.simulation.threshold_checks_experiments W CA CB`, `python -m src.simulation.threshold_checks_analysis` (needs the runs of the row above) | 13109 (chooses the bar), 13110, 13111, 9009; 12109 to 12111 for the units | 6 h, of which 5.5 h are the 100 redraws | `threshold_checks.csv` |
| The other 600 human-AI settings with every bar | `python -m src.simulation.thresholds_experiments P3 --settings 800`, `python -m src.simulation.thresholds_analysis --settings 800` | 12109 (chooses the bar), 12110, 12111 | 5 h 34 min | `all_settings.csv` |
| Three objections: a bar without knowing the noise, the same number of looks, a prior view | `python -m src.simulation.objections_experiments B1 B2 B3`, `python -m src.simulation.objections_analysis` | 14109 (chooses the bar), 14110, 14111 | 25 min | `objections.csv` |
| Equal looks at smaller limits | `python -m src.simulation.equal_looks_experiments E9 E6`, `python -m src.simulation.equal_looks_analysis` (reads `objections.csv` for 12 looks) | 15109 (chooses the bar), 15110, 15111 | 35 min | `equal_looks.csv` |
| A head office that remembers | `python -m src.simulation.threshold_checks_experiments M`, `python -m src.simulation.memory_analysis` | 13209 (chooses the bar), 13210, 13211 | 14 min | `memory.csv` |
| Benchmark against Knudsen and Levinthal (2007) | `python -m src.checks.published_model` | 13009 | 1 min | `published_model.csv` |
| Independent version | `python tests/compare_independent.py` | 912 (own version), 12009 (main code) | 1 min | `independent_check.csv` |

`decision_rights_untuned_ai.csv` holds the first results on who should decide (seeds 8008 and
8009), made before the AI's penalty was tuned. They are kept as a record.

The runs from "Who should search" on save their parts as they go. From "Voting with a
second look" on they continue where they stopped if the same command is given again.

## Figures

| Figure in `reports/figures/` | Made by |
|---|---|
| `level_by_design.png`, `shock_timeline_k6.png`, `temporary_decentralization.png`, `ai_prediction_error.png` | `src.simulation.run_experiments` |
| `decision_rights_map.png`, `one_factor_sweeps.png`, `synergy_by_unevenness.png`, `breadth_information.png` | `src.simulation.decision_rights_report` |
| `who_supplies_the_options.png`, `country_profiles.png` | `src.simulation.supply_and_countries_report` |
| `best_design_map.png`, `gap_against_rho.png`, `shock_under_noise.png` | `src.simulation.who_searches_report` |
| `second_look_by_noise.png`, `second_look_by_r.png` | `src.simulation.second_look_report` |
| `gain_by_bar.png` | `src.simulation.thresholds_analysis` |
| `ml_loss_by_model_v2.png`, `ml_shap_summary_v2.png` | `src.models.prediction_tools` |
| `paper/fig1_*.png` to `paper/fig6_*.png` | `src.visualization.paper_figures` |
| `dashboard/readme_overview.png` | `src.dashboard.pictures`, from the running dashboard |

Five more figures that no text shows go to `outputs/figures/`: `adaptation_by_k.png`,
`country_results.png`, `sensitivity.png`, `ml_loss_by_model.png` and `ml_shap_summary.png`.
The pictures of every dashboard page, light and dark, go to `outputs/pictures/`.

## The paper and its summary

```bash
make paper        # python -m src.visualization.paper_figures, python -m src.visualization.build_pdf
```

The first command draws the six figures of the paper from `reports/tables/`.
The second turns `reports/paper.md` and `reports/summary.md` into PDFs with
Typst, which `pip` installs. No browser and no LaTeX are needed. The fonts are
in `assets/fonts/` (TeX Gyre, free under the GUST Font License, whose text is
beside them), so the pages look the same on every computer. No simulation is
run. `tests/test_paper.py` checks that every sentence of the two files is in its
PDF, and that every cited paper is in the list of checked references in
`reports/literature_check.md`.

## Country data and the index

```bash
make data         # python -m src.data.build_dataset
make index        # python -m src.data.build_index, python -m src.data.calibration
```

`make data` uses the saved copies of the World Bank data in `data/raw/`, so it
gives the same table every time. With `--refresh` it downloads them again, and
values can then differ because the sources are revised.

## Website and dashboard

```bash
python -m src.dashboard.tables        # small tables in app/data/, from reports/tables/
make website                          # python -m src.site.build --serve, http://localhost:8000
make app                              # streamlit run app/streamlit_app.py, http://localhost:8501
```

The website in `site/` is plain HTML, CSS and JavaScript. `src/site/build.py`
writes its numbers (`site/data.js`) from the tables and puts the finished pages
into `outputs/site/`. Its simulation, `site/engine.js`, is the model of
`src/simulation/` in JavaScript: tests compare the two period by period. Two
small tables are made in JavaScript and need Node:

| Table in `reports/tables/` | Made by | Time |
|---|---|---|
| `site_game.csv`, the averages shown after the game | `python -m src.site.build --games` | seconds |
| `site_run_check.csv`, who comes first at every position of the sliders of "Run it yourself" | `node src/site/run_grid.js` with `search`, `decide` and `count` in turn | about 40 min |

The second is a check of the page, not a result of the study.

The tests of both in a real browser, and the pictures of the dashboard, need
one more package:

```bash
pip install -r requirements-site.txt && playwright install chromium
python -m pytest -q tests/site
make pictures                         # python -m src.dashboard.pictures
```

## Structure of the repository

```text
african-firm-adaptation-lab/
├── data/            # raw and processed institutional indicators
├── notebooks/       # one notebook: the institutional index
├── src/
│   ├── data/        # load, build index, calibration, validation
│   ├── simulation/  # NK landscape, architectures, human-AI designs, experiments
│   ├── models/      # prediction tools and exact Shapley values
│   ├── dashboard/   # small tables and the fresh simulation behind the app
│   ├── site/        # builds the website from the tables
│   ├── checks/      # the numbers in the texts against their tables
│   └── visualization/  # figures and PDFs of the paper
├── assets/          # fonts of the PDFs, with their license; addresses.json
├── site/            # the website: HTML, CSS, JavaScript, fonts, three.js
├── app/             # Streamlit dashboard: pages, small tables
├── reports/         # paper, summary, technical report, plan, tables, figures
├── tests/           # test suite; independent/ is a second version of the model
└── outputs/         # raw simulation results (not in the repository)
```

It uses NumPy, pandas and SciPy, an agent-based model written for this project,
scikit-learn, LightGBM, matplotlib, and Streamlit with Altair.
