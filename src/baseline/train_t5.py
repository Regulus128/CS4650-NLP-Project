"""Fine-tune the original T5 on project train/dev only."""
import argparse
import csv
import hashlib
import json
import random
from pathlib import Path
import torch
from transformers import (AutoTokenizer, AutoModelForSeq2SeqLM, DataCollatorForSeq2Seq,
                          Seq2SeqTrainer, Seq2SeqTrainingArguments, set_seed)
from transformers.trainer_utils import get_last_checkpoint
from .format import load_jsonl, load_records, prepare_dataset, tokenizer_checks, metric_function


def gpu_check():
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable. Run setup_r2.ps1 and check NVIDIA driver.')
    device = torch.cuda.get_device_properties(0)
    # A real operation catches an unsupported architecture, not just CUDA visibility.
    x = torch.ones((32, 32), device='cuda')
    (x @ x).sum().item()
    bf16 = torch.cuda.is_bf16_supported()
    if bf16:
        y = x.to(torch.bfloat16)
        (y @ y).sum().item()
    print(f'GPU: {device.name}; VRAM: {device.total_memory / 2**30:.1f} GiB; '
          f'CUDA {torch.version.cuda}; BF16: {bf16}', flush=True)
    return bf16


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def save_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, default=str) + '\n', encoding='utf-8')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--system', choices=['A', 'B'], required=True)
    p.add_argument('--model', choices=['t5-base', 't5-small'], default='t5-base')
    p.add_argument('--epochs', type=int, default=3)
    p.add_argument('--batch-size', type=int, default=4)
    p.add_argument('--eval-batch-size', type=int, default=4)
    p.add_argument('--grad-accum', type=int, default=8)
    p.add_argument('--lr', type=float, default=1e-4)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--smoke', action='store_true')
    p.add_argument('--resume', action='store_true')
    p.add_argument('--run-name', help='Optional distinct checkpoint directory name')
    p.add_argument('--no-gradient-checkpointing', action='store_true')
    args = p.parse_args()
    if min(args.batch_size, args.eval_batch_size, args.grad_accum, args.epochs) < 1:
        p.error('Batch sizes, accumulation and epochs must be positive')
    name = args.run_name or (args.system + ('_smoke' if args.smoke else ''))
    if Path(name).name != name or name in ('.', '..'):
        p.error('run-name must be a single directory name')
    out = Path('checkpoints') / name
    if out.exists() and any(out.iterdir()) and not args.resume:
        p.error(f'{out} already exists; use --resume or a different --run-name')
    resume = get_last_checkpoint(str(out)) if args.resume and out.exists() else None
    if args.resume and not resume:
        p.error('No saved checkpoint to resume')
    bf16 = gpu_check()
    set_seed(args.seed)
    data = Path('data/processed')
    train_path, dev_path = data / 'train.jsonl', data / 'dev.jsonl'
    train, dev = load_jsonl(train_path), load_jsonl(dev_path)
    train_records = dev_records = None
    hashes = {'train': digest(train_path), 'dev': digest(dev_path)}
    if args.system == 'B':
        tr, dr = data / 'records_train.jsonl', data / 'records_dev.jsonl'
        train_records, dev_records = load_records(tr), load_records(dr)
        hashes.update(records_train=digest(tr), records_dev=digest(dr))
    if args.smoke:
        train = random.Random(args.seed).sample(train, min(1000, len(train)))
        dev = random.Random(args.seed).sample(dev, min(128, len(dev)))
    epochs = 1 if args.smoke else args.epochs
    config = dict(vars(args), epochs=epochs, precision='bf16' if bf16 else 'fp32',
                  gpu=torch.cuda.get_device_name(0), torch=torch.__version__,
                  hashes=hashes, max_input=512, max_target=32, beams=4,
                  effective_batch=args.batch_size * args.grad_accum,
                  n_train=len(train), n_dev=len(dev))
    # Resume only with identical settings/data, except for the resume flag itself.
    if resume:
        old = json.loads((out / 'run_config.json').read_text(encoding='utf-8'))
        if {k:v for k,v in old.items() if k != 'resume'} != {k:v for k,v in config.items() if k != 'resume'}:
            p.error('Resume settings/data differ from original run; use original flags or new run-name')
    out.mkdir(parents=True, exist_ok=True)
    save_json(out / 'run_config.json', config)
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    tokenizer_checks(tokenizer)
    train_ds, train_stats = prepare_dataset(train, tokenizer, args.system, train_records)
    dev_ds, dev_stats = prepare_dataset(dev, tokenizer, args.system, dev_records)
    stats = {'train': train_stats, 'dev': dev_stats}
    save_json(out / 'truncation.json', stats)
    print(json.dumps(stats, indent=2), flush=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(args.model)
    model.generation_config.num_beams = 4
    model.generation_config.max_new_tokens = 32
    settings = Seq2SeqTrainingArguments(
        output_dir=str(out), num_train_epochs=epochs, learning_rate=args.lr,
        optim='adamw_torch', per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.eval_batch_size,
        gradient_accumulation_steps=args.grad_accum, bf16=bf16, fp16=False,
        gradient_checkpointing=not args.no_gradient_checkpointing,
        eval_strategy='epoch', save_strategy='epoch', save_total_limit=2,
        load_best_model_at_end=True, metric_for_best_model='f1', greater_is_better=True,
        predict_with_generate=True, generation_num_beams=4,
        generation_max_length=33, eval_accumulation_steps=16,
        logging_steps=25, logging_first_step=True, report_to='none',
        seed=args.seed, data_seed=args.seed, dataloader_num_workers=0,
        save_safetensors=True, remove_unused_columns=True,
    )
    trainer = Seq2SeqTrainer(model=model, args=settings, train_dataset=train_ds,
        eval_dataset=dev_ds, processing_class=tokenizer,
        data_collator=DataCollatorForSeq2Seq(tokenizer, model=model, pad_to_multiple_of=8),
        compute_metrics=metric_function(tokenizer, dev))
    trainer.train(resume_from_checkpoint=resume)
    best = out / 'best'
    # Restore generation cache for the saved inference model.
    trainer.model.config.use_cache = True
    trainer.save_model(str(best))
    tokenizer.save_pretrained(str(best))
    trainer.save_state()
    save_json(out / 'history.json', trainer.state.log_history)
    summary = {'run': name, 'system': args.system, 'model': args.model,
               'smoke': args.smoke, 'epochs': epochs, 'lr': args.lr,
               'batch_size': args.batch_size, 'effective_batch': config['effective_batch'],
               'precision': config['precision'], 'gpu': config['gpu'],
               'best_checkpoint': trainer.state.best_model_checkpoint,
               'best_dev_f1': trainer.state.best_metric,
               'best_dev_em': next((r['eval_em'] for r in trainer.state.log_history
                                    if r.get('eval_f1') == trainer.state.best_metric and 'eval_em' in r), None),
               'train_truncation_rate': train_stats['input_truncation_rate'],
               'dev_truncation_rate': dev_stats['input_truncation_rate']}
    save_json(out / 'summary.json', summary)
    log = Path('outputs/runs.csv')
    log.parent.mkdir(exist_ok=True)
    new = not log.exists() or log.stat().st_size == 0
    with log.open('a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary))
        if new:
            writer.writeheader()
        writer.writerow(summary)
    print(json.dumps(summary, indent=2), flush=True)
    print(f'Best model saved to {best}', flush=True)


if __name__ == '__main__':
    main()
