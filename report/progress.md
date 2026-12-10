# Project progress

Last updated: **December 6, 2026**. Task IDs and dependencies follow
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
Named owners remain unassigned in the plan; the current contributor is R1.

## R1 — Data and evaluation

| Task | State | Evidence / handoff | Remaining work or dependency |
|---|---|---|---|
| R1.1 Data | Complete | `src/data/prepare.py`; local `data/processed/{train,dev,test}.jsonl`; `outputs/data_stats.json` | Train/dev ready for R2/R3/R4; distribution not confirmed |
| R1.2 Evaluation | Complete | `src/eval/drop_eval.py`, `evaluate.py`; official metric parity and JSONL tests | API ready for R2 checkpoint scoring and R4 error analysis |
| R1.3 Template stats | Complete | `src/data/stats.py`; local `outputs/train_template_stats.json`, top 50 train-only templates and cross-tabs | Ready for R4.1; delivery not confirmed |
| R1.4 Significance | Complete | `src/eval/significance.py`; seeded paired bootstrap and exact McNemar tests | Available to R1.6 |
| R1.5 Test gold | In progress | 20 passages / 167 assistant-transcribed events saved locally and structurally validated; SHA-256 recorded locally | Independent human review and ambiguity adjudication required before final gold hash; sealed until G |
| R1.6 Tables + dev dry run | In progress | `src/analysis/make_tables.py`, `categorize.py`; all eight sections tested synthetically; template contract updated | A_dev and B_dev received and scored; collect the R4 C_dev handoff for the team dry run |
| R1 report drafts | In progress | [Data/metric/Setup draft](data_setup.md) | Integrate actual hyperparameters, hardware and run evidence from R2 |
| G Gold release | Waiting | Release and hash requirements documented | F + completed R1.5; record gold hash before any test score, then release and notify R3/R4 |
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
| R3.1 Schema + serializer | Complete | Shared dataclass and serializer in src/extraction | Available to R1, R2 and R4; receipt unconfirmed |
| R3.2 Dev gold | Prepared | 10 internal-dev passages, 72 assistant-annotated plays in annotations/gold_events_dev.jsonl | Independent human review outstanding |
| R3.3 Extractor v1 | Complete | Patterns, quarter tracking and train-derived tests | Available locally |
| R3.4 Train/dev records | Complete | 2,663 train and 296 dev passage rows; generation commands in report/extraction.md | Ready for R2/R4; receipt unconfirmed |
| R3.5 Extraction eval | Complete on current annotations | 39 matches, 41 predictions, 72 references; dev F1 0.6903 | Re-score if annotations change |
| R3.6 Extractor v2 | Waiting | Dev metrics available | R4.5 routed dev error log |
| R3 report draft | Complete | [Extraction methods and dev evaluation](extraction.md) | Update after v2 and freeze |
| R3.7 Test records | Waiting | Use tagged extractor without code changes | F |
| R3.8 Test extraction metrics | Waiting | Send metric JSON to R1 | R3.7, G |

## R4 — Parsing, execution and routing

| Task | State | Evidence / next action | Dependencies for completion |
|---|---|---|---|
| R4.1 Templates | Not reported | Train statistics available from R1; parser template list not supplied | K; R1.3 available |
| R4.2 Parser | Not reported | Only package skeleton in checkout | R4.1, R3.1 |
| R4.3 Executor | Not reported | Hand-written record tests and executor not supplied | R3.1 |
| R4.4 Router + C_dev | Not reported | `C_dev.jsonl` not supplied; include T1–T10/null `template_id` on every row | R4.2, R4.3, R3.4, R2.3 for real fallback |
| R4.5 Dev error loop | Not reported | Error log and final routing policy not supplied | R4.4; R1.2 available |
| R4 report drafts | Not reported | Intro/hypotheses and QA Methods not supplied | Intro can start now; Methods uses R4.4 |
| R4.6 C_test | Waiting | Generate once from tagged code with A_test fallback | F, A_test from R2.6, R3.7 |
| R4.7 Oracles | Waiting | Send C-oracle and router-oracle artifacts to R1 | R4.6, G |

## Shared milestones

| Task | State | Evidence / remaining work |
|---|---|---|
| K Kickoff | In progress | Repo skeleton, one requirements file, ignores and shared plan exist; confirm owners, GPU allocation, deadline and format agreement |
| F Freeze | Waiting | Real dev dry run and model/rule work incomplete; no freeze tag or manifest exists |
| P1 Manual categories | Waiting | After F: 150 questions, 50 double-labeled, Cohen's κ and adjudicated labels |
| P2 Error analysis | Waiting | Requires R1.7; use plan §7.2 samples and taxonomy |
| P3 Final report sections | Waiting | R1.7, P1, P2 and owner drafts |
| P4 Submission | Waiting | P3, number checks, proofreading and final reproducibility review |

## Validation and local artifacts

- **82 automated tests pass on main**, including official metric parity, deterministic
  splits, subset alignment, bootstrap/McNemar checks, and CLI integration.
- Template tests cover `T1`–`T10` validation, matched-but-abstained questions,
  routed subsets, and missing metadata rejection.
- Dev sanity check: all **4,146** questions score **100 EM/F1** when using gold
  answers and **0 EM/F1** with empty predictions. Stored in local
  `outputs/validation/dev_metric_sanity.json`; these are not model results.
- Local splits: **37,432 train / 4,146 dev / 2,796 test** questions.
- No test scores, event-gold release, model predictions, or freeze have been
  produced by this R1 workflow. Generated datasets and outputs are ignored by
  Git and must be regenerated or transferred through the team's agreed channel.
- R1 artifacts are prepared; teammate notification/receipt is not recorded.

## Next handoffs

1. **R2:** preserve the selected A/B checkpoints for F. R1 received both dev prediction files.
2. **R3:** share the available v1 schema, serializer and train/dev records; review the dev annotations and await R4’s routed error log.
3. **R4:** use train template statistics and implement the parser/executor;
   provide C_dev with full routing/template metadata.
4. **R1:** arrange independent review of the sealed annotation draft; run the real dev table
   pipeline when predictions arrive. Before F, prepare the checkpoint manifest;
   before test scoring, record/verify the event-gold and all input hashes.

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
  the evaluation CLIs do not enforce it. Agree how to identify/hash multi-file
  model checkpoints and record the exact processed test/oracle input files
  alongside the manifest's named records/gold/prediction artifacts.

## Update log

| Date | Contributor | Change | Verification / handoff |
|---|---|---|---|
| 2026-12-03 | R1 | Data pipeline, scoring, template stats, significance, table tooling, annotation sample and report draft | R1.1–R1.4 completed; local artifacts ready |
| 2026-12-03 | R1 | Reconciled F/G/R3.8/R4.7 and required template metadata; centralized progress here; removed README status sections | 55 tests pass; real dev predictions and schema still awaited |
| 2026-12-06 | R1 | Pulled R3, prepared sealed annotation draft, added validator, regenerated dev artifacts | 79 tests pass; human annotation review and real dev predictions outstanding |
| 2026-12-09 | R2 | Implemented T5 formatting, training and prediction pipeline; configured local RTX 5070 environment | R2.1 in progress; smoke training pending |
| 2026-12-09 | R2 | Completed GPU setup and 1k-example T5-base smoke training. EM 28.125, F1 33.9375. | R2.1 complete; R2.2 training started |
| 2026-12-10 | R2 | Completed T5-base training for Systems A and B on RTX 5070. | A_dev and B_dev generated and delivered via Teams. A: EM 45.369, F1 49.781; B: EM 45.321, F1 49.776. R2.1–R2.4 complete. |

## R1 follow-up after the R3 merge — December 6

- Pulled `66fffd8` (PR #1). R3.1 is available; the previous schema blocker is
  cleared. R1's sealed annotation draft covers all 20 selected passages and
  167 events. It is assistant-prepared, not independently human-reviewed gold.
- Added `src/data/validate_gold.py` and ten synthetic tests for schema fields,
  source spans/surface forms, order and sample membership. Validation does not
  assess semantics or completeness. Private review notes and draft hashes stay
  under ignored paths, with the gold itself. No test scoring has occurred.
- Regenerated train/dev records locally (2,663 / 296 passages) and saved
  `outputs/extraction_metrics_dev.json`; reproduced 39/41/72 matched/predicted/
  gold events and F1 0.690265. Ready for R2/R4; receipt remains unconfirmed.
- Real R1.6 dry run still awaits A_dev/C_dev; independent annotation review is
  outstanding for both R3's dev mini-set and R1's sealed draft.
- **R3 regression to fix using train/synthetic evidence:** a trailing quarter
  phrase is not applied to the preceding event. Synthetic example:
  `Moss got a 3-yard TD run in the first quarter.` yields `quarter=null`, not 1.
  This was found before R1 inspected test passages. R1 has left extraction
  rules unchanged to preserve the separation in plan §1; R3 owns the fix.
- 79 tests pass. Validation commands are in README. No freeze manifest/tag or
  gold release was created; the draft hash is not a final gold commitment.
