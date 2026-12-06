"""Score within gold passages. Pair duplicate keys in narrative order."""
import argparse
from collections import Counter, defaultdict, deque
import json
from pathlib import Path
import re
import unicodedata


def key(event):
    name = unicodedata.normalize("NFKC", event["scorer"] or "").casefold()
    return event["event_type"], event["yards"], re.sub(r"[\W_]+", "", name)


def load(path):
    passages = {}
    with path.open() as source:
        for row in map(json.loads, source):
            pid = row["passage_id"]
            if pid in passages:
                raise ValueError(f"Duplicate passage {pid}")
            passages[pid] = row["events"]
    return passages


def evaluate(gold, predictions):
    matched = predicted = expected = 0
    fields = ("event_type", "yards", "scorer", "passer", "quarter", "order", "sent_idx")
    correct = Counter()
    for pid, references in gold.items():
        candidates = defaultdict(deque)
        for event in predictions[pid]:
            candidates[key(event)].append(event)
        predicted += len(predictions[pid])
        expected += len(references)
        for reference in references:
            group = candidates[key(reference)]
            if group:
                event = group.popleft()
                matched += 1
                correct.update(f for f in fields if event[f] == reference[f])
    return {"matched": matched, "predicted": predicted, "gold": expected,
            "precision": matched / predicted if predicted else 0,
            "recall": matched / expected if expected else 0,
            "f1": 2 * matched / (expected + predicted) if expected + predicted else 0,
            "scale": "fraction",
            "field_accuracy": {f: correct[f] / matched if matched else None for f in fields}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--pred", type=Path, required=True)
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    args = parser.parse_args()
    print(json.dumps({args.split: evaluate(load(args.gold), load(args.pred))}, indent=2))


if __name__ == "__main__":
    main()
