# Reproducing the experiment

Run commands from the repository root with Python 3.11 or 3.12. Use a fresh
checkout for new runs. The extractor and router write directly to their output
paths. Keep any original predictions and records separate.

| Goal | Inputs beyond the checkout |
| --- | --- |
| [Run the example](../README.md#try-a-question) | Python only |
| [Run tests](../README.md#run-the-project) | NumPy, SciPy and pytest |
| [Rebuild splits and score the extractor](#data-and-extraction) | Original DROP release, NumPy and SciPy |
| [Train A and B](#neural-models) | Full dependencies, CUDA GPU, T5-base weights and Git history for extractor v1 |
| [Run C](#symbolic-routing-and-evaluation) | Split, extracted records and A predictions |
| [Verify all nine published tables](#published-tables) | Rebuilt data and the four original prediction files |

The [offline checks](../tests/test_publication.py) verify the released annotation
hashes, the main scores and the generated Markdown tables using only tracked files.

The [manifest](../report/results/freeze_manifest.json) identifies the inference
revision [`v-freeze`](https://github.com/Regulus128/CS4650-NLP-Project/tree/v-freeze)
(`4472e44`), checkpoint fingerprints, routing policy and input hashes. Use
`main` for the released annotations and analysis code. The test annotations and
final analysis were added after the tag.

## Data and extraction

The following commands use Bash. For a CPU-only environment you can install
just the dependencies used by the tests, data preparation and evaluation.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "numpy>=1.26,<3" "scipy>=1.10,<2" "pytest>=7,<10"
python -m pytest -q
```

Prepare the NFL subset from the [original DROP release](https://allenai.org/data/drop).
The download step checks the archive SHA-256 and reuses a cached
`data/raw/drop_dataset.zip`. If you already have the two original JSON files,
place `drop_dataset_train.json` and `drop_dataset_dev.json` in `data/raw/` and
omit `--download`.

```bash
python -m src.data.prepare --download
python -m src.data.stats
```

Check `outputs/data_stats.json` against the [split counts](../report/data_setup.md#data).
Each line of `data/processed/{train,dev,test}.jsonl` contains one question.
Join questions to passage records by `passage_id` and to predictions by
`query_id`. Each element of `answers` is one reference answer represented
as a list of spans.

Generate the final v2 records and score them on the two annotated subsets.
The [event schema](../src/extraction/schema.py) stores one event per scoring
play. Each JSONL row contains a passage ID and its ordered list of events.

```bash
for split in dev test; do
  python -m src.extraction.extractor \
    "data/processed/$split.jsonl" "data/processed/records_$split.jsonl"
  python -m src.extraction.eval_extraction --split "$split" \
    --gold "annotations/gold_events_$split.jsonl" \
    --pred "data/processed/records_$split.jsonl" > "outputs/extraction_metrics_$split.json"
done
```

Compare the two outputs with [Table 6](../report/results/tables.md#6_extraction).
On the 20 held-out passages, 111 of 114 predictions match the 167 gold events.
The JSON reports fractions, with F1 approximately 0.7900.

To check the released gold against the original passage sample, regenerate the
IDs under `outputs/`. This validates membership, ordering, fields and evidence
spans. It cannot establish whether every scoring play was annotated correctly.

```bash
python -m src.data.sample_gold --output outputs/validation/test_passage_ids.txt
python -m src.data.validate_gold --gold annotations/gold_events_test.jsonl \
  --data data/processed/test.jsonl --ids outputs/validation/test_passage_ids.txt \
  --output outputs/validation/gold_test_validation.json
```

## Neural models

Install the [full dependencies](../requirements.txt) with a CUDA-enabled build of
PyTorch. The Windows training machine used Python 3.11 and an RTX 5070.
The optional [PowerShell setup script](../scripts/setup_r2.ps1) creates
`.venv-r2`, installs PyTorch 2.7.1 with CUDA 12.8 and checks GPU operations.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_r2.ps1
.\.venv-r2\Scripts\python.exe -m pytest -q
```

In PowerShell use that interpreter in place of `python`. The commands below
use Bash. A and B start independently from T5-base. For a short GPU check,
add `--smoke` to the training command. Prediction requires a full checkpoint.

```bash
python -m src.baseline.train_t5 --system A
python -m src.baseline.predict_t5 --system A --split dev
```

**B used v1 for training and checkpoint selection, then v2 for inference.**
The following block temporarily writes v1 records to the paths used by the
trainer, then restores v2 development records. Run it in a fresh working copy.
It reads [the v1 revision](https://github.com/Regulus128/CS4650-NLP-Project/commit/58ab3fe51e96dbc5445ca459154aa0d462fe04aa)
without switching branches. A shallow clone or a source ZIP may lack this history.

```bash
(
  set -eo pipefail
  mkdir -p outputs/extractor-v1
  git archive 58ab3fe src | tar -x -C outputs/extractor-v1
  (
    cd outputs/extractor-v1 || exit 1
    for split in train dev; do
      python -m src.extraction.extractor \
        "../../data/processed/$split.jsonl" "../../data/processed/records_$split.jsonl"
    done
  )
  python -m src.baseline.train_t5 --system B
  python -m src.extraction.extractor data/processed/dev.jsonl data/processed/records_dev.jsonl
  python -m src.baseline.predict_t5 --system B --split dev
)
```

The [training settings](../report/neural_models.md) describe the original runs.
Keep `checkpoints/{A,B}/best/` with the corresponding parent `run_config.json`.
For an original checkpoint, compare the result of
`python -m src.eval.artifact_hash checkpoints/A/best` (or B) with the manifest.
Retraining may produce different weights and scores.

## Symbolic routing and evaluation

The frozen policy allows T1, T2, T3, T4 and T7. Pass them explicitly because the
CLI default allows every template. The fallback must cover the same query IDs as
the questions. A prediction row contains a `query_id` and a `prediction` list of
answer spans. C also records the program, template, routing decision and reason
for abstaining.

```bash
python -m src.qa.router --questions data/processed/dev.jsonl \
  --records data/processed/records_dev.jsonl --fallback outputs/predictions/A_dev.jsonl \
  --enabled-templates T1 T2 T3 T4 T7 --output outputs/predictions/C_dev.jsonl
python -m src.eval.evaluate --gold data/processed/dev.jsonl \
  --pred outputs/predictions/C_dev.jsonl --output outputs/evaluation/C_dev.json
python -m src.eval.significance --gold data/processed/dev.jsonl \
  --a outputs/predictions/A_dev.jsonl --b outputs/predictions/C_dev.jsonl \
  --output outputs/evaluation/A_vs_C_dev.json
python -m src.analysis.make_tables --gold data/processed/dev.jsonl \
  --a outputs/predictions/A_dev.jsonl --b outputs/predictions/B_dev.jsonl \
  --c outputs/predictions/C_dev.jsonl --data-stats outputs/data_stats.json \
  --extraction-metrics outputs/extraction_metrics_dev.json --output-dir outputs/tables/dev
```

The paired comparison reports C minus A. The [development comparison](../report/results/dev_routing_comparison.json)
used the same questions as template selection.

For a separate held-out experiment, fix the model and routing choices first.
Run each neural prediction command with `--split test --after-freeze` in place
of `--split dev`. Use the test filenames in the routing and scoring commands.
The neural CLI refuses to overwrite existing test predictions. Use extracted
v2 records for B and C. The gold events are only for extraction scoring and
the separate oracle diagnostic.

## Published tables

The committed [tables](../report/results/tables.md) and [JSON](../report/results/tables.json)
can be read directly. To rebuild them, complete the data and extraction steps
and supply these original files under `outputs/predictions/`.

- `A_test.jsonl`, `B_test.jsonl` and `C_test.jsonl` cover all 2,796 test questions.
- `C_oracle_test.jsonl` covers all 317 questions on the 20 annotated passages.

```bash
python -m src.analysis.review_tables
diff -u report/results/tables.json outputs/tables/test/tables.json
diff -u report/results/tables.md outputs/tables/test/tables.md
```

The review checks input hashes, recomputes the comparisons and writes to
`outputs/tables/test/`. Hashes depend on exact bytes, including line endings.
Use `src.analysis.make_tables` for new predictions. The published review
requires the original files even if a new run gives the same scores.
