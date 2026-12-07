"""Write System C predictions from processed questions and passage event records."""
import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
import json
from pathlib import Path

from src.eval.evaluate import load_jsonl
from src.extraction.schema import EventRecord

from .executor import execute
from .parser import is_unsupported, parse


def route_row(row: dict, events: Sequence[EventRecord], fallback: Mapping[str, list[str]]) -> dict:
    query_id = row["query_id"]
    question = row["question"]
    parsed = parse(question)
    if parsed is None:
        answer = None
        reason = "unsupported" if is_unsupported(question) else "no_parse"
    else:
        answer, reason = execute(parsed.program, events)
    return {
        "query_id": query_id,
        "prediction": answer if answer is not None else fallback.get(query_id, []),
        "system": "C",
        "routed": answer is not None,
        "program": parsed.program if parsed else None,
        "abstain_reason": reason,
        "template_id": parsed.template_id if parsed else None,
    }


def load_records(path: Path) -> dict[str, list[EventRecord]]:
    records = {}
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            passage_id = row["passage_id"]
            if passage_id in records:
                raise ValueError(f"{path}:{line_no}: duplicate passage_id {passage_id!r}")
            records[passage_id] = [EventRecord(**event) for event in row["events"]]
    return records


def load_fallback(path: Path | None) -> dict[str, list[str]]:
    if path is None:
        return {}
    predictions = {}
    for row in load_jsonl(path):
        prediction = row.get("prediction")
        if not isinstance(prediction, list) or not all(isinstance(value, str) for value in prediction):
            raise ValueError(f"{path}: prediction for {row['query_id']!r} must be a list of strings")
        predictions[row["query_id"]] = prediction
    return predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", required=True, type=Path, help="Processed questions JSONL")
    parser.add_argument("--records", required=True, type=Path, help="Extractor records JSONL")
    parser.add_argument("--fallback", type=Path, help="System A predictions JSONL")
    parser.add_argument("--output", required=True, type=Path, help="System C predictions JSONL")
    args = parser.parse_args()

    questions = load_jsonl(args.questions)
    records = load_records(args.records)
    fallback = load_fallback(args.fallback)
    predictions = [route_row(row, records.get(row["passage_id"], ()), fallback) for row in questions]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        for row in predictions:
            print(json.dumps(row, ensure_ascii=False), file=handle)

    routed = sum(row["routed"] for row in predictions)
    abstentions = Counter(row["abstain_reason"] for row in predictions if not row["routed"])
    print(json.dumps({"questions": len(predictions), "routed": routed,
                      "routing_rate": routed / len(predictions), "abstain_reasons": abstentions}, sort_keys=True))


if __name__ == "__main__":
    main()
