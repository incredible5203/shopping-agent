"""Record one read-only assessment command without replacing earlier evidence."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def targets():
    record = json.loads((HERE / "before.json").read_text())
    paths = sorted({row[key] for row in record["targets"] for key in ("source", "artifact")})
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}


def main():
    label, *command = sys.argv[1:]
    if command and command[0] == "--":
        command = command[1:]
    assert label.replace("-", "").isalnum() and command
    output, raw = HERE / (label + ".json"), HERE / (label + ".log")
    started = HERE / (label + "-started.json")
    assert not any(path.exists() for path in (output, raw, started))
    record = {"command": command, "cwd": str(ROOT), "python": sys.version,
              "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "before": targets(), "environment": {key: os.environ.get(key) for key in
                  ("ORO_PARITY_ARTIFACTS", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE")}}
    with started.open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    start = time.monotonic()
    with raw.open("xb") as handle:
        run = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
    record.update(returncode=run.returncode, elapsed_seconds=time.monotonic() - start,
                  after=targets(), stdout_sha256=hashlib.sha256(raw.read_bytes()).hexdigest())
    with output.open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"label": label, "returncode": run.returncode,
                      "targets_stable": record["before"] == record["after"]}))
    raise SystemExit(run.returncode)


if __name__ == "__main__":
    main()
