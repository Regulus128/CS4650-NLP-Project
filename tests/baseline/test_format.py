from src.baseline.format import input_text, split_prediction, target_text, metric_function, load_records
import json
import numpy as np
import pytest

ROW = {'passage_id': 'nfl_1', 'question': 'Who?', 'passage': 'A scored.', 'answers': [['A', 'B'], ['C']]}

def test_formats():
    assert input_text(ROW, 'A') == 'question: Who? context: A scored.'
    assert input_text(ROW, 'B', {'nfl_1': '[1] rush_td A 5 yds'}) == 'question: Who? events: [1] rush_td A 5 yds context: A scored.'
    assert input_text(ROW, 'B', {'nfl_1': ''}) == 'question: Who? events:  context: A scored.'
    with pytest.raises(ValueError):
        input_text(ROW, 'B', {})
    assert target_text(ROW) == 'A ; B'
    assert split_prediction(' A ; B ; ') == ['A', 'B']
    assert split_prediction('') == []

def test_records(tmp_path):
    f = tmp_path / 'r.jsonl'
    event = dict(event_id='e1', order=1, sent_idx=0, char_span=[0, 4], quarter=1,
                 team=None, event_type='rush_td', scorer='A', passer=None, yards=5, text='A ran')
    f.write_text(json.dumps({'passage_id': 'nfl_1', 'events': [event]}))
    assert load_records(f)['nfl_1'] == '[1] Q1 rush_td A 5 yds'

def test_metric_all_alternatives():
    class Tok:
        pad_token_id = 0
        def batch_decode(self, ids, **kw):
            return ['C']
    class Eval:
        predictions = np.array([[1, -100]])
    assert metric_function(Tok(), [ROW])(Eval()) == {'em': 100., 'f1': 100.}
