# Project Plan — Sports QA with Structured Event Extraction & Numerical Reasoning

**Team:** Tam Le Nguyen, Wenwei Xu, Padmanaban Saravanan, Zayd Patel
**Dataset:** DROP, NFL subset
**Timeline:** **2 weeks**, from Thu Dec 3 to **Wed Dec 16, 2026** (assumed deadline; shift every date if yours differs)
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
- **The report is written in parallel from Day 3**, not at the end.

---

## 1. Roles

| Role | Owns | Main deliverables | Owner |
|---|---|---|---|
| **R1: Data & Evaluation** | `src/data/`, `src/eval/`, `src/analysis/` | NFL subset, splits, official evaluation, significance tests, tables, **gold test-set annotation**, report §Data/§Setup | _TBD_ |
| **R2: Neural Models** | `src/baseline/` | Systems A and B (training + predictions), report §Related Work | _TBD_ |
| **R3: Event Extraction** | `src/extraction/` | Extractor, record schema, serializer, dev gold mini-set, extraction P/R/F1, report §Methods (extraction) | _TBD_ |
| **R4: Question Parsing & Execution** | `src/qa/` | Parser, executor, router (System C), coverage analysis, report §Methods (QA) | _TBD_ |
| **All** | `annotations/`, `report/` | Question categorization (with κ), error analysis, Results/Analysis | Everyone |

> [!IMPORTANT]
> **Test-set hygiene:** R3 and R4 write rules and must **never look at official-validation (test) passages or questions before the FREEZE (Fri Dec 11)**. R1 annotates the gold test records and does not write extraction rules.

---

## 2. Day-by-Day Schedule

| Day | Date | R1: Data & Eval | R2: Neural | R3: Extraction | R4: QA / Router |
|---|---|---|---|---|---|
| 1 | **Thu Dec 3** | **Kickoff (M0)**. Repo skeleton, download DROP, start `prepare.py` | Set up GPU env; write `format.py`; tokenizer checks | Schema + read 30 train passages; list phrasings | Read 100 train questions; draft template list |
| 2 | Fri Dec 4 | Splits done → **share `train/dev.jsonl`**; vendor `drop_eval.py` + tests | Truncation check; training script; smoke-train on 1k examples | Annotate **10 dev gold passages**; patterns: pass TD, rush TD, FG | Parser skeleton + lexicon; templates 1–3 |
| 3 | Sat Dec 5 | `evaluate.py` + question-template stats → **share with R4** | **Launch full A training** | Quarter tracking; returns/safety; pytest cases | Templates 4–7; executor skeleton |
| 4 | Sun Dec 6 | `significance.py`; draft report §Data | A training continues; draft §Related Work | Extractor v1 → `records_{train,dev}.jsonl` (**M1.5**) | Executor ops: count/max/min/argmax/nth/diff/sum |
| 5 | Mon Dec 7 | Sample + start annotating **20 sealed test passages** | **A done (M2)** → `A_dev.jsonl`; launch B training on v1 records | `eval_extraction.py`; field P/R/F1 on dev gold | `router.py`; first **C end-to-end on dev (M3)** |
| 6 | Tue Dec 8 | Continue test gold; `make_tables.py` | B training; A hyperparameter check (≤2 extra runs) | Fix top extraction errors from R4's error log | Dev error loop: `c_dev_errors.jsonl`; label error types |
| 7 | Wed Dec 9 | Finish test gold; `categorize.py` heuristic labels | **B done** → `B_dev.jsonl` | Team attribution (only if cheap); v2 fixes | Templates 8–10 if time; per-template routing policy |
| 8 | Thu Dec 10 | Dry-run the full test pipeline on **dev** (all tables generate) | Pick final checkpoints; draft §Methods (models) | Final regression tests; draft §Methods (extraction) | Final dev numbers; draft §Methods (QA) |
| 9 | **Fri Dec 11** | **FREEZE (M5)**, see §6 | | | |
| 10 | Sat Dec 12 | Run all test evaluation + significance → tables (**M6**) | `A_test`, `B_test` predictions | Extraction P/R/F1 on test gold | `C_test`, C-oracle, router-oracle |
| 11 | Sun Dec 13 | **All:** manual categorization (150 test questions, 50 double-labeled) | | | |
| 12 | Mon Dec 14 | **All:** error analysis (§7); fill in Results tables | | | |
| 13 | Tue Dec 15 | **All:** Analysis + Limitations + Conclusion; **full draft done** | | | |
| 14 | **Wed Dec 16** | **Proofread, check numbers against tables, clean README, submit (M7)** | | | |

**Daily:** a 15-minute stand-up (async message is fine): what you finished, what you're blocked on, and any change to a shared format.

### Milestones

| ID | Date | Definition of done |
|---|---|---|
| M0 | Thu Dec 3 | Roles assigned, repo skeleton + shared formats (§4) merged |
| M1 | Sat Dec 5 | Splits, official evaluation (unit tests pass), template stats shared |
| M1.5 | Sun Dec 6 | Extractor v1 records for train/dev shared with R2 + R4 |
| M2 | Mon Dec 7 | A trained; `A_dev.jsonl` evaluated |
| M3 | Mon Dec 7 | C runs end-to-end on dev with routing rate + accuracy |
| M4 | Wed Dec 9 | B trained; C v2 after one error loop |
| **M5** | **Fri Dec 11** | **FREEZE**: `v-freeze` tag |
| M6 | Sat Dec 12 | All test results + significance + oracle numbers |
| M7 | Wed Dec 16 | Report submitted |

> [!WARNING]
> **Critical path:** A training must start by **Sat Dec 5**. If you don't have a GPU by Dec 4, switch to T5-small that day (see §9).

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
├── outputs/predictions/         # {system}_{split}.jsonl
├── tests/                       # pytest: extractor, parser, eval sanity
└── report/
```

**Git:** work on branches `r1/...`, `r2/...` etc.; merge through quick PRs (one reviewer; same-day review). Never commit data or checkpoints. At the freeze, tag `v-freeze`.

---

## 4. Shared Data Formats (agree at kickoff, Day 1)

Components communicate only through these formats, so all four roles can work in parallel from day 1.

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
 "routed": true, "program": {...}, "abstain_reason": null}
```
- `prediction` is always a **list of strings**.
- `abstain_reason` ∈ `no_parse | no_records | missing_field | tie | unsupported`.

---

## 5. Detailed Tasks by Role

### R1: Data & Evaluation

**R1.1 Data (Days 1–2)**
- Download the original DROP release (`drop_dataset.zip`, linked from allenai.org / the AllenNLP S3 bucket) into `data/raw/`.
- Format: a dict keyed by passage id (`nfl_XXXX`, `history_XXXX`), each with `passage` and `qa_pairs`. Each QA pair has `question`, `query_id`, `answer` {`number`, `date`, `spans`}, and, in dev only, `validated_answers`.
- `prepare.py`:
  1. Keep `nfl_*` passages.
  2. Convert answers with the official `answer_json_to_strings`.
  3. Split NFL **train** 90/10 at the **passage level** (seed 42) into `train`/`dev`.
  4. NFL **official dev** becomes `test`.
  5. Assert there is no `passage_id` overlap between splits.
  6. Save counts to `outputs/data_stats.json`.

**R1.2 Evaluation (Days 2–3)**
- Vendor the official `drop_eval.py` (keep the license header). For each question, score `get_metrics(prediction, gold)` against every gold answer and take the **max**.
- `evaluate.py --pred P.jsonl --gold test.jsonl [--subset ids.txt]` reports EM/F1 overall, by `answer_type`, by heuristic category, and by `routed`.
- Unit tests: gold-as-prediction gives 100; an empty prediction gives 0; multi-span answers in a different order still score 100.

**R1.3 Template stats for R4 (Day 3)**
- On **train only**: mask names and numbers in questions and list the 50 most frequent templates; add heuristic category × answer-type counts.

**R1.4 Significance (Day 4)**
- `significance.py --a A.jsonl --b C.jsonl --gold test.jsonl [--subset ids.txt]`: paired bootstrap on per-question F1 (10k resamples, 95% CI) plus an exact McNemar test on EM.

**R1.5 Gold test annotation (Days 5–7, sealed)**
- Sample **20 test passages** (fixed seed; save the ids). Annotate every scoring play with the §4.2 schema into `annotations/gold_events_test.jsonl`.
- Rules: one record per scoring play; names exactly as written; unstated fields `null`. About 10 minutes per passage.

**R1.6 Tables + dry run (Days 6–8)**
- `make_tables.py` generates every table in §8 from prediction files. Do a **dry run on dev on Day 8** so that test day is just one command.

---

### R2: Neural Models

**R2.1 Format (Days 1–2)**
- **A input:** `question: {q} context: {passage}`
- **B input:** `question: {q} events: {serialized_records} context: {passage}` (records come first, so truncation cuts the passage tail).
- **Target:** answers joined with ` ; `. At prediction time, split on `;`.
- Check that the tokenizer round-trips the delimiter, numbers, and names with `'`/`-`. Report the truncation rate at 512 tokens.

**R2.2 Train A (launch by Day 3)**
- `t5-base` with HF Seq2SeqTrainer. Hyperparameters: AdamW lr 1e-4, effective batch 32, max input 512, max target 32, **3–5 epochs**. Evaluate with the official DROP F1 on dev each epoch and keep the best checkpoint.
- Use **bf16** on Ampere+ GPUs and **fp32** otherwise. **Never fp16 with T5** (NaN issues).
- At most 2 extra tuning runs (e.g., lr 3e-4). Log everything to `outputs/runs.csv`.
- Smoke-test on 1k examples first (Day 2) so the full run doesn't crash overnight.

**R2.3 Predict**
- Beam search, 4 beams, max 32 tokens → `A_dev.jsonl` (Day 5). **Test predictions only after the freeze.**

**R2.4 Train B (Days 5–7)**
- Use the same hyperparameters as the best A run, on R3's v1 records. If extraction changes a lot by Day 8, re-run prediction only (no retraining) on the frozen records and note this in the report.

**R2.5 Report:** §Related Work (Day 4–6) and §Methods (models).

---

### R3: Event Extraction

**R3.1 Schema + serializer (Day 1)**
- `EventRecord` dataclass matching §4.2.
- The serializer for B produces e.g. `[1] Q1 pass_td Rodgers->Jennings 45 yds [2] Q1 fg Gould 38 yds ...`

**R3.2 Dev gold mini-set (Day 2)**
- Annotate 10 internal-dev passages in `annotations/gold_events_dev.jsonl`.

**R3.3 Extractor v1 (Days 2–4)**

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

**R3.4 Deliver v1 records by Day 4** → `records_{train,dev}.jsonl` for R2 and R4. (The frozen extractor produces `records_test.jsonl` at the freeze.)

**R3.5 Evaluation (Day 5)**
- `eval_extraction.py`: match events by (`event_type`, `yards`, normalized `scorer`); report event P/R/F1 plus field accuracy.

**R3.6 v2 (Days 6–8)**
- Fix whatever causes the most **routed dev errors** in R4's error log, not just whatever has the lowest F1.

---

### R4: Question Parsing, Execution & Routing

**R4.1 Templates.** Core templates 1–7 are must-haves; 8–10 only if time allows. Re-prioritize using R1's stats on Day 3.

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

**R4.2 Parser (Days 2–4)**
- Lexicon:
  - **events:** "touchdown pass / TD pass / touchdown reception" → `pass_td`; "touchdown run / rushing touchdown" → `rush_td`; "field goal" → `fg`; "touchdown" → all TD types.
  - **time:** "first half" → {1,2}, "second half" → {3,4,5}.
  - **ordinals:** first = 1, last/final = -1.
- Players: match question text against the `scorer`/`passer` values in that passage's records (case-insensitive, last name allowed).
- **Return `None` when unsure.** Automatically treat negation, "not/except", percentages, and "passing/rushing yards" (statistics, not scoring events) as `unsupported`.
- Tests: 3 questions per template, plus at least 10 questions that must return `None`.

**R4.3 Executor (Days 3–4)**
- Filter, then apply the op.
- Abstain on: no matching records, a required field that is null, or ties (try "return all tied entities" vs "abstain" on dev and keep the better one).
- Output plain integers ("45"), and names as written.

**R4.4 Router (Day 5)**
- If the parser and executor produce an answer, use it; otherwise use A's prediction for that `query_id`. Write `C_dev.jsonl`; report the routing rate and an abstain-reason histogram.

**R4.5 Dev error loop (Days 6–8)**
- Log routed dev errors to `outputs/c_dev_errors.jsonl` with labels `extraction` (→ R3), `parse`, `exec`, or `gold_noise`.
- **Routing policy:** disable any template whose routed dev accuracy is below A's on the same questions. This is decided on dev only.

**R4.6 Diagnostics (Day 10)**
- **C-oracle:** run parser + executor on the 20 sealed passages using gold records.
- **Router-oracle:** per question, max(A correct, C correct).

---

## 6. FREEZE (Fri Dec 11) — Checklist

- [ ] No more code changes in `src/extraction/` or `src/qa/`; routing policy final.
- [ ] Final A (and B) checkpoints chosen on dev.
- [ ] `records_test.jsonl` generated with the frozen extractor.
- [ ] Commit tagged `v-freeze`.
- [ ] Only now: generate `*_test.jsonl`, **run once**, and record the numbers.
- [ ] Only now: R1 releases `gold_events_test.jsonl`.

Report any post-freeze bug fix in the report, with the numbers before and after the fix.

---

## 7. Post-Freeze Analysis (Dec 12–14) — Everyone

**7.1 Manual categorization (Day 11)**
- Sample **150 test questions**. Categories: `lookup`, `count`, `compare/superlative`, `ordering`, `arithmetic`, `multi-step`, `other`.
- Two people independently label the same **50**; report **Cohen's κ**. The other two split the remaining 100.

**7.2 Error analysis (Day 12)**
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
1. Intro + hypotheses (**R4**, Day 6)
2. Related work: DROP/NAQANet, NumNet, GenBERT, Neural Symbolic Reader, PAL/Program-of-Thoughts, T5 (**R2**, Days 4–6)
3. Data + metric (**R1**, Day 4)
4. Methods: A/B (**R2**), extraction (**R3**), QA/router (**R4**) (Day 8)
5. Setup: hyperparameters, freeze protocol, significance tests (**R1**, Day 8)
6. Results, 7. Analysis, 8. Limitations, 9. Conclusion (**All**, Days 12–15)

Fix in the references: remove `?utm_source=chatgpt.com`, and use the exact counts (77,409 train / 9,536 dev, all categories).

---

## 9. Cut Ladder (if behind, cut in this order)

| Trigger | Cut |
|---|---|
| Behind on Day 7 | Drop templates 8–10 and team attribution |
| B not trained by Day 8 | **Drop System B**; state it as future work (H2 becomes untested) |
| No GPU by Day 4, or A training too slow | Switch to **T5-small** (disclose); fewer epochs |
| Behind on Day 11 | Halve the analysis samples (categorization 100 / 30 double-labeled; error analysis 25 / 15) |
| Test gold not finished by the freeze | Reduce C-oracle to 10 passages |

**Never cut:** official evaluation, routed-subset comparison, significance tests, freeze protocol.

---

## 10. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| GPU access or training time | Smoke test on Day 2; launch by Day 3; T5-small fallback |
| Low rule coverage | Report it honestly; focus on the routed subset + C-oracle |
| Name mismatches ("Brady" vs "Tom Brady") | Last-name matching; output the passage surface form; track as an error type |
| Wrong gold answers in DROP | Label as `gold noise`; don't tune rules to fit them |
| Test leakage | Sealed test set; `v-freeze`; R1 annotates, R3/R4 don't look |
| Late integration | Shared formats fixed on Day 1; C end-to-end on dev by Day 5 |

---

## 11. Kickoff Agenda (Thu Dec 3, ~45 min)

1. Assign R1–R4 owners (§1) and confirm the deadline.
2. Walk through the shared formats (§4) and agree on any changes now.
3. Create the repo skeleton (§3), `requirements.txt` (torch, transformers, datasets, sentencepiece, accelerate, numpy, pandas, scikit-learn, scipy, tqdm, pytest) and `.gitignore`.
4. Confirm GPU access (PACE ICE / Colab) and who runs training.
5. Set a daily stand-up time and a channel for format-change announcements.
