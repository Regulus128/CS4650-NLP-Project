import pytest

from src.analysis.categorize import categorize
from src.analysis.make_tables import build_tables, render_markdown
from src.data.stats import mask_template, template_stats


@pytest.mark.parametrize("question, category", [
    ("Who threw the longest touchdown pass?", "compare/superlative"),
    ("How many field goals were scored in the first half?", "count"),
    ("Who scored the first touchdown?", "ordering"),
    ("How many total yards were the field goals?", "arithmetic"),
    ("How many yards longer was the longest TD than the shortest FG?", "multi-step"),
    ("Who kicked the field goal?", "lookup"),
    ("Describe the game.", "other"),
])
def test_categories(question, category):
    assert categorize(question) == category


def test_templates_mask_names_numbers_preserve_operators():
    assert mask_template("How many field goals did Tom Brady kick over 30 yards?") == mask_template("How many field goals did Adam Vinatieri kick over 45 yards?")
    assert "<NUM>" in mask_template("Who scored two touchdowns?")
    assert "first" in mask_template("Who scored the first touchdown?")
    assert "<NAME>" not in mask_template("Who scored the first TD?")
    result = template_stats([{"question": "Who scored?", "answer_type": "span"}] * 3)
    assert result["top_templates"][0]["count"] == 3
    assert result["category_by_answer_type"]["lookup"]["span"] == 3


def fixture():
    gold = [dict(query_id=f"q{i}", passage_id=f"p{i}", question="How many field goals?", answer_type="number", answers=[["2"]]) for i in range(3)]
    a = [dict(query_id=f"q{i}", prediction=["2" if i == 0 else "3"]) for i in range(3)]
    c = [dict(query_id=f"q{i}", prediction=["2"], routed=i > 0, template_id="T4" if i > 0 else None) for i in range(3)]
    return gold, {"A": a, "C": c}


def test_tables_compare_exact_same_routed_ids_and_optional_inputs():
    gold, predictions = fixture()
    result = build_tables(gold, predictions, resamples=100)
    tables = result["tables"]
    assert len(tables) == 8
    assert tables["3_routed"]["routing_rate"] == 2 / 3
    assert tables["3_routed"]["rows"][0]["em"] == 0
    assert tables["3_routed"]["rows"][1]["em"] == 100
    assert tables["3_routed"]["rows"][1]["significance_vs_A"]["n"] == 2
    assert tables["6_extraction"]["status"] == "pending"
    assert "pending" in render_markdown(result)


def test_all_optional_tables_and_no_routed_questions():
    gold, predictions = fixture()
    for row in predictions["C"]:
        row["routed"] = False
    result = build_tables(gold, predictions, resamples=100,
        data_stats={"splits": {"dev": {"questions": 3, "passages": 3}}},
        manual=[{"query_id": "q0", "category": "count"}],
        extraction={"dev": {"precision": 1, "recall": 0.5, "f1": 2 / 3}},
        oracle=[{"query_id": "q0", "prediction": ["2"]}],
        errors=[{"query_id": "q1", "label": "missing record"}])
    assert result["tables"]["3_routed"]["rows"][0]["em"] is None
    assert result["tables"]["8_errors"]["rows"] == [{"label": "missing record", "count": 1}]
    assert len(result["tables"]["7_oracles"]["rows"]) == 3


def test_tables_reject_incomplete_system_predictions():
    gold, predictions = fixture()
    predictions["A"].pop()
    with pytest.raises(ValueError, match="complete predictions"):
        build_tables(gold, predictions)


def test_oracle_rejects_partial_passages():
    gold, predictions = fixture()
    gold[1]["passage_id"] = gold[0]["passage_id"]
    with pytest.raises(ValueError, match="all questions"):
        build_tables(gold, predictions, oracle=[{"query_id": "q0", "prediction": ["2"]}], resamples=10)


def test_template_table_includes_parser_matches_that_abstain():
    gold, predictions = fixture()
    predictions['C'][0].update(template_id='T4', abstain_reason='missing_field')
    rows = build_tables(gold, predictions, resamples=10)['tables']['5_templates']['rows']
    matched_a = next(r for r in rows if r['subset'] == 'matched' and r['system'] == 'A')
    routed_a = next(r for r in rows if r['subset'] == 'routed' and r['system'] == 'A')
    assert matched_a['n'] == 3
    assert matched_a['matched_n'] == 3
    assert matched_a['routed_n'] == 2
    assert matched_a['routing_rate_within_template'] == 2 / 3
    assert matched_a['coverage'] == 1
    assert routed_a['n'] == 2
    assert routed_a['coverage'] == 2 / 3
    assert routed_a['em'] == 0


@pytest.mark.parametrize('template', ['4', 'T0', 'T11', 4, [], None])
def test_template_contract_rejects_invalid_routed_ids(template):
    gold, predictions = fixture()
    predictions['C'][1]['template_id'] = template
    with pytest.raises(ValueError, match='template_id'):
        build_tables(gold, predictions, resamples=10)


def test_template_contract_requires_field_even_for_unrouted_questions():
    gold, predictions = fixture()
    del predictions['C'][0]['template_id']
    with pytest.raises(ValueError, match='template_id'):
        build_tables(gold, predictions, resamples=10)
