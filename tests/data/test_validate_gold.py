import copy
import pytest
from src.data.validate_gold import validate


def fixture():
    text = 'Moss caught a 7-yard touchdown pass from Brady.'
    event = dict(event_id='p_e1', order=1, sent_idx=0, char_span=[0,len(text)],
                 quarter=1, team=None, event_type='pass_td', scorer='Moss',
                 passer='Brady', yards=7, text=text)
    return [{'passage_id':'p', 'events':[event]}], {'p':text}


def test_source_alignment_and_sample():
    rows, passages = fixture()
    assert validate(rows, passages, ['p'])['events'] == 1
    with pytest.raises(ValueError, match='sample'):
        validate(rows, passages, ['other'])
    with pytest.raises(ValueError, match='Duplicate'):
        validate(rows + rows, passages)


@pytest.mark.parametrize('field,value', [('text','invented'), ('scorer','Randy Moss'),
    ('quarter',True), ('yards',-1), ('order',2), ('event_type','unknown'),
    ('char_span',[0,100]), ('sent_idx',-1)])
def test_invalid_annotations_rejected(field, value):
    rows, passages = fixture()
    rows[0]['events'][0][field] = value
    with pytest.raises(ValueError):
        validate(rows, passages)


def test_shared_evidence_for_coordinated_plays_is_allowed():
    rows, passages = fixture()
    second = copy.deepcopy(rows[0]['events'][0])
    second.update(event_id='p_e2', order=2)
    rows[0]['events'].append(second)
    assert validate(rows, passages)['events'] == 2
