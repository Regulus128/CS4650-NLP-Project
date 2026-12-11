"""Parse the seven core NFL scoring-question templates."""
from dataclasses import dataclass
import re
from typing import get_args

from src.extraction.schema import EventType

from .program import EventFilter, PlayerRole, Program


TOUCHDOWNS = [kind for kind in get_args(EventType) if kind.endswith("_td")]
EVENT_TYPES: dict[str, list[EventType]] = {
    r"(?:field goals?|fgs?)": ["fg"],
    r"(?:touchdowns?|tds?) (?:pass(?:es)?|receptions?)": ["pass_td"],
    r"passing (?:touchdowns?|tds?)": ["pass_td"],
    r"(?:rushing (?:touchdowns?|tds?)|(?:touchdowns?|tds?) runs?)": ["rush_td"],
    r"(?:touchdowns?|tds?)": TOUCHDOWNS,
    r"safet(?:y|ies)": ["safety"],
}
EVENT = "(?:" + "|".join(EVENT_TYPES) + ")"

PERIODS = {
    "first half": [1, 2], "second half": [3, 4, 5],
    "first quarter": [1], "1st quarter": [1], "second quarter": [2], "2nd quarter": [2],
    "third quarter": [3], "3rd quarter": [3], "fourth quarter": [4], "4th quarter": [4],
    "overtime": [5],
}
PERIOD = r"(?: in (?:the )?(?P<period>" + "|".join(PERIODS) + r"))?"
VERBS: dict[str, tuple[PlayerRole, str | None]] = {
    "caught": ("scorer", "pass_td"), "catch": ("scorer", "pass_td"),
    "threw": ("passer", "pass_td"), "throw": ("passer", "pass_td"),
    "completed": ("passer", "pass_td"), "complete": ("passer", "pass_td"),
    "kicked": ("scorer", "fg"), "kick": ("scorer", "fg"),
    "made": ("scorer", "fg"), "make": ("scorer", "fg"),
    "scored": ("scorer", None), "score": ("scorer", None),
    "ran for": ("scorer", "rush_td"), "run for": ("scorer", "rush_td"),
    "rushed for": ("scorer", "rush_td"), "rush for": ("scorer", "rush_td"),
}
WHO_VERB = r"(?P<verb>caught|threw|completed|kicked|made|scored|ran for|rushed for)"
DID_VERB = r"(?P<verb>catch|throw|complete|kick|make|score|run for|rush for)"
PLAYER = r"(?P<player>[^\W\d_][\w.'-]*(?: [^\W\d_][\w.'-]*)*)"
EXTREME = r"(?P<extreme>longest|shortest)"

T1 = re.compile(rf"how many yards (?:was|were) the {EXTREME} (?P<event>{EVENT})(?: of the game)?")
T2 = re.compile(rf"who {WHO_VERB} the {EXTREME} (?P<event>{EVENT})")
T3 = re.compile(rf"who {WHO_VERB} the (?P<ordinal>first|last|final) (?P<event>{EVENT}){PERIOD}(?: of the game)?")
T4 = re.compile(rf"how many (?P<event>{EVENT}) did {PLAYER} {DID_VERB}{PERIOD}")
T5 = re.compile(
    rf"how many (?P<event>{EVENT}) (?:were )?(?:"
    r"(?P<comparison>longer than|shorter than|over|under) (?P<yards>[0-9]+)"
    r"|between (?P<lower>[0-9]+)(?: yards)? and (?P<upper>[0-9]+)) yards"
)
T6 = re.compile(rf"how many yards longer was the longest (?P<left>{EVENT}) than the shortest (?P<right>{EVENT})")
T7 = re.compile(rf"how many (?P<event>{EVENT}) (?:were scored|were there) in the (?P<period>first half|second half)")
UNSUPPORTED = re.compile(r"\b(?:not|never|except|excluding|without|percent(?:age)?s?|(?:passing|rushing) yards)\b|n't\b|%", re.I)


@dataclass(frozen=True)
class ParsedQuestion:
    template_id: str
    program: Program


def is_unsupported(question: str) -> bool:
    return bool(UNSUPPORTED.search(" ".join(question.replace("’", "'").split())))


def event_filter(event: str, period: str | None = None) -> EventFilter:
    event_types = next(kinds for pattern, kinds in EVENT_TYPES.items() if re.fullmatch(pattern, event))
    return {"event_type": list(event_types), "quarter": PERIODS.get(period),
            "player": None, "yards_min": None, "yards_max": None}


def parse(question: str) -> ParsedQuestion | None:
    if is_unsupported(question):
        return None
    text = " ".join(question.casefold().replace("’", "'").split()).removesuffix("?").rstrip()

    if match := T1.fullmatch(text):
        op = "max" if match["extreme"] == "longest" else "min"
        return ParsedQuestion("T1", {"op": op, "key": "yards", "filter": event_filter(match["event"])})

    for template, pattern in (("T2", T2), ("T3", T3), ("T4", T4)):
        match = pattern.fullmatch(text)
        if match is None:
            continue
        fields = match.groupdict()
        filters = event_filter(match["event"], fields.get("period"))
        role, required_event = VERBS[match["verb"]]
        if required_event is not None:
            filters["event_type"] = [kind for kind in filters["event_type"] if kind == required_event]
            if not filters["event_type"]:
                return None
        if template == "T2":
            op = "argmax" if match["extreme"] == "longest" else "argmin"
            return ParsedQuestion(template, {"op": op, "key": "yards", "target": role, "filter": filters})
        if template == "T3":
            ordinal = 1 if match["ordinal"] == "first" else -1
            return ParsedQuestion(template, {"op": "nth", "n": ordinal, "target": role, "filter": filters})
        # Player names are resolved against the passage records during execution.
        filters["player"] = {"field": role, "name": match["player"]}
        return ParsedQuestion(template, {"op": "count", "filter": filters})

    if match := T5.fullmatch(text):
        filters = event_filter(match["event"])
        if match["lower"] is not None:
            lower, upper = int(match["lower"]), int(match["upper"])
            if lower > upper:
                return None
            filters.update(yards_min=lower, yards_max=upper)
        elif match["comparison"] in ("longer than", "over"):
            filters["yards_min"] = int(match["yards"]) + 1
        else:
            filters["yards_max"] = int(match["yards"]) - 1
        return ParsedQuestion("T5", {"op": "count", "filter": filters})

    if match := T6.fullmatch(text):
        return ParsedQuestion("T6", {"op": "diff", "args": [
            {"op": "max", "key": "yards", "filter": event_filter(match["left"])},
            {"op": "min", "key": "yards", "filter": event_filter(match["right"])},
        ]})

    if match := T7.fullmatch(text):
        return ParsedQuestion("T7", {"op": "count", "filter": event_filter(match["event"], match["period"])})

    return None
