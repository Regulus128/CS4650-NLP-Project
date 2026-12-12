# Data, evaluation, and experimental setup (R1 draft)

## Data

We use the original DROP release, which contains 77,409 training questions and
9,536 official development questions across all domains. These counts were
verified against the downloaded JSON. We retain passages whose IDs begin with
`nfl_`. We sort the original training passage IDs, shuffle them using Python's
`random.Random(42)`, and reserve the first `ceil(0.10 * N)` passages for internal
development. Official development is reserved for the final test set. No passage
ID or source question ID overlaps across the three splits.

| Split | Passages | Questions | Number | Single span | Multiple spans | Date |
|---|---:|---:|---:|---:|---:|---:|
| Train | 2,663 | 37,432 | 23,410 | 11,797 | 2,222 | 3 |
| Internal dev | 296 | 4,146 | 2,590 | 1,295 | 261 | 0 |
| Test (official dev) | 188 | 2,796 | 1,788 | 897 | 111 | 0 |

Answer-type counts use the primary annotation. All answer alternatives are
preserved for scoring. Official train, and therefore internal dev, normally
contains only the primary answer. Official dev additionally supplies validated
answers. One official-dev NFL passage contains two questions with the same
source query ID and different text. We retain both rows, add `__duplicate_2` to
the second processed ID, and retain its original ID in `source_query_id`.
Thus prediction IDs are unique without removing any question.

Source archive SHA-256:
`39d2278a29fd729de301b111a45f434c24834f40df8f4ff116d864589e3249d6`.
Source JSON hashes, counts, and split settings are saved in
`outputs/data_stats.json`. Dataset and evaluator provenance are documented in
the README and `src/eval/UPSTREAM.md`.

## Metrics

We use the unmodified official DROP answer converter and EM/F1 implementation.
For each question we compute EM and F1 against every nonempty reference answer
and maximize each metric independently. Multi-span answers use the official
alignment and numerical matching rules. We average per-question scores and
report percentages. Missing predictions contribute zero and are counted
explicitly. Invalid or duplicate IDs are rejected. Answer-type breakdowns use
the primary reference type consistently, rather than changing with the model's
best-matching alternative.

Train template statistics mask capitalized name candidates and numeric
expressions. Limitations include lowercase names, capitalized common words,
and incomplete number-word normalization.

## Question categories

[Table 4](results/tables.md#4_categories) reports two breakdowns. Fixed
question-text rules assign approximate categories to all 2,796 questions.
For P1, we sampled 150 unique processed test IDs without replacement using
`random.Random(42).sample(sorted(test_query_ids), 150)`.

Four worksheets each covered 50 questions. Two covered the same 50 and
the other two covered 100 additional questions. We paired labels by question
ID before resolving disagreements. The two overlapping worksheets agreed
on 42 of 50 questions (84%). Expected agreement from the category frequencies
was 18.92%, giving unweighted Cohen’s κ = 0.803. This measures agreement
between worksheets. Reviewer independence has not been verified.

The [final labels](../annotations/question_categories.csv) retain the 42 matches
and the 100 singly labeled items. For the eight differences, the question and
passage determined the final category. For example, retrieving several stated
distances counts as lookup, while adding distances counts as arithmetic.
These decisions did not enter the agreement calculation.

The sample contains 37 comparisons or superlatives, 34 counts, 32 lookups,
22 arithmetic questions, 15 ordering questions, 8 multi-step questions and
2 other cases. All systems use the same IDs. Category scores are descriptive,
especially for the smallest groups.

## Comparisons and significance

We compare all systems on identical question IDs. The routed subset is defined
by System C's `routed=true`; A and B are evaluated on exactly that same subset.
The routing rate uses all questions as the denominator. Comparisons use a paired
bootstrap of per-question F1 differences (candidate minus A), with 10,000
resamples, seed 42, and a 95% percentile interval. Both systems use the same
sampled question indices. Differences and interval bounds are reported in
percentage points. The exact two-sided McNemar test conditions on discordant
EM outcomes and uses a Binomial(n, 0.5) test; with no discordances, p=1.

Question-level resampling follows the plan but does not model correlation among
questions sharing a passage. Intervals are pointwise, not corrected for multiple
comparisons. These limitations should accompany the final results.

Router-oracle reports the independent per-question maxima of A/C EM and F1 as
an optimistic bound. C-oracle comparisons restrict ordinary C to precisely the
same gold-record passages and require all questions from those passages.

## Freeze and gold release protocol

R3/R4 use only train and internal dev before F; R1 keeps event-gold annotations
sealed until G. Task F freezes extraction, QA, and baseline code, routing
policy, and checkpoints after the real dev dry run. The checkpoint paths and
hashes are recorded in `report/results/freeze_manifest.json`, and the reviewed
revision receives the annotated `v-freeze` tag.

Test records (R3.7) and A predictions (R2.6) follow F. B predictions also require
test records; C predictions (R4.6) require records and A's fallback predictions.
Each test prediction file is generated once. R1 records the completed test
event-gold SHA-256 before any test score is shown, then releases the gold under
G after F and R1.5. G is independent of R1.7. R3.8 evaluates test extraction and
R4.7 computes diagnostics after G.

Before scoring, verify each input hash against the manifest. R1.7 can produce
main tables while extraction/oracle inputs are pending, then regenerate tables
from the same frozen predictions when they arrive. Generated working files
remain in `outputs/`; reviewed final copies go in `report/results/`. Any
post-freeze bug fix must document before/after results.

Per-template analysis follows plan §4.4: `template_id` is T1–T10 whenever parsing
matches, even if execution abstains, and null otherwise. We report both the
matched-question and routed-question subsets, comparing all systems on the
same IDs within each subset. Coverage uses all questions as the denominator;
the within-template routing rate uses matched questions as the denominator.

## Model setup

R2 trained separate T5-base models for A and B on an NVIDIA GeForce RTX 5070
with PyTorch 2.7.1+cu128, BF16 and gradient checkpointing. Each run used seed
42, AdamW at 1e-4, three epochs and an effective batch of 32 (four examples
per microbatch, eight accumulation steps). Input sequences were limited to 512
tokens and targets to 32. Both runs selected checkpoint step 3510 by internal-dev
F1. Predictions used four beams and up to 32 generated tokens. Adding v1
event records increased input truncation from 13.75% to 20.86% on train and
from 15.61% to 28.32% on dev. These settings come from R2’s delivered run
configurations and summaries. See [neural model methods](neural_models.md).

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

## Final pre-freeze System C comparison

R1 reproduced all 4,146 delivered predictions with the merged router, R3’s
final records and templates T1, T2, T3, T4 and T7 enabled. C routed 398
questions, used A for the other 3,748 and scored 45.95 EM / 50.38 F1.
Compared with A, C gained 49 exact matches and lost 21. The paired F1 gain
was 0.69 points (95% interval 0.32 to 1.06). The policy was selected on this
internal-dev split. The refreshed B delivery scored 45.13 EM / 49.58 F1, compared with
45.30 EM / 49.77 F1 for B with v1 records. Across the same questions, 340
predictions changed, gaining 61 exact matches and losing 68.

## Event-gold annotation provenance

R1 sampled 20 test passages using seed 42. An AI assistant transcribed the
scoring plays from passage text. At R1’s request, an AI assistant then read
all 20 passages into a separate worksheet before comparing it with the draft
and its ambiguity notes. Both readings identified the same 167 individually
described plays. Adjudication changed three quarter assignments and added
146 scoring-team names supported by the evidence sentences.

Coordinated scoring plays have separate records and can share evidence spans.
Player stat totals, duplicate recaps and conversions are excluded. Ambiguous
multiplicities follow the explicitly described plays, with decisions recorded
privately. Missing fields remain null. The validator checked sample membership,
schema, order, surface forms and source spans. R1 recorded the reviewed file’s
SHA-256 before test scoring and approved that version on December 10, 2026.
At G, R1 releases the approved event file. The worksheet and passage-level
decisions stay private.
