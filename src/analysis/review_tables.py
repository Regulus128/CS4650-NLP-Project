"""Integrate reviewed post-freeze inputs while checking the published main scores."""
import argparse
import json
from pathlib import Path

from src.analysis.error_analysis import RESULTS, TAXONOMY, sample, samples, verified_inputs
from src.analysis.make_tables import build_tables, csv_rows, render_markdown
from src.analysis.manual_categories import LABELS, SUMMARY, single_summary, validate_labels
from src.data.prepare import sha256
from src.eval.evaluate import aggregate, load_jsonl, score_rows, write_json
from src.extraction.eval_extraction import evaluate, load


TEST_METRICS = RESULTS / "extraction_metrics_test.json"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def extraction_metrics(manifest):
    for path in ("data/processed/records_dev.jsonl", "annotations/gold_events_dev.jsonl",
                 "outputs/data_stats.json"):
        if sha256(Path(path)) != manifest["dev_input_sha256"][path]:
            raise ValueError(f"Dev input differs from the manifest: {path}")
    metrics = {}
    for split in ("dev", "test"):
        references = load(Path(f"annotations/gold_events_{split}.jsonl"))
        records = load(Path(f"data/processed/records_{split}.jsonl"))
        metrics[split] = evaluate(references, records)
    delivered = read_json(TEST_METRICS)
    if delivered != {"test": metrics["test"]}:
        raise ValueError("Delivered test extraction metrics differ from the frozen evaluation")
    return {"dev": metrics["dev"], "test": delivered["test"]}


def manual_inputs(gold):
    if not LABELS.exists() and not SUMMARY.exists():
        return None, None
    stats = read_json(SUMMARY)
    rows = csv_rows(LABELS)
    if stats.get("method") == "single_ai_review" or any(r.get("label_source") == "AI review" for r in rows):
        if stats != single_summary(rows, gold):
            raise ValueError("Revalidate the single P1 review before updating Table 4")
    else:
        validate_labels(rows, sample(gold, 150))
        if sha256(LABELS) != stats["categories_sha256"]:
            raise ValueError("Collect the P1 responses again before updating Table 4")
    return rows, stats


def hypothesis_subsets(gold, predictions, manual):
    """Use primary answer types and identical IDs across systems for H2/H4."""
    scores = {s: score_rows(list(gold.values()), list(rows.values()))
              for s, rows in predictions.items()}
    numbers = {r["query_id"] for r in scores["A"] if r["answer_type"] == "number"}
    spans = {r["query_id"] for r in scores["A"] if r["answer_type"] in {"span", "spans"}}
    routed = {r["query_id"] for r in scores["C"] if r["routed"]}
    subsets = {
        "H2 numeric": numbers,
        "H2 routed numeric": numbers & routed,
        "H4 heuristic lookup spans": spans & {r["query_id"] for r in scores["A"] if r["category"] == "lookup"},
    }
    if manual:
        subsets["H4 reviewed lookup spans"] = spans & {r["query_id"] for r in manual if r["category"] == "lookup"}
    rows = []
    for subset, ids in subsets.items():
        metrics = {s: aggregate([r for r in items if r["query_id"] in ids]) for s, items in scores.items()}
        for system, values in metrics.items():
            delta = {f"{key}_difference_vs_A": values[key] - metrics["A"][key] if ids else None
                     for key in ("em", "f1")}
            rows.append(dict(subset=subset, system=system, **values, **delta))
    return {"scope": "Primary answer types. Spans include single and multiple spans. Routing is defined by C.",
            "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Also update the reviewed copies in report/results")
    args = parser.parse_args()
    manifest = read_json(RESULTS / "freeze_manifest.json")
    gold, predictions = verified_inputs()
    extraction = extraction_metrics(manifest)
    manual, agreement = manual_inputs(gold)
    groups = samples(gold, predictions)
    previous = read_json(RESULTS / "tables.json")
    inputs = previous["inputs"].copy()
    inputs.update(extraction_metrics="report/results/extraction_metrics.json",
                  extraction_metrics_test=str(TEST_METRICS),
                  error_labels="annotations/error_labels.csv",
                  manual_categories=str(LABELS) if manual else None)
    oracle = load_jsonl("outputs/predictions/C_oracle_test.jsonl")
    approved = load(Path("annotations/gold_events_test.jsonl"))
    expected = {qid for qid, row in gold.items() if row["passage_id"] in approved}
    if {r["query_id"] for r in oracle} != expected:
        raise ValueError("Oracle must cover every question on the approved passages")
    errors = csv_rows(inputs["error_labels"])
    if len(errors) != 30 or {r["query_id"] for r in errors} != set(groups["errors"]):
        raise ValueError("Expected one label per P2(b) question")
    review = {row["query_id"]: row for row in csv_rows("annotations/error_review.csv")}
    for row in errors:
        if row["label"] not in TAXONOMY or row["label"] != review[row["query_id"]]["label"]:
            raise ValueError("Error labels differ from the reviewed cases")
    report = build_tables(list(gold.values()), {s: list(rows.values()) for s, rows in predictions.items()},
                          data_stats=read_json(inputs["data_stats"]), manual=manual,
                          extraction=extraction, oracle=oracle, errors=errors,
                          seed=inputs["seed"], resamples=inputs["resamples"])
    report["inputs"] = inputs
    tables = report["tables"]
    tables["9_hypothesis_subsets"] = hypothesis_subsets(gold, predictions, manual)
    for key in ("1_data", "2_main", "3_routed", "5_templates", "7_oracles"):
        if tables[key] != previous["tables"][key]:
            raise ValueError(f"Published results changed in {key}")
    if agreement:
        if "limitation" in agreement:
            tables["4_categories"]["scope"] = agreement["limitation"]
        tables["4_categories"]["raw_agreement"] = agreement["observed"]
        tables["4_categories"]["cohen_kappa"] = agreement["cohen_kappa"]
    tables["8_errors"]["scope"] = "AI review of 30 sampled routed C exact-match errors, one primary label per ID"
    destinations = [Path("outputs/tables/test")]
    if args.publish:
        destinations.append(RESULTS)
    for folder in destinations:
        write_json(folder / "extraction_metrics.json", extraction)
        write_json(folder / "tables.json", report)
        (folder / "tables.md").write_text(render_markdown(report).rstrip() + "\n", encoding="utf-8")
    print("Verified main scores, routed comparisons, template results and oracles.")


if __name__ == "__main__":
    main()
