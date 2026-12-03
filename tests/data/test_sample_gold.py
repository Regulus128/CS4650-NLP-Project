import pytest
from src.data.sample_gold import sample_passages


def test_sampling_is_passage_level_and_order_independent():
    rows = [{"passage_id": f"p{i}"} for i in range(30)]
    sample = sample_passages(rows)
    assert len(sample) == len(set(sample)) == 20
    assert sample == sample_passages(list(reversed(rows)) + rows[:4])
    assert sample != sample_passages(rows, seed=7)
    with pytest.raises(ValueError):
        sample_passages(rows, count=31)
