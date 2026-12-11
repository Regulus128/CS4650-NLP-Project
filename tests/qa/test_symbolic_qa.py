from dataclasses import replace

import pytest

from src.extraction.schema import EventRecord
from src.qa.executor import execute
from src.qa.parser import parse
from src.qa.router import route_row


def event(order, quarter, kind, scorer, yards, passer=None):
    return EventRecord(str(order), order, 0, (0, 0), quarter, None, kind, scorer, passer, yards, "")


@pytest.fixture
def events():
    return [
        event(1, 1, "fg", "Mason Crosby", 48),
        event(2, 2, "pass_td", "Greg Jennings", 45, "Aaron Rodgers"),
        event(3, 2, "fg", "David Akers", 37),
        event(4, 3, "rush_td", "Ryan Grant", 8),
        event(5, 4, "fg", "Mason Crosby", 32),
        event(6, 4, "punt_return_td", "Tim Smith", 20),
        event(7, 5, "pass_td", "Jordy Nelson", 13, "Aaron Rodgers"),
    ]


@pytest.mark.parametrize("template,question,answer", [
    ("T1", "How many yards was the longest field goal?", "48"),
    ("T1", "How many yards was the shortest TD pass?", "13"),
    ("T1", "How many yards was the longest touchdown run?", "8"),
    ("T1", "How many yards was the longest field goal of the game?", "48"),
    ("T2", "Who caught the longest touchdown reception?", "Greg Jennings"),
    ("T2", "Who threw the shortest touchdown?", "Aaron Rodgers"),
    ("T2", "Who kicked the longest FG?", "Mason Crosby"),
    ("T3", "Who scored the first touchdown?", "Greg Jennings"),
    ("T3", "Who scored the final touchdown in the second half?", "Jordy Nelson"),
    ("T3", "Who scored the first rushing touchdown in the 3rd quarter?", "Ryan Grant"),
    ("T3", "Who threw the first touchdown pass of the game?", "Aaron Rodgers"),
    ("T3", "Who kicked the last field goal in the first half of the game?", "David Akers"),
    ("T4", "How many field goals did Crosby kick?", "2"),
    ("T4", "How many TD passes did GREG JENNINGS catch in the first half?", "1"),
    ("T4", "How many touchdowns did Rodgers throw in overtime?", "1"),
    ("T5", "How many field goals were over 37 yards?", "1"),
    ("T5", "How many field goals were shorter than 48 yards?", "2"),
    ("T5", "How many field goals were between 32 and 37 yards?", "2"),
    ("T6", "How many yards longer was the longest TD pass than the shortest field goal?", "13"),
    ("T6", "How many yards longer was the longest field goal than the shortest rushing touchdown?", "40"),
    ("T6", "How many yards longer was the longest touchdown than the shortest touchdown?", "37"),
    ("T7", "How many field goals were scored in the first half?", "2"),
    ("T7", "How many touchdowns were scored in the second half?", "3"),
    ("T7", "How many touchdown passes were there in the second half?", "1"),
])
def test_core_templates(template, question, answer, events):
    parsed = parse(question)
    assert parsed is not None and parsed.template_id == template
    assert execute(parsed.program, list(reversed(events))) == ([answer], None)


@pytest.mark.parametrize("question", [
    "Who won the game?",
    "What was the halftime score?",
    "How many points did Green Bay win by?",
    "Who did not score the first touchdown?",
    "Who didn't score the first touchdown?",
    "How many field goals were scored, except in overtime?",
    "What percentage of plays were touchdowns?",
    "What fraction of plays was 50%?",
    "How many passing yards did Rodgers have?",
    "How many rushing yards did Grant have?",
    "Who threw the longest field goal?",
    "How many field goals were between 50 and 40 yards?",
])
def test_unmatched_or_unsupported_questions(question):
    assert parse(question) is None


def test_extreme_tie_preserves_unambiguous_yardage(events):
    events[2] = replace(events[2], yards=48)
    assert execute(parse("Who kicked the longest field goal?").program, events) == (None, "tie")
    assert execute(parse("How many yards was the longest field goal?").program, events) == (["48"], None)


def test_ambiguous_surname_abstains_but_full_name_works(events):
    events[2] = replace(events[2], scorer="John Crosby")
    assert execute(parse("How many field goals did Crosby kick?").program, events) == (None, "unsupported")
    assert execute(parse("How many field goals did Mason Crosby kick?").program, events) == (["2"], None)


@pytest.mark.parametrize("question,index,changes", [
    ("How many field goals did Mason Crosby kick?", 4, {"scorer": "Crosby"}),
    ("How many field goals did Crosby kick?", 4, {"scorer": "Crosby"}),
    ("How many touchdown passes did Aaron Rodgers throw?", 6, {"passer": "Rodgers"}),
])
def test_counts_include_unambiguous_surname_mentions(events, question, index, changes):
    events[index] = replace(events[index], **changes)
    assert execute(parse(question).program, events) == (["2"], None)


def test_full_name_abstains_when_an_ambiguous_alias_could_change_count(events):
    events[2] = replace(events[2], scorer="John Crosby")
    events[4] = replace(events[4], scorer="Crosby")
    full_name = parse("How many field goals did Mason Crosby kick?").program
    first_half = parse("How many field goals did Mason Crosby kick in the first half?").program
    assert execute(full_name, events) == (None, "unsupported")
    assert execute(first_half, events) == (["1"], None)


def test_full_name_is_not_inferred_from_surname_alone(events):
    events[0] = replace(events[0], scorer="Crosby")
    events[4] = replace(events[4], scorer="Crosby")
    program = parse("How many field goals did Mason Crosby kick?").program
    assert execute(program, events) == (None, "unsupported")


@pytest.mark.parametrize("index,changes,question", [
    (0, {"yards": None}, "How many yards was the longest field goal?"),
    (0, {"yards": None}, "How many field goals were under 40 yards?"),
    (0, {"scorer": None}, "Who kicked the longest field goal?"),
    (1, {"passer": None}, "How many TD passes did Rodgers throw?"),
    (3, {"quarter": None}, "How many touchdowns were scored in the second half?"),
])
def test_required_unknown_field_abstains(index, changes, question, events):
    events[index] = replace(events[index], **changes)
    assert execute(parse(question).program, events) == (None, "missing_field")


def test_ignore_unknown_fields_on_excluded_events(events):
    events[2] = replace(events[2], quarter=None)
    program = parse("How many field goals did Crosby kick in the first half?").program
    assert execute(program, events) == (["1"], None)


@pytest.mark.parametrize("question,reason,template", [
    ("How many field goals did Crosby kick?", "no_records", "T4"),
    ("Who had the ball?", "no_parse", None),
    ("What percentage of plays were touchdowns?", "unsupported", None),
])
def test_router_without_fallback(question, reason, template):
    result = route_row({"query_id": "q", "question": question}, [], {})
    assert result["template_id"] == template
    assert result["abstain_reason"] == reason
    assert result["prediction"] == []
    assert result["routed"] is False
