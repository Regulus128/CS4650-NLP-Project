"""Generate plan §8 tables; unavailable inputs are explicitly marked pending."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

from src.analysis.categorize import CATEGORIES
from src.eval.evaluate import aggregate, load_jsonl, score_rows, summarize, write_json
from src.eval.significance import compare


def csv_rows(path):
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def pending(reason):
    return {"status": "pending", "reason": reason, "rows": []}


def build_tables(gold, predictions, *, data_stats=None, manual=None, extraction=None,
                 oracle=None, errors=None, resamples=10000, seed=42):
    if not {"A", "C"} <= predictions.keys():
        raise ValueError("A and C predictions are required for comparable dev/test tables")
    scores = {name: score_rows(gold, rows) for name, rows in predictions.items()}
    if any(r["missing_prediction"] for rows in scores.values() for r in rows):
        raise ValueError("Tables require complete predictions for each supplied system")
    if any(r["routed"] is None for r in scores["C"]):
        raise ValueError("C predictions must include routed for every question")
    valid_templates = {f"T{i}" for i in range(1, 11)}
    for row in predictions["C"]:
        if "template_id" not in row:
            raise ValueError("C predictions must include template_id (T1–T10 or null)")
        template = row["template_id"]
        if template is not None and (not isinstance(template, str) or template not in valid_templates):
            raise ValueError("template_id must be T1–T10 or null")
        if row["routed"] and template is None:
            raise ValueError("Routed C predictions require a non-null template_id")
    tables = {}
    if data_stats:
        tables["1_data"] = {"rows": [{"split": name, **counts} for name, counts in data_stats["splits"].items()]}
    else:
        tables["1_data"] = pending("Supply --data-stats for all-split counts")
    tables["2_main"] = {"rows": [{"system": name, **aggregate(rows),
        "significance_vs_A": compare(scores["A"], rows, resamples, seed) if name != "A" else None}
        for name, rows in scores.items()]}
    routed = {r["query_id"] for r in scores["C"] if r["routed"]}
    restricted = {name: [r for r in rows if r["query_id"] in routed] for name, rows in scores.items()}
    tables["3_routed"] = {"routing_rate": len(routed) / len(gold), "rows": [
        {"system": name, **aggregate(rows), "significance_vs_A":
         compare(restricted["A"], rows, resamples, seed) if routed and name != "A" else None}
        for name, rows in restricted.items()]}
    category_rows = []
    for name, rows in scores.items():
        for category, metrics in summarize(rows)["by_category"].items():
            category_rows.append({"label_source": "heuristic", "system": name, "category": category, **metrics})
    manual_status = "pending: adjudicated category CSV"
    if manual is not None:
        sources = {row.get("label_source", "manual") for row in manual}
        if len(sources) != 1 or not sources <= {"manual", "AI review", "worksheet"}:
            raise ValueError("Category labels require one consistent review source")
        source = sources.pop()
        manual_status = {"AI review": "single AI review", "worksheet": "reconciled worksheets", "manual": "provided"}[source]
        known = {r["query_id"] for r in gold}
        labels = {}
        for row in manual:
            qid, category = row["query_id"], row["category"]
            if qid in labels or category not in CATEGORIES or qid not in known:
                raise ValueError("Reviewed categories require unique known IDs and valid categories")
            labels[qid] = category
        for name, rows in scores.items():
            groups = defaultdict(list)
            for row in rows:
                if row["query_id"] in labels:
                    groups[labels[row["query_id"]]].append(row)
            category_rows.extend({"label_source": source, "system": name, "category": k, **aggregate(v)} for k, v in sorted(groups.items()))
    tables["4_categories"] = {"manual_status": manual_status, "rows": category_rows}
    c_predictions = {r["query_id"]: r for r in predictions["C"]}
    template_groups = defaultdict(set)
    for qid, prediction in c_predictions.items():
        template = prediction["template_id"]
        if template is not None:
            template_groups[template].add(qid)
    tables["5_templates"] = {"status": "complete",
        "scope": "matched includes executor abstentions; routed includes only C answers; coverage denominator is all gold questions",
        "rows": [{"template_id": template, "subset": subset, "system": name,
                  "matched_n": len(matched), "routed_n": len(matched & routed),
                  "routing_rate_within_template": len(matched & routed) / len(matched),
                  "coverage": len(ids) / len(gold),
                  **aggregate([r for r in rows if r["query_id"] in ids])}
                 for template, matched in sorted(template_groups.items(), key=lambda item: int(item[0][1:]))
                 for subset, ids in (("matched", matched), ("routed", matched & routed))
                 for name, rows in scores.items()]}
    tables["6_extraction"] = {"rows": [{"split": k, **v} for k, v in extraction.items()]} if extraction is not None else pending("R3 extraction metrics unavailable")
    oracle_rows = []
    for name, rows in scores.items():
        if name == "A":
            continue
        optimistic = [{"query_id": a["query_id"], "em": max(a["em"], b["em"]), "f1": max(a["f1"], b["f1"])} for a, b in zip(scores["A"], rows)]
        if name == "C":
            oracle_rows.append({"system": "Router-oracle", **aggregate(optimistic)})
    if oracle is not None:
        ids = {r["query_id"] for r in oracle}
        if not ids:
            raise ValueError("Oracle predictions are empty")
        # Require every question from the selected passages, not a cherry-picked subset.
        selected_passages = {r["passage_id"] for r in gold if r["query_id"] in ids}
        expected = {r["query_id"] for r in gold if r["passage_id"] in selected_passages}
        if ids != expected:
            raise ValueError("C-oracle must cover all questions in its selected passages")
        oracle_scores = score_rows(gold, oracle, ids)
        oracle_rows.extend([{"system": "C (oracle passages)", **aggregate([r for r in scores["C"] if r["query_id"] in ids])},
                            {"system": "C-oracle", **aggregate(oracle_scores)}])
    tables["7_oracles"] = {"C_oracle_status": "provided" if oracle is not None else "pending: gold-record predictions",
        "router_oracle_note": "Independent per-question maxima for EM/F1; an upper bound, not a deployable router.", "rows": oracle_rows}
    if errors is not None:
        valid_ids = {r["query_id"] for r in gold}
        if any(r.get("query_id") not in valid_ids or not r.get("label") for r in errors):
            raise ValueError("Error labels need known query_id and nonempty label")
        counts = Counter(r["label"] for r in errors)
        tables["8_errors"] = {"rows": [{"label": k, "count": v} for k, v in sorted(counts.items())]}
    else:
        tables["8_errors"] = pending("Manual error labels unavailable")
    return {"metric_scale": "EM/F1 percent; coverage/routing fractions; CI differences percentage points",
            "systems": list(scores), "tables": tables}


def render_markdown(report):
    lines = ["# Evaluation tables", "", report["metric_scale"], ""]
    def cell(value):
        text = json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value) if value is not None else "—"
        return text.replace("|", "\\|").replace("\n", " ")
    for name, table in report["tables"].items():
        lines.extend([f"## {name}", ""])
        lines.extend(f"{key}: {cell(value)}\n" for key, value in table.items() if key != "rows")
        rows = table["rows"]
        if rows:
            keys = list(dict.fromkeys(k for row in rows for k in row))
            lines.extend(["| " + " | ".join(keys) + " |", "| " + " | ".join("---" for _ in keys) + " |"])
            lines.extend("| " + " | ".join(cell(row.get(k)) for k in keys) + " |" for row in rows)
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", required=True)
    parser.add_argument("--a", required=True)
    parser.add_argument("--b")
    parser.add_argument("--c", required=True)
    parser.add_argument("--data-stats")
    parser.add_argument("--manual-categories")
    parser.add_argument("--extraction-metrics")
    parser.add_argument("--oracle")
    parser.add_argument("--error-labels")
    parser.add_argument("--output-dir", default="outputs/tables")
    parser.add_argument("--resamples", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    predictions = {name: load_jsonl(path) for name, path in (("A", args.a), ("B", args.b), ("C", args.c)) if path}
    def optional_json(path):
        return json.loads(Path(path).read_text(encoding="utf-8")) if path else None
    report = build_tables(load_jsonl(args.gold), predictions,
        data_stats=optional_json(args.data_stats), manual=csv_rows(args.manual_categories) if args.manual_categories else None,
        extraction=optional_json(args.extraction_metrics), oracle=load_jsonl(args.oracle) if args.oracle else None,
        errors=csv_rows(args.error_labels) if args.error_labels else None, resamples=args.resamples, seed=args.seed)
    report["inputs"] = {k: v for k, v in vars(args).items() if k != "output_dir"}
    output = Path(args.output_dir)
    write_json(output / "tables.json", report)
    (output / "tables.md").write_text(render_markdown(report), encoding="utf-8")
    print(f"Wrote {output / 'tables.json'} and {output / 'tables.md'}")


if __name__ == "__main__":
    main()
