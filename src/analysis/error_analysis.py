"""Prepare reproducible §7 samples from frozen inputs and check the P2 review."""
import argparse
import csv
import json
import random
from pathlib import Path

from src.analysis.make_tables import csv_rows
from src.baseline.format import load_records
from src.data.prepare import sha256
from src.eval.drop_eval import get_metrics
from src.eval.evaluate import load_jsonl, score_prediction, write_json

RESULTS = Path("report/results")
WORK = Path("outputs/review")
TAXONOMY = ("missing record", "wrong field value", "spurious record", "name mismatch",
            "wrong operation", "wrong filter", "formatting", "gold noise")
EVIDENCE = ("consistent", "contradicted", "inconclusive")


def verified_inputs():
    manifest = json.loads((RESULTS / "freeze_manifest.json").read_text())
    paths = {Path("data/processed/test.jsonl"): manifest["processed_test_sha256"],
             Path("data/processed/records_test.jsonl"): manifest["records_test_sha256"],
             Path("annotations/gold_events_test.jsonl"): manifest["gold_events_test_sha256"]}
    for system, digest in manifest["predictions_sha256"].items():
        paths[Path(f"outputs/predictions/{system}.jsonl")] = digest
    for path, digest in paths.items():
        if not digest or sha256(path) != digest:
            raise ValueError(f"Missing or changed frozen input: {path}")
    gold = {row["query_id"]: row for row in load_jsonl("data/processed/test.jsonl")}
    predictions = {}
    for system in "ABC":
        rows = load_jsonl(f"outputs/predictions/{system}_test.jsonl")
        predictions[system] = {row["query_id"]: row for row in rows}
        if predictions[system].keys() != gold.keys():
            raise ValueError(f"Test ID mismatch for {system}")
    return gold, predictions


def sample(ids, size):
    return random.Random(42).sample(sorted(ids), size)


def samples(gold, predictions):
    groups = {"ac": [], "errors": [], "ab": []}
    for qid, row in gold.items():
        a, b, c = (predictions[s][qid] for s in "ABC")
        if c["routed"]:
            if not get_metrics(a["prediction"], c["prediction"])[0]:
                groups["ac"].append(qid)
            if not score_prediction(c["prediction"], row["answers"])[0]:
                groups["errors"].append(qid)
        if not get_metrics(a["prediction"], b["prediction"])[0]:
            groups["ab"].append(qid)
    sizes = {"ac": 50, "errors": 30, "ab": 20}
    return {name: sample(ids, sizes[name]) for name, ids in groups.items()}


def prepare(gold, predictions, groups):
    records = load_records("data/processed/records_test.jsonl")
    WORK.mkdir(parents=True, exist_ok=True)
    for name, ids in groups.items():
        with (WORK / f"{name}.jsonl").open("w", encoding="utf-8") as out:
            for qid in ids:
                row = gold[qid]
                case = dict(row, records=records[row["passage_id"]])
                for system in ("AB" if name == "ab" else "AC"):
                    prediction = predictions[system][qid]
                    em, f1 = score_prediction(prediction["prediction"], row["answers"])
                    case[system] = dict(prediction, em=em, f1=f1)
                print(json.dumps(case, ensure_ascii=False), file=out)


def summarize_review(groups, gold, predictions):
    notes = csv_rows("annotations/error_review.csv")
    by_id = {row["query_id"]: row for row in notes}
    if len(notes) != len(by_id) or set(by_id) != set().union(*groups.values()):
        raise ValueError("Expected one review per distinct sampled question")
    summary = {}
    for name, ids in groups.items():
        outcomes = []
        for qid in ids:
            note = by_id[qid]
            if not note["reason"].strip():
                raise ValueError(f"Missing explanation for {qid}")
            if name == "ab" and note["b_evidence"] not in EVIDENCE:
                raise ValueError(f"Missing B evidence assessment for {qid}")
            if name == "errors" and note["label"] not in TAXONOMY:
                raise ValueError(f"Invalid primary error for {qid}")
            systems = "AB" if name == "ab" else "AC"
            correct = [s for s in systems if score_prediction(
                predictions[s][qid]["prediction"], gold[qid]["answers"])[0]]
            outcomes.append({"query_id": qid, "exact_matches": correct})
        summary[name] = outcomes
    labels = [{"query_id": qid, "label": by_id[qid]["label"]} for qid in groups["errors"]]
    with Path("annotations/error_labels.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=["query_id", "label"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(labels)
    write_json(RESULTS / "error_samples.json", {"seed": 42, "reviewer": "AI assistant", **summary})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", action="store_true", help="Validate completed P2 notes and export labels")
    args = parser.parse_args()
    gold, predictions = verified_inputs()
    groups = samples(gold, predictions)
    if args.review:
        summarize_review(groups, gold, predictions)
    else:
        prepare(gold, predictions, groups)


if __name__ == "__main__":
    main()
