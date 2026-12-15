# Do Structured Events Help Numerical Question Answering?

**A Study of NFL Game Summaries** · Georgia Tech CS 4650

Tam Le Nguyen · Wenwei Xu · Padmanaban Saravanan · Zayd Patel

[Results and evidence](report/README.md) · [All nine tables](report/results/tables.md) · [Reproduction guide](docs/reproduction.md) · [Experiment manifest](report/results/freeze_manifest.json)

We tested whether extracting scoring plays from NFL game summaries helps a model
answer questions about distances, players and counts. We tried two uses for the
same records. System B reads them as additional text. System C runs a program
over them when it can answer a question and otherwise uses System A.

## Results

On **2,796 questions from 188 passages**, direct T5 achieved the highest F1.
Neither change from A was statistically significant. Our held-out split is
the NFL subset of the official [DROP](https://allenai.org/data/drop)
development set. These scores apply to that subset only.

| System | Exact match | Token F1 | F1 change vs. A (95% CI) |
| --- | ---: | ---: | ---: |
| **A** · T5-base with question and passage | **57.62** | **59.19** | — |
| **B** · T5-base with extracted scoring plays | 57.33 | 59.05 | −0.13 [−1.37, +1.05] |
| **C** · Symbolic execution with A as fallback | 57.05 | 58.62 | −0.56 [−1.20, +0.05] |

Scores are percentages. Differences use unrounded scores and are in percentage points.

C answered **323 questions** symbolically. It corrected 34 of A’s errors but
lost 50 exact matches. Four of the five templates that beat A on development
data trailed it on the held-out split. [Error analysis](report/error_analysis.md)
traced 26 of 30 sampled symbolic errors to missing plays. Substituting annotated
records on the [317-question diagnostic subset](report/results/tables.md#7_oracles)
raised C’s F1 by 1.89 points.

## Try a question

From the repository root, run the symbolic example with Python 3.11 or newer.
It uses only the standard library and a short synthetic passage.

```bash
python -m scripts.demo
```

The [example](scripts/demo.py) extracts two field goals, parses the question
and executes a maximum over the recorded distances.

```text
In the first quarter, Alex Lee kicked a 29-yard field goal. In the third quarter, Lee kicked a 43-yard field goal.
How many yards was the longest field goal?
  Q1  fg  Alex Lee  29 yards
  Q3  fg  Lee  43 yards
T1 (max) → 43
```

## Run the project

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

The tests run without DROP, trained models or a GPU. A smaller
[CPU-only setup](docs/reproduction.md#data-and-extraction) also supports
rebuilding the splits and evaluating extraction with the original DROP release.

The repository includes code, annotations and aggregate results.
Raw data, model checkpoints and per-question predictions are excluded.
[Training and inference](docs/reproduction.md#neural-models) require a CUDA GPU.
[Rebuilding the published QA tables](docs/reproduction.md#published-tables)
requires the original predictions.

## Repository guide

| Path | Contents |
| --- | --- |
| [report/](report/README.md) | Methods, error examples and links from the paper to the supporting results |
| [annotations/](annotations/) | Development and test event records, question categories and error labels |
| [src/data/](src/data/) · [src/eval/](src/eval/) | Split preparation, annotation validation, [official DROP scorer](src/eval/UPSTREAM.md) and paired tests |
| [src/baseline/](src/baseline/) | T5 training, event input formatting and prediction for A and B |
| [src/extraction/](src/extraction/) | Scoring rules, event schema, serialization and extraction evaluation |
| [src/qa/](src/qa/) | Question parser, symbolic executor and fallback policy for C |
| [src/analysis/](src/analysis/) | Category analysis, error sampling and table generation |
| [tests/](tests/) | Unit and integration tests |
| [archive/](archive/README.md) | Original plan, progress log and team handoffs |
