from dataclasses import asdict

import pytest

from src.extraction.extractor import extract
from src.extraction.eval_extraction import evaluate
from src.extraction.serialize import serialize


# Train passages only. Negatives replace the scoring cue with a non-score.
@pytest.mark.parametrize("pid,text,kind,scorer,passer,yards,cue,replacement", [
    ("951", "QB Philip Rivers completing a 14-yard TD pass to WR Malcom Floyd", "pass_td", "Malcom Floyd", "Philip Rivers", 14, "TD pass", "pass"),
    ("1079", "Johnnie Lee Higgins caught a 29-yard touchdown pass from Russell", "pass_td", "Johnnie Lee Higgins", "Russell", 29, "touchdown pass", "pass"),
    ("1198", "McNabb found Greg Lewis on a 10-yard touchdown pass", "pass_td", "Greg Lewis", "McNabb", 10, "touchdown pass", "gain"),
    ("1121", "RB Chester Taylor got a 3-yard TD run", "rush_td", "Chester Taylor", None, 3, "TD run", "gain"),
    ("117", "RB Clinton Portis ran 38 yards for a touchdown", "rush_td", "Clinton Portis", None, 38, "a touchdown", "a first down"),
    ("951", "kicker Rian Lindell got a 38-yard field goal", "fg", "Rian Lindell", None, 38, "got", "missed"),
    ("1017", "a 44-yard field goal by Nick Folk", "fg", "Nick Folk", None, 44, "field goal", "punt"),
    ("1121", "LB Napoleon Harris returned a fumble 27&#160;yards for a touchdown", "fumble_return_td", "Napoleon Harris", None, 27, "a touchdown", "a first down"),
    ("1042", "Moss returned a punt 80 yards for a touchdown", "punt_return_td", "Moss", None, 80, "a touchdown", "a first down"),
    ("10", "RB J.J. Arrington returned a kickoff 99 yards for a touchdown", "kick_return_td", "J.J. Arrington", None, 99, "a touchdown", "a first down"),
    ("1002", "safety Jim Leonhard returned an interception 35 yards for a touchdown", "int_return_td", "Jim Leonhard", None, 35, "a touchdown", "a first down"),
    ("1121", "the Jaguars were given a safety", "safety", None, None, None, "given", "looking for"),
])
def test_scoring_phrase(pid, text, kind, scorer, passer, yards, cue, replacement):
    event, = extract(pid, text)
    assert (event.event_type, event.scorer, event.passer, event.yards) == (kind, scorer, passer, yards)
    assert not extract(pid, text.replace(cue, replacement))


def test_list_and_duplicate_matching():
    text = "Rob Bironas kicked field goals of 49 and 41 yards."
    events = extract("1047", text)
    assert [e.yards for e in events] == [49, 41]
    assert not extract("1047", text.replace("kicked", "missed"))
    first, second = map(asdict, events)
    result = evaluate({"1047": [first, second]}, {"1047": [first, first, second]})
    assert result["matched"] == 2
    assert result["precision"] == 2 / 3


def test_quarters_spans_and_serialization():
    text = ("St. Louis opened slowly. After a scoreless first quarter, Moss got a one-yard TD run "
            "and Gould made a 38-yard field goal. In overtime, Gould made a 42-yard field goal.")
    events = extract("game", text)
    assert [(e.sent_idx, e.quarter) for e in events] == [(1, 2), (1, 2), (2, 5)]
    assert all(text[slice(*e.char_span)] == e.text for e in events)
    assert serialize(events) == "[1] Q2 rush_td Moss 1 yds [2] Q2 fg Gould 38 yds [3] Q5 fg Gould 42 yds"
