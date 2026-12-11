"""Reproduce the R1 internal-dev analysis from the delivered A/B/C predictions."""
import argparse
import json
from collections import Counter
from pathlib import Path

from src.analysis.make_tables import build_tables, render_markdown
from src.data.prepare import sha256
from src.eval.evaluate import load_jsonl, score_rows, summarize, write_json
from src.qa.router import load_records, route_row


def audit_predictions(gold, predictions):
    ids = {row["query_id"] for row in gold}
    indexed = {}
    scores = {}
    for system, rows in predictions.items():
        indexed[system] = {row["query_id"]: row for row in rows}
        if indexed[system].keys() != ids:
            raise ValueError(f"{system} predictions must cover exactly the dev IDs")
        scores[system] = score_rows(gold, rows)
    errors = []
    for i, row in enumerate(gold):
        qid = row["query_id"]
        c = indexed["C"][qid]
        if type(c.get("routed")) is not bool:
            raise ValueError(f"Missing routing decision: {qid}")
        if not c["routed"]:
            if c["prediction"] != indexed["A"][qid]["prediction"]:
                raise ValueError(f"Fallback differs from A: {qid}")
            continue
        if scores["C"][i]["em"] == 0:
            errors.append({
                "query_id": qid, "passage_id": row["passage_id"], "question": row["question"],
                "answers": row["answers"], "template_id": c["template_id"], "program": c["program"],
                "predictions": {s: index[qid]["prediction"] for s, index in indexed.items()},
                "scores": {s: {k: values[i][k] for k in ("em", "f1")} for s, values in scores.items()},
                "label": None,
            })
    return indexed, scores, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enabled-templates", nargs="*", choices=[f"T{i}" for i in range(1, 8)],
                        help="Use the same template IDs as the router for replay and oracle evaluation")
    args = parser.parse_args()
    enabled = None if args.enabled_templates is None else set(args.enabled_templates)
    data = Path("data/processed")
    out = Path("outputs/dev_audit")
    paths = {"questions": data / "dev.jsonl", "records": data / "records_dev.jsonl",
             "annotations": Path("annotations/gold_events_dev.jsonl"),
             "data_stats": Path("outputs/data_stats.json"),
             "extraction": Path("outputs/extraction_metrics_dev.json")}
    for system in "ABC":
        paths[system] = Path(f"outputs/predictions/{system}_dev.jsonl")
    gold = load_jsonl(paths["questions"])
    predictions = {s: load_jsonl(paths[s]) for s in "ABC"}
    indexed, scores, errors = audit_predictions(gold, predictions)
    fallback = {qid: row["prediction"] for qid, row in indexed["A"].items()}
    records = load_records(paths["records"])
    if records.keys() != {row["passage_id"] for row in gold}:
        raise ValueError("Dev records do not cover the dev passage set")
    for row in gold:
        replay = route_row(row, records[row["passage_id"]], fallback, enabled)
        delivered = indexed["C"][row["query_id"]]
        if any(key not in delivered or delivered[key] != value for key, value in replay.items()):
            raise ValueError("C_dev differs from the current router and input files")

    annotated = load_records(paths["annotations"])
    if not annotated or annotated.keys() - records.keys():
        raise ValueError("Oracle annotations must identify internal-dev passages")
    oracle = [route_row(row, annotated[row["passage_id"]], fallback, enabled) for row in gold
              if row["passage_id"] in annotated]
    tables = build_tables(gold, predictions,
                          data_stats=json.loads(paths["data_stats"].read_text()),
                          extraction=json.loads(paths["extraction"].read_text()), oracle=oracle)
    tables["enabled_templates"] = sorted(enabled) if enabled is not None else None
    tables["split"] = "internal dev"
    tables["input_sha256"] = {k: sha256(v) for k, v in paths.items()}
    tables["oracle_passages"] = len(annotated)
    write_json(out / "tables.json", tables)
    (out / "tables.md").write_text(render_markdown(tables), encoding="utf-8")
    for system, rows in scores.items():
        write_json(out / f"{system}_evaluation.json", summarize(rows))
    for name, rows in (("routed_errors", errors), ("C_oracle_dev", oracle)):
        with (out / f"{name}.jsonl").open("w", encoding="utf-8") as handle:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False), file=handle)
    print(f"Validated {len(gold)} dev questions; {len(errors)} routed EM errors. "
          f"Oracle rehearsal: {len(oracle)} questions from {len(annotated)} dev passages.")
    print("Routed EM errors by template:", dict(Counter(row["template_id"] for row in errors)))


if __name__ == "__main__":
    main()
