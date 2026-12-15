# Intermediate development experiments

These comparisons used earlier records or routing policies. See the
[final development comparison](../report/data_setup.md#development-comparison)
for the model inputs used at freeze.

## Internal-dev comparisons before routing-policy selection

We evaluated the delivered predictions on all 4,146 internal-dev questions.
B gained 0.08 F1 points over A (95% paired interval −0.84 to +1.01, exact
McNemar p = 1.00). Among the 2,590 primary number answers, F1 was 38.97 for
A, 39.10 for B and 36.53 for C. These results give little evidence of a numeric
gain from adding event text to T5 in this run.

The initial C router used the executor for 286 questions (6.90%). On those IDs
it corrected 16 of A’s mistakes and lost 86 exact matches that A had answered
correctly. The other 184 had the same EM outcome. C’s routed F1 difference
was −24.07 points (95% interval −30.06 to −17.79). Across all questions, C’s
F1 difference was −1.66 points (−2.13 to −1.20). The exact McNemar p-value
was 9.13e−13 in both comparisons because every fallback preserved A’s answer.

To rehearse the oracle analysis, we reran the same router with R3’s dev event
annotations on all 166 questions belonging to those ten passages. EM/F1 rose
from 43.37/48.72 with extracted records to 44.58/49.92 with annotated records.
This small, assistant-annotated dev sample subsequently received targeted review by R3. The
full-dev router-oracle upper bound was 45.66 EM and 50.07 F1. The final
hypothesis tests use the held-out split after F.

## Early extractor changes

The first v2 pass produced 1,028 events and answered 21 of the 107 saved programs exactly. After R4’s review, we expanded possessive and coordinated kicks, alternative passing phrases, player names and end-zone recoveries. Missing yardage remains null. Evidence can include the preceding sentence for a shared kicker. The sentence index identifies the scoring clause.

## Intermediate v2 development comparison

This comparison used the router and executor at `48ac97c`, the original records from `R4_dev_review.zip` and the supplied `A_dev.jsonl`. Across 4,146 dev questions, routed answers increased from 286 to 316. Exact match rose from 43.584% to 44.911% and F1 from 48.023% to 49.354%. There were 67 gains and 12 losses in exact match.

Separately, replaying the saved programs for 88 original and 19 follow-up extraction questions without fallback yielded 0 exact matches with v1 and 67 with v2. Of the 40 remaining questions, 24 returned a different answer, 15 abstained as unsupported and one lacked a required field. Answer mismatches can involve name matching, answer formatting, ambiguous scoring context or missing plays. Replay does not establish that each record is correct.

All 1,229 v2 events across 296 passages passed structural validation. The ten tuning passages still score 70/72 with 98.6% extraction F1. Neither comparison measures held-out performance.

The replay depended on private review files. The original comparison
utility is [compare_dev.py](../src/extraction/compare_dev.py).

## Final corrections

Relative to 6d062ff, two passages changed. Added Jed Collins's Q2 1-yard rushing touchdown (nfl_2261) and Prater's Q4 48-yard field goal (nfl_2745). The 43-yard attempt was void. R4's reported 90/107 and 45.90 EM / 50.33 F1 apply to the previous records. With the final records and frozen routing policy, System C scored [45.95 EM / 50.38 F1](../report/data_setup.md#development-comparison) on internal dev.
