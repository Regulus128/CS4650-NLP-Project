# Project progress

> Archived project notes. For the final results and current instructions, see the [project overview](../README.md).

Last updated: **December 14, 2026**. Task IDs and dependencies follow
[plan.md](plan.md). This file is the shared progress tracker; the README
contains setup, usage, and [integration contracts](workflow.md#table-input-contracts).

**Phase 4 is open.** Use `v-freeze` (4472e44) for test runs. All three prediction files and extracted records are verified. All [nine test tables](../report/results/tables.md) are available. Table 4 includes the reconciled P1 worksheets.

## How to update

Each owner updates their rows when work starts, a dependency changes, or a
handoff is ready. Include the artifact path or PR, verification performed,
remaining work, and the next owner unblocked. Mark a task complete only after
its definition of done is met. Record team notification separately from
artifact preparation. Keep sealed passage IDs, questions, and annotations out
of this tracker.

States: **Complete**, **In progress**, **Waiting**, **Not reported**, and
**Not started**. “Not reported” means no deliverable or owner update is available
in this checkout; it does not imply a teammate has done no work elsewhere.

## R1 — Data and evaluation

| Task | State | Evidence / handoff | Remaining work or dependency |
|---|---|---|---|
| R1.1 Data | Complete | `src/data/prepare.py`; local `data/processed/{train,dev,test}.jsonl`; `outputs/data_stats.json` | Train/dev splits used in training, extraction and routing |
| R1.2 Evaluation | Complete | `src/eval/drop_eval.py`, `evaluate.py`; official metric parity and JSONL tests | Used for checkpoint scoring and dev evaluation |
| R1.3 Template stats | Complete | `src/data/stats.py`; local `outputs/train_template_stats.json`, top 50 train-only templates and cross-tabs | Included in the R4 dev review package |
| R1.4 Significance | Complete | `src/eval/significance.py`; seeded paired bootstrap and exact McNemar tests | Used in the dev tables |
| R1.5 Test gold | Complete | R1 approved the AI-reviewed annotations for all 20 passages (167 events) on December 10. The validated SHA-256 is recorded below. | Released at G. |
| R1.6 Tables + dev dry run | Complete | Replayed all 4,146 final C predictions, verified all 3,748 fallbacks and reproduced R4’s supplied tables. Full dev tables and input hashes in `outputs/dev_audit/`. | Selected policy frozen at F. |
| R1 report drafts | Complete (drafts) | [Data/metric/Setup draft](../report/data_setup.md) | Data, metrics, hardware, run settings and initial and final-policy dev comparisons integrated |
| G Gold release | Released | Approved event file published on main after F. | Used in R3.8 and R4.7. |
| R1.7 Test evaluation | Complete | [Test results](../report/results/tables.md) and paired comparisons verified on all 2,796 questions. | Includes supplemental H2/H4 results. |

## R2 — Neural models

| Task | State | Evidence / next action | Dependencies for completion |
|---|---|---|---|
| R2.1 Format + smoke train | Complete | RTX 5070 with BF16 verified. Smoke test completed with EM 28.125 and F1 33.938. Train/dev truncation: 13%/25%. | None |
| R2.2 Train A | Complete | T5-base trained for 3 epochs. Dev EM 45.369, F1 49.781. Train/dev truncation: 13.75%/15.61%. Best model saved to `checkpoints/A/best`. | None |
| R2.3 A_dev | Complete | `A_dev.jsonl` generated and delivered via Teams. | None |
| R2.4 B training + B_dev | Complete | The refreshed B delivery covers all 4,146 dev IDs. File-based EM/F1 is 45.13/49.58. | Preserve checkpoint for R2.6. |
| R2.5 Report | Complete | Related Work, neural model Methods, training configuration and development results documented in `report/neural_models.md`. | None |
| R2.6 Test predictions | Complete | R1 verified both supplied hashes and all 2,796 IDs for each of A_test and B_test. | Included in the main test tables. |

## R3 — Event extraction

| Task | State | Evidence / next action | Dependencies for completion |
|---|---|---|---|
| R3.1 Schema + serializer | Complete | Shared dataclass and serializer in src/extraction | Used by R1’s validator, R2’s System B and R4’s executor |
| R3.2 Dev gold | Complete with targeted human review | All 72 events across 10 passages passed structural validation after expanding 11 evidence spans | R3 approved the AI review and resolved ambiguous cases. See [review details](../report/extraction.md). |
| R3.3 Extractor v1 | Complete | Patterns, quarter tracking and train-derived tests | Available locally |
| R3.4 Train/dev records | Complete | 2,663 train and 296 dev passage rows; generation commands in report/extraction.md | Used for System B and the initial C dev run |
| R3.5 Extraction eval | Complete | Dev F1 rose from 0.6903 to 0.9859 on the same 10 tuning passages | See [extraction report](../report/extraction.md) |
| R3.6 Extractor v2 | Complete | Final records at `de9ed7d` contain 1,231 events across 296 dev passages. R1 verified the delivered digest and replayed C. | Used in the final dev comparison. |
| R3 report draft | Complete | [Extraction methods, reviewed dev evaluation and final record digest](../report/extraction.md) | Held-out metrics integrated. |
| R3.7 Test records | Complete | R1 ran the tagged extractor once. All 880 events across 188 passages passed structural validation. | Used by B and C and verified for R3.8. |
| R3.8 Test extraction metrics | Complete | R1 reproduced [R3’s delivered metrics](../report/results/extraction_metrics_test.json) with 111 matches from 114 predictions and 167 references over 20 passages. Precision 97.37%, recall 66.47%, F1 79.00%. | [Table 6](../report/results/tables.md#6_extraction) |

## R4 — Parsing, execution and routing

| Task | State | Evidence / next action | Dependencies for completion |
|---|---|---|---|
| R4.1 Templates | In progress | T1–T7 implemented in `src/qa/parser.py`. R1.3 train stats available. | R4 to confirm final template priorities against train questions and stats |
| R4.2 Parser | Complete (core parser) | T1–T7, unsupported-question tests and three examples per template in `tests/qa`. Matched 554 of 4,146 questions in the final dev run. | Selected templates recorded in R4.5 |
| R4.3 Executor | Complete | `src/qa/executor.py` uses R3's `EventRecord` schema. Hand-written record tests cover core operations and abstentions | The tie-policy comparison from plan §5 has no recorded result. |
| R4.4 Router + C_dev | Complete | Verified the final C file from `bb5f688` against the merged code at `c645bc6` and R3’s final records. | Included in the freeze. |
| R4.5 Dev error loop | Complete | Both error reviews delivered. T1, T2, T3, T4 and T7 enabled with A fallback. Each enabled template exceeded A’s exact match on its routed dev questions. | Policy recorded in the freeze manifest. |
| R4 report drafts | Complete (drafts) | Introduction, hypotheses and hybrid QA methods integrated. | Team review |
| R4.6 C_test | Complete | R1 ran the frozen policy once. 323 routed answers and 2,473 verified A fallbacks. | Used in R4.7. |
| R4.7 Oracles | Complete | R1 reproduced all 317 oracle rows and the paired comparison. [Oracle results](../report/results/oracle_results.json) | Included in Table 7. |

## Shared milestones

| Task | State | Evidence / remaining work |
|---|---|---|
| K Kickoff | In progress (administrative confirmation) | All four roles have delivered work, the shared formats are in use, and GPU training and repository setup are complete. Deadline and stand-up arrangements from §11 are unconfirmed in the repository. |
| F Freeze | Complete | Annotated tag `v-freeze` pins the reviewed code and approved gold hash. See the [manifest](../report/results/freeze_manifest.json). |
| P1 Question categories | Worksheets reconciled | [150 labels](../annotations/question_categories.csv) in [Table 4](../report/results/tables.md#4_categories). Agreement before reconciliation was 42/50 (84%), κ = 0.803. [Method and limitations](../report/data_setup.md#question-categories) |
| P2 Error analysis | Complete (AI review) | [Reviewed all three samples](../report/error_analysis.md) covering 50 A/C disagreements, 30 routed errors and 20 A/B disagreements. Table 8 and four examples available. |
| P3 Final report sections | In progress | Integrated draft revised after feedback. Final team review pending. |
| P4 Submission | Waiting | P3, number checks, proofreading and final reproducibility review |

## Validation and local artifacts

- **166 automated tests pass in the R1 checkout**, including official metric parity, deterministic
  splits, subset alignment, bootstrap/McNemar checks, and CLI integration.
- Template tests cover `T1`–`T10` validation, matched-but-abstained questions,
  routed subsets, and missing metadata rejection.
- Dev sanity check: all **4,146** questions score **100 EM/F1** when using gold
  answers and **0 EM/F1** with empty predictions. Stored in local
  `outputs/validation/dev_metric_sanity.json`; these are not model results.
- Local splits: **37,432 train / 4,146 dev / 2,796 test** questions.
- R1 has published the freeze tag and approved gold. R1 verified the input hashes and scored all three systems.

The SHA-256 of the sealed, AI-reviewed event file on December 10 is
`4881b402c03fbc9117c1ee5ae34e1f382a12eb0641880c50b8885873479d74bf`.
R1 recorded it before running any test evaluation. The private review receipt
and validation output identify the file R1 approved on December 10.

## Next handoffs

1. **All** — review the paper, citations and disclosures against the course instructions.
2. **R1** — insert the video link, check playback permissions and confirm all four members on Gradescope.

R1 derived the expected directory digests from R2’s eight reported per-file
hashes for each checkpoint. R2 can verify the bytes with
`python -m src.eval.artifact_hash CHECKPOINT_PATH --expect EXPECTED_DIGEST`.

| Checkpoint path | Expected directory SHA-256 from R2’s inventory |
|---|---|
| `checkpoints/A/best` | `7e2a063d85153d25605d83baf5dea71a6c1ac3b29f0f4f14b9c94707fdab7147` |
| `checkpoints/B/best` | `b8bf1bcbd4ffa984a3c9f93f1049a0ce9d59d955c03c52b4fabf8c047936ee45` |

## Update log

| Date | Contributor | Change | Verification / handoff |
|---|---|---|---|
| 2026-12-03 | R1 | Data pipeline, scoring, template stats, significance, table tooling, annotation sample and report draft | R1.1–R1.4 completed; local artifacts ready |
| 2026-12-03 | R1 | Reconciled F/G/R3.8/R4.7 and required template metadata; centralized progress here; removed README status sections | 55 tests pass; real dev predictions and schema still awaited |
| 2026-12-06 | R3 | Implemented the event schema, serializer, v1 extractor, dev mini-set and extraction evaluation in `58ab3fe`, merged via PR #1 (`66fffd8`). | R3.1 and R3.3–R3.5 delivered on the current dev draft. Reproduced 39 matched / 41 predicted / 72 reference events. |
| 2026-12-06 | R1 | Pulled R3, prepared sealed annotation draft, added validator, regenerated dev artifacts | 79 tests pass; human annotation review and real dev predictions outstanding |
| 2026-12-07 | R4 | Implemented typed programs, T1–T7 parsing, executor, System C fallback routing and tests in `55034cf`. | Synthetic parser, executor and router tests accompanied the implementation. Real A fallback integration followed on December 10. |
| 2026-12-09 | R2 | Implemented T5 formatting, training and prediction pipeline; configured local RTX 5070 environment | R2.1 in progress; smoke training pending |
| 2026-12-09 | R2 | Completed GPU setup and 1k-example T5-base smoke training. EM 28.125, F1 33.9375. | R2.1 complete; R2.2 training started |
| 2026-12-10 | R2 | Completed T5-base training for Systems A and B on RTX 5070. | A_dev and B_dev generated and delivered via Teams. A: EM 45.369, F1 49.781; B: EM 45.321, F1 49.776. R2.1–R2.4 complete. |
| 2026-12-10 | R2 | Merged neural pipeline and report in PR #2 (`0c0ebd4`). Training summaries select step 3510 for both systems. | R2.5 draft available. Per-file checkpoint hashes provided locally for F. |
| 2026-12-10 | R4 / R1 | Integrated System C on main in `f6f52f6` and ran the router with R2’s A fallback and R3’s v1 records. | 286 routed, 3,860 fallbacks. All fallback answers matched A. Abstentions comprised 3,602 no parse, 170 no records, 78 unsupported, 9 missing field and 1 tie. |
| 2026-12-10 | R1 | Completed the initial real A/B/C dev table run and generated R4’s routing review queue. | 4,146 aligned questions and 136 routed C errors. R4 owns the labels and final policy. |
| 2026-12-10 | R1 | Approved the reconciled annotations after a second model-generated pass over all 20 sealed passages. Preserved the draft, completed worksheet and adjudication notes privately. | 167 events validated. Reviewed SHA-256 recorded above. |
| 2026-12-10 | R1 | Closed R1.5. | Verified the approved file against the recorded SHA-256. G awaits F. |
| 2026-12-10 | R1 | Prepared `outputs/handoffs/R4_dev_review.zip` with the review queue, paired tables, internal-dev questions and records, and train template statistics. Ready to send to R4. | Regenerated the queue and tables from the delivered A/B files in a clean working directory. Both matched byte for byte. |
| 2026-12-10 | R3 | Reviewed the dev annotations and incorporated both R4 extraction reviews in `6d062ff`. | On the ten tuning passages, 70 of 72 reference events matched. |
| 2026-12-10 | R4 | Labeled the routed errors, evaluated R3’s first v2 records and supplied the selected policy at `bb5f688`. | C answered 90 of 107 flagged questions correctly. R4 supplied remaining cases and regressions to R3. |
| 2026-12-11 | R3 | Added the two remaining reviewed scoring plays in `de9ed7d`, merged via PR #3. | R1 verified the final records across 296 dev passages and 1,231 events. R3.6 complete. |
| 2026-12-11 | R4 | Delivered final C_dev and tables using those records and templates T1–T4 and T7. Routing changes merged at `c645bc6`. | 398 symbolic answers and 3,748 A fallbacks. R4.4 and R4.5 complete. |
| 2026-12-11 | R1 | Verified R4’s final C predictions and supplied tables against R3’s final dev records. Replayed the oracle with the selected templates. | C scored 45.95 EM / 50.38 F1. The full R1 tables, policy and input hashes are in `outputs/dev_audit/`. |
| 2026-12-11 | R1 | Prepared the R2 final-v2 dev prediction package with records and Windows instructions. | Awaiting B_dev_v2.jsonl. Freeze preparation is underway. |
| 2026-12-11 | R2 / R1 | Received and scored B_dev_v2. Refreshed the policy-aware dev tables. | 340 predictions changed from v1, with 61 EM gains and 68 losses. The original B file is preserved. |
| 2026-12-11 | R1 | Prepared the freeze manifest with R2 checkpoint inventories, approved gold digest, selected routing policy and final dev input hashes. | Replayed all 4,146 questions and passed 160 tests. Tag and post-freeze artifacts pending. |
| 2026-12-11 | R1 | Published annotated tag `v-freeze` and released the approved gold on main after the tag. | Gold SHA-256 verified. R2.6 (A), R3.7 and P1 can begin. |
| 2026-12-11 | R1 | Verified A_test and generated records_test and C_test from v-freeze. | Hashes recorded in the manifest. No QA scores computed. |
| 2026-12-11 | R1 | Verified the six test artifact hashes and evaluated all 2,796 questions. | EM/F1 for A 57.62/59.19, B 57.33/59.05, C 57.05/58.62. Both paired F1 intervals include zero. |
| 2026-12-11 | R4 / R1 | Verified both R4.7 delivery hashes and reproduced the frozen oracle on all 317 questions from 20 approved passages. | Six additional exact matches and zero losses. EM and F1 both increased by 1.89 points. |
| 2026-12-11 | R1 | Verified R3.8 on both splits and integrated extraction metrics and oracle results. | Main scores and paired comparisons reproduced. |
| 2026-12-11 | R1 | Prepared P1 packets and checked the agreement and adjudication workflow on synthetic labels. | Validated the workflow before collection. |
| 2026-12-11 | R1 | Reviewed 86 distinct IDs across 100 P2 sample positions. | Exported 30 taxonomy labels and four illustrative cases. |
| 2026-12-11 | P1 | Reconciled eight differences across 50 shared questions. | Verified 150 unique IDs and updated Table 4 for all systems. |
| 2026-12-11 | R3 / R1 | Integrated the R3.8 delivery after verifying every metric against frozen records and approved gold. | Table 6 values unchanged. |
| 2026-12-14 | R1 | Integrated review feedback and added reproducible [H2/H4 subset scores](../report/results/tables.md#9_hypothesis_subsets). | Original eight result tables unchanged. |
