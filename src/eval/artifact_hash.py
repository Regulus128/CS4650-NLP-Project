"""Fingerprint a file or a multi-file model checkpoint for the freeze manifest."""
import argparse
import hashlib
import json
from pathlib import Path

from src.data.prepare import sha256


def fingerprint(path):
    path = Path(path)
    if path.is_symlink():
        raise ValueError("Use a regular file or a directory containing regular files")
    if path.is_file():
        return {"kind": "file", "sha256": sha256(path)}
    if not path.is_dir():
        raise ValueError(f"Missing artifact: {path}")
    files = {}
    for entry in sorted(path.rglob("*")):
        if entry.is_symlink() or not (entry.is_file() or entry.is_dir()):
            raise ValueError(f"Unsupported checkpoint entry: {entry}")
        if entry.is_file():
            files[entry.relative_to(path).as_posix()] = sha256(entry)
    if not files:
        raise ValueError("Checkpoint directory contains no files")
    # Canonical JSON keeps the digest independent of the absolute path and host OS.
    payload = json.dumps(files, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    return {"kind": "directory", "method": "sha256-path-map-v1", "files": files,
            "sha256": hashlib.sha256(payload.encode("ascii")).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--expect", metavar="SHA256", help="Fail if the artifact differs from this digest")
    args = parser.parse_args()
    result = fingerprint(args.path)
    if args.expect is not None and result["sha256"] != args.expect.lower():
        parser.exit(1, f"Digest mismatch for {args.path}\n")
    print(json.dumps({"path": str(args.path), **result}, indent=2))


if __name__ == "__main__":
    main()
