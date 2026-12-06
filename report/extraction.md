# Methods and internal-dev results

We scan each unique NFL passage for scoring phrases in narrative order. The extractor preserves character offsets in the original passage, numbers sentences from zero and events from one, and carries the most recent explicit quarter forward. Overtime is quarter five. Ordered regular expressions handle touchdown passes, scoring runs, field goals, enumerated field-goal distances, return touchdowns and explicit safeties. At the same start offset the longest matching phrase takes priority. Player names retain their surface forms. Unknown fields are null, including team throughout v1. The serializer emits ordered event summaries for System B.

For development evaluation, we sampled ten passage IDs from sorted internal-dev IDs using Python's Random(42). An AI assistant read the passages and independently transcribed scoring plays before scoring the extractor. The annotations have not had a second human review. Two passages contained no described scoring plays. Coordinated clauses can describe several scores; each score receives its own record. Conversions and recap totals are excluded. Team attribution is omitted in this mini-set.

Within each passage the evaluator pairs each prediction with at most one reference sharing its event type, yardage and normalized scorer. Name normalization folds case and removes spacing and punctuation. Repeated keys pair in text order. Across the ten passages, 39 of 41 predictions matched 72 references (precision 95.1%, recall 54.2%, F1 69.0%). Field accuracy is conditional on these 39 matches, includes null agreement and is especially optimistic for fields used to match. Exact order agreed on 23/39. Missing earlier plays can shift the order of subsequent records. The small reference set and lack of independent review limit interpretation. Coordinated descriptions and scores without a local explicit scoring phrase are sources of missed events.

## Reproduction from the project root

After the data preparation step in the README, run:

    python -m src.extraction.extractor data/processed/train.jsonl data/processed/records_train.jsonl
    python -m src.extraction.extractor data/processed/dev.jsonl data/processed/records_dev.jsonl
    python -m src.extraction.eval_extraction --gold annotations/gold_events_dev.jsonl --pred data/processed/records_dev.jsonl --split dev > outputs/extraction_metrics_dev.json
    python -m pytest -q

The metrics file can be passed directly to make_tables.py with --extraction-metrics. Extractor v2 awaits R4's routed dev error log.
