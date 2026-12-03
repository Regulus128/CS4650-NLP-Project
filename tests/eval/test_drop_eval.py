import pytest
from src.eval.drop_eval import get_metrics


@pytest.mark.parametrize("gold", [["45"], ["Greg Jennings"], ["One", "Two"], [" May 2001"]])
def test_gold_prediction_is_perfect(gold):
    assert get_metrics(gold, gold) == (1.0, 1.0)


@pytest.mark.parametrize("prediction", [[], [""], ""])
def test_empty_prediction_is_zero(prediction):
    assert get_metrics(prediction, ["Greg Jennings"]) == (0.0, 0.0)


def test_multispan_order_invariant():
    assert get_metrics(["Tom Brady", "Randy Moss"], ["Randy Moss", "Tom Brady"]) == (1.0, 1.0)


def test_number_mismatch_blocks_partial_credit():
    assert get_metrics(["40 yards"], ["45 yards"]) == (0.0, 0.0)
