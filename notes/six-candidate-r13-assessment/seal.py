"""Bind new assessment records without modifying the protected input tree."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEAL = HERE / "seal.json"
DOCUMENTS = [ROOT / "notes/six-candidate-r13-update-plan.md",
             ROOT / "notes/kevin-r13-feedback.md"]


def inventory():
    paths = sorted([path for path in HERE.rglob("*") if path.is_file() and path != SEAL]
                   + DOCUMENTS)
    return [{"path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size,
             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()} for path in paths]


def main():
    if sys.argv[1:] == ["--check"]:
        record = json.loads(SEAL.read_text())
        assert record["files"] == inventory(), "Assessment file set or bytes changed"
        print(json.dumps({"sealed_files_verified": len(record["files"]),
                          "seal_sha256": hashlib.sha256(SEAL.read_bytes()).hexdigest()}))
        return
    assert not sys.argv[1:]
    record = {"scope": "New round 13 assessment records and two decision documents only",
              "excluded": "seal.json itself", "files": inventory()}
    with SEAL.open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"sealed_files": len(record["files"]),
                      "seal_sha256": hashlib.sha256(SEAL.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
