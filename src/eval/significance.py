"""Paired question bootstrap for F1 and exact two-sided McNemar on EM."""
import argparse
import json
import numpy as np
from scipy.stats import binomtest

from src.eval.evaluate import load_jsonl, read_subset, score_rows, write_json


def compare(a, b, resamples=10000, seed=42):
    if not a or len(a) != len(b) or [r["query_id"] for r in a] != [r["query_id"] for r in b]:
        raise ValueError("Systems must be aligned on the same nonempty query IDs")
    if resamples < 1:
        raise ValueError("resamples must be positive")
    delta = np.array([rb["f1"] - ra["f1"] for ra, rb in zip(a, b)], dtype=float)
    rng = np.random.default_rng(seed)
    boot = np.empty(resamples)
    # Bound index-array memory for large splits.
    batch = max(1, min(128, 1_000_000 // len(delta)))
    for start in range(0, resamples, batch):
        size = min(batch, resamples - start)
        boot[start:start + size] = delta[rng.integers(0, len(delta), (size, len(delta)))].mean(axis=1)
    a_only = sum(ra["em"] == 1 and rb["em"] != 1 for ra, rb in zip(a, b))
    b_only = sum(rb["em"] == 1 and ra["em"] != 1 for ra, rb in zip(a, b))
    discordant = a_only + b_only
    return {"n": len(a), "direction": "second system minus first system", "units": "percentage points",
            "f1_difference": float(delta.mean() * 100),
            "f1_ci95": (np.quantile(boot, [0.025, 0.975]) * 100).tolist(),
            "bootstrap": {"resamples": resamples, "seed": seed, "unit": "question", "method": "paired percentile"},
            "mcnemar": {"a_only_correct": a_only, "b_only_correct": b_only,
                        "p_value": float(binomtest(a_only, discordant, 0.5).pvalue) if discordant else 1.0}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a", required=True)
    parser.add_argument("--b", required=True)
    parser.add_argument("--gold", required=True)
    parser.add_argument("--subset")
    parser.add_argument("--resamples", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output")
    args = parser.parse_args()
    gold, subset = load_jsonl(args.gold), read_subset(args.subset)
    a = score_rows(gold, load_jsonl(args.a), subset)
    b = score_rows(gold, load_jsonl(args.b), subset)
    result = compare(a, b, args.resamples, args.seed)
    result["missing_predictions"] = {"a": sum(r["missing_prediction"] for r in a), "b": sum(r["missing_prediction"] for r in b)}
    if args.output:
        write_json(args.output, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
