import copy
import json

import pytest

from src.data.prepare import build_splits, download, examples, prepare


def answer(number="", spans=None, day="", month="", year=""):
    return {"number": number, "spans": spans or [],
            "date": {"day": day, "month": month, "year": year}}


def passage(i):
    return {"passage": "Synthetic passage.", "qa_pairs": [
        {"query_id": f"q{i}_{j}", "question": "Synthetic question?",
         "answer": answer(number=str(j)), "validated_answers": [answer(number="9")]}
        for j in range(2)]}


@pytest.fixture
def raw():
    train = {f"nfl_{i}": passage(i) for i in range(20)}
    train["history_1"] = passage("history")
    return train, {"nfl_100": passage(100)}


def test_splits_are_reproducible_disjoint_and_passage_level(raw):
    train, official_dev = raw
    splits = build_splits(*raw)
    assert splits == build_splits(dict(reversed(list(train.items()))), official_dev)
    assert [len(splits[s]) for s in ("train", "dev", "test")] == [36, 4, 2]
    sets = [{r["passage_id"] for r in rows} for rows in splits.values()]
    assert all(not a & b for i, a in enumerate(sets) for b in sets[i + 1:])
    assert all(r["passage_id"].startswith("nfl_") for rows in splits.values() for r in rows)
    assert all(len(r["answers"]) == 1 for r in splits["train"])
    assert all(len(r["answers"]) == 2 for r in splits["dev"] + splits["test"])
    assert splits != build_splits(*raw, seed=7)


@pytest.mark.parametrize("gold, expected, kind", [
    (answer(number="0"), ["0"], "number"),
    (answer(spans=["Player One"]), ["Player One"], "span"),
    (answer(spans=["Player One", "Player Two"]), ["Player One", "Player Two"], "spans"),
    (answer(month="May", year="2001"), [" May 2001"], "date"),
])
def test_official_answer_conversion(gold, expected, kind):
    p = passage(1)
    p["qa_pairs"][0]["answer"] = gold
    row = examples({"nfl_1": p}, ["nfl_1"], False)[0]
    assert row["answers"] == [expected]
    assert row["answer_type"] == kind


def test_leakage_rejected(raw):
    train, dev = raw
    with pytest.raises(ValueError, match="Passage leakage"):
        build_splits(train, {"nfl_1": passage(100)})
    dev["nfl_100"]["qa_pairs"][0]["query_id"] = "q0_0"
    with pytest.raises(ValueError, match="query_id"):
        build_splits(train, dev)


def test_duplicate_source_ids_preserve_both_questions(raw):
    train, dev = raw
    duplicate = copy.deepcopy(dev["nfl_100"]["qa_pairs"][0])
    duplicate["question"] = "A different question?"
    dev["nfl_100"]["qa_pairs"].append(duplicate)
    rows = build_splits(train, dev)["test"]
    assert len(rows) == 3
    assert len({r["query_id"] for r in rows}) == 3
    assert rows[-1]["source_query_id"] == "q100_0"
    assert rows[-1]["query_id"] == "q100_0__duplicate_2"


@pytest.mark.parametrize("fraction", [0, 1, -0.1, 0.999])
def test_invalid_fraction(raw, fraction):
    with pytest.raises(ValueError):
        build_splits(*raw, dev_fraction=fraction)


def test_written_outputs_and_counts(raw, tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    for name, dataset in zip(("train", "dev"), raw):
        (raw_dir / f"drop_dataset_{name}.json").write_text(json.dumps(dataset))
    out = tmp_path / "processed"
    stats_file = tmp_path / "stats.json"
    stats = prepare(raw_dir, out, stats_file)
    before = {p.name: p.read_bytes() for p in out.iterdir()}
    prepare(raw_dir, out, stats_file)
    assert before == {p.name: p.read_bytes() for p in out.iterdir()}
    assert stats == json.loads(stats_file.read_text())
    for name, counts in stats["splits"].items():
        rows = [json.loads(line) for line in (out / f"{name}.jsonl").read_text().splitlines()]
        assert counts["questions"] == len(rows)
        assert sum(counts["answer_types"].values()) == len(rows)


def test_corrupt_archive_rejected(tmp_path):
    (tmp_path / "drop_dataset.zip").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        download(tmp_path)
