# Final report draft

Start with the [eight evaluation tables](results/tables.md) and the
[experiment manifest](results/freeze_manifest.json). The frozen predictions
cover the same 2,796 test questions for all three systems. The
[progress tracker](progress.md) lists outstanding sections and owners.

## Draft sections

| Section | Material for the report |
|---|---|
| Related work and neural baselines | [Model setup, training and development results](neural_models.md) |
| Data and evaluation | [Splits, metrics, significance tests and annotation methods](data_setup.md) |
| Event extraction | [Methods, development iterations and held-out evaluation](extraction.md) |
| Error analysis | [Routed errors, system disagreements and examples](error_analysis.md) |

## Results and supporting files

| Tables | Evidence |
|---|---|
| 1–3. Data, overall results and routed subset | [A](results/A_test.json), [B](results/B_test.json), [C](results/C_test.json), paired [A versus B](results/A_vs_B.json) and [A versus C](results/A_vs_C.json) |
| 4. Question categories | [150 reconciled labels](../annotations/question_categories.csv) and [agreement on 50 shared questions](results/category_agreement.json) |
| 5. Template performance | [Matched and routed questions](results/tables.md#5_templates) |
| 6. Extraction | [Both splits](results/extraction_metrics.json) and [original test delivery](results/extraction_metrics_test.json) |
| 7. Oracles | [Oracle comparisons](results/oracle_results.json) including the 317 questions on 20 annotated passages |
| 8. Error analysis | [Sample outcomes](results/error_samples.json), [case notes](../annotations/error_review.csv) and [30 primary labels](../annotations/error_labels.csv) |

Use [tables.json](results/tables.json) for unrounded values. QA scores are
percentages. Extraction metrics and routing rates are fractions. The
[review commands](../README.md#phase-4-review) rebuild tables from existing
local inputs. Raw predictions, worksheets and checkpoints stay outside Git.
