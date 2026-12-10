import pytest

from src.analysis.dev_audit import audit_predictions


def test_audit_joins_by_id_and_rejects_incorrect_fallbacks():
    gold = [{"query_id": q, "answers": [["10"]], "answer_type": "number",
             "question": "How many yards?", "passage_id": "p"} for q in ("1", "2")]
    a = [{"query_id": q, "prediction": ["10"]} for q in ("2", "1")]
    c = [{"query_id": "2", "prediction": ["10"], "routed": False},
         {"query_id": "1", "prediction": ["5"], "routed": True,
          "template_id": "T1", "program": {"op": "max"}}]
    predictions = {"A": a, "B": a, "C": c}
    _, _, errors = audit_predictions(gold, predictions)
    assert [r["query_id"] for r in errors] == ["1"]
    assert errors[0]["label"] is None
    c[0]["prediction"] = []
    with pytest.raises(ValueError, match="Fallback differs"):
        audit_predictions(gold, predictions)
