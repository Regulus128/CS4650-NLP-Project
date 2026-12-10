import json
import subprocess
import sys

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
