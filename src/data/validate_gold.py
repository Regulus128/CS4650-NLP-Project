"""Validate event annotations against source text without computing test scores."""
import argparse
from dataclasses import fields
import json
from pathlib import Path
from typing import get_args

from src.data.prepare import sha256
from src.eval.evaluate import write_json
from src.extraction.schema import EventRecord, EventType


def validate(rows, passages, expected_ids=None):
    seen = set()
    count = 0
    required = {field.name for field in fields(EventRecord)}
    for row in rows:
        pid = row['passage_id']
        if pid in seen or pid not in passages:
            raise ValueError('Duplicate or unknown passage ID')
        seen.add(pid)
        text = passages[pid]
        if not isinstance(row.get('events'), list):
            raise ValueError('events must be a list')
        last_start = -1
        for order, event in enumerate(row['events'], 1):
            if set(event) != required:
                raise ValueError('Event fields do not match EventRecord')
            if event['event_id'] != f'{pid}_e{order}' or type(event['order']) is not int or event['order'] != order:
                raise ValueError('Event IDs and order must be consecutive from one')
            span = event['char_span']
            if not isinstance(span, (list, tuple)) or len(span) != 2 or any(type(x) is not int for x in span):
                raise ValueError('Invalid character span')
            start, end = span
            if not 0 <= start < end <= len(text) or start < last_start:
                raise ValueError('Character spans must be in bounds and in text order')
            if text[start:end] != event['text']:
                raise ValueError('Evidence text does not match source offsets')
            last_start = start
            if type(event['sent_idx']) is not int or event['sent_idx'] < 0:
                raise ValueError('sent_idx must be nonnegative')
            if event['event_type'] not in get_args(EventType):
                raise ValueError('Unknown event type')
            for field in ('scorer', 'passer', 'team'):
                value = event[field]
                if value is not None and (not isinstance(value, str) or not value or value not in event['text']):
                    raise ValueError(f'{field} must be null or an exact evidence surface form')
            if event['event_type'] != 'pass_td' and event['passer'] is not None:
                raise ValueError('Only pass_td may have a passer')
            quarter = event['quarter']
            if quarter is not None and (type(quarter) is not int or quarter not in range(1, 6)):
                raise ValueError('quarter must be null or 1–5')
            yards = event['yards']
            if yards is not None and (type(yards) is not int or yards < 0):
                raise ValueError('yards must be null or a nonnegative integer')
            count += 1
    if expected_ids is not None and seen != set(expected_ids):
        raise ValueError('Annotation passages do not match the selected sample')
    if not seen:
        raise ValueError('No annotated passages')
    return {'passages': len(seen), 'events': count, 'structural_validation': 'passed',
            'semantic_review': 'not assessed; requires independent review',
            'test_scores_computed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gold', type=Path, required=True)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--ids', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    with args.data.open(encoding='utf-8') as handle:
        passages = {row['passage_id']: row['passage'] for row in map(json.loads, handle)}
    with args.gold.open(encoding='utf-8') as handle:
        rows = list(map(json.loads, handle))
    ids = args.ids.read_text().splitlines()
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate selected passage ID')
    result = validate(rows, passages, ids)
    result['sha256'] = {key: sha256(getattr(args, key)) for key in ('gold', 'data', 'ids')}
    write_json(args.output, result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
