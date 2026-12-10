"""Generate team-compatible predictions using a saved best checkpoint."""
import argparse
import json
from pathlib import Path
import torch
from tqdm import tqdm
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from .format import load_jsonl, load_records, input_text, split_prediction
from .train_t5 import gpu_check


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--system', choices=['A', 'B'], required=True)
    p.add_argument('--split', choices=['dev', 'test'], default='dev')
    p.add_argument('--checkpoint', type=Path)
    p.add_argument('--batch-size', type=int, default=8)
    p.add_argument('--after-freeze', action='store_true', help='Confirm team has frozen models/rules')
    p.add_argument('--overwrite-dev', action='store_true')
    args = p.parse_args()
    if args.split == 'test' and not args.after_freeze:
        p.error('Test is sealed until team freeze; pass --after-freeze only after approval')
    if args.batch_size < 1:
        p.error('batch size must be positive')
    out = Path('outputs/predictions') / f'{args.system}_{args.split}.jsonl'
    if out.exists() and (args.split == 'test' or not args.overwrite_dev):
        p.error(f'{out} already exists. Dev overwrite requires --overwrite-dev; test never overwritten.')
    checkpoint = args.checkpoint or Path('checkpoints') / args.system / 'best'
    config_path = checkpoint.parent / 'run_config.json'
    if not config_path.exists():
        p.error(f'Missing training config: {config_path}')
    config = json.loads(config_path.read_text(encoding='utf-8'))
    if config['system'] != args.system or config['smoke']:
        p.error('Use a full trained checkpoint for the requested system, not a smoke model')
    bf16 = gpu_check()
    data = Path('data/processed')
    rows = load_jsonl(data / f'{args.split}.jsonl')
    records = load_records(data / f'records_{args.split}.jsonl') if args.system == 'B' else None
    tokenizer = AutoTokenizer.from_pretrained(checkpoint)
    model = AutoModelForSeq2SeqLM.from_pretrained(checkpoint).to('cuda').eval()
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = out.with_suffix('.jsonl.part')
    try:
        with temp.open('w', encoding='utf-8') as f, torch.inference_mode():
            for start in tqdm(range(0, len(rows), args.batch_size), desc=f'{args.system}_{args.split}'):
                batch = rows[start:start + args.batch_size]
                inputs = tokenizer([input_text(r, args.system, records) for r in batch],
                    padding=True, truncation=True, max_length=512, return_tensors='pt').to('cuda')
                with torch.autocast('cuda', dtype=torch.bfloat16, enabled=bf16):
                    ids = model.generate(**inputs, num_beams=4, max_new_tokens=32, use_cache=True)
                for row, text in zip(batch, tokenizer.batch_decode(ids, skip_special_tokens=True)):
                    pred = {'query_id': row['query_id'], 'prediction': split_prediction(text), 'system': args.system}
                    f.write(json.dumps(pred, ensure_ascii=False) + '\n')
        temp.replace(out)
    finally:
        temp.unlink(missing_ok=True)
    print(f'Wrote {len(rows)} predictions to {out}', flush=True)


if __name__ == '__main__':
    main()
