"""Evaluate project JSONL predictions using unmodified official DROP metrics."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from src.analysis.categorize import categorize
from src.eval.drop_eval import get_metrics


def load_jsonl(path):
    rows, seen = [], set()
    with Path(path).open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_no}: expected an object")
            qid = row.get("query_id")
            if not isinstance(qid, str) or not qid or qid in seen:
                raise ValueError(f"{path}:{line_no}: invalid or duplicate query_id")
            seen.add(qid)
            rows.append(row)
    if not rows:
        raise ValueError(f"Empty JSONL file: {path}")
    return rows


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def read_subset(path):
    if path is None:
        return None
    ids = {line.strip() for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()}
    if not ids:
        raise ValueError("Subset file is empty")
    return ids


def score_prediction(prediction, answers):
    """Return independent max EM/F1 on a 0–1 scale, skipping empty golds."""
    if not isinstance(prediction, list) or not all(isinstance(s, str) for s in prediction):
        raise ValueError("prediction must be a list of strings")
    if not isinstance(answers, list) or not answers:
        raise ValueError("answers must be a nonempty list of alternatives")
    em, f1 = 0.0, 0.0
    for gold in answers:
        if not isinstance(gold, list) or not gold or not all(isinstance(s, str) for s in gold):
            raise ValueError("Each gold alternative must be a nonempty list of strings")
        if not gold[0].strip():
            continue  # Exact upstream evaluate_json convention.
        current_em, current_f1 = get_metrics(prediction, gold)
        em, f1 = max(em, float(current_em)), max(f1, float(current_f1))
    return em, f1


def score_rows(gold_rows, prediction_rows, subset=None):
    gold = {r["query_id"]: r for r in gold_rows}
    predictions = {r["query_id"]: r for r in prediction_rows}
    if len(gold) != len(gold_rows) or len(predictions) != len(prediction_rows):
        raise ValueError("Duplicate query_id")
    if predictions.keys() - gold.keys():
        raise ValueError("Predictions contain IDs absent from gold")
    if subset is not None and subset - gold.keys():
        raise ValueError("Subset contains IDs absent from gold")
    for pred in prediction_rows:
        if "routed" in pred and not isinstance(pred["routed"], bool):
            raise ValueError("routed must be a boolean when present")
        if not isinstance(pred.get("prediction"), list) or not all(isinstance(s, str) for s in pred["prediction"]):
            raise ValueError("prediction must be a list of strings")
    scored = []
    for qid, row in gold.items():
        if subset is not None and qid not in subset:
            continue
        pred = predictions.get(qid)
        em, f1 = score_prediction(pred["prediction"] if pred else [], row["answers"])
        scored.append(dict(query_id=qid, em=em, f1=f1, answer_type=row["answer_type"],
                           category=categorize(row["question"]),
                           routed=pred.get("routed") if pred else None,
                           missing_prediction=pred is None,
                           abstain_reason=pred.get("abstain_reason") if pred else None))
    if not scored:
        raise ValueError("No questions selected")
    return scored


def aggregate(rows):
    n = len(rows)
    return {"n": n, "em": 100 * sum(r["em"] for r in rows) / n if n else None,
            "f1": 100 * sum(r["f1"] for r in rows) / n if n else None}


def summarize(rows):
    result = {"metric_scale": "percent", "overall": aggregate(rows),
              "missing_predictions": sum(r["missing_prediction"] for r in rows)}
    for field in ("answer_type", "category", "routed"):
        groups = defaultdict(list)
        for row in rows:
            value = row[field]
            key = "unknown" if value is None else str(value).lower() if isinstance(value, bool) else value
            groups[key].append(row)
        result[f"by_{field}"] = {k: aggregate(v) for k, v in sorted(groups.items())}
    result["routing_rate"] = sum(r["routed"] is True for r in rows) / len(rows)
    result["routing_metadata_complete"] = all(r["routed"] is not None for r in rows)
    result["abstain_reasons"] = dict(Counter(r["abstain_reason"] for r in rows if r["abstain_reason"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pred", required=True)
    parser.add_argument("--gold", required=True)
    parser.add_argument("--subset", help="One processed query_id per line")
    parser.add_argument("--output")
    args = parser.parse_args()
    result = summarize(score_rows(load_jsonl(args.gold), load_jsonl(args.pred), read_subset(args.subset)))
    if args.output:
        write_json(args.output, result)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
