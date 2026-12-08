"""Deterministic lossless gzip storage for large raw paired-gate records.

`compress(path)` writes `path.gz` (gzip, mtime 0, no embedded filename), verifies
the round trip byte-for-byte, removes the original and returns the uncompressed
SHA-256/size plus the compressed SHA-256. `read_bytes(path)` transparently
reads `path` or `path.gz`. Usage as a tool, for an existing run directory:

  python3 rawstore.py RUN_DIR      # converts control/ and current/ raw files,
                                   # writes RUN_DIR/raw-compression.json (exclusive)
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import sys

RAW_SUFFIXES = (".stdout", ".stderr", ".trace.json")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compress(path: Path) -> dict:
    path = Path(path)
    data = path.read_bytes()
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, compresslevel=6, mtime=0) as handle:
        handle.write(data)
    packed = buffer.getvalue()
    assert gzip.decompress(packed) == data
    target = path.with_name(path.name + ".gz")
    with target.open("xb") as handle:
        handle.write(packed)
    assert gzip.decompress(target.read_bytes()) == data
    os.remove(path)
    return {"sha256": sha(data), "bytes": len(data), "gz_sha256": sha(packed), "gz_bytes": len(packed)}


def read_bytes(path: Path) -> bytes | None:
    path = Path(path)
    if path.exists():
        return path.read_bytes()
    packed = path.with_name(path.name + ".gz")
    if packed.exists():
        return gzip.decompress(packed.read_bytes())
    return None


def read_text(path: Path, errors: str = "replace") -> str:
    data = read_bytes(path)
    return "" if data is None else data.decode("utf-8", errors=errors)


def convert_run(run: Path) -> dict:
    run = Path(run)
    record_path = run / "raw-compression.json"
    assert not record_path.exists(), "refusing to overwrite an existing conversion record"
    files = {}
    for side in ("control", "current"):
        for path in sorted((run / side).iterdir()):
            if path.name.endswith(RAW_SUFFIXES):
                files[side + "/" + path.name] = compress(path)
    checked = mismatched = 0
    comparison = run / "comparison.json"
    if comparison.exists():
        report = json.loads(comparison.read_text())
        for row in report.get("records", []):
            stem = "%04d" % row["index"]
            for side, values in row["sides"].items():
                for kind in ("stdout", "stderr"):
                    entry = files.get(side + "/" + stem + "." + kind)
                    if entry is not None:
                        checked += 1
                        mismatched += entry["sha256"] != values[kind + "_sha256"]
    result = {"scope": "Lossless deterministic gzip conversion of raw stdout/stderr/trace records; "
                       "uncompressed SHA-256 retained per file and checked against comparison.json.",
              "files": files, "stdout_stderr_checked_against_comparison": checked,
              "mismatches": mismatched,
              "uncompressed_bytes": sum(v["bytes"] for v in files.values()),
              "compressed_bytes": sum(v["gz_bytes"] for v in files.values())}
    assert mismatched == 0, "raw file differs from the hash recorded at run time"
    with record_path.open("x") as handle:
        json.dump(result, handle, indent=1, sort_keys=True)
        handle.write("\n")
    return result


if __name__ == "__main__":
    out = convert_run(Path(sys.argv[1]))
    print(json.dumps({k: out[k] for k in ("stdout_stderr_checked_against_comparison", "mismatches",
                                          "uncompressed_bytes", "compressed_bytes")}))


def load_trace(path):
    """Aggregate one historical trace file: the main record plus forked-worker lines (R17).

    Returns None when absent/empty. Worker episodes are appended with `worker_pid`
    set; `workers` counts worker lines. The main record is the first non-worker line.
    """
    text = read_text(Path(path), errors="strict")
    if not text.strip():
        return None
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    main = next((row for row in rows if row.get("status") != "worker"), None)
    record = dict(main) if main else {"status": "missing_main_record", "episodes": []}
    record["episodes"] = list(record.get("episodes", []))
    workers = [row for row in rows if row.get("status") == "worker"]
    for row in workers:
        record["episodes"].extend(dict(episode, worker_pid=row["pid"]) for episode in row["episodes"])
    record["workers"] = len(workers)
    return record
