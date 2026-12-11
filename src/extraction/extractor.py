"""Extract one JSONL event collection per unique passage."""
import argparse
import json
import re
from dataclasses import asdict
from pathlib import Path

from .patterns import JOIN, PASS_ITEM, PASS_LIST, RULES, WORDS
from .schema import EventRecord

BREAK = re.compile(r"(?<!\b[A-Z]\.)(?<![A-Z]\.[A-Z]\.)(?<!\bJr\.)(?<!\bSt\.)(?<!\bSr\.)(?<=[.!?])\s+")
QUARTERS = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3,
            "3rd": 3, "fourth": 4, "4th": 4, "overtime": 5}
Q = "|".join(QUARTERS)
PERIOD = re.compile(rf"\b(?:(?P<after>after a scoreless) (?P<skip>{Q}) quarter|"
                    rf"(?P<ordinal>{Q}) quarter|(?:in|into) the (?P<bare>{Q})\b(?! half| drive| play| game)|"
                    r"(?P<restart>initial possession of the second half)|(?P<ot>overtime))", re.I)
RETURNS = {"interception": "int_return_td", "fumble": "fumble_return_td",
           "kickoff": "kick_return_td", "punt": "punt_return_td"}


def sentences(text):
    start = 0
    for match in BREAK.finditer(text):
        yield start, text[start:match.start()]
        start = match.end()
    if start < len(text):
        yield start, text[start:]


def candidates_for(sentence):
    """Yield evidence bounds, event kind, captures and the local scoring cue."""
    for kind, rule in RULES:
        for match in rule.finditer(sentence):
            yield match.start(), match.end(), kind, match.groupdict(), match.start()
    for header in PASS_LIST.finditer(sentence):
        pos = header.end()
        while item := PASS_ITEM.match(sentence, pos):
            fields = dict(item.groupdict(), passer=header["passer"])
            yield header.start(), item.end(), "pass_td", fields, item.start()
            join = JOIN.match(sentence, item.end())
            if not join:
                break
            pos = join.end()


def player(name):
    if not name:
        return None
    return re.sub(r"^(?:\S+['’]s |(?:QB|TE|WR|RB|CB|LB|S|K|KR|FB|Fullback|Kicker|Quarterback|Linebacker) )", "", name)


def extract(passage_id, text):
    events = []
    quarter = None
    prior_sentence = ""
    for index, (offset, sentence) in enumerate(sentences(text)):
        markers = []
        for match in PERIOD.finditer(sentence):
            if match["restart"]:
                markers.append((match.start(), 3))
                continue
            word = match["skip"] or match["ordinal"] or match["bare"] or match["ot"]
            pos = match.start("bare") if match["bare"] else match.start()
            markers.append((pos, min(5, QUARTERS[word.lower()] + bool(match["after"]))))
        candidates = sorted(candidates_for(sentence), key=lambda c: (c[4], -c[1]))
        end = -1
        previous = None
        for start, stop, kind, fields, cue in candidates:
            if cue < end:
                continue
            # A cancelled or missed play can still contain a complete scoring phrase.
            if re.search(r"\b(?:missed|blocked|attempted|overturned|negated|called back)\s+(?:an? |the )?$",
                         sentence[:start], re.I):
                continue
            if re.match(r"\s+(?:was |that was )?(?:called back|nullified|overturned|blocked|missed|no good|attempt\b)\b",
                        sentence[stop:], re.I):
                continue
            period_after_summary = None
            if kind == "kick_retry":
                if "field goal" not in prior_sentence.lower() or not re.search(
                        rf"\b{re.escape(fields['scorer'])}\b", prior_sentence):
                    continue
                kind = "fg"
            if kind == "run_in_summary":
                # Require both a scoring summary and independent rushing-TD evidence.
                if not re.search(r"rushed for [\d,]+ yards with (?:2|two) touchdowns", text, re.I):
                    continue
                boundary = re.search(r"end(?:ed)? the (first|second|third) quarter", prior_sentence, re.I)
                if boundary:
                    period_after_summary = QUARTERS[boundary[1].lower()] + 1
                kind = "rush_td"
            evidence_start = offset + start
            if kind == "pass_follow":
                if not previous or previous.event_type != "pass_td" or not previous.passer:
                    continue
                kind = "pass_td"
                fields["passer"] = previous.passer
                evidence_start = previous.char_span[0]
            # A bare pass can inherit the preceding passer across a conjunction.
            if kind == "pass_td" and not fields.get("passer") and previous:
                if previous.event_type == "pass_td" and re.fullmatch(r",? (?:and|along with|followed by) ", sentence[end:start]):
                    fields["passer"] = previous.passer
                    evidence_start = previous.char_span[0]
            # Pronoun-led kick lists need the preceding sentence as evidence.
            # sent_idx still identifies the sentence describing the kicks.
            if kind == "fg_list" and not fields.get("scorer"):
                if not events or events[-1].event_type != "fg" or events[-1].sent_idx != index - 1:
                    continue
                fields["scorer"] = events[-1].scorer
                evidence_start = events[-1].char_span[0]
            end = stop
            period = period_after_summary or quarter
            for pos, value in markers:
                if pos <= cue or (pos >= end and re.fullmatch(
                        r",?\s+(?:early |late )?(?:in|during|of)(?: the)?\s+", sentence[end:pos], re.I)):
                    period = value
            event_type = RETURNS[fields["kind"]] if kind == "return" else kind
            values = [fields.get("yards") or ("one" if fields.get("one") else None)]
            if kind in ("fg_list", "rush_list"):
                event_type = "fg" if kind == "fg_list" else "rush_td"
                values = re.findall(r"\d+", fields["distances"])
            for value in values:
                yards = None if value is None else int(value) if value.isdigit() else WORDS.index(value)
                order = len(events) + 1
                previous = EventRecord(
                    f"{passage_id}_e{order}", order, index, (evidence_start, offset + end),
                    period, None, event_type, player(fields.get("scorer")),
                    player(fields.get("passer")), yards, text[evidence_start:offset + end],
                )
                events.append(previous)
        prior_sentence = sentence
        if markers:
            quarter = markers[-1][1]
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    seen = set()
    with args.input.open() as source, args.output.open("w") as target:
        for row in map(json.loads, source):
            pid = row["passage_id"]
            if pid in seen:
                continue
            seen.add(pid)
            events = [asdict(event) for event in extract(pid, row["passage"])]
            print(json.dumps({"passage_id": pid, "events": events}), file=target)


if __name__ == "__main__":
    main()
