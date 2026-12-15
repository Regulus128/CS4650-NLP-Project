# Results and supporting evidence

[Project overview](../README.md) · [Evaluation tables](results/tables.md) · [Unrounded JSON](results/tables.json) · [Experiment manifest](results/freeze_manifest.json) · [Reproduction guide](../docs/reproduction.md)

The nine repository tables include supplementary breakdowns. Their numbers
identify sections of `tables.md`. The paper groups some of these results
together. QA scores are percentages, paired differences are percentage points,
and the JSON stores extraction scores and routing rates as fractions.

## Find a result from the paper

| Paper section | Repository tables | Supporting files |
| --- | --- | --- |
| §3 · Data and metrics | [1. Splits](results/tables.md#1_data) | [Data preparation, annotation and paired tests](data_setup.md) · [DROP evaluator](../src/eval/UPSTREAM.md) |
| §§4–5 · Methods and setup | [5. Templates](results/tables.md#5_templates) | [Neural models](neural_models.md) · [Extractor](extraction.md) · [Routing policy](#which-templates-transferred) · [Checkpoints](results/freeze_manifest.json) |
| §6.1 · Full test set and routed questions | [2. Overall](results/tables.md#2_main) · [3. Routed](results/tables.md#3_routed) | [A](results/A_test.json) · [B](results/B_test.json) · [C](results/C_test.json) · [A vs. B](results/A_vs_B.json) · [A vs. C](results/A_vs_C.json) |
| §6.2 · Reasoning categories and templates | [4. Categories](results/tables.md#4_categories) · [5. Templates](results/tables.md#5_templates) · [9. Hypothesis subsets](results/tables.md#9_hypothesis_subsets) | [150 question labels](../annotations/question_categories.csv) · [Agreement on 50 shared items](results/category_agreement.json) · [Development comparisons](results/dev_routing_comparison.json) |
| §7.1 · Extraction and oracle experiments | [6. Extraction](results/tables.md#6_extraction) · [7. Oracles](results/tables.md#7_oracles) | [Both splits](results/extraction_metrics.json) · [Test extraction](results/extraction_metrics_test.json) · [Oracle comparisons](results/oracle_results.json) |
| §7.2 · Error analysis | [8. Errors](results/tables.md#8_errors) | [Analysis and examples](error_analysis.md) · [Sample outcomes](results/error_samples.json) · [Case notes](../annotations/error_review.csv) · [Primary labels](../annotations/error_labels.csv) |

## Which templates transferred?

On internal development data, C gained **0.69 F1 points** over A
(95% paired interval +0.32 to +1.06). We selected the five templates on
these same questions. On the held-out split C scored **0.56 points lower**
than A (−1.20 to +0.05). Only player-specific counting retained an advantage
in exact match.

Each cell below gives the number of exact matches **on the questions C
answered symbolically**. Both systems are evaluated on the same IDs within
each split.

| Template | Dev questions | Dev A | Dev C | Test questions | Test A | Test C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T1 · Longest or shortest distance | 181 | 157 | 159 | 155 | 140 | 131 |
| T2 · Player on the longest or shortest play | 50 | 33 | 34 | 32 | 27 | 24 |
| T3 · Player on the first or last play | 46 | 38 | 39 | 37 | 32 | 25 |
| T4 · Count for a player | 111 | 77 | 96 | 90 | 70 | 74 |
| T7 · Count within a half | 10 | 4 | 9 | 9 | 4 | 3 |
| **All routed** | **398** | **309** | **337** | **323** | **273** | **257** |

The [router](../src/qa/router.py) used A for the remaining 2,473 test questions.
T5 (threshold counts) and T6 (distance differences) were disabled. A template
can match a question and still abstain, for example when the required yardage
is missing. [Table 5](results/tables.md#5_templates) separates matches from
successful executions.

## Interpreting the oracle results

The router oracle takes the better score from A and C for each of the 2,796
questions. It estimates an upper bound for choosing between their predictions.
The record oracle instead reruns C with [annotated events](../annotations/gold_events_test.jsonl)
and compares it with ordinary C on the same 317 questions from 20 passages.
F1 rose from 57.67 to 59.56. These diagnostics use different denominators.
