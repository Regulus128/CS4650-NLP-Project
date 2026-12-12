# Event extraction methods and evaluation

We scan each unique NFL passage for scoring phrases in narrative order. The extractor preserves character offsets in the original passage, numbers sentences from zero and events from one, and carries the most recent explicit quarter forward. Overtime is quarter five. Ordered regular expressions handle touchdown passes, scoring runs, field goals, enumerated field-goal distances, return touchdowns and explicit safeties. At the same start offset the longest matching phrase takes priority. Player names retain their surface forms. Unknown fields are null, including team throughout v1. The serializer emits ordered event summaries for System B.

For development evaluation, we sampled ten passage IDs from sorted internal-dev IDs using Python's Random(42). An AI assistant read the passages and independently transcribed scoring plays before scoring the extractor. An assistant checked all ten passages. The human reviewer checked the first two passages, resolved the flagged cases below and accepted the remaining assessment. This was a targeted review. Two passages contained no described scoring plays. Coordinated clauses can describe several scores; each score receives its own record. Conversions and recap totals are excluded. Team attribution is omitted in this mini-set.

In `nfl_257`, the scoring narrative supports counting Ferguson’s 4-yard reception for Green Bay and McAllister’s 23-yard run for New Orleans as touchdowns. In `nfl_1468`, Barber’s return and Jones’s final run inherit Q3 from the preceding play. The passage does not explicitly state their quarter. Team fields remain null throughout the sample. We expanded 11 evidence spans to include shared player names. All 72 records passed structural validation and the scores remained unchanged.

Within each passage the evaluator pairs each prediction with at most one reference sharing its event type, yardage and normalized scorer. Name normalization folds case and removes spacing and punctuation. Repeated keys pair in text order. For v1 across the ten passages, 39 of 41 predictions matched 72 references (precision 95.1%, recall 54.2%, F1 69.0%). Field accuracy is conditional on these 39 matches, includes null agreement and is especially optimistic for fields used to match. Exact order agreed on 23/39. Missing earlier plays can shift the order of subsequent records. The small reference set and limited independent review limit interpretation. Coordinated descriptions and scores without a local explicit scoring phrase are sources of missed events.

## Where v1 lost matches

The evaluator counted 33 unmatched references and two unmatched predictions. Manual comparison found 31 omitted plays and two detected plays with incorrect scorer fields. Those two errors account for both false positives. The safety lacked Elvis Dumervil and the kicker was recorded as “Oakland’s Sebastian Janikowski”.

Each reference appears once below. For example, 1087.2 means event 2 of `nfl_1087`. Counts describe these ten passages only.

| Cause | Count | Gold references | Candidate change |
|---|---:|---|---|
| Field-goal lists | 10 | 1087.2, 1087.3, 257.2, 257.3, 257.6, 257.7, 2365.6, 2365.7, 844.6, 844.7 | Split shared distances, including parenthetical lists and a yard unit that appears only once. |
| Shared passer | 6 | 1604.9, 2365.3, 2365.4, 2365.5, 2365.10, 2365.11 | Carry the passer across linked throws. Resolve the quarter separately at each distance because the period changes mid-list in 2365. |
| Single field goals | 5 | 2365.2, 2365.8, 1745.13, 1581.4, 1581.5 | Handle placekicker titles, alternate verbs and a kicker referred to later as “he”. |
| Other explicit TD passes | 5 | 257.1, 257.9, 257.11, 2365.9, 844.9 | Allow an unnamed passer, “from X to Y” and joint subject phrasing. Leave absent passers null. |
| Returns | 2 | 1604.6, 844.4 | Recognize strip-and-score wording and modifiers before kickoff. Preserve source offsets around HTML entities. |
| Interrupted rushing phrase | 1 | 1604.1 | Allow intervening descriptions without assigning the run to the injured player named in parentheses. |
| Implied touchdowns | 2 | 257.8, 257.10 | Keep the reviewed labels. Avoid treating ordinary passes or runs as scores solely because they have yardage. |
| Scorer mismatches | 2 | 2365.1, 1581.3 | Capture the defender credited with the safety and exclude the possessive team prefix from the kicker name. |

Lists account for 16 of 33 unmatched references. Two passages (2365 and 257) account for 20 of 33, so check candidate rules on other training examples before generalizing. Start with shared distances and passers if R4’s routed errors support that priority. Test ordinary non-scoring plays, repeated distances, duplicate matches, quarter changes and trailing quarter phrases. Compare extraction scores and rerun System C on internal dev with the same fallback and routing policy to isolate the effect. Final priorities depend on R4’s labels.

## V2 internal-dev results

V2 expands coordinated field goals and touchdown passes into individual records. A shared passer can carry across linked throws within a sentence. Each throw uses its own location for quarter tracking, even when its evidence starts at the shared passer. Additional rules handle returns, safety attribution, alternative scoring phrases and trailing quarter markers. Player cleanup removes common position titles and possessive team prefixes.

| Version | Matched | Predicted | Reference | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| v1 | 39 | 41 | 72 | 95.1% | 54.2% | 69.0% |
| v2 | 70 | 70 | 72 | 100% | 97.2% | 98.6% |

We used these same ten passages to design the rules, so the improvement measures development progress. The held-out evaluation below uses separate passages. The two implied touchdowns in `nfl_257` remain unmatched because a pass or run with yardage alone provides weak scoring evidence. Order agrees on 68 of 70 matches. All other evaluated fields agree on those matches, subject to the matching and null-agreement limitations above.

The first v2 pass produced 1,028 events and answered 21 of the 107 saved programs exactly. After R4’s review, we expanded possessive and coordinated kicks, alternative passing phrases, player names and end-zone recoveries. Missing yardage remains null. Evidence can include the preceding sentence for a shared kicker. The sentence index identifies the scoring clause.

## Intermediate v2 development comparison

This comparison used the router and executor at `48ac97c`, the original records from `R4_dev_review.zip` and the supplied `A_dev.jsonl`. Across 4,146 dev questions, routed answers increased from 286 to 316. Exact match rose from 43.584% to 44.911% and F1 from 48.023% to 49.354%. There were 67 gains and 12 losses in exact match.

Separately, replaying the saved programs for 88 original and 19 follow-up extraction questions without fallback yielded 0 exact matches with v1 and 67 with v2. Of the 40 remaining questions, 24 returned a different answer, 15 abstained as unsupported and one lacked a required field. Answer mismatches can involve name matching, answer formatting, ambiguous scoring context or missing plays. Replay does not establish that each record is correct.

All 1,229 v2 events across 296 passages passed structural validation. The ten tuning passages still score 70/72 with 98.6% extraction F1. Neither comparison measures held-out performance.

To reproduce the comparison, extract the original records from the review ZIP and supply both labeled files. The command uses the checked-out QA code, so record its revision when comparing later runs.

    unzip -p ~/Downloads/R4_dev_review.zip data/processed/records_dev.jsonl > outputs/records_dev_v1.jsonl
    python -m src.extraction.compare_dev --questions data/processed/dev.jsonl --fallback ~/Downloads/A_dev.jsonl --v1 outputs/records_dev_v1.jsonl --v2 data/processed/records_dev.jsonl --review ~/Downloads/routed_errors_labeled.jsonl ~/Downloads/routed_errors_followup.jsonl --output outputs/r3_handoff

## Reproduction from the project root

After the data preparation step in the README, run:

    python -m src.extraction.extractor data/processed/train.jsonl data/processed/records_train_v2.jsonl
    python -m src.extraction.extractor data/processed/dev.jsonl data/processed/records_dev.jsonl
    python -m src.extraction.eval_extraction --gold annotations/gold_events_dev.jsonl --pred data/processed/records_dev.jsonl --split dev > outputs/extraction_metrics_dev.json
    python -m pytest -q

The metrics file can be passed directly to make_tables.py with --extraction-metrics. Keep the original v1 training records for reproducing System B. The optional train command above writes a separate v2 file.

## Final dev records

296 passages, 1,231 events. SHA-256 bc74f669e7d65adeb20c622be44aeb7fed51cd05b5b94fd8478ebe3ed1c19171

Relative to 6d062ff, two passages changed. Added Jed Collins's Q2 1-yard rushing touchdown (nfl_2261) and Prater's Q4 48-yard field goal (nfl_2745). The 43-yard attempt was void. R4's reported 90/107 and 45.90 EM / 50.33 F1 apply to the previous records. With the final records and frozen routing policy, System C scored [45.95 EM / 50.38 F1](data_setup.md#final-pre-freeze-system-c-comparison) on internal dev.

## Held-out extraction results (R3.8)

On the 20 annotated test passages, the frozen extractor matched 111 of 167 gold events and produced 114 predictions. Precision was **97.37%**, recall **66.47%** and F1 **79.00%**. The 56 unmatched references account for most of the errors, alongside three unmatched predictions. The 98.6% dev F1 came from ten passages used to refine the rules, which limits comparison with held-out performance.

Among the 111 matched events, quarter agreed for 108 (97.30%), sentence index for 104 (93.69%) and event order for 86 (77.48%). Missing plays can shift the order of later events. Event type, yards, scorer and passer agreed on all matches. Matching uses type, yards and normalized scorer, and field accuracy includes null agreement.

The official records matched the [freeze manifest](results/freeze_manifest.json). The evaluator from v-freeze (4472e44) scored the released annotations from dcbb940. The [metrics JSON](results/extraction_metrics_test.json) uses fractions.

    python -m src.extraction.eval_extraction --gold annotations/gold_events_test.jsonl --pred data/processed/records_test.jsonl --split test

The 56 unmatched references included 20 field goals, 18 passing touchdowns,
12 rushing touchdowns and six other events. R1 reproduced the delivered
metrics from the frozen records. [Table 6](results/tables.md#6_extraction)
reports both splits as fractions. The [error review](error_analysis.md)
examines how missing events affect QA.
