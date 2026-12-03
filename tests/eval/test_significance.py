import pytest
from src.eval.significance import compare


def rows(values):
    return [dict(query_id=str(i), em=v, f1=v) for i, v in enumerate(values)]


def test_identical_systems():
    result = compare(rows([1, 0, 1]), rows([1, 0, 1]))
    assert result["f1_ci95"] == [0, 0]
    assert result["mcnemar"]["p_value"] == 1


def test_constant_improvement_and_exact_mcnemar():
    result = compare(rows([0] * 6), rows([1] * 6))
    assert result["f1_difference"] == 100
    assert result["f1_ci95"] == [100, 100]
    assert result["mcnemar"]["p_value"] == 0.03125
    assert result["mcnemar"]["b_only_correct"] == 6


def test_seeded_bootstrap_and_pairing():
    a, b = rows([0, 1, 1, 0]), rows([1, 0, 1, 1])
    assert compare(a, b, 200, 7) == compare(a, b, 200, 7)
    assert compare(a, b, 200, 7)["f1_difference"] == 25
    with pytest.raises(ValueError, match="aligned"):
        compare(a, list(reversed(b)))
