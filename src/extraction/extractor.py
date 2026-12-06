"""Extract one JSONL event collection per unique passage."""
import argparse
import json
import re
from dataclasses import asdict
from pathlib import Path

from .patterns import RULES, WORDS
from .schema import EventRecord

BREAK = re.compile(r"(?<![A-Z]\.[A-Z]\.)(?<!\bJr\.)(?<!\bSt\.)(?<!\bSr\.)(?<=[.!?])\s+")
QUARTERS = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3,
            "3rd": 3, "fourth": 4, "4th": 4, "overtime": 5}
Q = "|".join(QUARTERS)
PERIOD = re.compile(rf"\b(?:(?P<after>after a scoreless) (?P<skip>{Q}) quarter|"
                    rf"(?P<ordinal>{Q}) quarter|(?:in|into) the (?P<bare>{Q})\b(?! half| drive| play| game)|"
                    r"(?P<ot>overtime))", re.I)
RETURNS = {"interception": "int_return_td", "fumble": "fumble_return_td",
           "kickoff": "kick_return_td", "punt": "punt_return_td"}


def sentences(text):
    start = 0
    for match in BREAK.finditer(text):
        yield start, text[start:match.start()]
        start = match.end()
    if start < len(text):
        yield start, text[start:]


def extract(passage_id, text):
    events = []
    quarter = None
    for index, (offset, sentence) in enumerate(sentences(text)):
        markers = []
        for match in PERIOD.finditer(sentence):
            word = match["skip"] or match["ordinal"] or match["bare"] or match["ot"]
            markers.append((match.start(), min(5, QUARTERS[word.lower()] + bool(match["after"]))))
        candidates = sorted(((m.start(), -m.end(), kind, m) for kind, rule in RULES
                             for m in rule.finditer(sentence)), key=lambda item: item[:2])
        end = -1
        for start, _, kind, match in candidates:
            if start < end:
                continue
            end = match.end()
            fields = match.groupdict()
            period = quarter
            for pos, value in markers:
                if pos <= start or re.match(r"\s+in the\s*$", sentence[end:pos], re.I):
                    period = value
            event_type = RETURNS[fields["kind"]] if kind == "return" else kind
            values = [fields.get("yards") or ("one" if fields.get("one") else None)]
            if kind == "fg_list":
                event_type = "fg"
                values = re.findall(r"\d+", fields["distances"])
            for value in values:
                yards = None if value is None else int(value) if value.isdigit() else WORDS.index(value)
                order = len(events) + 1
                def player(key):
                    name = fields.get(key)
                    return re.sub(r"^(?:QB|TE|WR|RB|CB|LB|S|K) ", "", name) if name else None
                events.append(EventRecord(f"{passage_id}_e{order}", order, index,
                                          (offset + start, offset + end), period, None,
                                          event_type, player("scorer"), player("passer"), yards, match[0]))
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
