# Project progress

Last updated: **December 10, 2026**. Task IDs and dependencies follow
[plan.md](../plan.md). This file is the shared progress tracker; the README
contains setup, usage, and [integration contracts](../README.md#table-input-contracts).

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
Named owners remain unassigned in the plan.

## R1 — Data and evaluation

| Task | State | Evidence / handoff | Remaining work or dependency |
|---|---|---|---|
| R1.1 Data | Complete | `src/data/prepare.py`; local `data/processed/{train,dev,test}.jsonl`; `outputs/data_stats.json` | Train/dev ready for R2/R3/R4; distribution not confirmed |
| R1.2 Evaluation | Complete | `src/eval/drop_eval.py`, `evaluate.py`; official metric parity and JSONL tests | API ready for R2 checkpoint scoring and R4 error analysis |
| R1.3 Template stats | Complete | `src/data/stats.py`; local `outputs/train_template_stats.json`, top 50 train-only templates and cross-tabs | Ready for R4.1; delivery not confirmed |
| R1.4 Significance | Complete | `src/eval/significance.py`; seeded paired bootstrap and exact McNemar tests | Available to R1.6 |
| R1.5 Test gold | Complete | R1 approved the AI-reviewed annotations for all 20 passages (167 events) on December 10. The validated SHA-256 is recorded below. | Keep sealed until G. |
| R1.6 Tables + dev dry run | Complete | Generated all eight table sections on 4,146 internal-dev questions with A/B/C and R3 dev extraction metrics. Working tables in `outputs/tables/dev/`. | Repeat with the selected routing policy before F. Manual labels and C-oracle inputs are later tasks. |
| R1 report drafts | Complete (drafts) | [Data/metric/Setup draft](data_setup.md) | Data, metrics, hardware, run settings and initial dev comparisons integrated; refresh after policy selection |
| G Gold release | Waiting | Reviewed digest recorded before scoring | After F, release the matching file and notify R3/R4 |
| R1.7 Test evaluation | Waiting | Evaluation/table tooling available; `report/results/` created | F, required input hashes, A/C test predictions (B if included); R3.8/R4.7 for remaining tables |

## R2 — Neural models

| Task | State | Evidence / next action | Dependencies for completion |
|---|---|---|---|
| R2.1 Format + smoke train | Complete | RTX 5070 with BF16 verified. Smoke test completed with EM 28.125 and F1 33.938. Train/dev truncation: 13%/25%. | None |
| R2.2 Train A | Complete | T5-base trained for 3 epochs. Dev EM 45.369, F1 49.781. Train/dev truncation: 13.75%/15.61%. Best model saved to `checkpoints/A/best`. | None |
| R2.3 A_dev | Complete | `A_dev.jsonl` generated and delivered via Teams. | None |
| R2.4 B training + B_dev | Complete | T5-base trained for 3 epochs. Dev EM 45.321, F1 49.776. Train/dev truncation: 20.86%/28.32%. Best model saved to `checkpoints/B/best`. `B_dev.jsonl` delivered via Teams. | None |
| R2.5 Report | Complete | Related Work, neural model Methods, training configuration and development results documented in `report/neural_models.md`. | None |
| R2.6 Test predictions | Waiting | Both trained models ready for final test predictions. | F; R3.7 for B only |

## R3 — Event extraction

| Task | State | Evidence / next action | Dependencies for completion |
|---|---|---|---|
| R3.1 Schema + serializer | Complete | Shared dataclass and serializer in src/extraction | Used by R1’s validator, R2’s System B and R4’s executor |
| R3.2 Dev gold | Complete with targeted human review | All 72 events across 10 passages passed structural validation after expanding 11 evidence spans | R3 approved the AI review and resolved ambiguous cases. See [review details](extraction.md). |
| R3.3 Extractor v1 | Complete | Patterns, quarter tracking and train-derived tests | Available locally |
| R3.4 Train/dev records | Complete | 2,663 train and 296 dev passage rows; generation commands in report/extraction.md | Used for System B and the initial C dev run |
| R3.5 Extraction eval | Complete | Dev F1 rose from 0.6903 to 0.9859 on the same 10 tuning passages | See [extraction report](extraction.md) |
| R3.6 Extractor v2 | R4 cases reviewed, awaiting rerun | Replayed 107 extraction questions. Generated 1,229 events for 296 passages. Repository System C gained 55 net exact matches. | Share the local R3 handoff with R1/R4 and check regressions on the latest router before freeze |
| R3 report draft | Complete | [Extraction methods and dev evaluation](extraction.md) | Update after v2 and freeze |
| R3.7 Test records | Waiting | Use tagged extractor without code changes | F |
| R3.8 Test extraction metrics | Waiting | Send metric JSON to R1 | R3.7, G |

## R4 — Parsing, execution and routing

| Task | State | Evidence / next action | Dependencies for completion |
|---|---|---|---|
| R4.1 Templates | In progress | T1–T7 implemented in `src/qa/parser.py`. R1.3 train stats available. | R4 to confirm final template priorities against train questions and stats |
| R4.2 Parser | Complete (core parser) | T1–T7, unsupported-question tests and three examples per template in `tests/qa`. Matched 488 of 4,146 internal-dev questions. | R4.5 owns any revisions from dev errors |
| R4.3 Executor | Complete | `src/qa/executor.py` uses R3's `EventRecord` schema. Hand-written record tests cover core operations and abstentions | Compare tie handling on dev during R4.5 |
| R4.4 Router + C_dev | Complete | Generated `outputs/predictions/C_dev.jsonl` using the delivered A fallback and v1 dev records. Verified fallback answers on all 3,860 abstentions. | R4.5 can start with these predictions and per-template tables. |
| R4.5 Dev error loop | In progress (queue ready) | R1 reproduced C and prepared 136 routed errors with paired A/C results. | R4 supplied both labeled reviews. Rerun with v2 and select the final policy |
| R4 report drafts | Not reported | Intro/hypotheses and QA Methods not supplied | Intro can start now; Methods uses R4.4 |
| R4.6 C_test | Waiting | Generate once from tagged code with A_test fallback | F, A_test from R2.6, R3.7 |
| R4.7 Oracles | Waiting | Send C-oracle and router-oracle artifacts to R1 | R4.6, G |

## Shared milestones

| Task | State | Evidence / remaining work |
|---|---|---|
| K Kickoff | In progress | Repo skeleton, one requirements file, ignores and shared plan exist; confirm owners, GPU allocation, deadline and format agreement |
| F Freeze | Waiting | Initial dev dry run passed. R4.5 routing decisions, R3.6 review, checkpoint verification and manifest/tag remain. R2 selected step 3510 for A and B. |
| P1 Manual categories | Waiting | After F: 150 questions, 50 double-labeled, Cohen's κ and adjudicated labels |
| P2 Error analysis | Waiting | Requires R1.7; use plan §7.2 samples and taxonomy |
| P3 Final report sections | Waiting | R1.7, P1, P2 and owner drafts |
| P4 Submission | Waiting | P3, number checks, proofreading and final reproducibility review |

## Validation and local artifacts

- **129 automated tests pass in the R1 checkout**, including official metric parity, deterministic
  splits, subset alignment, bootstrap/McNemar checks, and CLI integration.
- Template tests cover `T1`–`T10` validation, matched-but-abstained questions,
  routed subsets, and missing metadata rejection.
- Dev sanity check: all **4,146** questions score **100 EM/F1** when using gold
  answers and **0 EM/F1** with empty predictions. Stored in local
  `outputs/validation/dev_metric_sanity.json`; these are not model results.
- Local splits: **37,432 train / 4,146 dev / 2,796 test** questions.
- No test scores, event-gold release, test predictions, or freeze have been
  produced by this R1 workflow. Generated datasets and outputs are ignored by
  Git and must be regenerated or transferred through the team's agreed channel.
- R1 artifacts are prepared; teammate notification/receipt is not recorded.

The SHA-256 of the sealed, AI-reviewed event file on December 10 is
`4881b402c03fbc9117c1ee5ae34e1f382a12eb0641880c50b8885873479d74bf`.
R1 recorded it before running any test evaluation. The private review receipt
and validation output identify the file R1 approved on December 10.

## Next handoffs

1. **R2** — verify the two directory digests below on the machine holding the weights and return the output to R1 for F. Preserve each checkpoint and its parent `run_config.json`.
2. **R3** — share the prepared v2 handoff with R1 and R4. Review remaining errors after the latest routing comparison.
3. **R1 → R4** — share the routed error queue, paired dev tables and train template statistics. R4 labels the 136 cases, sends extraction errors to R3 and selects the policy on dev. The queue and records can also be [regenerated from the dev inputs](../README.md#reproduce-the-r1-internal-dev-handoff).
4. **R1** — repeat the dev tables after policy selection and include the approved gold digest in the freeze tag or manifest per §6.

R1 derived the expected directory digests from R2’s eight reported per-file
hashes for each checkpoint. R2 can verify the bytes with
`python -m src.eval.artifact_hash CHECKPOINT_PATH --expect EXPECTED_DIGEST`.

| Checkpoint path | Expected directory SHA-256 from R2’s inventory |
|---|---|
| `checkpoints/A/best` | `7e2a063d85153d25605d83baf5dea71a6c1ac3b29f0f4f14b9c94707fdab7147` |
| `checkpoints/B/best` | `b8bf1bcbd4ffa984a3c9f93f1049a0ce9d59d955c03c52b4fabf8c047936ee45` |

On the initial dev run, C answered 286 of 4,146 questions symbolically (6.90%).
On those 286 questions, EM was 76.92% for A, 75.87% for B and 52.45% for C.
Overall EM/F1 was 45.27/49.68 for A, 45.30/49.77 for B and 43.58/48.02 for C.

### R1 handoff for R4.5

The initial dev router produced the following paired exact-match counts. Each
column uses exactly the routed IDs for that template.

| Template | Routed | A correct | C correct | C errors to review |
|---|---:|---:|---:|---:|
| T1 | 151 | 132 | 97 | 54 |
| T2 | 50 | 31 | 26 | 24 |
| T3 | 6 | 5 | 3 | 3 |
| T4 | 65 | 44 | 18 | 47 |
| T5 | 4 | 4 | 1 | 3 |
| T6 | 0 | 0 | 0 | 0 |
| T7 | 10 | 4 | 5 | 5 |

Applying the plan’s lower-EM rule to this snapshot flags T1–T5 for R4.
T6 has no routed evidence. T7 gained one exact match in ten examples. R4
should reassess after any extractor or parser fixes and owns the policy decision.
The 136 routed C errors are available for labeling by running
`python -m src.analysis.dev_audit`. The review queue is rebuilt on each run;
save adjudications in a separate file. The script verifies the current router
reproduces all delivered C rows, scores the three systems, and records input
hashes. It exercises the oracle table using internal-dev annotations. Human
labels for P1/P2 remain outstanding.

## Plan reconciliation and open details

The new plan resolves the old test-record/gold-release cycles: F freezes code;
R3.7 generates test records afterwards; G releases gold independently of R1.7;
R3.8 and R4.7 produce extraction/oracle diagnostics. Final reviewed artifacts
belong in `report/results/`, while `outputs/` remains ignored. Documentation now
uses these task IDs. No new freeze manifest has been fabricated.

The table code now follows §4.4: `template_id` is required on every C row, must
be T1–T10 or null, and is retained on parser matches that abstain. Table 5
reports matched and routed subsets separately.

Details to settle when executing freeze:

- The manifest is committed before the tag, so it cannot contain the future
  tag's commit hash in that same commit. Fill its `commit` field after tagging,
  using `git rev-parse 'v-freeze^{commit}'` (an annotated tag without peeling
  resolves to a tag object), then commit that manifest update without moving
  the tag. Confirm this bookkeeping sequence with the team.
- The dependency graph groups A/B test prediction under R3.7, but the explicit
  task text allows A_test immediately after F. Follow the task text: only B
  needs R3.7. If B is cut under §9, record that decision rather than waiting for B.
- Manifest input-hash verification is currently a manual workflow requirement;
  the evaluation CLIs do not enforce it. Use the directory fingerprint in the README for multi-file checkpoints. R2’s local `R2_checkpoint_hashes.csv` supplies per-file SHA-256 values for both best checkpoints, including weights and tokenizer files. R1 has no checkpoint bytes here for independent verification. Record the exact processed test/oracle inputs alongside the manifest’s named artifacts.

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
| 2026-12-10 | R1 | Completed a passage-first review and reconciled all 20 sealed passages. Preserved the draft, completed worksheet and adjudication notes privately. | 167 events validated. Reviewed SHA-256 recorded above. |
| 2026-12-10 | R1 | Closed R1.5. | Verified the approved file against the recorded SHA-256. G awaits F. |
| 2026-12-10 | R1 | Prepared `outputs/handoffs/R4_dev_review.zip` with the review queue, paired tables, internal-dev questions and records, and train template statistics. Ready to send to R4. | Regenerated the queue and tables from the delivered A/B files in a clean working directory. Both matched byte for byte. |
