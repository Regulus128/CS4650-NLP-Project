"""Train-only template frequencies and heuristic category × answer-type counts."""
import argparse
from collections import Counter, defaultdict
import re
from pathlib import Path

from src.analysis.categorize import categorize
from src.data.prepare import sha256
from src.eval.evaluate import load_jsonl, write_json

# Keep question operators, ordinals, and football abbreviations informative.
PROTECTED = set("Who What Which When Where How Did Does Do Was Were Is Are In During After Before The A An And Of For To NFL AFC NFC TD QB RB WR TE FG First Second Third Fourth Last".lower().split())
CARDINAL = re.compile(r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)\b", re.I)
TOKEN = re.compile(r"[A-Za-z]+(?:['’.-][A-Za-z]+)*|\d+(?:[,.]\d+)*|[^\w\s]")


def mask_template(question):
    tokens = TOKEN.findall(question)
    result = []
    name_active = False
    for token in tokens:
        if token[0].isdigit() or CARDINAL.fullmatch(token):
            result.append("<NUM>")
            name_active = False
            continue
        is_name = token[0].isupper() and token.lower() not in PROTECTED
        if is_name:
            if not name_active:
                result.append("<NAME>")
            name_active = True
            continue
        name_active = False
        result.append(token.lower())
    return " ".join(result)


def template_stats(rows, top_k=50):
    if top_k < 1:
        raise ValueError("top_k must be positive")
    counts = Counter(mask_template(r["question"]) for r in rows)
    categories = defaultdict(Counter)
    for row in rows:
        categories[categorize(row["question"])][row["answer_type"]] += 1
    return {"split": "train", "questions": len(rows), "unique_templates": len(counts),
            "masking": "Capitalized tokens/runs except question words and football abbreviations; numeric tokens and cardinal words. Heuristic, not NER.",
            "top_templates": [{"template": t, "count": n} for t, n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:top_k]],
            "category_by_answer_type": {k: dict(sorted(v.items())) for k, v in sorted(categories.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=Path("data/processed/train.jsonl"))
    parser.add_argument("--output", default="outputs/train_template_stats.json")
    parser.add_argument("--top-k", type=int, default=50)
    args = parser.parse_args()
    if args.train.name != "train.jsonl":
        parser.error("Use the processed train.jsonl; dev/test template mining is prohibited")
    result = template_stats(load_jsonl(args.train), args.top_k)
    result["source"] = str(args.train)
    result["source_sha256"] = sha256(args.train)
    write_json(args.output, result)
    print(f"Wrote {len(result['top_templates'])} templates from {result['questions']} train questions to {args.output}")


if __name__ == "__main__":
    main()
