# Role 2 — Windows / RTX 5070

Merge the contents of this ZIP into the existing repository root (the folder containing `plan.md`, `README.md`, and `src`). Do not replace the repository or delete your teammates' files. New files: `src/baseline/{format,train_t5,predict_t5}.py`, `tests/baseline/test_format.py`, `requirements-r2.txt`, `setup_r2.ps1`, and this guide.

## 1. Install

Install 64-bit Python 3.11 from https://www.python.org/downloads/ if `py -3.11 --version` fails. Update the NVIDIA driver if needed. Open Windows PowerShell in the repository root. Run:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_r2.ps1
$py = '.\.venv-r2\Scripts\python.exe'
```

This creates an isolated environment and installs PyTorch 2.7.1 with CUDA 12.8 (Blackwell support), Transformers 4.52.4 and compatible dependencies. It verifies real CUDA operations and BF16, then runs the formatting tests. It does not require the standalone CUDA toolkit. The script does not change system-wide execution policy. Keep the `$py` assignment in any new PowerShell session. Keep `.venv-r2/` out of Git (add it to `.git/info/exclude` in a cloned repository, or to `.gitignore` with your team's approval).

## 2. Prepare data

Prefer the identical `train.jsonl` and `dev.jsonl` from R1, placed in `data/processed/`. If you have not received them, run the existing project pipeline with the defaults:

```powershell
& $py -m src.data.prepare --download
```

Expected: 37,432 training questions and 4,146 internal dev questions. This also creates the sealed test file; do not inspect or use it before the team freeze. Use the same data as R1; confirm `outputs/data_stats.json` and split hashes if regenerating.

## 3. Smoke train, then full A

```powershell
& $py -m src.baseline.train_t5 --system A --smoke
```

This samples 1,000 train and 128 dev questions reproducibly and trains for one epoch. The smoke checkpoint is separate; it is never used for final predictions. After it succeeds:

```powershell
& $py -m src.baseline.train_t5 --system A
```

Defaults: original T5-base, 3 epochs, AdamW 1e-4, 4 microbatch × 8 accumulation = effective batch 32, input/target lengths 512/32, BF16 (FP32 only if BF16 unsupported), gradient checkpointing, seed 42. Evaluates official DROP EM/F1 on all dev references each epoch. Best checkpoint is selected by dev F1. Dynamic padding is used. The linear learning-rate schedule and zero warmup/weight decay are implementation defaults; coordinate any changes with your team.

Resume an interrupted full run after a completed epoch with the same flags:

```powershell
& $py -m src.baseline.train_t5 --system A --resume
```

Checkpoints are saved after each epoch; work since the most recent completed checkpoint may be lost. If a run failed before saving a checkpoint, choose a new `--run-name` or move the failed checkpoint directory out of the way. Never delete good checkpoints accidentally. Keep at least 20–30 GB free for caches, datasets and checkpoint files across A/B.

If you hit CUDA out-of-memory, close other GPU-heavy apps and rerun with smaller microbatch, maintaining effective batch 32:

```powershell
& $py -m src.baseline.train_t5 --system A --batch-size 2 --grad-accum 16 --eval-batch-size 2 --run-name A_lowmem
& $py -m src.baseline.predict_t5 --system A --split dev --checkpoint checkpoints/A_lowmem/best --batch-size 2
```

The approved fallback is `--model t5-small --run-name A_small`; use the corresponding checkpoint in prediction, and disclose this change. Use matching model/hyperparameters for B.

## 4. Generate A development predictions immediately

```powershell
& $py -m src.baseline.predict_t5 --system A --split dev
& $py -m src.eval.evaluate --gold data/processed/dev.jsonl --pred outputs/predictions/A_dev.jsonl --output outputs/A_dev_metrics.json
```

Send `outputs/predictions/A_dev.jsonl` to R1 and R4. This is the fallback used in System C. If using an alternative run name, add `--checkpoint checkpoints/<run-name>/best` to prediction. Dev regeneration needs `--overwrite-dev` if output already exists.

## 5. System B

Ask R3 for their approved v1 `records_train.jsonl` and `records_dev.jsonl`, placed in `data/processed/`. If they confirm the extractor in this checkout is the approved v1, you can generate them using the existing CLI:

```powershell
& $py -m src.extraction.extractor data/processed/train.jsonl data/processed/records_train.jsonl
& $py -m src.extraction.extractor data/processed/dev.jsonl data/processed/records_dev.jsonl
```

Do not use manual gold event annotations for model B. Then:

```powershell
& $py -m src.baseline.train_t5 --system B
& $py -m src.baseline.predict_t5 --system B --split dev
& $py -m src.eval.evaluate --gold data/processed/dev.jsonl --pred outputs/predictions/B_dev.jsonl --output outputs/B_dev_metrics.json
```

Use the same model and training hyperparameters as the selected A run, adding the same overrides if needed. Each model starts from the original pretrained weights independently. B is optional under the plan if time runs out; A is required.

## 6. After team freeze ONLY

After checkpoint selection and team freeze, and after R3 supplies frozen test records for B:

```powershell
& $py -m src.baseline.predict_t5 --system A --split test --after-freeze
& $py -m src.baseline.predict_t5 --system B --split test --after-freeze
```

Omit B if cut. Use the selected checkpoint path if not default. Share both prediction files with R1/R4. Do not tune from test scores or generate test predictions before the freeze. Coordinate the freeze manifest and artifact hashes with R1; these scripts log input hashes and configuration but do not create the team freeze manifest.

## Outputs

- `checkpoints/A/best/` and `checkpoints/B/best/`: best saved models and tokenizers.
- `checkpoints/<run>/run_config.json`: hardware, settings, and data hashes.
- `checkpoints/<run>/truncation.json`, `history.json`, `summary.json`: truncation, training logs, best dev scores.
- `outputs/runs.csv`: completed run summaries (including smoke runs, labeled).
- `outputs/predictions/A_dev.jsonl` and `B_dev.jsonl`: predictions in the project's schema.

Do not commit datasets, virtual environments, checkpoints or outputs. Share generated predictions separately; commit the code files. The training scripts were syntax checked and their three formatting/metric tests passed against your repository. Real model download, CUDA execution, and full training were not tested on your GPU here; setup and smoke train are the required validation. The first run needs internet access for the packages, original DROP archive (if not already shared) and T5 model.
