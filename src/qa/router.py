"""Write System C predictions from processed questions and passage event records."""
import argparse
from collections import Counter
from collections.abc import Mapping, Sequence, Set
import json
from pathlib import Path

from src.eval.evaluate import load_jsonl
from src.extraction.schema import EventRecord

from .executor import execute
from .parser import is_unsupported, parse


def route_row(
    row: dict,
    events: Sequence[EventRecord],
    fallback: Mapping[str, list[str]],
    enabled_templates: Set[str] | None = None,
) -> dict:
    query_id = row["query_id"]
    question = row["question"]
    parsed = parse(question)
    if parsed is None:
        answer = None
        reason = "unsupported" if is_unsupported(question) else "no_parse"
    elif enabled_templates is not None and parsed.template_id not in enabled_templates:
        answer = None
        reason = "template_disabled"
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
    parser.add_argument("--enabled-templates", nargs="*", choices=tuple(f"T{i}" for i in range(1, 8)),
                        help="Templates allowed to override A (default: all; pass no IDs to disable all)")
    parser.add_argument("--output", required=True, type=Path, help="System C predictions JSONL")
    args = parser.parse_args()

    questions = load_jsonl(args.questions)
    fallback = load_fallback(args.fallback)
    if args.fallback is not None:
        question_ids = {row["query_id"] for row in questions}
        missing_ids = question_ids - fallback.keys()
        unexpected_ids = fallback.keys() - question_ids
        if missing_ids or unexpected_ids:
            parser.error(f"fallback query IDs must match the question split: "
                         f"{len(missing_ids)} missing, {len(unexpected_ids)} unexpected")

    records = load_records(args.records)
    enabled_templates = set(args.enabled_templates) if args.enabled_templates is not None else None
    predictions = [route_row(row, records.get(row["passage_id"], ()), fallback, enabled_templates)
                   for row in questions]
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
