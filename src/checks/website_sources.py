"""Where every sentence of the website comes from, or why it needs no source.

`SOURCES` lists each sentence that `website_text.every_sentence` finds, under its
source. A test fails if the website says something that is not listed here, or if
a listed sentence is no longer on it. {} is a gap that the page fills from
`site/data.js` or from the simulation it has just run. Sentences with numbers are
also rebuilt from their tables in `claims_website.py`."""

from __future__ import annotations

from src.checks.website_text import every_sentence

BAR, SET = "thresholds", "all_settings"

SOURCES = {
    "No claim: a name, a heading, a button, a label or a question": """
        African Firm Adaptation Lab
        Skip to the content
        Play
        Findings
        Simulate
        Why Africa
        Read more
        Light mode
        Dark mode
        Start
        Pause
        Menu
        Sections
        Open the menu
        Close the menu
        How sure should a company be before it changes something?
        Play ten decisions
        See what was found
        How foggy is the information?
        Change the market
        How to read the city
        A tower
        Its height
        A ball
        The fog
        You are the boss.
        Ten decisions.
        Your company
        Your ten decisions
        Decision 1 of 10
        Decision {} of {}
        points
        Change it
        Leave it
        Next decision
        See how you did
        Play again
        You
        What the simulations show
        Worth asking in any company
        How far off were our last ten forecasts?
        Who does the second check?
        The exact numbers
        When one department changes something, who else feels it?
        How connected are the departments?
        What did our AI learn from, and is it still true?
        When does the company change something?
        How clearly do we see results before we decide?
        Run it yourself
        How connected are the decisions?
        Changes the company can study at a time
        Pick a question
        How sure should it be?
        Who should look for changes?
        Human or AI?
        Looks at possible changes, the same for everyone
        Do departments see their own results more clearly than head office?
        Past cases the AI learned from
        How often do conditions change?
        How fresh is the second check?
        Simulate 800 companies
        Simulate {} companies
        Simulating {} of {}
        Simulating 0 of {}
        What went wrong, and what this cannot tell you
        Choose a profile
        Two-page summary
        The project in five minutes
        The paper
        Code and data
        Full research dashboard
        Every design, setting and table
        , opens in a new tab
        Page not found: African Firm Adaptation Lab
        There is nothing at this address.
        The link may be old or have a typing mistake.
        Go to the start page
        Simulated companies, a short game and four plain findings.
        A 3D city of towers beside the question: How sure should a company be before it changes something?""",
    "The names of the rules and of the ways of deciding, described in reports/paper.md, sections 2 and 3": """
        As soon as it looks better
        Only for a clear gain
        Changes whenever it looks better
        Asks for a clear gain
        Asks for a clearly bigger gain
        Checks twice
        Changes as soon as something looks better
        Changes only for a clear gain
        Companies that change as soon as something looks better
        Companies that wait for a clearly bigger gain
        Both change as soon as something looks better
        Both ask for a clear gain
        Head office
        Manager and AI decide together
        Manager decides, AI advises
        AI lists options, manager chooses
        Manager alone
        AI proposes, manager approves
        AI has the final say
        The departments
        Departments
        The mix
        The mix: departments propose, head office picks
        AI decides alone
        AI advises
        Together
        AI alone""",
    "Everyday knowledge, and what the project does": """
        Sales reports can be wrong.
        Forecasts can be wrong.
        A change that looks good on paper can make a company worse.
        This project uses simulated companies to test which ways of deciding hold up best.""",
    "The page itself: it says what the page does or shows, and the browser tests use it": """
        Best possible
        The city, the game and the charts need JavaScript.
        The findings can be read without it.
        This device cannot show the 3D city, but the scores below are live.
        A 3D city of towers.
        Each tower is one way to run a company, and taller towers perform better.
        Small balls are companies that move from tower to tower.
        The left and right arrow keys turn the city.
        The differences are drawn bigger than they are, so that you can see them.
        Head office above three departments
        Six predictions held and eight failed
        800 dots, one for each situation, colored by the best way to decide
        Each dot is one simulated situation.
        Its color shows which way of deciding came first.
        From left to right, the manager's information gets foggier.
        Vertical lines show the uncertainty.
        But look at the second line.
        Lead of advice over deciding together, from clear to foggy information
        Average performance over 60 periods, one line for each way of deciding
        The simulation cannot run in this browser.
        After 60 periods""",
    "The model: src/simulation/nk_landscape.py and noisy_architectures.py, which site/engine.js follows step by step (tests/site/test_engine.py and test_ways.py)": """
        One way to run a company.
        There are 4,096 of them, because the company makes 12 yes-or-no decisions.
        How well that way of running the company works, as a score out of 100.
        The best possible is 100.
        One company.
        Each step it studies four possible changes and may jump to a new tower.
        Errors in the reports.
        The company never sees the real height of a new tower, only a guess that may be wrong.
        This is the research model, running in your browser.
        Pick a question and a situation.
        It then simulates 800 new companies and lets each of them decide in every one of these ways, with the same market and the same luck.
        {} new companies
        Average performance, out of the best possible.
        Conditions change now and then, as in the study.
        "A clear gain" here means a gain larger than the usual error in the reports.
        A small run like this can differ a little from the full study.""",
    "The AI and the manager in \"Human or AI?\": src/simulation/hybrid_coupling.py; one noise for both, as in the country profiles": """
        The fog is in the manager's reports and also in the past cases that the AI learned from.
        The manager can study 4 changes at a time.
        The AI looks through all changes of up to three decisions, and it learns again every 20 periods.""",
    "site_run_check (the AI alone is first in 37 of 3,136 positions of the sliders with any gain, and in none with the other two rules)": """
        In rare situations the AI alone can come first here: few connections, much fog, many past cases and few changes.
        Choose "Checks twice" to see what happens when the manager checks twice.""",
    "Checks twice: decentral_recheck, central_recheck, human_recheck, advisory_recheck and voting_recheck with r = 0 and any gain (tests/site/test_ways.py)": """
        Head office and the departments check twice here.
        The mix already has two judges, so it stays as it is.
        The manager checks twice here.
        When the AI decides alone, nobody checks its choice.""",
    "site_run_check, and thresholds, p2_cells: there head office had 2, 4, 6 or 12 looks and the departments 12": """
        With loose connections, head office leads more often here than in the finding above.
        There it often had fewer looks than the departments, and here everyone has the same number.""",
    "site_run_check (with any gain the mix is first in 324 of 504 positions of the sliders), and the propose design in noisy_architectures.py": """
        The mix often comes first here, because it is the only one whose changes must convince two judges: the department and then head office.
        Choose "Checks twice" to give the others a second check too.""",
    "The game: site/engine.js, with the averages in site_game": """
        Each round your team studies four possible changes and brings you the one that looks best.
        The report is often wrong, typically by about 13 points.
        You see the truth only after you decide.
        The report says this change is worth
        You changed
        In truth it was worth
        Check again (3 left)
        points on the second check.
        The first report said {}.
        You changed it
        You left it
        In truth the change was worth
        In truth the change would have been worth
        It made almost no difference.
        Good call.
        The report looked better than the truth.
        This one was a real gain.
        You beat both rules.
        You matched the best rule.
        You beat one of the two rules.
        This time the rules did as well or better.
        Ten decisions are few, so luck matters a lot.
        Over {} games played by the computer, asking for a clear gain ended at {} points on average.
        Changing whenever the report looked better ended at {}.""",
    "One scale of noise for the whole page: the five groups of all_settings, p3_by_noise (0.01 to 0.04, 0.06, 0.08, 0.10, above)": """
        Very clear
        Clear
        A bit foggy
        Foggy
        Very foggy""",
    "Words for the sliders of the simulation, whose values are in site/runs.js: K, r, looks, the departments' noise and turbulence": """
        Not at all
        A little
        Quite
        Strongly
        Very strongly
        Fresh eyes
        Mostly fresh
        Partly the same
        Mostly repeats
        {} per period
        No
        Yes
        Much more
        Never
        Every {} periods""",
    "The run that the visitor has just started; a difference below half a point or inside its uncertainty is not called one": """
        When the information is {}, asking for a clear gain {}.
        Checking twice {}.
        and the departments are {} connected
        {}, first place goes to {}, {} points ahead of {}.
        {}, all {} are too close to call.
        {}, the first places are too close to call: {} and {}.
        When the information is {}{}
        head office
        the departments
        the mix
        the manager alone
        the AI as an adviser
        the AI as a partner
        the AI alone
        makes no clear difference
        adds {} points
        costs {} points""",
    f"{BAR}, p1_gains: noise 0.10, both seeds, a suitable threshold against a fresh second look": """
        Being harder to convince does most of the work
        But part of the reason is simple: a company that checks twice says no more often.
        A company that just asks for a clearly bigger gain gets most of the same benefit, with no second check.
        At a noise of 0.10, over 12 cases and two sets of random numbers, a suitable threshold gives 75% to 93% of the gain of a fresh second look.""",
    f"{BAR}, p1_gains: a second look gains at a noise of 0.10 and 0.15 in every case, and costs points at 0.02": """
        When information is foggy, checking twice protects a company from bad changes.
        This does not hold everywhere.
        When information is very clear, being stricter does not pay.""",
    f"{BAR}, p1_gains: the case shown, with r = 0, 0.5 and 0.8": """
        Someone with fresh eyes
        Someone who shares part of the first mistake
        Someone who mostly repeats the first mistake
        Points gained over a company that changes as soon as something looks better.
        One example case with foggy information.
        The chart shows one case: noise 0.10, decisions linked across units, each depending on 4 others, 4 options studied per period.""",
    "objections, b1_table: firms that do not know their noise": """
        The company must also know how foggy its information is.
        If it first has to find that out, it gains less.
        In separate runs with 18 cases, a firm that first has to measure its noise gets about 71% on average, and one that only learns from its disappointments about 59%.""",
    "memory, m_table (a head office that remembers its looks), and objections, b3_table (one with a prior view)": """
        It often gains less, too, if it remembers all its earlier reports, because a good memory is already a protection.
        At this noise, both protections add less if head office remembers everything it has seen.
        At a noise of 0.15 a threshold helps such a firm as much as one without memory (5.0 against 4.9 points).
        If head office also starts from a sensible view of untried options and knows its noise, a threshold adds nothing.""",
    f"{BAR}, p2_counts, suitable thresholds": """
        Who should look for changes depends on how connected the departments are
        When departments are closely connected, a change in one keeps upsetting the others.
        Then head office usually does better, because it sees the whole company.
        When each department's problems are its own, the departments do better by themselves.
        When they are only loosely connected, the departments come out ahead a little more often.
        Loosely
        Closely
        Loosely means that each decision has one link to another department.
        Closely means several.
        Head office does better
        Departments do better
        Out of {} simulated situations.
        Gray: {} with no clear winner.
        Both sides ask for the gain that suits their noise, and both may check twice.
        With several links to other units, head office does better in 352 of 384 simulated conditions.
        With one link the units do better in 37 of 64 and head office in 24.
        When problems are separate, the units do better in 191 of 192.""",
    "Three equal units in the model (src/simulation/organization_designs.py); the page says that the names are examples": """
        Sales
        Production
        Finance
        The department names are only examples.""",
    "equal_looks, by_limit": """
        There is also a mix: departments propose, head office picks.
        When everyone gets the same amount of attention to spend, this mix seldom comes first.
        If head office, the units and the mix all get the same 6, 9 or 12 looks per period, the mix comes first in 1, 6 and 14 of 160 conditions.""",
    "The AI of the model: src/simulation/hybrid_coupling.py (trained on past cases with errors, and again every 20 periods)": """
        This AI learned from the company's own past data, with all its errors, and it goes out of date when conditions change.""",
    f"{SET}, p3_wins, all 800 settings, seed 12110": """
        The AI was never the best one to have the final say
        In 800 different situations it was never best to let it decide alone, or to let a manager only block its big mistakes.
        It was still useful.
        It did best as an adviser or a partner, with a manager involved in the decision.
        When companies asked for a clear gain, it also did well as a source of options for the manager to choose from.
        Ten designs were compared in 800 settings, and similar ones are grouped here.
        A second check does not change the group.
        Without thresholds the two designs led by the AI are best in 0 of 800, and with suitable thresholds also in 0 of 800.
        The settings spread every condition evenly over its range, so these are not shares of real companies.""",
    "ai_accuracy, dial": """
        A much more accurate AI was tested only with the rule that any gain is enough.
        There it came first in some settings, but by less than 0.1 points.""",
    f"{SET}, p3_by_noise, all 800 settings, seed 12110": """
        When the manager sees clearly, the AI's advice works better.
        In thick fog, deciding together is slightly ahead.
        Taking the AI's advice works better while the manager has good information.
        When the manager's information is very foggy, averaging both views works better.
        When both ways ask for a clear gain, most of that lead goes away, and what is left is too close to call.
        Part of the strength of deciding together is, again, being harder to convince.
        Points ahead: taking advice
        Points ahead: deciding together
        deciding together ahead
        Two lines, from clear to very foggy information.
        If both change as soon as something looks better, taking advice starts {} points ahead and ends {} points behind.
        If both ask for a clear gain, it starts {} points ahead and ends {} points behind, {}.
        Averages over all 800 settings, grouped by the noise in the manager's data.
        The manager checks twice in both designs.
        At a noise above 0.10 the joint decision leads by 0.9 points if any gain is enough, and by 0.35 points if each design has a suitable threshold.""",
    "The limit of half a point used in the whole study: reports/paper.md": """
        Too close to call
        too close to call
        A lead below half a point counts as too close to call.""",
    "data/processed/institutional_index.csv; the indicators and what they set: data/README.md and reports/calibration_protocol.md": """
        Companies do not all decide under the same conditions.
        Electricity, credit, internet access, corruption and political stability differ from country to country.
        Eight simulated company profiles are built from public indicators for eight African countries.
        0 means the least held back of these eight on that point, 100 the most.
        Electricity supply
        Credit and bank accounts
        Internet, phones and websites
        Corruption, bribery and weak rules
        Political instability and weak government
        In the model:
        how foggy the information is
        how few options a company can study
        how little the AI can learn from
        how costly a change is
        how often conditions change
        What each point sets in the model is a choice made for this study, not a measurement.
        Only the country indicators come from real surveys and statistics.""",
    "The aim of the project, and the limits stated in reports/paper.md": """
        That was the starting point of this project.
        They let the same ways of deciding be tested under different conditions.
        The site names no best way for any country.
        This is not a ranking, and a profile is not a description of real companies in that country.
        The results come from simulated companies.
        No result here was measured in a real one.
        It does not tell you what your company should do.
        It cannot say how foggy the information of a real company is.
        That would have to be measured first.
        The simulated companies do not have politics, fear or bad moods.
        Real ones do.
        Simulated companies.
        Not estimates, and not advice to real companies or governments.""",
    "threshold_checks, ca_changes": """
        When companies ask for a clear gain instead of any gain, 13 of 24 country results change.
        So the answer depends on how companies decide, not only on where they are.""",
    "The verdicts in all_settings, objections and equal_looks": """
        8 of 14 predictions failed.
        Before the last tests were run, the author wrote down what he expected.
        Six held and eight did not.
        All of them are reported.""",
    "reports/paper.pdf, REPRODUCE.md and the author": """
        How Much Evidence Before a Change? 17 pages
        Every number here can be rebuilt
        By Peter Adepoju, final-year computer engineering student at Haliç University, Istanbul.
        Built with Claude's help for most of the technical work.""",
}


def by_sentence() -> dict[str, str]:
    """Sentence -> its source. Each sentence is listed once."""
    out: dict[str, str] = {}
    for source, sentences in SOURCES.items():
        for sentence in (line.strip() for line in sentences.strip().splitlines()):
            assert sentence not in out, f"listed twice: {sentence}"
            out[sentence] = source
    return out


def rows() -> list[tuple[str, str]]:
    """(sentence, source) in the order of the website, each once."""
    known = by_sentence()
    return [(s, known.get(s, "MISSING")) for s in dict.fromkeys(s for found in every_sentence().values() for s in found)]


def unlisted_and_gone() -> tuple[list[str], list[str]]:
    said = {s for found in every_sentence().values() for s in found}
    known = set(by_sentence())
    return sorted(said - known), sorted(known - said)
