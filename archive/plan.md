# Project Plan — Sports QA with Structured Event Extraction & Numerical Reasoning

> Archived project notes. For the final results and current instructions, see the [project overview](../README.md).

**Team:** Tam Le Nguyen, Wenwei Xu, Padmanaban Saravanan, Zayd Patel
**Dataset:** DROP, NFL subset
**Timeline:** 2 weeks. Work is ordered by **task dependencies** (§2), not by dates: start a task as soon as everything it waits on is done.
**Status:** Plan v2 (2-week version). Fill in the *Owner* column at kickoff.

---

## 0. What We Are Building

We compare **three systems** on the NFL questions of DROP:

| ID | System | What it tests | Priority |
|---|---|---|---|
| **A** | **T5-base, direct**: passage + question → answer | Baseline | Must |
| **C** | **Hybrid**: rule-based extractor + question parser + symbolic executor; abstains → falls back to A | Does *structure + explicit computation* help? | Must |
| **B** | **T5-base + records**: extracted event records serialized as text and added to the input | Does *structured information* alone help a neural model (no calculator)? | Should (first to cut, see §9) |

We also run two **diagnostic experiments** that need no extra training:

| ID | Experiment | What it tests |
|---|---|---|
| **C-oracle** | System C run on hand-annotated (gold) event records for **20 test passages** | How much do extraction errors limit C? |
| **Router-oracle** | For each question, pick whichever of A/C is correct | How much room is left for a better router? |

**Research question:** Does structured event extraction improve performance on counting, comparison, ordering and arithmetic questions compared with direct answer generation?

**Hypotheses (state these in the report):**
- **H1:** On questions C handles (doesn't abstain on), C has higher EM than A, especially on counting and arithmetic questions.
- **H2:** B outperforms A on numeric questions, but by less than C does on its routed subset.
- **H3:** C-oracle is substantially better than C, which shows that extraction quality is the bottleneck.
- **H4:** On direct-lookup span questions, structure gives little or no gain.

### Decisions already made

- **T5-base (original `t5-base`), NOT Flan-T5:** Flan's training mixture contains DROP (data contamination). If GPU time is short, fall back to T5-small and disclose it.
- **Rule-based extraction:** DROP has no event annotations, NFL summaries are formulaic, and rules are interpretable.
- **The original DROP JSON is the source of truth.** Its dev set has the `validated_answers` that the official metric uses.
- **Precision over coverage:** C abstains whenever it is unsure. A small, accurate routed subset is a valid finding.
- **Cut for time:** multiple seeds, an LLM baseline, a T5 that generates expressions, score-line ("won by N points") questions, and team-based filters, unless they turn out easy.
- **The report is written in parallel** (report tasks in §2), not at the end.

---

## 1. Roles

| Role | Owns | Main deliverables | Owner |
|---|---|---|---|
| **R1: Data & Evaluation** | `src/data/`, `src/eval/`, `src/analysis/` | NFL subset, splits, official evaluation, significance tests, tables, **gold test-set annotation**, report §Data/§Setup | Tam Le Nguyen |
| **R2: Neural Models** | `src/baseline/` | Systems A and B (training + predictions), report §Related Work |  Wenwei Xu |
| **R3: Event Extraction** | `src/extraction/` | Extractor, record schema, serializer, dev gold mini-set, extraction P/R/F1, report §Methods (extraction) | Zayd Patel |
| **R4: Question Parsing & Execution** | `src/qa/` | Parser, executor, router (System C), coverage analysis, report §Methods (QA) | Padmanaban Saravanan |
| **All** | `annotations/`, `report/` | Question categorization (with κ), error analysis, Results/Analysis | Everyone |

> [!IMPORTANT]
> **Test-set hygiene:** R3 and R4 write rules and must **never look at official-validation (test) passages or questions before the FREEZE (task F)**. R1 annotates the gold test records and does not write extraction rules.

---

## 2. Task Dependencies (what to do, and who you wait on)

There are no dates. **Start a task as soon as everything in "Waits on" is done.** When you finish a task, **tell the owners of the tasks in "Unblocks"**. Task IDs match the detailed instructions in §5.

> [!TIP]
> Don't sit idle while blocked. Most tasks can start early with stubs, e.g. R4 tests the executor on hand-written records before R3's records exist, and R2 writes the training script on raw DROP before R1's splits are ready. Swap in the real inputs once they arrive.

### Phase 1: Setup

| ID | Owner | Task | Waits on | Unblocks |
|---|---|---|---|---|
| **K** | All | Kickoff: assign roles, agree on the §4 formats, create the repo skeleton, `requirements.txt`, `.gitignore` | — | Everything |
| **R1.1** | R1 | Download DROP; `prepare.py` → `train/dev/test.jsonl` + `data_stats.json` | K | R1.2, R1.3, R1.5, R2.1, R3.2, R3.4 |
| **R2.1** | R2 | GPU environment; `format.py`; tokenizer + truncation checks; smoke-train on 1k examples | K (code), **R1.1** (real data for the smoke test) | R2.2 |
| **R3.1** | R3 | `EventRecord` schema + serializer | K | R1.5, R2.4, R4.2, R4.3 |
| **R4.1** | R4 | Draft the question-template list by reading train questions (raw DROP is fine); finalize it with R1's stats | K (draft), **R1.3** (final) | R4.2 |

### Phase 2: Build

| ID | Owner | Task | Waits on | Unblocks |
|---|---|---|---|---|
| **R1.2** | R1 | Vendor `drop_eval.py`; write `evaluate.py` + unit tests | R1.1 | R1.4, R1.6, R2.2, R4.5 |
| **R1.3** | R1 | Question-template stats (train only) | R1.1 | R4.1 (final) |
| **R1.4** | R1 | `significance.py` | R1.2 | R1.6 |
| **R1.5** | R1 | Hand-annotate 20 **sealed** test passages | R1.1, **R3.1** (schema) | G (released only after F) |
| **R2.2** | R2 | Full A training ⚠️ *critical path* | R2.1; **R1.2** (official F1 for choosing the checkpoint; training can start before R1.2 and checkpoints be scored after) | R2.3, R2.4 |
| **R2.3** | R2 | `A_dev.jsonl` predictions | R2.2 | R1.6, R4.4 (fallback), R4.5 |
| **R3.2** | R3 | Hand-annotate 10 internal-dev gold passages | **R1.1** (internal dev split) | R3.5 |
| **R3.3** | R3 | Extractor v1: patterns, quarter tracking, pytest cases | R3.1 | R3.4 |
| **R3.4** | R3 | Run the extractor → `records_{train,dev}.jsonl` | R3.3, **R1.1** | R2.4, R4.4 |
| **R3.5** | R3 | `eval_extraction.py`; P/R/F1 on dev gold | R3.2, R3.4 | R3.6 |
| **R4.2** | R4 | Parser: lexicon, templates 1–7, tests | R4.1, **R3.1** (field names) | R4.4 |
| **R4.3** | R4 | Executor (test on hand-written records first) | **R3.1** | R4.4 |
| **R4.4** | R4 | Router; first C end-to-end run → `C_dev.jsonl` | R4.2, R4.3, **R3.4** (dev records), **R2.3** (A_dev for the fallback; use an empty fallback until then) | R1.6, R4.5 |
| **R2.4** | R2 | Train B on v1 records → `B_dev.jsonl` | R2.2 (best hyperparameters), **R3.1** (serializer), **R3.4** (records) | R1.6, F |

### Phase 3: Improve + freeze

| ID | Owner | Task | Waits on | Unblocks |
|---|---|---|---|---|
| **R4.5** | R4 | Dev error loop: `c_dev_errors.jsonl`, routing policy, templates 8–10 if time | R4.4, **R1.2** | R3.6, F |
| **R3.6** | R3 | Extractor v2: fix the errors in R4's log (repeat with R4.5) | R3.5, **R4.5** (error log) | R4.5 (next round), F |
| **R1.6** | R1 | `make_tables.py`, `categorize.py`; dry run of all tables on dev | R1.2, R1.4, **R2.3**, **R4.4** (+ **R2.4** B_dev if available) | F |
| **F** | R1 leads, All | **FREEZE** checklist (§6); tag `v-freeze` | R1.6, R2.3, R2.4 (unless B is cut), R3.6, R4.5 | All Phase 4 tasks |

### Phase 4: Test + analysis (only after F)

| ID | Owner | Task | Waits on | Unblocks |
|---|---|---|---|---|
| **R3.7** | R3 | `records_test.jsonl` from the tagged extractor | F | R2.6 (B_test), R4.6 |
| **R2.6** | R2 | `A_test.jsonl` (needs only F) and `B_test.jsonl` (needs R3.7) | F; **R3.7** for B | R1.7, R4.6 |
| **R4.6** | R4 | `C_test.jsonl` | **R2.6** (A_test as the fallback), **R3.7** | R1.7, R4.7 |
| **G** | R1 | **Release the test gold:** commit `annotations/gold_events_test.jsonl` and tell R3 and R4 | F, R1.5 | R3.8, R4.7 |
| **R3.8** | R3 | Extraction P/R/F1 on the test gold | R3.7, **G** | R1.7 (extraction table) |
| **R4.7** | R4 | C-oracle (gold records) + router-oracle | R4.6, **G** | R1.7 (oracle table) |
| **R1.7** | R1 | Test evaluation + significance → all tables → reviewed copies in `report/results/` | **R2.6**, **R4.6** for the main tables; **R3.8**, **R4.7** for the extraction and oracle tables (regenerate when they arrive) | P2, P3 |
| **P1** | All | Manual categorization: 150 test questions, 50 double-labeled, Cohen's κ | F (can run in parallel with the test runs) | P3 |
| **P2** | All | Error analysis (§7.2) | R1.7 | P3 |
| **P3** | All | Results, Analysis, Limitations, Conclusion | R1.7, P1, P2, report drafts | P4 |
| **P4** | All | Proofread, check numbers against the tables, clean README, submit | P3 | — |

### Report drafts (start whenever the input exists)

| Owner | Section | Waits on |
|---|---|---|
| R1 | Data + metric; Setup (freeze protocol, significance tests) | R1.1, R1.4 |
| R2 | Related Work (anytime); Methods: models | R2.2 |
| R3 | Methods: extraction | R3.3 |
| R4 | Intro + hypotheses (anytime); Methods: QA/router | R4.4 |

### Who waits on whom (quick reference)

| Role | You wait on | Others wait on you for |
|---|---|---|
| **R1** | R3 (schema, for test annotation); R2 + R4 (dev predictions for the dry run; test predictions for the final tables) | **Splits** (everyone), **evaluation** (R2, R4), **template stats** (R4), the freeze, final tables |
| **R2** | R1 (splits, evaluation); R3 (serializer + records, for B and B_test) | **A predictions** (R4 fallback, R1 tables), B predictions (R1) |
| **R3** | R1 (splits; gold test release, G); R4 (error log, for v2) | **Schema** (R1, R2, R4), **records** (R2, R4) |
| **R4** | R1 (template stats, evaluation; gold test release, G); R3 (schema, records); R2 (A predictions, for the fallback) | Error log (R3), C predictions (R1) |

### Dependency graph

```mermaid
flowchart LR
    K["K Kickoff"] --> R1_1["R1.1 Splits"]
    K --> R3_1["R3.1 Schema"]
    K --> R4_1["R4.1 Templates"]
    R1_1 --> R2_1["R2.1 Format + smoke test"]
    R1_1 --> R1_2["R1.2 Eval"]
    R1_1 --> R1_3["R1.3 Template stats"]
    R1_1 --> R3_2["R3.2 Dev gold"]
    R1_3 --> R4_1
    R1_2 --> R1_4["R1.4 Significance"]
    R1_1 & R3_1 --> R1_5["R1.5 Test gold (sealed)"]
    R2_1 & R1_2 --> R2_2["R2.2 Train A"]
    R2_2 --> R2_3["R2.3 A_dev"]
    R3_1 --> R3_3["R3.3 Extractor v1"]
    R3_3 & R1_1 --> R3_4["R3.4 Records train/dev"]
    R3_2 & R3_4 --> R3_5["R3.5 Extraction eval"]
    R4_1 & R3_1 --> R4_2["R4.2 Parser"]
    R3_1 --> R4_3["R4.3 Executor"]
    R4_2 & R4_3 & R3_4 & R2_3 --> R4_4["R4.4 Router + C_dev"]
    R2_2 & R3_4 --> R2_4["R2.4 Train B"]
    R4_4 --> R4_5["R4.5 Error loop"]
    R3_5 & R4_5 --> R3_6["R3.6 Extractor v2"]
    R3_6 -.-> R4_5
    R1_4 & R2_3 & R4_4 --> R1_6["R1.6 Tables dry run"]
    R1_6 & R2_4 & R3_6 & R4_5 --> F["F FREEZE"]
    F --> R3_7["R3.7 Test records"]
    F --> P1["P1 Categorization"]
    F & R3_7 --> R2_6["R2.6 A/B test"]
    R2_6 & R3_7 --> R4_6["R4.6 C test"]
    F & R1_5 --> G["G Release test gold"]
    R3_7 & G --> R3_8["R3.8 Test extraction P/R/F1"]
    R4_6 & G --> R4_7["R4.7 C-oracle + router-oracle"]
    R2_6 & R4_6 --> R1_7["R1.7 Test eval + tables"]
    R3_8 & R4_7 -.-> R1_7
    R1_7 --> P2["P2 Error analysis"]
    R1_7 & P1 & P2 --> P3["P3 Write results"]
    P3 --> P4["P4 Submit"]
```

> [!WARNING]
> **Critical path:** K → R1.1 → R2.1 → R2.2 → R2.3 → R4.4 → R4.5 → F → R2.6 → R4.6 → R1.7 → P2 → P3 → P4. Training A (R2.2) is the slowest step, so **R1.1 is the most urgent task** and R2 should launch R2.2 the moment R2.1 passes. If there is no GPU by the time R2.1 is done, switch to T5-small (see §9).

**Stand-ups:** a short regular check-in (an async message is fine): what you finished, who you unblocked, what you're waiting on, and any change to a shared format.

---

## 3. Repository Layout

```
CS4650-NLP-Project/
├── plan.md
├── README.md                    # setup + how to reproduce
├── requirements.txt
├── .gitignore                   # data/, checkpoints/, large outputs
├── data/                        # NOT committed
│   ├── raw/                     # drop_dataset_train.json, drop_dataset_dev.json
│   └── processed/               # train.jsonl, dev.jsonl, test.jsonl, records_*.jsonl
├── src/
│   ├── data/      prepare.py, stats.py
│   ├── eval/      drop_eval.py (vendored official), evaluate.py, significance.py
│   ├── baseline/  format.py, train_t5.py, predict_t5.py
│   ├── extraction/ schema.py, patterns.py, extractor.py, serialize.py, eval_extraction.py
│   ├── qa/        parser.py, executor.py, router.py
│   └── analysis/  categorize.py, make_tables.py, error_analysis.py
├── annotations/
│   ├── gold_events_dev.jsonl    # 10 internal-dev passages (R3)
│   ├── gold_events_test.jsonl   # 20 test passages (R1, sealed until freeze)
│   ├── question_categories.csv
│   └── error_labels.csv
├── outputs/                     # NOT committed: predictions/{system}_{split}.jsonl, logs, working files
├── tests/                       # pytest: extractor, parser, eval sanity
└── report/
    └── results/                 # committed: freeze_manifest.json (at F) + reviewed final tables/metrics (after F)
```

**Git:** work on branches `r1/...`, `r2/...` etc.; merge through quick PRs (one reviewer; same-day review). Never commit `data/`, `checkpoints/` or `outputs/` (all ignored). Reviewed final result files are copied to `report/results/` and committed after F. The sealed test gold is ignored until task G, then committed with `git add -f`. At the freeze, tag `v-freeze`.

---

## 4. Shared Data Formats (agree at kickoff, task K)

Components communicate only through these formats, so all four roles can work in parallel from the start.

### 4.1 Processed example (`data/processed/{train,dev,test}.jsonl`)

```json
{
  "query_id": "f37e81fa-ef7b-4583-b671-762fc433faa9",
  "passage_id": "nfl_1184",
  "passage": "Hoping to rebound from their loss ...",
  "question": "Who caught the longest touchdown pass?",
  "answers": [["Greg Jennings"], ["Greg Jennings"]],
  "answer_type": "span"
}
```
- `answers`: a list of gold answers, each a list of strings (multi-span answers have more than one). Train: `answer` only. Dev/test: `answer` + `validated_answers`.
- `answer_type` ∈ `number | span | spans | date`.

### 4.2 Event record (`data/processed/records_{split}.jsonl`, one line per passage)

```json
{
  "passage_id": "nfl_1184",
  "events": [
    {
      "event_id": "nfl_1184_e3", "order": 3, "sent_idx": 4, "char_span": [812, 880],
      "quarter": 2, "team": "Packers", "event_type": "pass_td",
      "scorer": "Greg Jennings", "passer": "Aaron Rodgers", "yards": 45,
      "text": "QB Aaron Rodgers completing a 45-yard TD pass to WR Greg Jennings"
    }
  ]
}
```

| Field | Values / notes |
|---|---|
| `event_type` | `pass_td`, `rush_td`, `fg`, `int_return_td`, `fumble_return_td`, `kick_return_td`, `punt_return_td`, `other_td`, `safety` |
| `scorer` | The player credited with the score (receiver for `pass_td`, runner, kicker, returner); the **surface form as written in the event sentence** |
| `passer` | Only for `pass_td`, else `null` |
| `quarter` | `1`–`4`, `5` = overtime, `null` if unknown |
| `team` | As written, or `null`. **Optional in v1.** |
| `yards` | int or `null` |
| `order` | Position in text order |

Unknown → `null`. **Never guess.**

### 4.3 Program (output of `qa/parser.py`)

```json
{"op": "argmax", "target": "scorer", "key": "yards",
 "filter": {"event_type": ["pass_td"], "quarter": null, "player": null,
            "yards_min": null, "yards_max": null}}
```

| `op` | Meaning | Example |
|---|---|---|
| `count` | number of matching events | "How many field goals did Crosby kick?" |
| `max` / `min` | value of `key` | "How many yards was the longest field goal?" |
| `argmax` / `argmin` | `target` of the max/min event | "Who caught the longest TD pass?" |
| `nth` | `target` of the n-th event (1, 2, …, -1 = last) | "Who scored the first touchdown?" |
| `sum` | sum of `key` | "How many total yards of field goals did Akers kick?" |
| `diff` | `args[0] − args[1]` (sub-programs) | "How many yards longer was the longest TD than the shortest FG?" |
| `list` | `target` of all matching events | "Which players scored rushing touchdowns?" (stretch) |

### 4.4 Prediction file (`outputs/predictions/{system}_{split}.jsonl`)

```json
{"query_id": "...", "prediction": ["Greg Jennings"], "system": "C",
 "routed": true, "program": {...}, "abstain_reason": null, "template_id": "T2"}
```
- `prediction` is always a **list of strings**.
- `abstain_reason` ∈ `no_parse | no_records | missing_field | tie | unsupported | template_disabled`.
- `template_id` (System C only): the §5 R4.1 template number that matched (`"T1"`…`"T10"`). It is set whenever the parser matched, even if the executor then abstained, and is `null` when nothing matched. R1's per-template table (§8, table 5) depends on it.

---

## 5. Detailed Tasks by Role

### R1: Data & Evaluation

**R1.1 Data**
- Download the original DROP release (`drop_dataset.zip`, linked from allenai.org / the AllenNLP S3 bucket) into `data/raw/`.
- Format: a dict keyed by passage id (`nfl_XXXX`, `history_XXXX`), each with `passage` and `qa_pairs`. Each QA pair has `question`, `query_id`, `answer` {`number`, `date`, `spans`}, and, in dev only, `validated_answers`.
- `prepare.py`:
  1. Keep `nfl_*` passages.
  2. Convert answers with the official `answer_json_to_strings`.
  3. Split NFL **train** 90/10 at the **passage level** (seed 42) into `train`/`dev`.
  4. NFL **official dev** becomes `test`.
  5. Assert there is no `passage_id` overlap between splits.
  6. Save counts to `outputs/data_stats.json`.

**R1.2 Evaluation**
- Vendor the official `drop_eval.py` (keep the license header). For each question, score `get_metrics(prediction, gold)` against every gold answer and take the **max**.
- `evaluate.py --pred P.jsonl --gold test.jsonl [--subset ids.txt]` reports EM/F1 overall, by `answer_type`, by heuristic category, and by `routed`.
- Unit tests: gold-as-prediction gives 100; an empty prediction gives 0; multi-span answers in a different order still score 100.

**R1.3 Template stats for R4**
- On **train only**: mask names and numbers in questions and list the 50 most frequent templates; add heuristic category × answer-type counts.

**R1.4 Significance**
- `significance.py --a A.jsonl --b C.jsonl --gold test.jsonl [--subset ids.txt]`: paired bootstrap on per-question F1 (10k resamples, 95% CI) plus an exact McNemar test on EM.

**R1.5 Gold test annotation (sealed)**
- Sample **20 test passages** (fixed seed; save the ids). Annotate every scoring play with the §4.2 schema into `annotations/gold_events_test.jsonl`.
- Rules: one record per scoring play; names exactly as written; unstated fields `null`. About 10 minutes per passage.

**R1.6 Tables + dry run**
- `make_tables.py` generates every table in §8 from prediction files. Do a **dry run on dev before the freeze**, so the test run is just one command.

**R1.7 Test evaluation (after the freeze)**
- Once `A_test`, `B_test` and `C_test` exist, run `evaluate.py`, `significance.py` and `make_tables.py` once on the test set. Generated files stay in `outputs/` (ignored). Review them, then copy the final tables/metrics to `report/results/` and commit them.
- The extraction and C-oracle tables show as pending until R3.8 and R4.7 deliver; regenerate the tables and update `report/results/` when they do.
- Releasing the test gold is a separate task (G, see §6). It happens after F and **does not wait for R1.7**.

---

### R2: Neural Models

**R2.1 Format + smoke test**
- **A input:** `question: {q} context: {passage}`
- **B input:** `question: {q} events: {serialized_records} context: {passage}` (records come first, so truncation cuts the passage tail).
- **Target:** answers joined with ` ; `. At prediction time, split on `;`.
- Check that the tokenizer round-trips the delimiter, numbers, and names with `'`/`-`. Report the truncation rate at 512 tokens.

**R2.2 Train A (critical path: launch as soon as R2.1 passes)**
- `t5-base` with HF Seq2SeqTrainer. Hyperparameters: AdamW lr 1e-4, effective batch 32, max input 512, max target 32, **3–5 epochs**. Evaluate with the official DROP F1 on dev each epoch and keep the best checkpoint.
- Use **bf16** on Ampere+ GPUs and **fp32** otherwise. **Never fp16 with T5** (NaN issues).
- At most 2 extra tuning runs (e.g., lr 3e-4). Log everything to `outputs/runs.csv`.
- Smoke-test on 1k examples first (part of R2.1) so the full run doesn't crash overnight.

**R2.3 Predict**
- Beam search, 4 beams, max 32 tokens → `A_dev.jsonl`. **Test predictions only after the freeze (R2.6).**

**R2.4 Train B**
- Use the same hyperparameters as the best A run, on R3's v1 records. If extraction changes a lot before the freeze, re-run prediction only (no retraining) on the frozen records and note this in the report.

**R2.5 Report:** §Related Work and §Methods (models).

**R2.6 Test predictions (after the freeze)**
- `A_test.jsonl` with the final A checkpoint; this needs only F, so run it right away. `B_test.jsonl` uses R3's `records_test.jsonl` from R3.7. Hand both to R4 (A is C's fallback) and R1.

---

### R3: Event Extraction

**R3.1 Schema + serializer**
- `EventRecord` dataclass matching §4.2.
- The serializer for B produces e.g. `[1] Q1 pass_td Rodgers->Jennings 45 yds [2] Q1 fg Gould 38 yds ...`

**R3.2 Dev gold mini-set**
- Annotate 10 internal-dev passages in `annotations/gold_events_dev.jsonl`.

**R3.3 Extractor v1**

Pipeline per passage:
1. **Sentence split.** A regex is fine; protect "Jr.", "St.".
2. **Quarter tracking.** Detect "In the first/second/third/fourth quarter", "In the third", "In overtime", "After a scoreless first quarter" (meaning the following events are in Q2). Carry the quarter forward.
3. **Patterns.** Use `finditer`, since a sentence can contain several events. Players are capitalized token sequences, optionally preceded by QB/WR/RB/TE/K/CB/S/LB.
   - **Pass TD:** `{passer} (threw|completed|hooked up with|found|connected with) ... (a|an) {N}-yard (TD|touchdown) pass to {receiver}` and `{receiver} caught a {N}-yard (TD|touchdown) pass from {passer}`
   - **Rush TD:** `{scorer} (got|had|ran|scored on) (a|an) {N}-yard (TD|touchdown) run`, `{scorer} ran {N} yards for a touchdown`
   - **FG:** `{kicker} (kicked|made|nailed|booted|got|connected on) (a|an) {N}-yard field goal`, plus `field goals of {N}, {N} and {N} yards`
   - **Returns:** `returned (an interception|a fumble|a kickoff|a punt) {N} yards for a touchdown`
   - **Safety:** sentences containing "safety"
   - Number words ("one-yard", "a yard") → int.
4. **Team (optional).** Only when the sentence names a team explicitly; otherwise `null`.
5. **Order.** Text order.

Each pattern gets at least one positive and one negative pytest case drawn from **train** passages.

**R3.4 Deliver v1 records** → `records_{train,dev}.jsonl` for R2 and R4. (The frozen extractor produces `records_test.jsonl` in R3.7.)

**R3.5 Evaluation**
- `eval_extraction.py`: match events by (`event_type`, `yards`, normalized `scorer`); report event P/R/F1 plus field accuracy.

**R3.6 v2**
- Fix whatever causes the most **routed dev errors** in R4's error log, not just whatever has the lowest F1.

**R3.7 Test records (after the freeze)**
- Run the extractor from the `v-freeze` tag → `records_test.jsonl` and hand it to R2 and R4. No code changes.

**R3.8 Test extraction metrics (after G)**
- Once R1 releases the test gold (G), run `eval_extraction.py` against it and send the metrics JSON to R1 for the extraction table.

---

### R4: Question Parsing, Execution & Routing

**R4.1 Templates.** Core templates 1–7 are must-haves; 8–10 only if time allows. Re-prioritize once R1 shares the template stats (R1.3).

| # | Template | Program |
|---|---|---|
| 1 | How many yards was the longest/shortest {event}? | `max`/`min` yards |
| 2 | Who {caught/threw/kicked/scored} the longest/shortest {event}? | `argmax`/`argmin` |
| 3 | Who scored the first/last {event} (in the {quarter/half})? | `nth` scorer |
| 4 | How many {event}s did {player} {verb} (in the {quarter/half})? | `count` |
| 5 | How many {event}s were (longer/shorter than / over / under / between) {N} yards? | `count` + yard filter |
| 6 | How many yards longer was the longest {event} than the shortest {event}? | `diff(max, min)` |
| 7 | How many {event}s were scored in the first/second half? | `count` + quarter filter |
| 8 | How many (total/combined) yards of {event}s ...? | `sum` |
| 9 | How many more {event}s did {X} have than {Y}? | `diff(count, count)` |
| 10 | Which players scored {event}s? | `list` |

**R4.2 Parser**
- Lexicon:
  - **events:** "touchdown pass / TD pass / touchdown reception" → `pass_td`; "touchdown run / rushing touchdown" → `rush_td`; "field goal" → `fg`; "touchdown" → all TD types.
  - **time:** "first half" → {1,2}, "second half" → {3,4,5}.
  - **ordinals:** first = 1, last/final = -1.
- Players: match question text against the `scorer`/`passer` values in that passage's records (case-insensitive, last name allowed).
- **Return `None` when unsure.** Automatically treat negation, "not/except", percentages, and "passing/rushing yards" (statistics, not scoring events) as `unsupported`.
- Tests: 3 questions per template, plus at least 10 questions that must return `None`.

**R4.3 Executor**
- Filter, then apply the op.
- Abstain on: no matching records, a required field that is null, or ties (try "return all tied entities" vs "abstain" on dev and keep the better one).
- Output plain integers ("45"), and names as written.

**R4.4 Router**
- If the parser and executor produce an answer, use it; otherwise use A's prediction for that `query_id`. Write `C_dev.jsonl` with `routed`, `program`, `abstain_reason` and `template_id` (§4.4). Report the routing rate and an abstain-reason histogram.

**R4.5 Dev error loop**
- Log routed dev errors to `outputs/c_dev_errors.jsonl` with labels `extraction` (→ R3), `parse`, `exec`, or `gold_noise`.
- **Routing policy:** disable any template whose routed dev accuracy is below A's on the same questions. This is decided on dev only. Pass the chosen IDs explicitly with `--enabled-templates` when running the frozen policy.

**R4.6 Test run (after the freeze)**
- **C_test:** run the router from the `v-freeze` tag on `records_test.jsonl`, with `A_test.jsonl` as the fallback. Generate it once.

**R4.7 Diagnostics (after G)**
- **C-oracle:** run parser + executor on the 20 released gold passages using the gold records.
- **Router-oracle:** per question, max(A correct, C correct).
- Send both to R1 for the oracle table.

---

## 6. FREEZE (task F) and Gold Release (task G)

Run F as soon as all of its dependencies in §2 are done.

**F: before the tag. Nothing test-related happens here.**
- [ ] No more code changes in `src/extraction/`, `src/qa/` or `src/baseline/`; routing policy final.
- [ ] Final A (and B) checkpoints chosen on dev.
- [ ] The real dev dry run (R1.6) passes.
- [ ] R1 creates `report/results/freeze_manifest.json` (template below) with the checkpoint paths and SHA-256 hashes (`sha256sum`), and commits it.
- [ ] Commit tagged: `git tag -a v-freeze -m "<message>"`. If R1.5 is already finished, put the gold file's SHA-256 in the message.

**After the tag, in this order:**
1. **R3.7:** generate `records_test.jsonl` with the tagged extractor. **R2.6:** generate `A_test` (immediately), then `B_test` (after R3.7).
2. **R4.6:** generate `C_test`. Generate every test prediction **once**.
3. **Gold hash:** if the gold hash isn't in the tag message, R1 records it in the manifest (and posts it to the team) as soon as R1.5 is finished, and **in any case before R1.7 shows anyone a test score**. This proves the gold wasn't edited after seeing results.
4. **G:** R1 releases `gold_events_test.jsonl` (commit it with `git add -f`, since `annotations/*test*` is ignored). G can happen any time after F; the rule is only that nothing before F may use it.
5. **R3.8 + R4.7:** compute the extraction metrics and oracles on the released gold.
6. **R1.7:** check that the hashes of every input file match the manifest; evaluate; generate the tables; review them; commit the final copies to `report/results/`.

**`freeze_manifest.json` template.** Each owner adds their own hashes as their files are produced:

```json
{
  "tag": "v-freeze",
  "commit": "<git rev-parse v-freeze>",
  "checkpoints": {"A": {"path": "...", "sha256": "..."},
                  "B": {"path": "...", "sha256": "..."}},
  "records_test_sha256": "<R3.7>",
  "gold_events_test_sha256": "<R1, before any test score is seen>",
  "predictions_sha256": {"A_test": "<R2.6>", "B_test": "<R2.6>", "C_test": "<R4.6>"}
}
```

Report any post-freeze bug fix in the report, with the numbers before and after the fix.

---

## 7. Post-Freeze Analysis — Everyone

**7.1 Manual categorization (task P1)**
- Sample **150 test questions**. Categories: `lookup`, `count`, `compare/superlative`, `ordering`, `arithmetic`, `multi-step`, `other`.
- Two people independently label the same **50**; report **Cohen's κ**. The other two split the remaining 100.

**7.2 Error analysis (task P2)**
- **(a)** 50 routed test questions where A and C disagree: who is right, and why.
- **(b)** 30 C errors on routed questions, each labeled as one of: `missing record`, `wrong field value`, `spurious record`, `name mismatch`, `wrong operation`, `wrong filter`, `formatting`, `gold noise`.
- **(c)** 20 A-vs-B disagreements: did B use the records?
- Pick 3–4 illustrative examples for the report.

---

## 8. Results Tables (generated by `make_tables.py`)

1. **Data:** passages/questions per split; answer-type distribution
2. **Main (test):** EM/F1 for A, B, C, with significance vs A
3. **Routed subset:** routing rate; A vs B vs C **on exactly the routed questions**; bootstrap CI + McNemar p
4. **By category:** manual (150) and heuristic (full test) categories
5. **By template:** coverage + accuracy, C vs A
6. **Extraction:** event P/R/F1 + field accuracy (dev gold, test gold)
7. **Oracles:** C vs C-oracle (20 passages); router-oracle
8. **Error taxonomy** counts

### Report outline (who drafts what)
1. Intro + hypotheses (**R4**)
2. Related work: DROP/NAQANet, NumNet, GenBERT, Neural Symbolic Reader, PAL/Program-of-Thoughts, T5 (**R2**)
3. Data + metric (**R1**)
4. Methods: A/B (**R2**), extraction (**R3**), QA/router (**R4**)
5. Setup: hyperparameters, freeze protocol, significance tests (**R1**)
6. Results, 7. Analysis, 8. Limitations, 9. Conclusion (**All**, task P3)

Fix in the references: remove `?utm_source=chatgpt.com`, and use the exact counts (77,409 train / 9,536 dev, all categories).

---

## 9. Cut Ladder (if behind, cut in this order)

| Trigger | Cut |
|---|---|
| R4.4 (first C end-to-end run) takes much longer than expected | Drop templates 8–10 and team attribution |
| Everything else is ready for F but B (R2.4) isn't trained | **Drop System B**; state it as future work (H2 becomes untested) |
| No GPU when R2.1 is done, or A training is too slow | Switch to **T5-small** (disclose); fewer epochs |
| Little time left after F | Halve the analysis samples (categorization 100 / 30 double-labeled; error analysis 25 / 15) |
| R1.5 (test gold) is still unfinished when the test predictions (R4.6) are done | Reduce C-oracle to 10 passages |

**Never cut:** official evaluation, routed-subset comparison, significance tests, freeze protocol.

---

## 10. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| GPU access or training time | Smoke test (R2.1) before the full run; launch R2.2 immediately after; T5-small fallback |
| Low rule coverage | Report it honestly; focus on the routed subset + C-oracle |
| Name mismatches ("Brady" vs "Tom Brady") | Last-name matching; output the passage surface form; track as an error type |
| Wrong gold answers in DROP | Label as `gold noise`; don't tune rules to fit them |
| Test leakage | Sealed test set; `v-freeze`; R1 annotates, R3/R4 don't look |
| Late integration | Shared formats fixed at kickoff (K); stubs so nobody waits idle; C end-to-end on dev (R4.4) as early as possible |

---

## 11. Kickoff Agenda (task K, ~45 min)

1. Assign R1–R4 owners (§1) and confirm the deadline.
2. Walk through the shared formats (§4) and agree on any changes now.
3. Create the repo skeleton (§3), `requirements.txt` (torch, transformers, datasets, sentencepiece, accelerate, numpy, pandas, scikit-learn, scipy, tqdm, pytest) and `.gitignore`.
4. Confirm GPU access (PACE ICE / Colab) and who runs training.
5. Set a daily stand-up time and a channel for format-change announcements.
