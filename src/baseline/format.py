"""Shared System A/B formatting, decoding and official DROP metrics."""
import json
from pathlib import Path
import numpy as np
from src.eval.evaluate import load_jsonl, score_prediction
from src.extraction.schema import EventRecord
from src.extraction.serialize import serialize


def load_records(path):
    records = {}
    with Path(path).open(encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            pid = row['passage_id']
            if pid in records:
                raise ValueError(f'Duplicate records for {pid}')
            records[pid] = serialize([EventRecord(**e) for e in row['events']])
    return records


def input_text(row, system, records=None):
    if system == 'A':
        return f"question: {row['question']} context: {row['passage']}"
    if system != 'B':
        raise ValueError(f'Unknown system {system}')
    if records is None or row['passage_id'] not in records:
        raise ValueError(f"Missing extracted records for {row['passage_id']}")
    return f"question: {row['question']} events: {records[row['passage_id']]} context: {row['passage']}"


def target_text(row):
    return ' ; '.join(row['answers'][0])


def split_prediction(text):
    return [x.strip() for x in text.split(';') if x.strip()]


def tokenizer_checks(tokenizer):
    for text in ["Greg Jennings ; Aaron Rodgers", "O'Brien ; Smith-Jones", '45 ; 3']:
        decoded = tokenizer.decode(tokenizer(text)['input_ids'], skip_special_tokens=True)
        if split_prediction(decoded) != split_prediction(text):
            raise ValueError(f'Tokenizer round-trip failed: {text!r} -> {decoded!r}')
    print('Tokenizer delimiter, number and name checks passed.', flush=True)


def prepare_dataset(rows, tokenizer, system, records=None, max_input=512, max_target=32):
    from datasets import Dataset
    texts = [input_text(r, system, records) for r in rows]
    targets = [target_text(r) for r in rows]
    output = {'input_ids': [], 'attention_mask': [], 'labels': []}
    long_inputs = long_targets = 0
    for start in range(0, len(rows), 256):
        stop = start + 256
        # Count lengths without truncation, then truncate using the same tokenizer.
        x = tokenizer(texts[start:stop], truncation=False, verbose=False)
        y = tokenizer(text_target=targets[start:stop], truncation=False, verbose=False)
        long_inputs += sum(len(ids) > max_input for ids in x['input_ids'])
        long_targets += sum(len(ids) > max_target for ids in y['input_ids'])
        x = tokenizer(texts[start:stop], max_length=max_input, truncation=True)
        y = tokenizer(text_target=targets[start:stop], max_length=max_target, truncation=True)
        output['input_ids'].extend(x['input_ids'])
        output['attention_mask'].extend(x['attention_mask'])
        output['labels'].extend(y['input_ids'])
    stats = {'n': len(rows), 'input_truncated': long_inputs,
             'input_truncation_rate': long_inputs / len(rows),
             'target_truncated': long_targets, 'target_truncation_rate': long_targets / len(rows)}
    return Dataset.from_dict(output), stats


def metric_function(tokenizer, gold_rows):
    """Score against ALL gold alternatives, not truncated training labels."""
    def compute(eval_prediction):
        ids = eval_prediction.predictions
        if isinstance(ids, tuple):
            ids = ids[0]
        ids = np.where(ids < 0, tokenizer.pad_token_id, ids)
        texts = tokenizer.batch_decode(ids, skip_special_tokens=True)
        if len(texts) != len(gold_rows):
            raise ValueError('Predictions/gold count mismatch')
        scores = [score_prediction(split_prediction(t), r['answers'])
                  for t, r in zip(texts, gold_rows)]
        return {'em': 100 * sum(s[0] for s in scores) / len(scores),
                'f1': 100 * sum(s[1] for s in scores) / len(scores)}
    return compute
