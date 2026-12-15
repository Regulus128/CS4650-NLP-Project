# Sports QA with Structured Event Extraction & Numerical Reasoning

> Archived project notes. For the final results and current instructions, see the [project overview](../README.md).

CS4650 project comparing direct T5 answers (A), T5 with event records (B), and
symbolic QA with T5 fallback (C) on the NFL subset of DROP. See [plan.md](plan.md)
for ownership, shared formats, dependencies, and freeze/release rules.
See the [report draft index](../report/README.md), [evaluation tables](../report/results/tables.md)
and [team tracker](progress.md).

## Setup

Run commands from the repository root. Python 3.11+ is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

`requirements.txt` is the single dependency list, grouped into data/evaluation,
neural models, and tests. Configure the PyTorch installation for your GPU before
training. For the Windows RTX 5070 environment, follow the [R2 setup guide](R2_START_HERE.md). Use bf16 on compatible GPUs or fp32 otherwise; the plan excludes fp16
for T5. Run all commands from the repository root.

## Repository layout

```text
src/
  data/          R1: DROP download and split preparation
  eval/          R1: official evaluator, license, and provenance
  analysis/      R1: question categories, error analysis, and tables
  baseline/      R2: neural models
  extraction/    R3: event extraction
  qa/            R4: parsing, execution, and routing
tests/
  data/          Data conversion and split tests
  eval/          Official metrics, JSONL evaluation, and significance tests
  analysis/      Categories, tables, and CLI integration tests
  baseline/      Model input formatting tests
  extraction/    Extraction and matching tests
  qa/            Parser, executor, and router tests
annotations/     Released events, category labels, and error reviews
report/          Report drafts and shared progress tracker
  results/       Freeze manifest and reviewed final tables/metrics
data/            Local raw and processed datasets (Git-ignored)
outputs/         Local experiment files (Git-ignored)
  predictions/   Verified prediction files used for evaluation
  handoffs/      Original model and evaluation deliveries
  review/        Private worksheets, sampled cases, and prior reviews
  tables/        Working copies of generated tables
```

`plan.md` defines team responsibilities and milestones. Run all commands from
the repository root; `pytest.ini` handles test discovery and local imports.

## Prepare the data

```bash
python -m src.data.prepare --download
```

This downloads the [original AllenAI DROP release](https://allenai.org/data/drop),
checks the archive's SHA-256, and extracts the source train/dev JSON into
`data/raw/`. A valid cached archive is reused. If the two original JSON files
are already present, omit `--download`.

Only `nfl_*` passages are retained. Passage IDs are sorted before shuffling with
Python's `random.Random(42)`. The first `ceil(0.10 * N)` passages become internal
dev; the rest become train. Output rows use sorted passage order and original
question order. Official DROP dev becomes this project's **test**, never its
internal dev. The pipeline rejects passage overlap and cross-split query-ID
leakage, and writes:

| Local output | Passages | Questions | Intended use |
|---|---:|---:|---|
| `data/processed/train.jsonl` | 2,663 | 37,432 | Training and rule development |
| `data/processed/dev.jsonl` | 296 | 4,146 | Model selection and rule tuning |
| `data/processed/test.jsonl` | 188 | 2,796 | Sealed until task F (`v-freeze`) |

`outputs/data_stats.json` records counts, answer-type distributions, split
parameters, source hashes, and the duplicate-ID count. Counts above are from the
original archive with the default seed/fraction. Options include `--raw-dir`,
`--output-dir`, `--stats-path`, `--seed`, and `--dev-fraction`; use defaults for
team experiments. Re-running overwrites generated outputs deterministically.

### Shared example format

Rows follow plan §4.1: `query_id`, `passage_id`, `passage`, `question`, `answers`,
and `answer_type`. `answers` is a list of alternatives, each a list of strings.
The primary answer comes first; dev/test retain all `validated_answers` when
present, including duplicates. Internal dev comes from official train, so it
normally has no validated alternatives. `answer_type` describes the primary
answer. Dates retain the official converter's spacing.

**Source anomaly:** two questions in one official-dev NFL passage share an ID
but have different question text. Both are retained. The second occurrence gets
`__duplicate_2` appended to its `query_id` and an extra `source_query_id` field
holding the original ID. Consumers must key predictions by the processed
`query_id`, not `source_query_id`. This preserves all 2,796 question rows without
prediction collisions. The same policy handles within-passage duplicates in
other input files; duplicates across passages or splits are rejected.

### Test hygiene and handoff

Before F, share train and internal-dev inputs and derived artifacts with
R2/R3/R4. R1 keeps the official DROP dev source and processed test split
private during development. After F, the team uses the processed test split
for the frozen runs. At G, R1 releases only the approved test event file.
The review worksheet, prior draft and adjudication notes stay private.

The vendored evaluator is unmodified upstream code; provenance and licensing
are in [src/eval/UPSTREAM.md](../src/eval/UPSTREAM.md). Its `get_metrics` returns EM/F1
on a 0–1 scale. The project CLI below handles processed JSONL and reports
percentages; the upstream CLI expects original DROP JSON.

## Evaluation and analysis

Run these on **internal dev** before freeze. To generate System C predictions
from R3's event records and R2's System A predictions, run the router.

```bash
python -m src.qa.router --questions data/processed/dev.jsonl \
  --records data/processed/records_dev.jsonl \
  --fallback outputs/predictions/A_dev.jsonl \
  --enabled-templates T1 T2 T3 T4 T7 --output outputs/predictions/C_dev.jsonl
```

Omit `--fallback` for a symbolic-only smoke run. Abstentions then produce an
empty prediction list. A supplied fallback must contain exactly the question
split's `query_id` set. The router prints the routing rate and abstention counts.
Omit `--enabled-templates` to evaluate all implemented templates. Pass
`--enabled-templates T7` to let only T7 override A, or pass the flag without IDs
to disable every symbolic override. Disabled matches retain their `program`
and `template_id` and report `abstain_reason: "template_disabled"`.
Use `python -m pytest -q tests/qa` to check the parser, executor, and integration
with the extractor on synthetic data.

```bash
python -m src.eval.evaluate --gold data/processed/dev.jsonl \
  --pred outputs/predictions/A_dev.jsonl --output outputs/evaluation/A_dev.json

python -m src.data.stats

python -m src.eval.significance --gold data/processed/dev.jsonl \
  --a outputs/predictions/A_dev.jsonl --b outputs/predictions/C_dev.jsonl \
  --output outputs/evaluation/A_vs_C_dev.json

python -m src.analysis.make_tables --gold data/processed/dev.jsonl \
  --a outputs/predictions/A_dev.jsonl --c outputs/predictions/C_dev.jsonl \
  --b outputs/predictions/B_dev.jsonl --data-stats outputs/data_stats.json \
  --extraction-metrics outputs/extraction_metrics_dev.json --output-dir outputs/tables/dev
```

Evaluation reports overall EM/F1 and breakdowns by primary answer type,
heuristic category, and routing status. Missing predictions count as zero;
unknown or duplicate IDs and malformed predictions are errors. Missing routing
metadata is reported as `unknown`, not `false`. `--subset ids.txt` selects
processed query IDs (one per line) in both evaluation and significance.
Unknown subset IDs and empty subsets are rejected.

The default significance run uses 10,000 paired question resamples, seed 42,
a 95% percentile F1-difference interval, and exact two-sided McNemar on EM.
The difference is the second system minus the first, in percentage points.
Use `--resamples` and `--seed` only when intentionally changing that protocol.

For checkpoint evaluation in R2, import
`from src.eval.evaluate import score_prediction` and call
`score_prediction(prediction_list, example["answers"])`. It returns `(em, f1)`
on a **0–1 scale**, independently maximized over references. Average these
values over all development questions when selecting the checkpoint.

Template statistics read only `data/processed/train.jsonl` and write the top
50 masked templates plus heuristic category × answer-type counts to
`outputs/train_template_stats.json`. Capitalization-based name masking is
approximate. The CLI requires a file named `train.jsonl` to prevent accidental
dev/test use; this is a guard against mistakes, not content-based enforcement.
Heuristic labels are analysis aids, not R4's question parser. To export labels:

```bash
python -m src.analysis.categorize --gold data/processed/dev.jsonl \
  --output outputs/dev_categories.json
```

Tables compare every system on the same C-routed subset. Use `--b` to include B, and
optional manual categories, extraction metrics, oracle predictions, and error
labels when available. The command writes `tables.json` and `tables.md` and
marks missing artifacts as pending. Table generation requires complete A/C
predictions on the selected gold split; B is optional if cut under plan §9.
C predictions must include `template_id`: `T1`–`T10` when a parser template
matched (including executor abstentions), and `null` otherwise. Per-template
tables report both matched and routed subsets; A/B/C use identical IDs within
each subset.

### Reproduce the R1 internal-dev handoff

Start with `data/processed/dev.jsonl` and `outputs/data_stats.json` from data
preparation. Place R2’s delivered `A_dev.jsonl` and `B_dev.jsonl` in
`outputs/predictions/`. From the repository root, run:

```bash
python -m src.extraction.extractor data/processed/dev.jsonl data/processed/records_dev.jsonl
python -m src.extraction.eval_extraction --split dev \
  --gold annotations/gold_events_dev.jsonl --pred data/processed/records_dev.jsonl \
  > outputs/extraction_metrics_dev.json
python -m src.qa.router --questions data/processed/dev.jsonl \
  --records data/processed/records_dev.jsonl --fallback outputs/predictions/A_dev.jsonl \
  --enabled-templates T1 T2 T3 T4 T7 --output outputs/predictions/C_dev.jsonl
python -m src.analysis.dev_audit --enabled-templates T1 T2 T3 T4 T7
```

The audit replays every routing decision and verifies all fallback answers.
`outputs/dev_audit/` contains system scores, paired tables, input hashes,
the dev C-oracle rehearsal and the review queue. For R4.5, start a working
copy of `routed_errors.jsonl` at `outputs/c_dev_errors.jsonl`. Fill its
`label` field with `extraction`, `parse`, `exec` or `gold_noise`. Use
`passage_id` to look up the dev passage and extracted records. Share the
extraction-labeled rows with R3. Subsequent audits regenerate the queue and
preserve the separately saved labels.

### Table input contracts

C predictions require boolean `routed` and a `template_id` field. Routed
predictions require a non-null template ID. Missing or invalid metadata is
rejected. Matched subsets include fallback answers after executor abstention;
routed subsets exclude them. Coverage uses all gold questions as the denominator,
and within-template routing rate is routed/matched. Empty subsets have null
EM/F1.

- `--manual-categories` accepts a CSV with `query_id,category` and one plan §7
  category per sampled question. The optional `label_source` defaults to
  `manual`. The P1 file uses `worksheet` for the reconciled labels.
- `--extraction-metrics`: JSON mapping split names to R3's metric objects, e.g.
  `{"dev": {"precision": 0.9, "recall": 0.8, "f1": 0.847, "scale": "fraction", "field_accuracy": {"yards": 0.95}}}`.
  Values are displayed as supplied; include their scale. R3 owns matching and
  metric computation; R3.8 supplies test metrics after G.
- `--oracle`: C-oracle prediction JSONL covering every question in the selected
  gold-record passages, using processed IDs. Ordinary C is restricted to those
  same IDs. Router-oracle is computed directly from A/C scores as independent
  per-question maxima for EM/F1.
- `--error-labels`: CSV `query_id,label`, one row per assigned label. Counts
  represent label assignments, not necessarily distinct questions.
- `--data-stats`: generated `outputs/data_stats.json`.

## Annotation sampling and release

R1 selects the sealed test annotation sample reproducibly:

```bash
python -m src.data.sample_gold
```

This saves 20 passage IDs (seed 42) and source metadata under `annotations/`;
it does not create event annotations. Annotate using R3's agreed event schema.
Keep the gold records sealed until task G, which requires F and R1.5.

Check annotation structure and source alignment without computing test scores:

```bash
python -m src.data.validate_gold \
  --gold annotations/gold_events_test.jsonl \
  --data data/processed/test.jsonl --ids annotations/test_passage_ids.txt \
  --output outputs/validation/gold_test_validation.json
```

This validates fields, evidence spans, surface-form names, ordering and sample
membership. It does not establish event completeness or semantic correctness;
independent review and adjudication are required before finalizing gold. Keep
review notes sealed alongside the annotations and record the final reviewed
file hash before any test score is seen. Draft hashes are provenance records,
not freeze commitments.

## Freeze and reproducibility

Follow [plan §6](plan.md#6-freeze-task-f-and-gold-release-task-g). Freeze the
code, routing policy, and selected checkpoints only after the real dev dry run.
Create and commit `report/results/freeze_manifest.json` with checkpoint paths
and hashes, then create the annotated `v-freeze` tag. Run test extraction and
prediction from that revision after tagging, once per system.

Record the test event-gold SHA-256 before anyone sees a test score. Release that
gold in G with `git add -f annotations/gold_events_test.jsonl`; G does not wait
for the test evaluation. Add records and prediction hashes to the manifest as
their owners deliver them, and verify input hashes before scoring. Hash checks
are a required workflow step; the evaluation CLIs do not enforce the manifest.

Keep raw data, checkpoints, predictions, logs, and working tables in Git-ignored
locations. Review final tables/metrics and copy them into `report/results/`
for committing. Main tables may precede R3.8 extraction metrics and R4.7 oracle
outputs; regenerate the tables from the same frozen predictions when those
inputs arrive. Document any post-freeze bug fix and its before/after numbers.

### Checkpoint fingerprints at freeze

On the machine holding each selected checkpoint, run
`python -m src.eval.artifact_hash checkpoints/A/best` and repeat for B.
Keep the file inventory and put the reported directory digest and checkpoint
path in the freeze manifest. The digest covers sorted relative filenames and
the SHA-256 of their exact bytes, including weights, tokenizer and configs.
To verify a copy, append `--expect DIGEST_FROM_MANIFEST`. The same command on
a single file uses standard SHA-256. For cross-platform transfers, preserve
exact bytes. The delivered R2 training-input hashes match the local train/dev
data and v1 records when reproduced with Windows CRLF newlines.

## Phase 4 review

Run from the project root with the original frozen inputs available locally.
The current [tracker](progress.md) lists the owners and handoffs.

### P1 question categories

The [150 final labels](../annotations/question_categories.csv) combine four
worksheets. Two covered the same 50 questions and agreed on 42 before
reconciliation (84%, Cohen’s κ = 0.803). See the [method](../report/data_setup.md#question-categories),
[agreement statistics](../report/results/category_agreement.json) and
[Table 4](../report/results/tables.md#4_categories).

With the original worksheets in `outputs/review/p1/returns/` and the eight
decisions in `outputs/review/p1/adjudication.csv`, run
`python -m src.analysis.manual_categories collect` to reproduce the labels
and agreement statistics. Keep the original worksheets local. Use the table
commands below to refresh Table 4 from the reconciled CSV.

### P2 and extraction tables

`python -m src.analysis.error_analysis` regenerates the three sampled review
files under `outputs/review/`. Reviewers can look up the full passage, records,
predictions and scores by query ID. The [case notes](../annotations/error_review.csv)
hold one explanation per unique ID. Only the 30 sampled routed C errors need a
primary label. A/B cases use consistent, contradicted or inconclusive to
describe whether the answer fits the serialized records.

```bash
python -m src.analysis.error_analysis --review
python -m src.analysis.review_tables
```

The first command checks the notes and exports the P2 sample outcomes and
labels. The second checks input hashes and verifies [R3’s test metrics](../report/results/extraction_metrics_test.json)
against the frozen records and approved gold. It combines the delivered test
metrics with recomputed dev metrics for Table 6 and writes working tables
to `outputs/tables/test/`. Inspect them,
then run `python -m src.analysis.review_tables --publish` to update the copies
in `report/results/`. This step preserves the published scores and includes
the oracle and the P1 labels. It uses existing predictions throughout.
