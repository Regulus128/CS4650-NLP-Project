import json
import subprocess
import sys

import pytest

from src.eval.evaluate import load_jsonl, score_rows


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def run(module, *args):
    return subprocess.run([sys.executable, "-m", module, *map(str, args)], check=True,
                          text=True, capture_output=True)


def test_router_uses_extractor_output_and_query_id_fallback(tmp_path):
    questions = tmp_path / "dev.jsonl"
    records = tmp_path / "records_dev.jsonl"
    fallback = tmp_path / "A_dev.jsonl"
    output = tmp_path / "predictions" / "C_dev.jsonl"
    passage = "In the first quarter, Mason Crosby made a 38-yard field goal."
    rows = [
        {"query_id": "symbolic", "passage_id": "game", "passage": passage,
         "question": "How many yards was the longest field goal?", "answer_type": "number", "answers": [["38"]]},
        {"query_id": "no-match", "passage_id": "game", "passage": passage,
         "question": "Who scored the first touchdown?", "answer_type": "span", "answers": [["Nate Doe"]]},
        {"query_id": "no-parse", "passage_id": "game", "passage": passage,
         "question": "Who won?", "answer_type": "span", "answers": [["Tigers"]]},
    ]
    write_jsonl(questions, rows)
    write_jsonl(fallback, [{"query_id": "no-parse", "prediction": ["Tigers"]},
                           {"query_id": "symbolic", "prediction": ["37"]},
                           {"query_id": "no-match", "prediction": ["Nate Doe"]}])
    run("src.extraction.extractor", questions, records)
    result = run("src.qa.router", "--questions", questions, "--records", records,
                 "--fallback", fallback, "--output", output)

    symbolic, no_match, no_parse = predictions = load_jsonl(output)
    assert (symbolic["prediction"], symbolic["routed"], symbolic["template_id"]) == (["38"], True, "T1")
    assert symbolic["program"]["op"] == "max" and symbolic["abstain_reason"] is None
    assert (no_match["prediction"], no_match["routed"], no_match["template_id"]) == (["Nate Doe"], False, "T3")
    assert no_match["program"]["op"] == "nth" and no_match["abstain_reason"] == "no_records"
    assert (no_parse["prediction"], no_parse["routed"], no_parse["template_id"]) == (["Tigers"], False, None)
    assert no_parse["program"] is None and no_parse["abstain_reason"] == "no_parse"
    assert all(prediction["system"] == "C" for prediction in predictions)
    assert [score["em"] for score in score_rows(rows, predictions)] == [1.0, 1.0, 1.0]
    assert json.loads(result.stdout) == {"questions": 3, "routed": 1, "routing_rate": 1 / 3,
                                         "abstain_reasons": {"no_records": 1, "no_parse": 1}}


@pytest.mark.parametrize("enabled", [("T7",), ()])
def test_router_template_gate_preserves_metadata_and_falls_back(tmp_path, enabled):
    questions, records, fallback, output = [tmp_path / f"{name}.jsonl"
                                            for name in ("dev", "records_dev", "A_dev", "C_dev")]
    passage = "In the first quarter, Mason Crosby made a 38-yard field goal."
    write_jsonl(questions, [
        {"query_id": "distance", "passage_id": "game", "passage": passage,
         "question": "How many yards was the longest field goal?"},
        {"query_id": "half", "passage_id": "game", "passage": passage,
         "question": "How many field goals were scored in the first half?"},
    ])
    write_jsonl(fallback, [{"query_id": "half", "prediction": ["2"]},
                          {"query_id": "distance", "prediction": ["37"]}])
    run("src.extraction.extractor", questions, records)
    result = run("src.qa.router", "--questions", questions, "--records", records,
                 "--fallback", fallback, "--output", output, "--enabled-templates", *enabled)

    distance, half = load_jsonl(output)
    assert (distance["prediction"], distance["routed"], distance["template_id"]) == (["37"], False, "T1")
    assert distance["program"]["op"] == "max" and distance["abstain_reason"] == "template_disabled"
    assert half["template_id"] == "T7" and half["program"]["op"] == "count"
    if enabled:
        assert (half["prediction"], half["routed"], half["abstain_reason"]) == (["1"], True, None)
    else:
        assert (half["prediction"], half["routed"], half["abstain_reason"]) == (["2"], False, "template_disabled")
    assert json.loads(result.stdout)["abstain_reasons"] == {"template_disabled": 2 - len(enabled)}


@pytest.mark.parametrize("fallback_ids,error", [
    (["first"], "1 missing, 0 unexpected"),
    (["first", "second", "other"], "0 missing, 1 unexpected"),
    (["other", "unrelated"], "2 missing, 2 unexpected"),
])
def test_router_rejects_fallback_for_wrong_question_ids(tmp_path, fallback_ids, error):
    questions, records, fallback, output = [tmp_path / f"{name}.jsonl"
                                            for name in ("dev", "records_dev", "A_dev", "C_dev")]
    write_jsonl(questions, [{"query_id": query_id, "passage_id": "game", "question": "Who won?"}
                           for query_id in ("first", "second")])
    write_jsonl(records, [{"passage_id": "game", "events": []}])
    write_jsonl(fallback, [{"query_id": query_id, "prediction": ["Tigers"]}
                          for query_id in fallback_ids])
    output.write_text("previous output\n", encoding="utf-8")

    with pytest.raises(subprocess.CalledProcessError) as failure:
        run("src.qa.router", "--questions", questions, "--records", records,
            "--fallback", fallback, "--output", output)

    assert failure.value.returncode == 2
    assert f"fallback query IDs must match the question split: {error}" in failure.value.stderr
    assert output.read_text(encoding="utf-8") == "previous output\n"
