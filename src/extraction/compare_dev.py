"""Compare two dev record sets with one router, fallback and set of R4 programs."""
import argparse
from collections import Counter
import json
from pathlib import Path

from src.data.validate_gold import validate
from src.eval.evaluate import score_prediction
from src.qa.executor import execute
from src.qa.router import load_fallback, load_records, route_row


def rows(path):
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source]


def save(path, items):
    with path.open("w", encoding="utf-8") as target:
        for item in items:
            print(json.dumps(item, ensure_ascii=False), file=target)


def compare(questions, fallback, versions, cases, output):
    ids = {q["query_id"] for q in questions}
    if len(ids) != len(questions) or ids != set(fallback):
        raise ValueError("Expected unique dev questions and matching fallback IDs")
    reviewed = [r["query_id"] for r in cases]
    if len(set(reviewed)) != len(reviewed) or not set(reviewed) <= ids:
        raise ValueError("Review IDs must be unique and belong to dev")
    totals = {name: Counter() for name in versions}
    changes = []
    replay = []
    for q in questions:
        result = {"query_id": q["query_id"], "passage_id": q["passage_id"], "question": q["question"]}
        for name, records in versions.items():
            row = route_row(q, records[q["passage_id"]], fallback)
            em, f1 = score_prediction(row["prediction"], q["answers"])
            totals[name].update(em=em, f1=f1, routed=int(row["routed"]))
            result[name] = dict(answer=row["prediction"], routed=row["routed"], em=em, f1=f1)
        if result["v1"]["em"] != result["v2"]["em"]:
            changes.append(result)
    for case in cases:
        result = {k: case[k] for k in ("query_id", "passage_id", "question", "answers", "evidence")}
        for name, records in versions.items():
            answer, reason = execute(case["program"], records[case["passage_id"]])
            em, _ = score_prediction(answer or [], case["answers"])
            result[name] = dict(answer=answer, abstention=reason, em=em)
        replay.append(result)
    save(output / "changed_exact_matches.jsonl", changes)
    save(output / "review_replay.jsonl", replay)
    gained = sum(r["v2"]["em"] for r in changes)
    summary = dict(questions=len(ids), reviewed=len(cases), gained=int(gained),
                   lost=len(changes)-int(gained))
    for name, counts in totals.items():
        summary[name] = dict(
            events=sum(map(len, versions[name].values())), routed=counts["routed"],
            em_pct=round(100 * counts["em"] / len(ids), 3),
            f1_pct=round(100 * counts["f1"] / len(ids), 3),
            replay_exact=int(sum(r[name]["em"] for r in replay)),
            replay_abstentions=dict(Counter(r[name]["abstention"] for r in replay if r[name]["abstention"])),
        )
    (output / "comparison.json").write_text(json.dumps(summary, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("questions", "fallback", "v1", "v2", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--review", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    questions = rows(args.questions)
    passages = {q["passage_id"]: q["passage"] for q in questions}
    validate(rows(args.v2), passages, passages)
    cases = [r for path in args.review for r in rows(path) if r["label"] == "extraction"]
    args.output.mkdir(parents=True, exist_ok=True)
    compare(questions, load_fallback(args.fallback),
            dict(v1=load_records(args.v1), v2=load_records(args.v2)), cases, args.output)


if __name__ == "__main__":
    main()
