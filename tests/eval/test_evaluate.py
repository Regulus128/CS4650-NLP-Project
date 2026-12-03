import json

import pytest

from src.eval.drop_eval import evaluate_json
from src.eval.evaluate import load_jsonl, score_prediction, score_rows, summarize


def gold():
    return [dict(query_id="q1", passage_id="p1", question="Who scored first?", answer_type="span", answers=[["Tom Brady"], ["Brady"]]),
            dict(query_id="q2", passage_id="p2", question="How many field goals were scored?", answer_type="number", answers=[["2"]])]


def test_multiple_golds_missing_predictions_and_breakdowns():
    rows = score_rows(gold(), [{"query_id": "q1", "prediction": ["Brady"], "routed": True}])
    result = summarize(rows)
    assert result["overall"] == {"n": 2, "em": 50, "f1": 50}
    assert result["missing_predictions"] == 1
    assert result["by_routed"]["true"]["em"] == 100
    assert result["by_routed"]["unknown"]["em"] == 0
    assert result["by_category"]["ordering"]["em"] == 100
    assert result["routing_rate"] == 0.5
    assert not result["routing_metadata_complete"]


def test_parity_with_official_evaluation(capsys):
    def answer(spans):
        return dict(spans=spans, number="", date=dict(day="", month="", year=""))
    original = {"p": {"qa_pairs": [
        {"query_id": "q1", "answer": answer(["Tom Brady"]), "validated_answers": [answer(["Brady"])]},
        {"query_id": "q2", "answer": answer(["2"])}]}}
    expected = evaluate_json(original, {"q1": ["Brady"], "q2": ["3"]})
    rows = score_rows(gold(), [{"query_id": "q1", "prediction": ["Brady"]}, {"query_id": "q2", "prediction": ["3"]}])
    result = summarize(rows)["overall"]
    assert (result["em"] / 100, result["f1"] / 100) == expected


def test_empty_gold_is_not_rewarded():
    assert score_prediction([""], [[""], ["   "]]) == (0, 0)
    assert score_prediction([], [["2"]]) == (0, 0)
    assert score_prediction(["B", "A"], [["A", "B"]]) == (1, 1)


def test_subset_keeps_missing_predictions():
    rows = score_rows(gold(), [{"query_id": "q1", "prediction": ["Brady"]}], {"q2"})
    assert rows[0]["missing_prediction"]
    assert rows[0]["em"] == 0
    with pytest.raises(ValueError, match="Subset"):
        score_rows(gold(), [], {"unknown"})


@pytest.mark.parametrize("pred", [
    {"query_id": "unknown", "prediction": []},
    {"query_id": "q1", "prediction": "Brady"},
    {"query_id": "q1", "prediction": [], "routed": "false"},
])
def test_bad_predictions_rejected(pred):
    with pytest.raises(ValueError):
        score_rows(gold(), [pred])


def test_duplicate_jsonl_ids_rejected(tmp_path):
    path = tmp_path / "duplicate.jsonl"
    path.write_text((json.dumps({"query_id": "q1"}) + "\n") * 2)
    with pytest.raises(ValueError, match="duplicate"):
        load_jsonl(path)
