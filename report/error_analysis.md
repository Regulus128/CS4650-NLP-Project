# Error analysis on the frozen test run

We sampled processed query IDs uniformly without replacement within each of
three groups. Each draw used Python Random(42) on sorted eligible IDs.
Disagreement means the official DROP exact-match comparison between the
two predicted answers was zero. Correctness uses all accepted references.
A question can belong to multiple groups. The 100 sample positions cover 86
distinct IDs, including repeated question wording under different IDs.

An AI assistant reviewed the passages, predictions, programs and extracted
records. The explanations and primary error labels are AI judgments.
The [sample IDs and exact-match outcomes](results/error_samples.json) link to
the [case notes](../annotations/error_review.csv) by query ID.

## A versus C on routed questions

Among 109 routed disagreements, the sample of 50 contained 24 questions
where only A received exact match and 14 where only C did. Both matched
on eight and neither matched on four. Multiple accepted answers explain how
two different predictions could both earn credit. Across **all 323 routed
questions**, C gained 34 exact matches and lost 50 relative to A.

## Primary causes of routed C errors

We assigned one primary label to each of 30 sampled errors out of 66 routed
exact-match misses. The sample spans 25 passages and 28 distinct
passage/question text pairs. Multiple questions can depend on one missing play.

| Primary cause | Questions |
|---|---:|
| Missing record | 26 |
| Name mismatch | 2 |
| Spurious record | 1 |
| Wrong field value | 1 |

No sampled question received wrong operation, wrong filter, formatting or
gold noise as its primary label. Conflicting references can still contribute
to a case. Of these 30 questions, A earned exact match on 22. The counts
describe this sample of failures, not the prevalence of errors on all questions.
[Table 8](results/tables.md#8_errors) uses only the [30 primary labels](../annotations/error_labels.csv).

## A versus B

Of 789 disagreements, we sampled 20. A alone matched on three, B alone on
two, both on one and neither on 14. For four questions B’s answer fit a
specific value or pattern in the serialized records. Six conflicted with
the operation on the available records and ten were inconclusive. An answer
can match an incomplete record list and still be wrong. The passage also
contains many of the same facts. These comparisons cannot establish whether
the model relied on the event input.

## Four examples

Query ID prefixes identify the corresponding case notes.

- **Missing play, 2676bb33.** Foster scored from eight and two yards. C had
  only the eight-yard run, so its minimum was too large. A returned two.
- **Correct ordering, 2cd96a0b.** Weddle returned an interception for a
  touchdown. Williams scored on a later run. A chose Weddle, while C selected
  Williams as the last scorer.
- **Name mismatch, d5d2d534.** The first passing touchdown was credited to
  Ponder. C returned the surname in the record, while A supplied the accepted
  full name Christian Ponder.
- **Ambiguous record use, 256b237a.** Three kick records mention Nedney and a
  fourth names the team. B returned three, consistent with counting explicit
  mentions. A matched the reference of four.
