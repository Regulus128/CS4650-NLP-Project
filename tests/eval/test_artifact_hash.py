from src.eval.artifact_hash import fingerprint


def test_checkpoint_digest_includes_names_and_contents(tmp_path):
    model = tmp_path / "best"
    model.mkdir()
    weights = model / "weights"
    weights.write_bytes(b"weights")
    first = fingerprint(model)
    moved = model.rename(tmp_path / "moved")
    assert fingerprint(moved) == first
    weights = (moved / "weights").rename(moved / "part-1")
    assert fingerprint(moved)["sha256"] != first["sha256"]
    second = fingerprint(moved)
    weights.write_bytes(b"updated")
    assert fingerprint(moved)["sha256"] != second["sha256"]
