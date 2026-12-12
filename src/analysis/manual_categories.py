"""Validate the single P1 review or manage optional independent assignments."""
import argparse
import csv
from collections import Counter
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from src.analysis.categorize import CATEGORIES
from src.analysis.error_analysis import RESULTS, WORK, sample
from src.analysis.make_tables import csv_rows
from src.data.prepare import sha256
from src.eval.evaluate import load_jsonl, write_json

P1 = WORK / "p1"
LABELS = Path("annotations/question_categories.csv")
SUMMARY = RESULTS / "category_agreement.json"
GUIDE = """Label each question independently using the passage for context.
Edit only the category column. Save the original filename as UTF-8 CSV.
Return it privately to R1 before discussing choices or seeing other labels.

Choose the simplest reasoning sufficient for a correct answer.
lookup: read one stated fact, including an explicitly stated quantity.
count: count qualifying items or events, including a period or player filter.
compare/superlative: select an extreme or compare values without computing a gap.
ordering: select by sequence (first/last/nth). A quarter alone is a time filter.
arithmetic: sum, subtract or otherwise calculate from stated values.
multi-step: combine distinct operations, e.g. subtract the shortest from the longest.
other: none of these fit, or the question is too unclear to classify.
"""


def assignments(ids):
    selected = sample(ids, 150)
    return {"R1": selected[:50], "R2": selected[:50], "R3": selected[50:100], "R4": selected[100:]}


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def prepare(gold, groups):
    packets = P1 / "packets"
    packets.mkdir(parents=True, exist_ok=True)
    (P1 / "returns").mkdir(exist_ok=True)
    for role, ids in groups.items():
        path = packets / f"{role}.csv"
        rows = ({"query_id": q, "question": gold[q]["question"], "category": "",
                 "passage": gold[q]["passage"]} for q in ids)
        write_csv(path, ["query_id", "question", "category", "passage"], rows)
        with ZipFile(packets / f"{role}.zip", "w", ZIP_DEFLATED) as archive:
            archive.write(path, path.name)
            archive.writestr("Instructions.txt", GUIDE)


def validate_labels(rows, expected):
    labels = {}
    for row in rows:
        qid = row["query_id"]
        category = row.get("category")
        if qid in labels or category not in CATEGORIES:
            raise ValueError(f"Duplicate ID or invalid category for {qid}")
        labels[qid] = category
    if labels.keys() != set(expected):
        raise ValueError("IDs must match the assigned questions exactly")
    return labels


def read_labels(path, expected):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return validate_labels(csv.DictReader(source), expected)


def single_summary(rows, gold):
    labels = validate_labels(rows, sample(gold, 150))
    if any(r.get("label_source") != "AI review" or not (r.get("reason") or "").strip() for r in rows):
        raise ValueError("Each single-review row needs AI review provenance and a reason")
    counts = Counter(labels.values())
    return {
        "method": "single_ai_review", "n": len(labels),
        "sampling": "random.Random(42).sample(sorted(test_query_ids), 150)",
        "category_counts": {category: counts[category] for category in CATEGORIES},
        "double_labeled": 0, "observed": None, "cohen_kappa": None,
        "limitation": "One AI reviewer supplied all labels. No independent second labels were collected.",
        "categories_sha256": sha256(LABELS),
    }


def single(gold):
    rows = csv_rows(LABELS)
    stats = single_summary(rows, gold)
    P1.mkdir(parents=True, exist_ok=True)
    write_csv(P1 / "review.csv", ["query_id", "question", "category", "label_source", "reason", "passage"],
              (dict(row, question=gold[row["query_id"]]["question"],
                    passage=gold[row["query_id"]]["passage"]) for row in rows))
    write_json(SUMMARY, stats)


def agreement(first, second):
    if not first or first.keys() != second.keys():
        raise ValueError("Agreement requires the same nonempty ID set")
    n = len(first)
    matches = sum(first[q] == second[q] for q in first)
    counts_a, counts_b = Counter(first.values()), Counter(second.values())
    expected = sum(counts_a[c] * counts_b[c] for c in CATEGORIES)
    denominator = n * n - expected
    return {"n": n, "agreements": matches, "observed": matches / n, "chance": expected / n**2,
            "cohen_kappa": (matches * n - expected) / denominator if denominator else None}


def collect(gold, groups):
    paths = {role: P1 / "returns" / f"{role}.csv" for role in groups}
    labels = {role: read_labels(path, groups[role]) for role, path in paths.items()}
    a, b = labels["R1"], labels["R2"]
    stats = agreement(a, b)
    conflicts = [q for q in groups["R1"] if a[q] != b[q]]
    stats["raw_sha256"] = {f"worksheet_{i}": sha256(path) for i, path in enumerate(paths.values(), 1)}
    stats["method"] = "worksheet_agreement"
    stats["limitation"] = "Agreement compares the two original worksheets on 50 shared questions before reconciliation. Reviewer independence is unverified."
    write_json(P1 / "raw_agreement.json", stats)
    print(f"Raw agreement: {stats['agreements']}/{stats['n']}, kappa={stats['cohen_kappa']}")
    decisions = P1 / "adjudication.csv"
    final = {**a, **labels["R3"], **labels["R4"]}
    if conflicts:
        fields = ["query_id", "question", "R1", "R2", "category"]
        if not decisions.exists():
            write_csv(decisions, fields, (dict(query_id=q, question=gold[q]["question"],
                                               R1=a[q], R2=b[q], category="") for q in conflicts))
            raise SystemExit(f"Resolve {len(conflicts)} disagreements in {decisions} and rerun collect")
        with decisions.open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                q = row["query_id"]
                if q not in conflicts or (row["R1"], row["R2"]) != (a[q], b[q]):
                    raise ValueError("Adjudication belongs to a different set of raw labels")
        final.update(read_labels(decisions, conflicts))
    write_csv(LABELS, ["query_id", "category", "label_source"],
              (dict(query_id=q, category=final[q], label_source="worksheet") for q in sorted(final)))
    stats.update(disagreements=len(conflicts), category_counts=dict(sorted(Counter(final.values()).items())))
    stats.update(adjudicated_count=len(final), categories_sha256=sha256(LABELS))
    write_json(SUMMARY, stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["single", "prepare", "collect"])
    args = parser.parse_args()
    path = Path("data/processed/test.jsonl")
    manifest = json.loads((RESULTS / "freeze_manifest.json").read_text())
    if sha256(path) != manifest["processed_test_sha256"]:
        raise ValueError("Test split hash mismatch")
    gold = {row["query_id"]: row for row in load_jsonl(path)}
    if args.action == "single":
        single(gold)
    elif args.action == "prepare":
        prepare(gold, assignments(gold))
    else:
        collect(gold, assignments(gold))


if __name__ == "__main__":
    main()
