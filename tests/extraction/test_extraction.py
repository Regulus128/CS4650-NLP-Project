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


@pytest.mark.parametrize("pid,phrase,negative", [
    ("1010", "J.J. Arrington returned the game's opening kickoff 93 yards for a touchdown", "a first down"),
    ("1054", "a 9-yard touchdown pass from Brian Griese to TE Alex Smith", "completion"),
    ("1759", "Kasay successfully put away a 37-yard field goal", "attempt"),
    ("1818", "Romo and Williams hooked up with each other again on a 2-yard touchdown pass", "completion"),
    ("1828", "a 45-yard field goal by placekicker Josh Scobee", "attempt"),
])
def test_additional_train_phrases(pid, phrase, negative):
    event, = extract(pid, phrase)
    assert event.scorer and event.yards
    cue = "touchdown" if "touchdown" in phrase else "field goal"
    assert not extract(pid, phrase.replace(cue, negative))


def test_shared_distances_and_repeat():
    text = "Neil Rackers gave Arizona a 21-yard and a 50-yard field goal."
    assert [e.yards for e in extract("10", text)] == [21, 50]
    assert not extract("10", text.replace("gave Arizona", "missed"))
    events = extract("example", "Two Lee Smith field goals (a 24-yarder and a 24-yarder).")
    assert [(e.scorer, e.yards) for e in events] == [("Lee Smith", 24)] * 2
    events = extract("example", "A pair of field goals by Smith&#8212;from 24 and 41 yards.")
    assert [e.yards for e in events] == [24, 41]


def test_pass_list_changes_quarter_and_preserves_offsets():
    text = ("In the first quarter, Cassel throwing a pair of touchdown passes&#8212;"
            "an 11-yarder to wide receiver Chris Chambers, followed in the second quarter "
            "by a 22-yarder to Smith. A 9-yard touchdown pass to Brown followed.")
    events = extract("1836-adapted", text)
    assert [(e.passer, e.scorer, e.quarter) for e in events] == [
        ("Cassel", "Chris Chambers", 1), ("Cassel", "Smith", 2), (None, "Brown", 2)]
    assert all(text[slice(*e.char_span)] == e.text for e in events)
    assert not extract("example", text.split(".")[0].replace("touchdown passes", "completions"))


def test_trailing_quarter_and_shared_passer():
    text = ("Smith threw a 7-yard touchdown pass to Bell and a 9-yard touchdown pass to Lee "
            "in the second quarter. Jones ran 4 yards for a touchdown late in the third quarter.")
    a, b, c = extract("example", text)
    assert a.quarter is None
    assert (b.passer, b.quarter, c.quarter) == ("Smith", 2, 3)


def test_scorer_cleanup_and_explicit_scores_only():
    text = ("Oakland's Alex Smith made a 31-yard field goal. "
            "Lee Jones sacked Smith in the end zone for a safety. "
            "Fullback Sam Brown would strip Smith of the ball and go 20 yards for a touchdown. "
            "Smith threw a 4-yard pass to Brown. Smith had a 23-yard run. "
            "A 9-yard touchdown pass to Brown was called back.")
    assert [(e.event_type, e.scorer) for e in extract("example", text)] == [
        ("fg", "Alex Smith"), ("safety", "Lee Jones"), ("fumble_return_td", "Sam Brown")]


def test_parenthetical_runner_and_trailing_overtime():
    text = "Lee Jones (replacing Pat Smith) scored on a 2-yard touchdown run in overtime."
    event, = extract("example", text)
    assert (event.scorer, event.quarter) == ("Lee Jones", 5)
    assert not extract("example", text.replace("touchdown run", "gain"))


def test_implicit_scores_are_not_inferred_from_distance():
    assert not extract("example", "Jones threw a 4-yard pass to Smith and Bell had a 23-yard run.")
    assert not extract("example", "Smith missed a 32-yard field goal by inches.")


def test_possessives_modifiers_and_failed_kicks():
    text = ("Smith's 39-yard field goal tied it. Jones nailed the game-winning 41-yard field goal. "
            "Smith's 44-yard field goal was blocked. Bell's 30-yard field goal attempt failed.")
    assert [(e.scorer, e.yards) for e in extract("example", text)] == [
        ("Smith", 39), ("Jones", 41)]


def test_followup_kicks_keep_source_evidence():
    text = ("In the second quarter, Lee made a 20-yard field goal. "
            "This was followed by his successful 30 and 38-yard field goals.")
    events = extract("example", text)
    assert [e.yards for e in events] == [20, 30, 38]
    assert all(e.scorer == "Lee" and text[slice(*e.char_span)] == e.text for e in events)
    assert not extract("example", "This was followed by his successful 30 and 38-yard field goals.")


def test_coordinated_scores_and_new_period():
    text = ("In the second quarter, Jones found TE Hall on a 3-yard TD pass and then "
            "in the 3rd quarter he found WR Lee on a 26-yard TD pass. "
            "Bell got a 1 and a 22-yard TD run. Smith hit a 31-yard, a 25-yard, & a 20-yard field goal.")
    events = extract("example", text)
    assert [e.yards for e in events] == [3, 26, 1, 22, 31, 25, 20]
    assert events[1].passer == "Jones" and events[1].quarter == 3


def test_recovery_without_distance_and_initials():
    text = ("Sam Jones recovered a fumble in the end zone for a touchdown. "
            "Smith threw a 10-yard touchdown pass to WR T. J. Hall.")
    recovery, catch = extract("example", text)
    assert (recovery.event_type, recovery.yards) == ("fumble_return_td", None)
    assert catch.scorer == "T. J. Hall"
    assert not extract("example", "Sam Jones recovered a fumble near midfield.")


def test_second_half_restart_and_omitted_kicker_distance():
    text = ("In the second quarter, Hall made a 20-yard field goal. "
            "On the initial possession of the second half, Lee made a 33-yard field goal. "
            "They scored with another Sam Lee field goal.")
    events = extract("example", text)
    assert [e.quarter for e in events] == [2, 3, 3]
    assert events[-1].yards is None


def test_retry_after_void_field_goal():
    text = ("In the fourth quarter, Bell missed a 43-yard field goal attempt after a whistle. "
            "Bell then nailed a 48-yarder as time expired.")
    event, = extract("retry", text)
    assert (event.event_type, event.scorer, event.yards, event.quarter) == ("fg", "Bell", 48, 4)
    assert not extract("retry", text.split(". ")[1])


def test_rush_in_scoring_summary_after_quarter_ends():
    text = ("They end the first quarter 21-0. They would continue with a Sam Bell 1-yard run "
            "and a field goal, but the visitors would score. The hosts rushed for 100 yards with 2 touchdowns.")
    event, = extract("summary", text)
    assert (event.event_type, event.scorer, event.yards, event.quarter) == ("rush_td", "Sam Bell", 1, 2)
    assert not extract("summary", text.split(" The hosts")[0])
