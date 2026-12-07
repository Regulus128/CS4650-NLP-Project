"""Select sealed annotation passage IDs; does not create gold event annotations."""
import argparse
from pathlib import Path
import random

from src.data.prepare import sha256
from src.eval.evaluate import load_jsonl, write_json


def sample_passages(rows, count=20, seed=42):
    ids = sorted({row["passage_id"] for row in rows})
    if not 1 <= count <= len(ids):
        raise ValueError("Sample size must be between 1 and the number of passages")
    return sorted(random.Random(seed).sample(ids, count))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", default="data/processed/test.jsonl")
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("annotations/test_passage_ids.txt"))
    args = parser.parse_args()
    ids = sample_passages(load_jsonl(args.gold), args.count, args.seed)
    content = "\n".join(ids) + "\n"
    if args.output.exists() and args.output.read_text(encoding="utf-8") != content:
        raise ValueError("Existing annotation sample differs; use a new output path instead of replacing it")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(content, encoding="utf-8")
    write_json(args.output.with_suffix(".metadata.json"), {
        "seed": args.seed, "count": args.count, "source_sha256": sha256(args.gold),
        "status": "Sample selected only; event annotation/review is managed separately. Sealed until task G.",
    })
    print(f"Selected {len(ids)} sealed passage IDs in {args.output}; no event annotations created")


if __name__ == "__main__":
    main()
