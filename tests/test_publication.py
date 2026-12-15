"""Checks that work in a public checkout without predictions, models or DROP."""
import json
from pathlib import Path

from scripts import demo
from src.analysis.make_tables import render_markdown
from src.data.prepare import sha256


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "report" / "results"


def result(filename):
    return json.loads((RESULTS / filename).read_text(encoding="utf-8"))


def test_symbolic_example(capsys):
    demo.main()
    assert capsys.readouterr().out.splitlines()[-1] == "T1 (max) → 43"


def test_released_annotation_hashes():
    manifest = result("freeze_manifest.json")
    dev = "annotations/gold_events_dev.jsonl"
    assert sha256(ROOT / dev) == manifest["dev_input_sha256"][dev]
    assert sha256(ROOT / "annotations/gold_events_test.jsonl") == manifest["gold_events_test_sha256"]
    agreement = result("category_agreement.json")
    assert sha256(ROOT / "annotations/question_categories.csv") == agreement["categories_sha256"]


def test_main_table_matches_individual_scores_and_comparisons():
    rows = result("tables.json")["tables"]["2_main"]["rows"]
    assert [row["system"] for row in rows] == ["A", "B", "C"]
    for row in rows:
        system = row["system"]
        scores = result(f"{system}_test.json")
        assert scores["missing_predictions"] == 0
        assert scores["overall"] == {key: row[key] for key in ("n", "em", "f1")}
        if system != "A":
            comparison = result(f"A_vs_{system}.json")
            assert comparison.pop("missing_predictions") == {"a": 0, "b": 0}
            assert comparison == row["significance_vs_A"]


def test_published_tables_match_json():
    markdown = (RESULTS / "tables.md").read_text(encoding="utf-8")
    assert markdown == render_markdown(result("tables.json")).rstrip() + "\n"
