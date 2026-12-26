"""The seven propositions and their verdicts, in plain words. The verdicts are
those of reports/model_design_and_propositions.md (a test compares them)."""

PROPOSITIONS = (
    ("P1", "When decisions depend more on each other, firms whose units search alone lose more "
           "than firms led by head office, with mixed designs in between.", "Reproduced",
     "A check that the model behaves like published work."),
    ("P2", "How do poor institutions shift the balance between head office and units? (an open "
           "question)", "Answered: it depends",
     "On how clearly units see, how much head office can study, whether decisions are linked "
     "across units, how fresh a second look is, and how big a gain each side asks for."),
    ("P3", "Firms that mix local search with regular coordination recover best from shocks.",
     "Not supported", "They often recovered fastest, but to a lower level than head office."),
    ("P4", "Letting the AI decide gives the best results in stable, data-rich conditions, and "
           "suffers most from shocks.", "Not supported",
     "It was never best, and it was not the most fragile design."),
    ("P5", "A manager who can reject the AI's proposals protects best against bad outcomes in "
           "turbulent times.", "Not supported",
     "When the AI is out of date, its proposals are rejected and the firm stands still."),
    ("P6", "AI advice with the manager deciding gives the best average result across mixed "
           "conditions.", "Supported, by small margins, and not robust",
     "The result changes when the AI is retrained more often or searches less widely."),
    ("P7", "The value of combining human and AI first rises and then falls as conditions get "
           "worse.", "Not supported",
     "The shape appears at one level of linked decisions only, and not for the stated reason."),
)
CORRECTIONS = (
    ("\"Checking twice pays when data are noisy\"",
     "It does, but most of that gain does not need a second look. A second look also makes a firm "
     "harder to convince. A head office that judges every option afresh, looks once and asks for a "
     "clearly bigger gain gets "
     "most of the same benefit, and more than a second look that mostly repeats the first."),
    ("The AI was badly tuned",
     "The AI used a fixed penalty setting that made its predictions worse than a plain average "
     "when it had little data. The setting is now chosen from the data, and everything was run "
     "again. The claim that AI advice was worse than a random suggestion no longer holds."),
    ("\"Managers must bring their own ideas\"",
     "A manager who only approves the AI's proposals did badly. The first explanation was "
     "that the manager's own ideas were missing. New designs showed the main cause: the AI often "
     "proposes nothing. "
     "With a steady list of AI options, most of the gap closes."),
    ("\"Units propose, head office picks\" is usually best",
     "Every change in that design is checked twice. Once other designs could check twice "
     "too, it was best in far fewer conditions. When every design also asked for the gain that "
     "suits its noise, it was again the most frequent winner, but it could use more looks than the "
     "others. With the same 6, 9 or 12 looks for everyone it came first in only 1, 6 and 14 of 160 "
     "conditions."),
    ("\"Advice beats a joint decision when data are noisy\"",
     "That compared a manager who checks twice with a joint decision in which nobody does. With a "
     "second check on both sides, advice leads by less, and a joint decision is better "
     "when the data are very noisy. When both also ask for the gain that suits their noise, most "
     "of that last lead goes away."),
)
