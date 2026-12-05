"""Run one offline check, preserving exact command, inputs and raw output."""
from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def bindings():
    names = sorted((ROOT / "implementations").glob("*/agent.py"))
    names += sorted((ROOT / "implementations").glob("*/alternate.py"))
    names += sorted((ROOT / "tests").glob("test_*.py"))
    names += sorted((ROOT / "miners").glob("*/agent*.py"))
    names += sorted(HERE.rglob("*.py"))
    names += [ROOT / "prepare_miners.py", ROOT / "prepare_six_miners.py"]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in names}


def main():
    label, *command = sys.argv[1:]
    if command and command[0] == "--":
        command = command[1:]
    assert label.replace("-", "").replace("_", "").isalnum() and command
    log, output = HERE / (label + ".log"), HERE / (label + ".json")
    started_output = HERE / (label + "-started.json")
    if log.exists() or output.exists() or started_output.exists():
        raise SystemExit("Refusing to overwrite an existing check record")
    record = {"command": command, "cwd": str(ROOT), "python": sys.version,
              "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "environment": {key: os.environ.get(key) for key in ("ORO_PARITY_ARTIFACTS", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE")},
              "before": bindings(), "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    # Persist the exact starting inventory even if an independent adverse
    # discovery requires interrupting the runner before normal final emission.
    with started_output.open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    start = time.monotonic()
    with log.open("xb") as handle:
        result = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
    record.update(returncode=result.returncode, elapsed_seconds=time.monotonic() - start,
                  after=bindings(), stdout_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),
                  finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    output.write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps({"label": label, "returncode": result.returncode, "elapsed_seconds": record["elapsed_seconds"],
                      "inputs_stable": record["before"] == record["after"], "log": str(log.relative_to(ROOT))}), flush=True)
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
