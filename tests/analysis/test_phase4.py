import json
from zipfile import ZipFile

import pytest

from src.analysis import manual_categories as p1
from src.analysis.make_tables import build_tables, csv_rows
from src.analysis.review_tables import manual_inputs


def test_single_review_preserves_provenance_and_has_no_agreement(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p1.LABELS.parent.mkdir()
    gold = {str(i): dict(query_id=str(i), question="Who scored?", passage="Kim scored.",
                         passage_id=str(i), answers=[["Kim"]], answer_type="span") for i in range(151)}
    rows = [dict(query_id=q, category="lookup", label_source="AI review", reason="Named scorer.")
            for q in p1.sample(gold, 150)]
    p1.write_csv(p1.LABELS, rows[0].keys(), rows)
    p1.single(gold)
    labels, stats = manual_inputs(gold)
    assert stats["category_counts"]["lookup"] == stats["n"] == 150
    assert stats["double_labeled"] == 0
    assert stats["observed"] is stats["cohen_kappa"] is None
    assert len(csv_rows(p1.P1 / "review.csv")) == 150
    predictions = [dict(query_id=q, prediction=["Kim"], routed=False, template_id=None) for q in gold]
    report = build_tables(list(gold.values()), {"A": predictions, "C": predictions},
                          manual=labels, resamples=10)
    table = report["tables"]["4_categories"]
    assert table["manual_status"] == "single AI review"
    for system in ("A", "C"):
        assert {r["label_source"]: r["n"] for r in table["rows"] if r["system"] == system} == {
            "AI review": 150, "heuristic": 151}
    stats["cohen_kappa"] = 1
    p1.write_json(p1.SUMMARY, stats)
    with pytest.raises(ValueError, match="Revalidate"):
        manual_inputs(gold)
    with pytest.raises(ValueError, match="Duplicate"):
        p1.single_summary(rows + rows[:1], gold)
    with pytest.raises(ValueError, match="exactly"):
        p1.single_summary(rows[1:], gold)
    rows[0]["reason"] = ""
    with pytest.raises(ValueError, match="reason"):
        p1.single_summary(rows, gold)


def test_blind_assignments_and_pre_adjudication_kappa(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "annotations").mkdir()
    gold = {str(i): {"question": "Who scored?", "passage": "Example"} for i in range(200)}
    groups = p1.assignments(gold)
    assert groups == p1.assignments(reversed(gold))
    assert groups["R1"] == groups["R2"]
    assert len(set().union(*groups.values())) == 150
    p1.prepare(gold, groups)
    for role, ids in groups.items():
        path = p1.P1 / "packets" / f"{role}.csv"
        with ZipFile(path.with_suffix(".zip")) as archive:
            assert archive.read(path.name) == path.read_bytes()
        rows = csv_rows(path)
        assert len(rows) == len(ids) == 50
        assert all(row["category"] == "" for row in rows)
        for i, row in enumerate(rows):
            row["category"] = "count" if i < 25 else "lookup"
        if role == "R2":
            rows[0]["category"] = "lookup"
        p1.write_csv(p1.P1 / "returns" / path.name, rows[0].keys(), reversed(rows))
    with pytest.raises(SystemExit, match="Resolve 1"):
        p1.collect(gold, groups)
    assert not (tmp_path / "annotations/question_categories.csv").exists()
    conflicts = p1.P1 / "adjudication.csv"
    rows = csv_rows(conflicts)
    rows[0]["category"] = "other"
    p1.write_csv(conflicts, rows[0].keys(), rows)
    p1.collect(gold, groups)
    stats = json.loads((p1.RESULTS / "category_agreement.json").read_text())
    assert stats["cohen_kappa"] == pytest.approx(0.96)
    assert stats["agreements"] == 49
    labels = p1.read_labels(tmp_path / "annotations/question_categories.csv", set().union(*groups.values()))
    assert labels[groups["R1"][0]] == "other"


def test_no_variation_has_undefined_kappa():
    labels = {"a": "lookup", "b": "lookup"}
    assert p1.agreement(labels, labels)["cohen_kappa"] is None


@pytest.mark.parametrize("value", ["", "unrecognized"])
def test_invalid_manual_labels_are_rejected(tmp_path, value):
    path = tmp_path / "answers.csv"
    path.write_text(f"query_id,category\n1,{value}\n")
    with pytest.raises(ValueError):
        p1.read_labels(path, ["1"])


def test_hypothesis_subsets_share_c_routing_and_separate_lookup_sources():
    from src.analysis.review_tables import hypothesis_subsets

    gold = {str(i): dict(query_id=str(i), passage_id="p", answer_type=kind,
                         question="Who scored?" if i != 3 else "Who scored first?", answers=[["1"]])
            for i, kind in enumerate(["number", "number", "span", "spans", "date"])}
    predictions = {s: {q: dict(query_id=q, prediction=["0" if s == "B" and q == "0" else "1"],
                              routed=s == "C" and q == "0") for q in gold} for s in "ABC"}
    manual = [dict(query_id=q, category="lookup") for q in ("0", "3", "4")]
    result = hypothesis_subsets(gold, predictions, manual)
    for system in "ABC":
        rows = [r for r in result["rows"] if r["system"] == system]
        assert [r["n"] for r in rows] == [2, 1, 1, 1]
        assert rows[1]["em_difference_vs_A"] == (-100 if system == "B" else 0)
