"""One plain name, one rule, one color and one marker per design.

The names were checked against the rules in `src/simulation/`. Colors stay
with a design on every page: one for the light theme, one for the dark. A diamond marks the designs in which someone
checks their choice twice. Every chart also writes the name next to the mark,
so nothing depends on color.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Design:
    code: str
    name: str
    rule: str
    color: str
    in_the_dark: str
    twice: bool = False

    def shade(self, dark: bool) -> str:
        return self.in_the_dark if dark else self.color

    @property
    def shape(self) -> str:
        return "diamond" if self.twice else "circle"


SEARCH = (
    Design("C", "Head office decides",
           "Head office studies some options each period and adopts the best one if it looks "
           "like a gain.", "#3a8be0", "#86b8f7"),
    Design("CR", "Head office decides, checks twice",
           "Head office studies some options, looks at its pick a second time and acts only if "
           "both looks show a gain. The second look uses up one of its options.", "#2149c9", "#6f8dff", True),
    Design("D", "Units decide",
           "Each of the three units changes its own decisions, judging only its own results.",
           "#e0651f", "#ffab7d"),
    Design("DR", "Units decide, check twice",
           "Each unit judges its own results and looks at its pick a second time before acting.",
           "#9c3d08", "#e8783a", True),
    Design("M4cap", "Units decide, head office coordinates every 4th period",
           "Units act on their own. Every 4th period they only propose, and head office picks "
           "the best combination of their proposals.", "#4d8a12", "#a9d86e"),
    Design("M1cap", "Units propose, head office picks among proposals",
           "Every period units propose, and head office adopts the combination of proposals it "
           "rates highest, or none.", "#6a4ce2", "#b9a6ff"),
)
DECIDE = (
    Design("human_only", "Manager alone",
           "The manager studies some options of their own and adopts the best one if it looks "
           "like a gain.", "#bf8600", "#e8b64c"),
    Design("human_recheck", "Manager alone, checks twice",
           "The manager studies some options of their own, looks at the pick a second time and "
           "acts only if both looks show a gain. The second look uses up one option.", "#8a5a00", "#bd8a35", True),
    Design("ai_only", "AI alone", "The AI's proposal is always adopted.", "#93201f", "#d9706c"),
    Design("ai_authority", "AI decides, manager can block large losses",
           "The AI's proposal goes ahead unless the manager sees a large loss.", "#ec4647", "#ff9a94"),
    Design("human_contestation", "AI proposes, manager approves or rejects",
           "The AI makes one proposal. It goes ahead only if the manager sees a gain.",
           "#5b6b7a", "#a9b8c6"),
    Design("shortlist_always", "AI lists options, manager chooses",
           "The AI shows its best-rated options every period, even when it expects no gain. The "
           "manager chooses.", "#00839b", "#4fc3da"),
    Design("ai_advisory", "AI advises, manager decides",
           "The manager studies the AI's proposal beside options of their own, and decides.",
           "#7b63ea", "#ad9cff"),
    Design("advisory_recheck", "AI advises, manager decides and checks twice",
           "The manager studies the AI's proposal beside options of their own, looks at the pick "
           "a second time and acts only if both looks show a gain. The second look uses up one "
           "option.", "#4b2fb8", "#8468f0", True),
    Design("hybrid_voting", "Manager and AI decide jointly",
           "Each option gets the average of the manager's and the AI's estimated gain. The best "
           "one is adopted if that average is a gain.", "#e0609a", "#ff9cc8"),
    Design("voting_recheck", "Manager and AI decide jointly, manager checks twice",
           "Each option gets the average of the manager's and the AI's estimated gain. The manager "
           "looks at the best one a second time, and it is adopted if the new average is still a "
           "gain. The second look uses up one option.", "#a3195a", "#e0559b", True),
)
# The ten human-AI designs in six kinds of arrangement: checking twice, or the
# manager's veto on an AI that decides, does not change the kind.
FAMILIES = {"manager_alone": "Manager alone",
            "ai_advises": "AI advises, manager decides",
            "joint_decision": "Manager and AI decide jointly",
            "ai_lists_options": "AI lists options, manager chooses",
            "manager_approves": "AI proposes, manager approves or rejects",
            "ai_decides": "AI decides"}
DESIGNS = {d.code: d for d in SEARCH + DECIDE}
BY_TOOL = {1: SEARCH, 2: DECIDE}


def name(code: str) -> str:
    return DESIGNS[code].name


def names(codes) -> str:
    """'A', 'A and B' or 'A; B; and C' (names contain commas)."""
    items = [name(c) for c in codes]
    if len(items) <= 2:
        return " and ".join(items)
    return "; ".join(items[:-1]) + "; and " + items[-1]


def wrap(text: str, width: int = 27) -> str:
    """Line breaks for chart labels, so long names fit on a phone."""
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return "\n".join(lines + [line])
