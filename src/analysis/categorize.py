"""Deterministic, approximate question labels; not the R4 parser or manual labels."""
import argparse
import re

CATEGORIES = ("lookup", "count", "compare/superlative", "ordering", "arithmetic", "multi-step", "other")


def categorize(question):
    q = question.lower()
    arithmetic = bool(re.search(r"\b(total|combined|altogether|difference|sum)\b|how many (?:yards |points )?(?:more|fewer|less|longer)|how much (?:more|less|longer)", q))
    compare = bool(re.search(r"\b(longest|shortest|most|least|highest|lowest|more|fewer|longer|shorter)\b", q))
    ordering = bool(re.search(r"\b(first|second|third|fourth|last|final|earliest|latest)\b(?!\s+(?:quarter|half)\b)", q))
    if arithmetic and (re.search(r"\b(longest|shortest|highest|lowest)\b", q) or ordering):
        return "multi-step"
    if arithmetic:
        return "arithmetic"
    if compare:
        return "compare/superlative"
    if ordering:
        return "ordering"
    if re.match(r"how many\b", q) and not re.match(r"how many (yards|points|years)\b", q):
        return "count"
    if re.match(r"(who|which|what|when|where)\b|how many (yards|points|years)\b", q):
        return "lookup"
    return "other"


def main():
    from src.eval.evaluate import load_jsonl, write_json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    write_json(args.output, {r["query_id"]: categorize(r["question"]) for r in load_jsonl(args.gold)})


if __name__ == "__main__":
    main()
