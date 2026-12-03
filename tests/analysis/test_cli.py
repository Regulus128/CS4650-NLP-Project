"""Exercise the public commands together using only synthetic examples."""
import json
from pathlib import Path
import subprocess
import sys


def test_cli_pipeline(tmp_path):
    def save(name, rows):
        path = tmp_path / name
        path.write_text(''.join(json.dumps(row) + '\n' for row in rows))
        return str(path)
    gold = save('train.jsonl', [dict(query_id=f'q{i}', passage_id=f'p{i}', question='How many field goals did Smith kick?', answer_type='number', answers=[['2']]) for i in range(3)])
    a = save('a.jsonl', [dict(query_id=f'q{i}', prediction=['2' if i == 0 else '3']) for i in range(3)])
    c = save('c.jsonl', [dict(query_id=f'q{i}', prediction=['2'], routed=i > 0, template_id='T4') for i in range(3)])
    def run(module, *args):
        return subprocess.run([sys.executable, '-m', module, *map(str, args)], capture_output=True, text=True, check=True)
    evaluation = tmp_path / 'evaluation.json'
    run('src.eval.evaluate', '--gold', gold, '--pred', c, '--output', evaluation)
    assert json.loads(evaluation.read_text())['overall']['em'] == 100
    subset = tmp_path / 'ids.txt'
    subset.write_text('q1\nq2\n')
    significance = tmp_path / 'significance.json'
    run('src.eval.significance', '--gold', gold, '--a', a, '--b', c, '--subset', subset, '--output', significance)
    assert json.loads(significance.read_text())['f1_difference'] == 100
    stats = tmp_path / 'stats.json'
    run('src.data.stats', '--train', gold, '--output', stats)
    assert json.loads(stats.read_text())['questions'] == 3
    run('src.analysis.categorize', '--gold', gold, '--output', tmp_path / 'categories.json')
    data_stats = tmp_path / 'data_stats.json'
    data_stats.write_text(json.dumps({'splits': {'synthetic': {'passages': 3, 'questions': 3}}}))
    extraction = tmp_path / 'extraction.json'
    extraction.write_text(json.dumps({'synthetic': {'precision': 1, 'recall': 1, 'f1': 1, 'scale': 'fraction'}}))
    manual = tmp_path / 'manual.csv'
    manual.write_text('query_id,category\nq0,count\n')
    errors = tmp_path / 'errors.csv'
    errors.write_text('query_id,label\nq1,wrong operation\n')
    oracle = save('oracle.jsonl', [{'query_id': 'q0', 'prediction': ['2']}])
    run('src.analysis.make_tables', '--gold', gold, '--a', a, '--c', c,
        '--data-stats', data_stats, '--extraction-metrics', extraction,
        '--manual-categories', manual, '--error-labels', errors, '--oracle', oracle,
        '--output-dir', tmp_path / 'tables')
    result = json.loads((tmp_path / 'tables/tables.json').read_text())
    assert len(result['tables']) == 8
    assert (tmp_path / 'tables/tables.md').exists()
    blocked = subprocess.run([sys.executable, '-m', 'src.data.stats', '--train', str(tmp_path / 'test.jsonl')], capture_output=True, text=True)
    assert blocked.returncode != 0
    assert 'prohibited' in blocked.stderr
