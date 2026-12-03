"""Prepare the NFL subset of the original DROP release (plan §4.1)."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import urllib.request
import zipfile

from src.eval.drop_eval import answer_json_to_strings

DROP_URL = "https://s3-us-west-2.amazonaws.com/allennlp/datasets/drop/drop_dataset.zip"
DROP_SHA256 = "39d2278a29fd729de301b111a45f434c24834f40df8f4ff116d864589e3249d6"
RAW_NAMES = ("drop_dataset_train.json", "drop_dataset_dev.json")


def sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def download(raw_dir):
    """Cache the official archive, verify it, and extract only the two JSON files."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    archive = raw_dir / "drop_dataset.zip"
    if not archive.exists():
        temporary = archive.with_suffix(".zip.part")
        try:
            with urllib.request.urlopen(DROP_URL, timeout=120) as response:
                with temporary.open("wb") as handle:
                    shutil.copyfileobj(response, handle)
            if sha256(temporary) != DROP_SHA256:
                raise ValueError("Downloaded DROP archive checksum mismatch")
            temporary.replace(archive)
        finally:
            temporary.unlink(missing_ok=True)
    if sha256(archive) != DROP_SHA256:
        raise ValueError("Cached DROP archive checksum mismatch")
    with zipfile.ZipFile(archive) as bundle:
        for name in RAW_NAMES:
            matches = [n for n in bundle.namelist() if Path(n).name == name]
            if len(matches) != 1:
                raise ValueError(f"Expected exactly one {name} in archive")
            with bundle.open(matches[0]) as source, (raw_dir / name).open("wb") as target:
                shutil.copyfileobj(source, target)


def examples(dataset, passage_ids, include_validated):
    rows = []
    seen = {}
    reserved_ids = {qa["query_id"] for pid in passage_ids for qa in dataset[pid]["qa_pairs"]}
    for passage_id in sorted(passage_ids):
        passage = dataset[passage_id]
        for qa in passage["qa_pairs"]:
            primary, answer_type = answer_json_to_strings(qa["answer"])
            answers = [list(primary)]
            if include_validated:
                answers.extend(list(answer_json_to_strings(a)[0])
                               for a in (qa.get("validated_answers") or []))
            query_id = qa["query_id"]
            row = dict(query_id=query_id, passage_id=passage_id,
                             passage=passage["passage"], question=qa["question"],
                             answers=answers, answer_type=answer_type)
            if query_id in seen:
                if seen[query_id][0] != passage_id:
                    raise ValueError("Duplicate source query_id across passages")
                seen[query_id][1] += 1
                unique_id = f"{query_id}__duplicate_{seen[query_id][1]}"
                if unique_id in reserved_ids:
                    raise ValueError("Generated query_id collides with a source ID")
                row.update(query_id=unique_id, source_query_id=query_id)
            else:
                seen[query_id] = [passage_id, 1]
            rows.append(row)
    return rows


def build_splits(train, official_dev, seed=42, dev_fraction=0.1):
    if not 0 < dev_fraction < 1:
        raise ValueError("dev_fraction must be between 0 and 1")
    ids = sorted(pid for pid in train if pid.startswith("nfl_"))
    test_ids = sorted(pid for pid in official_dev if pid.startswith("nfl_"))
    if len(ids) < 2 or not test_ids:
        raise ValueError("Need at least two NFL train passages and one NFL test passage")
    random.Random(seed).shuffle(ids)
    n_dev = math.ceil(len(ids) * dev_fraction)
    if n_dev >= len(ids):
        raise ValueError("dev_fraction leaves no training passages")
    passage_sets = {"train": set(ids[n_dev:]), "dev": set(ids[:n_dev]), "test": set(test_ids)}
    seen = set()
    for split, passage_ids in passage_sets.items():
        if seen & passage_ids:
            raise ValueError(f"Passage leakage involving {split}")
        seen.update(passage_ids)
    splits = {name: examples(official_dev if name == "test" else train, pids,
                             include_validated=name != "train")
              for name, pids in passage_sets.items()}
    seen_queries = set()
    source_splits = {}
    for name, rows in splits.items():
        if not rows:
            raise ValueError(f"Empty {name} split")
        for row in rows:
            query_id = row["query_id"]
            if not isinstance(query_id, str) or not query_id or query_id in seen_queries:
                raise ValueError(f"Invalid or duplicate query_id in {name}: {query_id!r}")
            seen_queries.add(query_id)
            source_id = row.get("source_query_id", query_id)
            if source_id in source_splits and source_splits[source_id] != name:
                raise ValueError(f"Source query_id leakage involving {name}")
            source_splits[source_id] = name
    return splits


def prepare(raw_dir, output_dir, stats_path, seed=42, dev_fraction=0.1):
    raw_dir, output_dir, stats_path = map(Path, (raw_dir, output_dir, stats_path))
    paths = [raw_dir / name for name in RAW_NAMES]
    datasets = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    splits = build_splits(*datasets, seed=seed, dev_fraction=dev_fraction)
    stats = {
        "seed": seed, "dev_fraction": dev_fraction,
        "split_method": "sorted passage IDs; Python Random(seed).shuffle; ceil(N*fraction) dev",
        "test_source": "official DROP dev; sealed until task F (v-freeze)",
        "source_url": DROP_URL,
        "source_sha256": {p.name: sha256(p) for p in paths},
        "splits": {name: {"passages": len({r["passage_id"] for r in rows}),
                           "questions": len(rows),
                           "disambiguated_query_ids": sum("source_query_id" in r for r in rows),
                           "answer_types": dict(sorted(Counter(r["answer_type"] for r in rows).items()))}
                   for name, rows in splits.items()},
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in splits.items():
        with (output_dir / f"{name}.jsonl").open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    stats_path.parent.mkdir(parents=True, exist_ok=True)
    stats_path.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Download/verify/extract original release")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--stats-path", type=Path, default=Path("outputs/data_stats.json"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dev-fraction", type=float, default=0.1)
    args = parser.parse_args()
    if args.download:
        download(args.raw_dir)
    stats = prepare(args.raw_dir, args.output_dir, args.stats_path, args.seed, args.dev_fraction)
    print(json.dumps(stats["splits"], indent=2))


if __name__ == "__main__":
    main()
